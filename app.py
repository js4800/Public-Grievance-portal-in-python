from flask import Flask, render_template, request, redirect, url_for, session
from models import db, User, Complaint, StatusLog
from werkzeug.security import generate_password_hash, check_password_hash
from flask import redirect, url_for, flash
from werkzeug.utils import secure_filename
import re
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Change this to something strong
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///grievances.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# ------------------ File Upload Config ------------------
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# Initialize DB
db.init_app(app)

# Create DB tables if not exist
with app.app_context():
    db.create_all()


# ------------------ ROUTES ------------------

# Home Page
@app.route('/')
def index():
    return render_template('index.html')

# User Registration
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        # Check if email already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("⚠️ Email already registered. Please login.", "error")
            return redirect(url_for('register'))

        # ✅ Password validation (must be at least 8 characters)
        if len(password) < 8:
            flash("❌ Password must be at least 8 characters long.", "error")
            return redirect(url_for('register'))

        # Hash password and save user
        hashed_password = generate_password_hash(password)
        user = User(name=name, email=email, password=hashed_password)
        db.session.add(user)
        db.session.commit()

        flash("✅ Registration successful! Please login.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')



# Login with role
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']

        if role == 'admin':
            # Hardcoded admin credentials
            if email == 'admin@gmail.com' and password == 'admin123':
                session['role'] = 'admin'
                session['user_name'] = 'Admin'
                return redirect(url_for('admin_dashboard'))
            else:
                return "Invalid Admin Credentials"
        else:
            # Normal user login
            user = User.query.filter_by(email=email).first()
            if user and check_password_hash(user.password, password):
                session['user_id'] = user.id
                session['user_name'] = user.name
                session['role'] = 'user'
                return redirect(url_for('submit_complaint'))
            else:
                return "Invalid User Credentials"

    return render_template('login.html')


# Submit Complaint
@app.route('/submit', methods=['GET', 'POST'])
def submit_complaint():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        desc = request.form['description']
        location = request.form['location']

        # Handle photo upload
        photo_file = request.files.get('photo')
        photo_filename = None
        if photo_file and allowed_file(photo_file.filename):
            filename = secure_filename(photo_file.filename)
            photo_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            photo_filename = filename

        complaint = Complaint(
            user_id=session['user_id'],
            description=desc,
            location=location,
            photo=photo_filename,
            status="Pending"
        )
        db.session.add(complaint)
        db.session.commit()

        # Add initial status log
        status_log = StatusLog(complaint_id=complaint.id, status="Pending")
        db.session.add(status_log)
        db.session.commit()

        return redirect(url_for('submit_complaint'))

    complaints = Complaint.query.filter_by(user_id=session['user_id']).all()
    return render_template('submit.html', complaints=complaints)


# Admin Dashboard
@app.route('/admin')
def admin_dashboard():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    complaints = Complaint.query.all()
    return render_template('admin_dashboard.html', complaints=complaints)


# Update Complaint Status (Admin)
@app.route('/update_status/<int:complaint_id>/<status>')
def update_status(complaint_id, status):
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    complaint = Complaint.query.get(complaint_id)
    if complaint:
        complaint.status = status
        db.session.commit()

        # Add status log
        log = StatusLog(complaint_id=complaint.id, status=status)
        db.session.add(log)
        db.session.commit()

    return redirect(url_for('admin_dashboard'))


# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


# ------------------ Forgot Password ------------------
@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        new_password = request.form['new_password']
        user = User.query.filter_by(email=email).first()

        if user:
            user.password = generate_password_hash(new_password)
            db.session.commit()

            # Flash message and redirect to login page
            flash("✅ Your password has been reset successfully! Please log in with your new password.", "success")
            return redirect(url_for('login'))

        else:
            # If email not found
            flash("❌ No account found with that email.", "error")
            return redirect(url_for('forgot_password'))

    return render_template('forgot_password.html')

# ------------------ RUN APP ------------------
if __name__ == "__main__":
    app.run(debug=True)
