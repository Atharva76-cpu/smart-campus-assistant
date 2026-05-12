# Smart Campus Assistant

A web-based academic management system built with Python Flask.

## Features
- User Authentication (Signup/Login/Logout)
- Dashboard with academic summary
- Attendance tracking with charts
- Assignment management with status updates
- Weekly timetable
- Analytics with Matplotlib graphs
- JSON/CSV data export

## Setup Instructions

### 1. Navigate to project folder
```
cd SmartCampusAssistant
```

### 2. Create a virtual environment (recommended)
```
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
```

### 3. Install dependencies
```
pip install -r requirements.txt
```

### 4. Run the application
```
python app.py
```

### 5. Open in browser
```
http://127.0.0.1:5000
```

## Project Structure
```
SmartCampusAssistant/
├── app.py              - Main Flask app & routes
├── models/
│   ├── database.py     - SQLite DB setup
│   └── classes.py      - OOP classes (Student, Assignment, Dashboard)
├── utils/
│   ├── charts.py       - Matplotlib chart generation
│   └── file_handler.py - JSON/CSV export utilities
├── templates/          - HTML pages
├── static/             - CSS, JS, chart images
├── database/           - SQLite database file
└── data/               - JSON and CSV backups
```

## Libraries Used
- **Flask** - Web framework
- **SQLite** - Database
- **Matplotlib** - Charts & graphs
- **NumPy** - Numeric computations
- **Pandas** - Data processing
