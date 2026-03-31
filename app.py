
import os
from flask import Flask, render_template, request, redirect, url_for, flash, send_file, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from datetime import datetime
import qrcode
from io import BytesIO
from PIL import Image

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET', 'dev-secret-key')

# Database config
db_url = os.environ.get('DATABASE_URL')
if db_url:
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///attendance.db'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Login manager
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- Models ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    roll = db.Column(db.String(80), unique=True, nullable=False)
    section = db.Column(db.String(10), nullable=True)  # A, B, C, D, E

class ClassSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    section = db.Column(db.String(10), nullable=False)
    date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('class_session.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='present')  # present / absent
    student = db.relationship('Student')
    session = db.relationship('ClassSession')

# Create DB & default admin
db_initialized = False

@app.before_request
def init_db():
    global db_initialized
    if not db_initialized:
        db.create_all()
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', password='admin')
            db.session.add(admin)
            db.session.commit()
        db_initialized = True


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Authentication routes ---
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        uname = request.form['username']
        pwd = request.form['password']
        user = User.query.filter_by(username=uname).first()
        if user and user.password == pwd:
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET','POST'])
def register():
    # create new admin-like user; you can limit this or remove later
    if request.method == 'POST':
        uname = request.form['username'].strip()
        pwd = request.form['password'].strip()
        if not uname or not pwd:
            flash('Enter both username and password', 'warning')
            return redirect(url_for('register'))
        if User.query.filter_by(username=uname).first():
            flash('Username exists', 'warning')
            return redirect(url_for('register'))
        u = User(username=uname, password=pwd)
        db.session.add(u); db.session.commit()
        flash('Account created — you can login now', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out', 'info')
    return redirect(url_for('login'))

# --- Dashboard ---
@app.route('/')
@login_required
def dashboard():
    # show quick counts and buttons linking to pages
    total_students = Student.query.count()
    total_sessions = ClassSession.query.count()
    return render_template('dashboard_material.html', total_students=total_students, total_sessions=total_sessions)

# --- Students & Sections ---
SECTIONS = ['A','B','C','D','E']

@app.route('/students')
@login_required
def students_index():
    # show section chooser only (not full list)
    return render_template('students_index.html', sections=SECTIONS)

@app.route('/students/section/<section_name>')
@login_required
def students_section(section_name):
    if section_name not in SECTIONS:
        flash('Unknown section', 'warning'); return redirect(url_for('students_index'))
    students = Student.query.filter_by(section=section_name).order_by(Student.name).all()
    return render_template('students_section.html', section=section_name, students=students)

@app.route('/students/add', methods=['POST'])
@login_required
def students_add():
    name = request.form.get('name','').strip()
    roll = request.form.get('roll','').strip()
    section = request.form.get('section','').strip()
    if section not in SECTIONS:
        flash('Invalid section', 'warning'); return redirect(url_for('students_index'))
    if not name or not roll:
        flash('Name and roll required', 'warning'); return redirect(url_for('students_section', section_name=section))
    if Student.query.filter_by(roll=roll).first():
        flash('Roll exists', 'warning'); return redirect(url_for('students_section', section_name=section))
    s = Student(name=name, roll=roll, section=section)
    db.session.add(s); db.session.commit()
    flash('Student added', 'success')
    return redirect(url_for('students_section', section_name=section))

@app.route('/students/edit/<int:student_id>', methods=['GET','POST'])
@login_required
def students_edit(student_id):
    s = Student.query.get_or_404(student_id)
    if request.method == 'POST':
        s.name = request.form.get('name','').strip() or s.name
        s.roll = request.form.get('roll','').strip() or s.roll
        new_section = request.form.get('section','').strip()
        if new_section and new_section in SECTIONS:
            s.section = new_section
        db.session.commit()
        flash('Student updated', 'success')
        return redirect(url_for('students_section', section_name=s.section or 'A'))
    return render_template('students_edit.html', student=s, sections=SECTIONS)

@app.route('/students/delete/<int:student_id>', methods=['POST'])
@login_required
def students_delete(student_id):
    s = Student.query.get_or_404(student_id)
    sec = s.section or 'A'
    db.session.delete(s); db.session.commit()
    flash('Deleted', 'info')
    return redirect(url_for('students_section', section_name=sec))

@app.route('/students/qrcode/<int:student_id>')
@login_required
def students_qr(student_id):
    s = Student.query.get_or_404(student_id)
    img = qrcode.make(s.roll)
    buf = BytesIO(); img.save(buf,"PNG"); buf.seek(0)
    return send_file(buf, mimetype='image/png', download_name=f'{s.roll}.png', as_attachment=False)

# --- Attendance: sessions per section ---
@app.route('/attendance')
@login_required
def attendance_index():
    return render_template('attendance_index.html', sections=SECTIONS)

@app.route('/attendance/section/<section_name>', methods=['GET','POST'])
@login_required
def attendance_section(section_name):
    if section_name not in SECTIONS:
        flash('Unknown section'); return redirect(url_for('attendance_index'))
    # list existing sessions for this section and option to create a new one
    sessions = ClassSession.query.filter_by(section=section_name).order_by(ClassSession.date.desc()).all()
    return render_template('attendance_section.html', section=section_name, sessions=sessions)

@app.route('/attendance/section/<section_name>/new', methods=['POST'])
@login_required
def attendance_section_new(section_name):
    if section_name not in SECTIONS:
        flash('Unknown section'); return redirect(url_for('attendance_index'))
    date_str = request.form.get('date')
    if not date_str:
        flash('Date required'); return redirect(url_for('attendance_section', section_name=section_name))
    date = datetime.strptime(date_str, '%Y-%m-%d').date()
    cs = ClassSession(section=section_name, date=date)
    db.session.add(cs); db.session.commit()
    flash('Session created. You can open it to mark attendance.', 'success')
    return redirect(url_for('attendance_session', session_id=cs.id))

@app.route('/attendance/session/<int:session_id>')
@login_required
def attendance_session(session_id):
    cs = ClassSession.query.get_or_404(session_id)
    # students in section unmarked: those without attendance entries for this session
    marked_student_ids = [a.student_id for a in Attendance.query.filter_by(session_id=cs.id).all()]
    unmarked = Student.query.filter_by(section=cs.section).filter(~Student.id.in_(marked_student_ids)).order_by(Student.name).all()
    marked = Attendance.query.filter_by(session_id=cs.id).all()
    return render_template('attendance_session.html', session=cs, unmarked=unmarked, marked=marked)

@app.route('/attendance/scan', methods=['POST'])
def attendance_scan():
    data = request.get_json() or {}
    roll = data.get('roll')
    session_id = data.get('session_id')
    if not roll or not session_id:
        return jsonify({'status':'error','message':'Missing data'}), 400
    student = Student.query.filter_by(roll=roll).first()
    if not student:
        return jsonify({'status':'error','message':'Student not found'}), 404
    cs = ClassSession.query.get(session_id)
    if not cs:
        return jsonify({'status':'error','message':'Session not found'}), 404
    # prevent duplicate
    exists = Attendance.query.filter_by(session_id=session_id, student_id=student.id).first()
    if exists:
        return jsonify({'status':'ok','message':'Already marked'}), 200
    att = Attendance(session_id=session_id, student_id=student.id, status='present')
    db.session.add(att); db.session.commit()
    return jsonify({'status':'ok','message':'Marked present', 'student': student.name}), 200

@app.route('/attendance/session/<int:session_id>/save', methods=['POST'])
@login_required
def attendance_session_save(session_id):
    cs = ClassSession.query.get_or_404(session_id)
    # find students in section who are not marked and add absent entries
    marked_ids = [a.student_id for a in Attendance.query.filter_by(session_id=cs.id).all()]
    to_mark = Student.query.filter_by(section=cs.section).filter(~Student.id.in_(marked_ids)).all()
    for s in to_mark:
        a = Attendance(session_id=cs.id, student_id=s.id, status='absent')
        db.session.add(a)
    db.session.commit()
    flash(f'Session {cs.id} saved — {len(to_mark)} students marked absent', 'success')
    return redirect(url_for('attendance_session', session_id=session_id))

# --- Export CSV if needed ---
@app.route('/export_csv')
@login_required
def export_csv():
    import csv
    path = 'attendance_export.csv'
    rows = Attendance.query.join(Student).join(ClassSession).order_by(Attendance.timestamp.desc()).all()
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Name','Roll','Section','Status','Timestamp','SessionDate'])
        for r in rows:
            w.writerow([r.student.name, r.student.roll, r.student.section or '', r.status, r.timestamp.strftime('%Y-%m-%d %H:%M:%S'), r.session.date.strftime('%Y-%m-%d')])
    return send_file(path, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)
