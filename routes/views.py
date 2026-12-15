from flask import Blueprint, render_template

views = Blueprint('views', __name__)

@views.route('/')
def index():
    """Redirect to attendance page"""
    return render_template('absen.html')

@views.route('/admin')
def admin_login():
    """Admin login page"""
    return render_template('login.html')

@views.route('/admin/dashboard')
def admin_dashboard():
    """Admin dashboard (requires login check on client side)"""
    return render_template('admin.html')

@views.route('/absen')
def absen():
    """Student attendance page"""
    return render_template('absen.html')
