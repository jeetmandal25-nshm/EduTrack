from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models import db
from models.user import User
from werkzeug.security import generate_password_hash
from datetime import date

# Create the blueprint FIRST
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            if user.is_active:
                login_user(user, remember=remember)
                flash(f'Welcome back, {user.full_name}!', 'success')
                
                # Redirect based on role
                if user.role == 'admin':
                    return redirect(url_for('admin.dashboard'))
                elif user.role == 'teacher':
                    return redirect(url_for('teacher.dashboard'))
                elif user.role == 'parent':
                    return redirect(url_for('parent.dashboard'))
            else:
                flash('Your account is deactivated. Contact administrator.', 'danger')
        else:
            flash('Invalid username or password.', 'danger')
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile')
@login_required
def profile():
    return render_template('auth/profile.html', user=current_user)

@auth_bp.route('/init-db')
def init_database_route():
    """Route to initialize database from browser"""
    from models.student import Student
    from models.class_model import Class, Subject
    from models.marks import Exam
    from models.notice import Notice
    
    try:
        # Check if tables exist by trying to query
        User.query.first()
        flash('Database already initialized!', 'info')
    except Exception as e:
        try:
            # Create tables
            db.create_all()
            
            # Create admin user
            admin = User(
                username='admin',
                email='admin@school.com',
                full_name='System Administrator',
                role='admin',
                phone='1234567890',
                is_active=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            
            # Create teacher
            teacher = User(
                username='teacher1',
                email='teacher1@school.com',
                full_name='John Teacher',
                role='teacher',
                phone='9876543210',
                is_active=True
            )
            teacher.set_password('teacher123')
            db.session.add(teacher)
            
            # Create another teacher
            teacher2 = User(
                username='teacher2',
                email='teacher2@school.com',
                full_name='Sarah Smith',
                role='teacher',
                phone='9876543211',
                is_active=True
            )
            teacher2.set_password('teacher123')
            db.session.add(teacher2)
            
            # Create parent
            parent = User(
                username='parent1',
                email='parent1@email.com',
                full_name='Jane Parent',
                role='parent',
                phone='5555555555',
                is_active=True
            )
            parent.set_password('parent123')
            db.session.add(parent)
            
            # Create another parent
            parent2 = User(
                username='parent2',
                email='parent2@email.com',
                full_name='Bob Parent',
                role='parent',
                phone='5555555556',
                is_active=True
            )
            parent2.set_password('parent123')
            db.session.add(parent2)
            
            db.session.commit()
            
            # Create classes
            class5a = Class(
                name='Class 5',
                section='A',
                academic_year='2024-2025',
                teacher_id=teacher.id,
                room_number='101',
                capacity=30
            )
            db.session.add(class5a)
            
            class5b = Class(
                name='Class 5',
                section='B',
                academic_year='2024-2025',
                teacher_id=teacher2.id,
                room_number='102',
                capacity=30
            )
            db.session.add(class5b)
            
            class6a = Class(
                name='Class 6',
                section='A',
                academic_year='2024-2025',
                teacher_id=teacher.id,
                room_number='201',
                capacity=35
            )
            db.session.add(class6a)
            
            db.session.commit()
            
            # Create subjects
            subjects = [
                Subject(name='Mathematics', code='MATH501', class_id=class5a.id, teacher_id=teacher.id),
                Subject(name='Science', code='SCI501', class_id=class5a.id, teacher_id=teacher.id),
                Subject(name='English', code='ENG501', class_id=class5a.id, teacher_id=teacher2.id),
                Subject(name='Hindi', code='HIN501', class_id=class5a.id, teacher_id=teacher2.id),
                Subject(name='Social Studies', code='SST501', class_id=class5a.id, teacher_id=teacher.id),
                Subject(name='Mathematics', code='MATH601', class_id=class6a.id, teacher_id=teacher2.id),
                Subject(name='Science', code='SCI601', class_id=class6a.id, teacher_id=teacher.id),
                Subject(name='English', code='ENG601', class_id=class6a.id, teacher_id=teacher.id),
            ]
            db.session.add_all(subjects)
            db.session.commit()
            
            # Create students
            students = [
                Student(
                    admission_number='STU2024001',
                    first_name='Tom',
                    last_name='Smith',
                    date_of_birth=date(2012, 5, 15),
                    gender='Male',
                    class_id=class5a.id,
                    section='A',
                    roll_number=1,
                    parent_id=parent.id,
                    guardian_name='Jane Parent',
                    guardian_phone='5555555555',
                    guardian_email='parent1@email.com',
                    guardian_relation='Mother',
                    blood_group='O+',
                    address='123 Main St, City'
                ),
                Student(
                    admission_number='STU2024002',
                    first_name='Emma',
                    last_name='Johnson',
                    date_of_birth=date(2012, 8, 22),
                    gender='Female',
                    class_id=class5a.id,
                    section='A',
                    roll_number=2,
                    parent_id=parent2.id,
                    guardian_name='Bob Parent',
                    guardian_phone='5555555556',
                    guardian_email='parent2@email.com',
                    guardian_relation='Father',
                    blood_group='A+',
                    address='456 Oak Ave, City'
                ),
                Student(
                    admission_number='STU2024003',
                    first_name='Alex',
                    last_name='Williams',
                    date_of_birth=date(2011, 3, 10),
                    gender='Male',
                    class_id=class6a.id,
                    section='A',
                    roll_number=1,
                    parent_id=parent.id,
                    guardian_name='Jane Parent',
                    guardian_phone='5555555555',
                    guardian_email='parent1@email.com',
                    guardian_relation='Mother',
                    blood_group='B+',
                    address='123 Main St, City'
                ),
            ]
            db.session.add_all(students)
            db.session.commit()
            
            # Create exams
            exams = [
                Exam(
                    name='Mid-Term Examination',
                    academic_year='2024-2025',
                    term='Term 1',
                    start_date=date(2024, 9, 15),
                    end_date=date(2024, 9, 25),
                    max_marks=100,
                    weightage=30.0
                ),
                Exam(
                    name='Final Examination',
                    academic_year='2024-2025',
                    term='Term 2',
                    start_date=date(2024, 12, 10),
                    end_date=date(2024, 12, 20),
                    max_marks=100,
                    weightage=70.0
                ),
            ]
            db.session.add_all(exams)
            db.session.commit()
            
            # Create notices
            notices = [
                Notice(
                    title='Welcome to New Academic Year',
                    content='We welcome all students and parents to the new academic year 2024-2025.',
                    notice_type='general',
                    target_role='all',
                    is_important=True,
                    is_pinned=True,
                    expiry_date=date(2024, 12, 31),
                    author_id=admin.id
                ),
                Notice(
                    title='Parent-Teacher Meeting',
                    content='Parent-Teacher Meeting will be held on 25th October 2024.',
                    notice_type='event',
                    target_role='parent',
                    is_important=True,
                    event_date=date(2024, 10, 25),
                    author_id=teacher.id
                ),
                Notice(
                    title='Holiday Notice',
                    content='School will remain closed from 10th to 15th November for Diwali vacation.',
                    notice_type='holiday',
                    target_role='all',
                    is_important=False,
                    event_date=date(2024, 11, 10),
                    expiry_date=date(2024, 11, 16),
                    author_id=admin.id
                ),
            ]
            db.session.add_all(notices)
            db.session.commit()
            
            flash('Database initialized successfully with sample data!', 'success')
            flash('Login credentials:', 'info')
            flash('Admin: username=admin, password=admin123', 'info')
            flash('Teacher: username=teacher1, password=teacher123', 'info')
            flash('Parent: username=parent1, password=parent123', 'info')
            
        except Exception as init_error:
            db.session.rollback()
            flash(f'Error initializing database: {str(init_error)}', 'danger')
    
    return redirect(url_for('auth.login'))