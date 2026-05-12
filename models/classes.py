"""
classes.py - OOP classes for Smart Campus Assistant.

Demonstrates Object-Oriented Programming with three main classes:
- Student: Represents a student user
- AssignmentItem: Represents a single assignment
- Dashboard: Aggregates data for the dashboard view
"""

from datetime import datetime, date
from models.database import get_connection
import numpy as np
import pandas as pd


class Student:
    """
    Represents a student user in the system.
    Wraps user data and provides helper methods.
    """

    def __init__(self, user_id, name, email):
        self.user_id = user_id
        self.name = name
        self.email = email

    def get_subject_count(self):
        """Return the number of unique subjects the student has in attendance records."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT COUNT(DISTINCT subject) FROM attendance WHERE user_id = ?',
            (self.user_id,)
        )
        count = cursor.fetchone()[0]
        conn.close()
        return count

    def get_overall_attendance(self):
        """Calculate and return the student's overall attendance percentage."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT SUM(attended), SUM(total_classes) FROM attendance WHERE user_id = ?',
            (self.user_id,)
        )
        row = cursor.fetchone()
        conn.close()

        total_attended = row[0] or 0
        total_classes = row[1] or 0

        if total_classes == 0:
            return 0.0

        # Use NumPy for percentage calculation (demonstrates NumPy usage)
        percentage = np.round((total_attended / total_classes) * 100, 2)
        return float(percentage)

    def __repr__(self):
        return f"Student(id={self.user_id}, name='{self.name}', email='{self.email}')"


class AssignmentItem:
    """
    Represents a single assignment.
    Provides methods to check status and deadlines.
    """

    def __init__(self, assignment_id, subject, title, deadline, status):
        self.assignment_id = assignment_id
        self.subject = subject
        self.title = title
        self.deadline = deadline  # Expected as a string 'YYYY-MM-DD'
        self.status = status

    def is_overdue(self):
        """Check if the assignment is past its deadline and still pending."""
        if self.status == 'Completed':
            return False
        try:
            deadline_date = datetime.strptime(self.deadline, '%Y-%m-%d').date()
            return date.today() > deadline_date
        except (ValueError, TypeError):
            return False

    def days_remaining(self):
        """Return the number of days until the deadline (negative if overdue)."""
        try:
            deadline_date = datetime.strptime(self.deadline, '%Y-%m-%d').date()
            delta = (deadline_date - date.today()).days
            return delta
        except (ValueError, TypeError):
            return 0

    def __repr__(self):
        return f"AssignmentItem('{self.title}', status='{self.status}')"


class Dashboard:
    """
    Aggregates data from the database to build the dashboard view.
    Uses Pandas DataFrames for data processing (demonstrates Pandas usage).
    """

    def __init__(self, user_id):
        self.user_id = user_id

    def get_attendance_summary(self):
        """
        Return attendance data as a Pandas DataFrame with percentage calculated.
        Columns: subject, total_classes, attended, percentage
        """
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT subject, SUM(total_classes) as total, SUM(attended) as present
               FROM attendance WHERE user_id = ? GROUP BY subject''',
            (self.user_id,)
        )
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            return pd.DataFrame(columns=['subject', 'total_classes', 'attended', 'percentage'])

        # Build a Pandas DataFrame from the results
        data = {
            'subject': [row['subject'] for row in rows],
            'total_classes': [row['total'] for row in rows],
            'attended': [row['present'] for row in rows]
        }
        df = pd.DataFrame(data)

        # Calculate percentage using NumPy
        df['percentage'] = np.where(
            df['total_classes'] > 0,
            np.round((df['attended'] / df['total_classes']) * 100, 2),
            0.0
        )

        return df

    def get_upcoming_assignments(self, limit=5):
        """Return a list of upcoming pending assignments as AssignmentItem objects."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT id, subject, title, deadline, status FROM assignments
               WHERE user_id = ? AND status = 'Pending'
               ORDER BY deadline ASC LIMIT ?''',
            (self.user_id, limit)
        )
        rows = cursor.fetchall()
        conn.close()

        assignments = []
        for row in rows:
            item = AssignmentItem(
                assignment_id=row['id'],
                subject=row['subject'],
                title=row['title'],
                deadline=row['deadline'],
                status=row['status']
            )
            assignments.append(item)

        return assignments

    def get_assignment_stats(self):
        """Return a dict with counts of pending and completed assignments."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT status, COUNT(*) as count FROM assignments WHERE user_id = ? GROUP BY status',
            (self.user_id,)
        )
        rows = cursor.fetchall()
        conn.close()

        stats = {'Pending': 0, 'Completed': 0}
        for row in rows:
            stats[row['status']] = row['count']

        return stats

    def get_todays_timetable(self):
        """Return today's timetable entries sorted by start time."""
        today = datetime.now().strftime('%A')  # e.g., 'Monday'
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            '''SELECT subject, start_time, end_time FROM timetable
               WHERE user_id = ? AND day = ? ORDER BY start_time ASC''',
            (self.user_id, today)
        )
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
