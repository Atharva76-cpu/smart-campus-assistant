"""Quick end-to-end verification of all routes."""
import requests

s = requests.Session()
BASE = "http://127.0.0.1:5000"
ok = True

def check(name, condition):
    global ok
    status = "PASS" if condition else "FAIL"
    if not condition:
        ok = False
    print(f"  [{status}] {name}")

print("=== Smart Campus Assistant - Route Tests ===\n")

# Signup
r = s.post(f"{BASE}/signup", data={"name":"Test Student","email":"test2@campus.com","password":"1234","confirm_password":"1234"}, allow_redirects=False)
check("Signup redirects", r.status_code == 302)

# Login
r = s.post(f"{BASE}/login", data={"email":"test2@campus.com","password":"1234"}, allow_redirects=False)
check("Login redirects", r.status_code == 302)

# Dashboard
r = s.get(f"{BASE}/dashboard")
check("Dashboard loads", r.status_code == 200 and "Welcome back" in r.text)

# Add attendance x2
r = s.post(f"{BASE}/attendance", data={"subject":"Mathematics","total_classes":"30","attended":"25","date":"2026-05-12"}, allow_redirects=False)
check("Add attendance 1", r.status_code == 302)
r = s.post(f"{BASE}/attendance", data={"subject":"Physics","total_classes":"20","attended":"18","date":"2026-05-12"}, allow_redirects=False)
check("Add attendance 2", r.status_code == 302)

# View attendance
r = s.get(f"{BASE}/attendance")
check("Attendance page has data", r.status_code == 200 and "Mathematics" in r.text and "Physics" in r.text)
check("Attendance chart generated", "attendance_" in r.text)

# Add assignment
r = s.post(f"{BASE}/assignments", data={"subject":"Physics","title":"Wave Optics Notes","deadline":"2026-05-20"}, allow_redirects=False)
check("Add assignment", r.status_code == 302)
r = s.get(f"{BASE}/assignments")
check("Assignment page has data", r.status_code == 200 and "Wave Optics" in r.text)

# Update assignment status
r = s.get(f"{BASE}/assignments/update/1/Completed", allow_redirects=False)
check("Toggle assignment status", r.status_code == 302)

# Add timetable
r = s.post(f"{BASE}/timetable", data={"day":"Monday","subject":"Mathematics","start_time":"09:00","end_time":"10:00"}, allow_redirects=False)
check("Add timetable entry", r.status_code == 302)
r = s.get(f"{BASE}/timetable")
check("Timetable has Monday", r.status_code == 200 and "Monday" in r.text)

# Analytics
r = s.get(f"{BASE}/analytics")
check("Analytics page loads", r.status_code == 200)
check("Analytics has charts", "attendance_" in r.text and "assignments_" in r.text)

# Export JSON
r = s.get(f"{BASE}/export/json", allow_redirects=False)
check("Export JSON", r.status_code == 302)

# Export CSV
r = s.get(f"{BASE}/export/csv", allow_redirects=False)
check("Export CSV", r.status_code == 302)

# Dashboard with populated data
r = s.get(f"{BASE}/dashboard")
check("Dashboard shows stats", r.status_code == 200 and "%" in r.text)

# Logout
r = s.get(f"{BASE}/logout", allow_redirects=False)
check("Logout", r.status_code == 302)

# Verify redirect after logout
r = s.get(f"{BASE}/dashboard", allow_redirects=False)
check("Protected after logout", r.status_code == 302)

print()
if ok:
    print("=== ALL TESTS PASSED ===")
else:
    print("=== SOME TESTS FAILED ===")
