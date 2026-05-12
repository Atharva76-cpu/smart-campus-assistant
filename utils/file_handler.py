"""
file_handler.py - File handling utilities for Smart Campus Assistant.

Demonstrates file handling with JSON and CSV formats.
Provides backup/export functionality for student data.
"""

import os
import json
import csv
import pandas as pd
from models.database import get_connection

# Base paths for data storage
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
JSON_DIR = os.path.join(DATA_DIR, 'json')
CSV_DIR = os.path.join(DATA_DIR, 'csv')


def export_attendance_to_csv(user_id):
    """
    Export a student's attendance data to a CSV file.
    File is saved as data/csv/attendance_{user_id}.csv
    Returns the filepath of the created file.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        '''SELECT subject, SUM(total_classes) as total_classes, SUM(attended) as attended
           FROM attendance WHERE user_id = ? GROUP BY subject''',
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    os.makedirs(CSV_DIR, exist_ok=True)
    filepath = os.path.join(CSV_DIR, f'attendance_{user_id}.csv')

    # Use Pandas to create and export the DataFrame
    if rows:
        df = pd.DataFrame([dict(row) for row in rows])
        df['percentage'] = round((df['attended'] / df['total_classes']) * 100, 2)
        df.to_csv(filepath, index=False)
    else:
        # Write empty CSV with headers
        with open(filepath, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['subject', 'total_classes', 'attended', 'percentage'])

    return filepath


def export_assignments_to_csv(user_id):
    """
    Export a student's assignment data to a CSV file.
    File is saved as data/csv/assignments_{user_id}.csv
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT subject, title, deadline, status FROM assignments WHERE user_id = ?',
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    os.makedirs(CSV_DIR, exist_ok=True)
    filepath = os.path.join(CSV_DIR, f'assignments_{user_id}.csv')

    if rows:
        df = pd.DataFrame([dict(row) for row in rows])
        df.to_csv(filepath, index=False)
    else:
        with open(filepath, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['subject', 'title', 'deadline', 'status'])

    return filepath


def export_data_to_json(user_id):
    """
    Export all student data (attendance, assignments, timetable) to a JSON file.
    File is saved as data/json/backup_{user_id}.json
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Fetch attendance
    cursor.execute('SELECT subject, total_classes, attended, date FROM attendance WHERE user_id = ?', (user_id,))
    attendance = [dict(row) for row in cursor.fetchall()]

    # Fetch assignments
    cursor.execute('SELECT subject, title, deadline, status FROM assignments WHERE user_id = ?', (user_id,))
    assignments = [dict(row) for row in cursor.fetchall()]

    # Fetch timetable
    cursor.execute('SELECT day, subject, start_time, end_time FROM timetable WHERE user_id = ?', (user_id,))
    timetable = [dict(row) for row in cursor.fetchall()]

    conn.close()

    # Build the backup dictionary
    backup = {
        'user_id': user_id,
        'attendance': attendance,
        'assignments': assignments,
        'timetable': timetable
    }

    os.makedirs(JSON_DIR, exist_ok=True)
    filepath = os.path.join(JSON_DIR, f'backup_{user_id}.json')

    # Write JSON file with readable formatting
    with open(filepath, 'w') as f:
        json.dump(backup, f, indent=4)

    return filepath


def import_data_from_json(user_id):
    """
    Read and return backup data from a JSON file for the given user.
    Returns the parsed dictionary, or None if no backup exists.
    """
    filepath = os.path.join(JSON_DIR, f'backup_{user_id}.json')

    if not os.path.exists(filepath):
        return None

    with open(filepath, 'r') as f:
        data = json.load(f)

    return data
