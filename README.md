# QRush - Modern QR Attendance System

![QRush Hero Banner](https://via.placeholder.com/1000x300/1a1d2d/6366f1?text=QRush+Attendance+System)

QRush is a fast, intuitive, and beautifully designed web application for tracking student attendance using QR codes. Built with Python (Flask) and a custom dark mode, glassmorphism UI, it streamlines the messy process of tracking presence during class sessions.

## ✨ Features

- **📱 Live QR Scanning**: Mark attendance instantly using your laptop webcam or smartphone camera via the built-in HTML5 QR Scanner.
- **🎨 Premium UI**: A highly responsive, custom dark-mode interface featuring glassmorphism cards and vibrant fluid gradients.
- **👥 Student Management**: Full CRUD operations for organizing students into different sections.
- **🔳 Auto QR Generation**: Automatically generates and serves unique, downloadable QR badges the moment a student is entered into the system. 
- **📅 Session Tracking**: Create class sessions by date/section. Missing students are automatically marked "absent" upon session save.
- **📊 Seamless Exports**: One-click download of all historical attendance data into a ready-to-use CSV file for Excel/Google Sheets.

## 🛠️ Tech Stack

- **Backend Filter**: `Flask`, `Flask-Login` (Authentication)
- **Database**: `Flask-SQLAlchemy` (SQLite default, easily swappable to PostgreSQL)
- **Frontend Engine**: Jinja2 templating with a unified Vanilla CSS custom framework.
- **QR Utilities**: `qrcode` & `Pillow` (Generation), `html5-qrcode` (Scanning)

---

## 🚀 Getting Started

Follow these steps to get QRush running on your local machine.

### 1. Clone the repository
```bash
git clone https://github.com/your-username/qrush.git
cd qrush
```

### 2. Create a virtual environment (Recommended)
```bash
python -m venv venv

# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the application
```bash
python app.py
```
The application will automatically build the SQLite database upon the first run. 

You can then visit the app in your browser at `http://127.0.0.1:5000/`.

> **Initial Login**: Because the database starts empty, the system automatically creates a default administrator account for you on the very first boot. 
> - **Username**: `admin`
> - **Password**: `admin`


## 📄 License
This project is open-source and available under the MIT License.
