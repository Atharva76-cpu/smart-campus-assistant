"""
app.py - Main Flask application for Smart Campus Assistant.

This is the entry point of the application. It defines all routes for:
- User Authentication (signup, login, logout)
- Dashboard
- Attendance Management
- Assignment Management
- Timetable Management
- Analytics (Charts)
- Data Export (JSON/CSV backup)
"""

import os
import hashlib
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash

# Import project modules
from models.database import init_db, get_connection
from models.classes import Student, Dashboard, AssignmentItem
from utils.charts import generate_attendance_chart, generate_assignment_chart
from utils.file_handler import export_data_to_json, export_attendance_to_csv, export_assignments_to_csv

# ---- Flask App Setup ----
app = Flask(__name__)
app.secret_key = 'smart_campus_secret_key_2024'  # Used for session management


# ============================================================
#  HELPER FUNCTIONS
# ============================================================

def hash_password(password):
    """Hash a password using SHA-256 for secure storage."""
    return hashlib.sha256(password.encode()).hexdigest()


def login_required(f):
    """
    Decorator to protect routes that require authentication.
    Redirects to login page if user is not logged in.
    """
    from functools import wraps

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)

    return decorated_function


def teacher_required(f):
    """
    Decorator to protect routes that only Teachers can access.
    """
    from functools import wraps

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'Teacher':
            flash('Access denied. Teachers only.', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)

    return decorated_function


# ============================================================
#  AUTHENTICATION ROUTES
# ============================================================

@app.route('/')
def home():
    """Redirect to dashboard if logged in, else to login page."""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Handle user registration."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm = request.form.get('confirm_password', '').strip()
        role = request.form.get('role', 'Student').strip()

        # --- Basic Validation ---
        if not name or not email or not password:
            flash('All fields are required.', 'error')
            return render_template('signup.html')

        if password != confirm:
            flash('Passwords do not match.', 'error')
            return render_template('signup.html')

        if role not in ['Student', 'Teacher']:
            flash('Invalid role selected.', 'error')
            return render_template('signup.html')

        if len(password) < 4:
            flash('Password must be at least 4 characters.', 'error')
            return render_template('signup.html')

        # --- Check if email already exists ---
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM users WHERE email = ?', (email,))
        existing = cursor.fetchone()

        if existing:
            conn.close()
            flash('Email already registered. Please login.', 'error')
            return render_template('signup.html')

        # --- Create user ---
        hashed = hash_password(password)
        cursor.execute(
            'INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)',
            (name, email, hashed, role)
        )
        conn.commit()
        conn.close()

        flash('Account created successfully! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login."""
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        if not email or not password:
            flash('Please enter both email and password.', 'error')
            return render_template('login.html')

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()
        conn.close()

        if user and user['password'] == hash_password(password):
            # Set session variables
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_email'] = user['email']
            session['role'] = user['role']
            flash(f'Welcome back, {user["name"]}! (Role: {user["role"]})', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'error')
            return render_template('login.html')

    return render_template('login.html')


@app.route('/logout')
def logout():
    """Clear session and redirect to login."""
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))


# ============================================================
#  DASHBOARD
# ============================================================

@app.route('/dashboard')
@login_required
def dashboard():
    """Display the main dashboard with summary cards."""
    user_id = session['user_id']
    role = session.get('role', 'Student')

    # Use OOP classes to gather data
    student = Student(user_id, session['user_name'], session['user_email'])
    dash = Dashboard(user_id)

    # If Teacher, we might want to aggregate data from all students?
    # To keep it simple and avoid breaking, we show current user data (their assigned class data)
    attendance_pct = student.get_overall_attendance()
    subject_count = student.get_subject_count()
    upcoming = dash.get_upcoming_assignments(limit=5)
    stats = dash.get_assignment_stats()
    todays_classes = dash.get_todays_timetable()

    return render_template('dashboard.html',
                           attendance_pct=attendance_pct,
                           subject_count=subject_count,
                           upcoming=upcoming,
                           assignment_stats=stats,
                           todays_classes=todays_classes,
                           role=role)


# ============================================================
#  ATTENDANCE MANAGEMENT
# ============================================================

@app.route('/attendance', methods=['GET', 'POST'])
@login_required
def attendance():
    """Manage attendance records."""
    user_id = session['user_id']
    role = session.get('role', 'Student')

    if request.method == 'POST':
        # Protect addition route
        if role != 'Teacher':
            flash('Access denied. Only teachers can add attendance.', 'error')
            return redirect(url_for('attendance'))
        subject = request.form.get('subject', '').strip()
        total_classes = request.form.get('total_classes', '0').strip()
        attended = request.form.get('attended', '0').strip()
        date = request.form.get('date', '').strip()

        # Validation
        if not subject or not date:
            flash('Subject and date are required.', 'error')
        else:
            try:
                total_int = int(total_classes)
                attended_int = int(attended)

                if attended_int > total_int:
                    flash('Attended classes cannot exceed total classes.', 'error')
                elif total_int < 0 or attended_int < 0:
                    flash('Class counts cannot be negative.', 'error')
                else:
                    conn = get_connection()
                    cursor = conn.cursor()
                    cursor.execute(
                        'INSERT INTO attendance (user_id, subject, total_classes, attended, date) VALUES (?, ?, ?, ?, ?)',
                        (user_id, subject, total_int, attended_int, date)
                    )
                    conn.commit()
                    conn.close()
                    flash('Attendance record added!', 'success')
            except ValueError:
                flash('Invalid number entered.', 'error')

        return redirect(url_for('attendance'))

    # Fetch attendance summary (grouped by subject)
    dash = Dashboard(user_id)
    df = dash.get_attendance_summary()

    attendance_data = []
    if not df.empty:
        attendance_data = df.to_dict('records')

    # Generate chart
    chart_file = generate_attendance_chart(user_id)

    return render_template('attendance.html',
                           attendance_data=attendance_data,
                           chart_file=chart_file)


@app.route('/attendance/delete/<int:record_id>')
@teacher_required
def delete_attendance(record_id):
    """Delete an attendance record."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM attendance WHERE id = ? AND user_id = ?',
                   (record_id, session['user_id']))
    conn.commit()
    conn.close()
    flash('Attendance record deleted.', 'success')
    return redirect(url_for('attendance'))


# ============================================================
#  ASSIGNMENT MANAGEMENT
# ============================================================

@app.route('/assignments', methods=['GET', 'POST'])
@login_required
def assignments():
    """Manage assignments."""
    user_id = session['user_id']
    role = session.get('role', 'Student')

    if request.method == 'POST':
        # Protect addition route
        if role != 'Teacher':
            flash('Access denied. Only teachers can add assignments.', 'error')
            return redirect(url_for('assignments'))
        subject = request.form.get('subject', '').strip()
        title = request.form.get('title', '').strip()
        deadline = request.form.get('deadline', '').strip()

        if not subject or not title or not deadline:
            flash('All fields are required.', 'error')
        else:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO assignments (user_id, subject, title, deadline, status) VALUES (?, ?, ?, ?, ?)',
                (user_id, subject, title, deadline, 'Pending')
            )
            conn.commit()
            conn.close()
            flash('Assignment added successfully!', 'success')

        return redirect(url_for('assignments'))

    # Fetch all assignments
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT * FROM assignments WHERE user_id = ? ORDER BY deadline ASC',
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    # Convert to AssignmentItem objects (demonstrates OOP usage)
    assignment_list = []
    for row in rows:
        item = AssignmentItem(
            assignment_id=row['id'],
            subject=row['subject'],
            title=row['title'],
            deadline=row['deadline'],
            status=row['status']
        )
        assignment_list.append(item)

    return render_template('assignments.html', assignments=assignment_list)


@app.route('/assignments/update/<int:assignment_id>/<string:status>')
@teacher_required
def update_assignment(assignment_id, status):
    """Update the status of an assignment."""
    if status not in ['Pending', 'Completed']:
        flash('Invalid status.', 'error')
        return redirect(url_for('assignments'))

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'UPDATE assignments SET status = ? WHERE id = ? AND user_id = ?',
        (status, assignment_id, session['user_id'])
    )
    conn.commit()
    conn.close()
    flash(f'Assignment marked as {status}.', 'success')
    return redirect(url_for('assignments'))


@app.route('/assignments/delete/<int:assignment_id>')
@teacher_required
def delete_assignment(assignment_id):
    """Delete an assignment."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assignments WHERE id = ? AND user_id = ?',
                   (assignment_id, session['user_id']))
    conn.commit()
    conn.close()
    flash('Assignment deleted.', 'success')
    return redirect(url_for('assignments'))


# ============================================================
#  TIMETABLE MANAGEMENT
# ============================================================

@app.route('/timetable', methods=['GET', 'POST'])
@login_required
def timetable():
    """Manage weekly timetable."""
    user_id = session['user_id']
    role = session.get('role', 'Student')

    if request.method == 'POST':
        # Protect addition route
        if role != 'Teacher':
            flash('Access denied. Only teachers can manage timetable.', 'error')
            return redirect(url_for('timetable'))
        day = request.form.get('day', '').strip()
        subject = request.form.get('subject', '').strip()
        start_time = request.form.get('start_time', '').strip()
        end_time = request.form.get('end_time', '').strip()

        if not day or not subject or not start_time or not end_time:
            flash('All fields are required.', 'error')
        else:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO timetable (user_id, day, subject, start_time, end_time) VALUES (?, ?, ?, ?, ?)',
                (user_id, day, subject, start_time, end_time)
            )
            conn.commit()
            conn.close()
            flash('Timetable entry added!', 'success')

        return redirect(url_for('timetable'))

    # Fetch timetable grouped by day
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT * FROM timetable WHERE user_id = ? ORDER BY start_time ASC',
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    # Organize by day of the week
    days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    timetable_data = {day: [] for day in days_order}
    for row in rows:
        day = row['day']
        if day in timetable_data:
            timetable_data[day].append(dict(row))

    return render_template('timetable.html', timetable_data=timetable_data, days=days_order)


@app.route('/timetable/delete/<int:entry_id>')
@teacher_required
def delete_timetable(entry_id):
    """Delete a timetable entry."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM timetable WHERE id = ? AND user_id = ?',
                   (entry_id, session['user_id']))
    conn.commit()
    conn.close()
    flash('Timetable entry deleted.', 'success')
    return redirect(url_for('timetable'))


# ============================================================
#  ANALYTICS
# ============================================================

@app.route('/analytics')
@login_required
def analytics():
    """Display analytics charts."""
    user_id = session['user_id']

    # Generate charts (saved as PNG files)
    attendance_chart = generate_attendance_chart(user_id)
    assignment_chart = generate_assignment_chart(user_id)

    return render_template('analytics.html',
                           attendance_chart=attendance_chart,
                           assignment_chart=assignment_chart)


# ============================================================
#  DATA EXPORT
# ============================================================

@app.route('/export/<string:format_type>')
@login_required
def export_data(format_type):
    """Export user data in JSON or CSV format."""
    user_id = session['user_id']

    if format_type == 'json':
        filepath = export_data_to_json(user_id)
        flash(f'Data exported to JSON successfully!', 'success')
    elif format_type == 'csv':
        export_attendance_to_csv(user_id)
        export_assignments_to_csv(user_id)
        flash(f'Data exported to CSV successfully!', 'success')
    else:
        flash('Invalid export format.', 'error')

    return redirect(url_for('dashboard'))


# ============================================================
#  RUN APPLICATION
# ============================================================

if __name__ == '__main__':
    # Initialize database tables on startup
    init_db()

    # Run the Flask development server
    print("=" * 50)
    print("  Smart Campus Assistant is running!")
    print("  Open: http://127.0.0.1:5000")
    print("=" * 50)
    app.run(debug=True, port=5000)
