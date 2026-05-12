"""
charts.py - Matplotlib chart generation helpers.

Generates PNG chart images and saves them to static/images/charts/.
Charts are regenerated each time the analytics page is loaded.
"""

import os
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend (no GUI window)
import matplotlib.pyplot as plt
import numpy as np
from models.database import get_connection

# Directory where chart images will be saved
CHARTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'images', 'charts')


def generate_attendance_chart(user_id):
    """
    Generate a bar chart of attendance percentage per subject.
    Saves the chart as 'attendance_{user_id}.png'.
    Returns the filename of the generated chart.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        '''SELECT subject, SUM(total_classes) as total, SUM(attended) as present
           FROM attendance WHERE user_id = ? GROUP BY subject''',
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return None

    subjects = [row['subject'] for row in rows]
    totals = np.array([row['total'] for row in rows], dtype=float)
    attended = np.array([row['present'] for row in rows], dtype=float)

    # Calculate percentages using NumPy
    percentages = np.where(totals > 0, np.round((attended / totals) * 100, 2), 0)

    # Create bar chart
    fig, ax = plt.subplots(figsize=(8, 5))

    # Color bars based on percentage (green > 75%, orange 50-75%, red < 50%)
    colors = []
    for p in percentages:
        if p >= 75:
            colors.append('#4CAF50')   # Green
        elif p >= 50:
            colors.append('#FF9800')   # Orange
        else:
            colors.append('#F44336')   # Red

    bars = ax.bar(subjects, percentages, color=colors, edgecolor='white', linewidth=1.2)

    # Add percentage labels on top of bars
    for bar, pct in zip(bars, percentages):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.5,
                f'{pct}%', ha='center', va='bottom', fontsize=11, fontweight='bold')

    ax.set_xlabel('Subjects', fontsize=12, fontweight='bold')
    ax.set_ylabel('Attendance %', fontsize=12, fontweight='bold')
    ax.set_title('Subject-wise Attendance', fontsize=14, fontweight='bold')
    ax.set_ylim(0, 110)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    plt.xticks(rotation=30, ha='right')
    plt.tight_layout()

    # Save chart
    filename = f'attendance_{user_id}.png'
    filepath = os.path.join(CHARTS_DIR, filename)
    os.makedirs(CHARTS_DIR, exist_ok=True)
    plt.savefig(filepath, dpi=100, bbox_inches='tight')
    plt.close(fig)

    return filename


def generate_assignment_chart(user_id):
    """
    Generate a pie chart of assignment status (Pending vs Completed).
    Saves the chart as 'assignments_{user_id}.png'.
    Returns the filename of the generated chart.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT status, COUNT(*) as count FROM assignments WHERE user_id = ? GROUP BY status',
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    if not rows:
        return None

    labels = [row['status'] for row in rows]
    counts = [row['count'] for row in rows]

    # Color mapping for statuses
    color_map = {'Pending': '#FF9800', 'Completed': '#4CAF50'}
    colors = [color_map.get(label, '#9E9E9E') for label in labels]

    # Create pie chart
    fig, ax = plt.subplots(figsize=(6, 5))
    wedges, texts, autotexts = ax.pie(
        counts, labels=labels, colors=colors, autopct='%1.1f%%',
        startangle=140, textprops={'fontsize': 12}
    )

    for autotext in autotexts:
        autotext.set_fontweight('bold')

    ax.set_title('Assignment Status Overview', fontsize=14, fontweight='bold')
    plt.tight_layout()

    # Save chart
    filename = f'assignments_{user_id}.png'
    filepath = os.path.join(CHARTS_DIR, filename)
    os.makedirs(CHARTS_DIR, exist_ok=True)
    plt.savefig(filepath, dpi=100, bbox_inches='tight')
    plt.close(fig)

    return filename
