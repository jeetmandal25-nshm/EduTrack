from flask import Flask, flash, redirect, url_for, request, send_file
from flask_login import current_user, logout_user
from config import Config
from models import init_db
from utils.email_helper import init_mail
import os

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize database
    init_db(app)
    
    # Initialize email (optional - won't crash if not configured)
    try:
        from utils.email_helper import init_mail
        init_mail(app)
    except:
        pass
    
    # Ensure upload directories exist
    directories = ['uploads', 'uploads/assignments', 'uploads/qr_codes', 
                   'uploads/id_cards', 'uploads/homework', 'uploads/chat']
    for directory in directories:
        os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], directory) 
                   if not directory.startswith('uploads') 
                   else directory, exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'assignments'), exist_ok=True)
    
    # Import and register blueprints
    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.teacher import teacher_bp
    from routes.parent import parent_bp
    from routes.fee import fee_bp
    from routes.exam_schedule import exam_schedule_bp
    from routes.library import library_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(teacher_bp, url_prefix='/teacher')
    app.register_blueprint(parent_bp, url_prefix='/parent')
    app.register_blueprint(fee_bp, url_prefix='/fee')
    app.register_blueprint(exam_schedule_bp, url_prefix='/exam-schedule')
    app.register_blueprint(library_bp, url_prefix='/library')
    
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif current_user.role == 'teacher':
                return redirect(url_for('teacher.dashboard'))
            elif current_user.role == 'parent':
                return redirect(url_for('parent.dashboard'))
        return redirect(url_for('auth.login'))
    
    # PWA Manifest route
    @app.route('/manifest.json')
    def manifest():
        return {
            "name": "EduTrack School Management",
            "short_name": "EduTrack",
            "start_url": "/",
            "display": "standalone",
            "theme_color": "#4f46e5",
            "background_color": "#ffffff",
            "icons": [
                {
                    "src": "/static/icons/icon-192.png",
                    "sizes": "192x192",
                    "type": "image/png"
                }
            ]
        }
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)