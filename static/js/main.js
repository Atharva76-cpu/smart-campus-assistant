/**
 * main.js - Basic JavaScript for Smart Campus Assistant
 *
 * Features:
 * - Mobile sidebar toggle
 * - Auto-dismiss flash messages
 * - Client-side form validation
 * - Date field default (today's date)
 */

// ---- Wait for DOM to be ready ----
document.addEventListener('DOMContentLoaded', function () {

    // ==========================================
    // 1. MOBILE SIDEBAR TOGGLE
    // ==========================================
    const toggleBtn = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('sidebar');

    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', function () {
            sidebar.classList.toggle('open');
        });

        // Close sidebar when clicking outside on mobile
        document.addEventListener('click', function (e) {
            if (window.innerWidth <= 768) {
                if (!sidebar.contains(e.target) && !toggleBtn.contains(e.target)) {
                    sidebar.classList.remove('open');
                }
            }
        });
    }

    // ==========================================
    // 2. AUTO-DISMISS FLASH MESSAGES
    // ==========================================
    const flashMessages = document.querySelectorAll('.flash-message');
    flashMessages.forEach(function (msg) {
        // Auto-remove after 4 seconds
        setTimeout(function () {
            if (msg && msg.parentElement) {
                msg.style.opacity = '0';
                msg.style.transition = 'opacity 0.4s ease';
                setTimeout(function () {
                    if (msg.parentElement) msg.remove();
                }, 400);
            }
        }, 4000);
    });

    // ==========================================
    // 3. SET DEFAULT DATE TO TODAY
    // ==========================================
    // Auto-fill date inputs with today's date
    const dateInputs = document.querySelectorAll('input[type="date"]');
    const today = new Date().toISOString().split('T')[0];
    dateInputs.forEach(function (input) {
        if (!input.value) {
            input.value = today;
        }
    });

    // ==========================================
    // 4. SIGNUP FORM - CONFIRM PASSWORD VALIDATION
    // ==========================================
    const signupForm = document.getElementById('signupForm');
    if (signupForm) {
        signupForm.addEventListener('submit', function (e) {
            const password = document.getElementById('password');
            const confirm = document.getElementById('confirm_password');

            if (password && confirm && password.value !== confirm.value) {
                e.preventDefault();
                alert('Passwords do not match. Please try again.');
                confirm.focus();
                return false;
            }

            const name = document.getElementById('name');
            if (name && name.value.trim().length < 2) {
                e.preventDefault();
                alert('Please enter your full name.');
                name.focus();
                return false;
            }
        });
    }

    // ==========================================
    // 5. ATTENDANCE FORM - VALIDATE ATTENDED <= TOTAL
    // ==========================================
    const attendanceForm = document.getElementById('add-attendance-form');
    if (attendanceForm) {
        attendanceForm.addEventListener('submit', function (e) {
            const total = parseInt(document.getElementById('total_classes')?.value || '0', 10);
            const attended = parseInt(document.getElementById('attended')?.value || '0', 10);

            if (attended > total) {
                e.preventDefault();
                alert('Classes attended cannot be more than total classes.');
                document.getElementById('attended').focus();
                return false;
            }

            if (total < 0 || attended < 0) {
                e.preventDefault();
                alert('Class counts cannot be negative.');
                return false;
            }
        });
    }

    // ==========================================
    // 6. ASSIGNMENT FORM - DEADLINE IN THE PAST WARNING
    // ==========================================
    const assignmentForm = document.getElementById('add-assignment-form');
    if (assignmentForm) {
        assignmentForm.addEventListener('submit', function (e) {
            const deadline = document.getElementById('deadline');
            if (deadline && deadline.value) {
                const selectedDate = new Date(deadline.value);
                const todayDate = new Date(today);

                if (selectedDate < todayDate) {
                    const confirmed = confirm('The deadline you entered is in the past. Do you still want to add this assignment?');
                    if (!confirmed) {
                        e.preventDefault();
                        return false;
                    }
                }
            }
        });
    }

    // ==========================================
    // 7. HIGHLIGHT ACTIVE NAV LINK
    // ==========================================
    // Already handled server-side with Jinja2, but keep
    // in sync for client-side navigation if needed.
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(function (link) {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        }
    });

});
