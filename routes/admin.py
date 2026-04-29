from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db
from models.user import User
from models.student import Student
from models.class_model import Class, Subject
from models.attendance import Attendance
from models.notice import Notice
from models.timetable import Timetable
from utils import sms_helper
from utils.decorators import admin_required
from datetime import datetime, date
from utils.qr_helper import generate_student_qr, generate_id_card
from models.transport import TransportRoute, RouteStop
import os

# Create the blueprint FIRST
admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    # Get statistics
    total_students = Student.query.filter_by(is_active=True).count()
    total_teachers = User.query.filter_by(role='teacher', is_active=True).count()
    total_parents = User.query.filter_by(role='parent', is_active=True).count()
    total_classes = Class.query.filter_by(is_active=True).count()
    
    # Recent activities
    recent_students = Student.query.order_by(Student.created_at.desc()).limit(5).all()
    recent_notices = Notice.query.order_by(Notice.created_at.desc()).limit(5).all()
    
    # Today's attendance summary
    today = date.today()
    today_attendance = Attendance.query.filter_by(date=today).all()
    present_count = sum(1 for a in today_attendance if a.status == 'present')
    absent_count = sum(1 for a in today_attendance if a.status == 'absent')
    
    return render_template('admin/dashboard.html',
                         total_students=total_students,
                         total_teachers=total_teachers,
                         total_parents=total_parents,
                         total_classes=total_classes,
                         recent_students=recent_students,
                         recent_notices=recent_notices,
                         present_count=present_count,
                         absent_count=absent_count)

@admin_bp.route('/students')
@login_required
@admin_required
def students():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    query = Student.query
    
    if search:
        query = query.filter(
            db.or_(
                Student.first_name.contains(search),
                Student.last_name.contains(search),
                Student.admission_number.contains(search)
            )
        )
    
    students = query.order_by(Student.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    classes = Class.query.filter_by(is_active=True).all()
    
    return render_template('admin/students.html', 
                         students=students, 
                         classes=classes,
                         search=search)

@admin_bp.route('/student/add', methods=['POST'])
@login_required
@admin_required
def add_student():
    try:
        student = Student(
            admission_number=request.form.get('admission_number'),
            first_name=request.form.get('first_name'),
            last_name=request.form.get('last_name'),
            date_of_birth=datetime.strptime(request.form.get('date_of_birth'), '%Y-%m-%d'),
            gender=request.form.get('gender'),
            class_id=request.form.get('class_id'),
            section=request.form.get('section'),
            roll_number=request.form.get('roll_number'),
            guardian_name=request.form.get('guardian_name'),
            guardian_phone=request.form.get('guardian_phone'),
            guardian_email=request.form.get('guardian_email'),
            guardian_relation=request.form.get('guardian_relation'),
            address=request.form.get('address'),
            blood_group=request.form.get('blood_group')
        )
        
        db.session.add(student)
        db.session.commit()
        
        flash('Student added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding student: {str(e)}', 'danger')
    
    return redirect(url_for('admin.students'))

@admin_bp.route('/classes')
@login_required
@admin_required
def classes():
    classes = Class.query.filter_by(is_active=True).order_by(Class.name, Class.section).all()
    teachers = User.query.filter_by(role='teacher', is_active=True).all()
    
    return render_template('admin/classes.html', classes=classes, teachers=teachers)

@admin_bp.route('/class/add', methods=['POST'])
@login_required
@admin_required
def add_class():
    try:
        new_class = Class(
            name=request.form.get('name'),
            section=request.form.get('section'),
            academic_year=request.form.get('academic_year'),
            teacher_id=request.form.get('teacher_id') or None,
            room_number=request.form.get('room_number'),
            capacity=request.form.get('capacity', type=int)
        )
        
        db.session.add(new_class)
        db.session.commit()
        flash('Class added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding class: {str(e)}', 'danger')
    
    return redirect(url_for('admin.classes'))

@admin_bp.route('/notices')
@login_required
@admin_required
def notices():
    notices = Notice.query.order_by(Notice.created_at.desc()).all()
    classes = Class.query.filter_by(is_active=True).all()
    
    return render_template('admin/notices.html', notices=notices, classes=classes)

@admin_bp.route('/notice/add', methods=['POST'])
@login_required
@admin_required
def add_notice():
    try:
        notice = Notice(
            title=request.form.get('title'),
            content=request.form.get('content'),
            notice_type=request.form.get('notice_type'),
            target_role=request.form.get('target_role'),
            target_class_id=request.form.get('target_class_id') or None,
            is_important=bool(request.form.get('is_important')),
            event_date=datetime.strptime(request.form.get('event_date'), '%Y-%m-%d') if request.form.get('event_date') else None,
            expiry_date=datetime.strptime(request.form.get('expiry_date'), '%Y-%m-%d') if request.form.get('expiry_date') else None,
            author_id=current_user.id
        )
        
        db.session.add(notice)
        db.session.commit()
        flash('Notice posted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error posting notice: {str(e)}', 'danger')
    
    return redirect(url_for('admin.notices'))

@admin_bp.route('/reports')
@login_required
@admin_required
def reports():
    classes = Class.query.filter_by(is_active=True).all()
    return render_template('admin/reports.html', classes=classes)

@admin_bp.route('/users')
@login_required
@admin_required
def users():
    users = User.query.order_by(User.role, User.full_name).all()
    return render_template('admin/users.html', users=users)

@admin_bp.route('/user/add', methods=['POST'])
@login_required
@admin_required
def add_user():
    try:
        user = User(
            username=request.form.get('username'),
            email=request.form.get('email'),
            full_name=request.form.get('full_name'),
            role=request.form.get('role'),
            phone=request.form.get('phone'),
            is_active=True
        )
        user.set_password(request.form.get('password'))
        
        db.session.add(user)
        db.session.commit()
        flash('User added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding user: {str(e)}', 'danger')
    
    return redirect(url_for('admin.users'))

# ============= TEACHER MANAGEMENT ROUTES =============

@admin_bp.route('/teachers')
@login_required
@admin_required
def teachers():
    """Manage teachers"""
    teachers = User.query.filter_by(role='teacher').order_by(User.full_name).all()
    classes = Class.query.filter_by(is_active=True).all()
    subjects = Subject.query.all()
    
    return render_template('admin/teachers.html', 
                         teachers=teachers, 
                         classes=classes,
                         subjects=subjects)

@admin_bp.route('/teacher/add', methods=['POST'])
@login_required
@admin_required
def add_teacher():
    """Add new teacher"""
    try:
        # Check if username already exists
        existing_user = User.query.filter_by(username=request.form.get('username')).first()
        if existing_user:
            flash('Username already exists!', 'danger')
            return redirect(url_for('admin.teachers'))
        
        # Create teacher
        teacher = User(
            username=request.form.get('username'),
            email=request.form.get('email'),
            full_name=request.form.get('full_name'),
            role='teacher',
            phone=request.form.get('phone'),
            is_active=True
        )
        teacher.set_password(request.form.get('password'))
        
        db.session.add(teacher)
        db.session.commit()
        
        flash(f'Teacher {teacher.full_name} added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding teacher: {str(e)}', 'danger')
    
    return redirect(url_for('admin.teachers'))

@admin_bp.route('/teacher/<int:id>/edit', methods=['POST'])
@login_required
@admin_required
def edit_teacher(id):
    """Edit teacher details"""
    teacher = User.query.get_or_404(id)
    
    try:
        teacher.full_name = request.form.get('full_name')
        teacher.email = request.form.get('email')
        teacher.phone = request.form.get('phone')
        teacher.is_active = bool(request.form.get('is_active'))
        
        # Update password if provided
        new_password = request.form.get('password')
        if new_password:
            teacher.set_password(new_password)
        
        db.session.commit()
        flash(f'Teacher {teacher.full_name} updated successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating teacher: {str(e)}', 'danger')
    
    return redirect(url_for('admin.teachers'))

@admin_bp.route('/teacher/<int:id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_teacher(id):
    """Delete/deactivate teacher"""
    teacher = User.query.get_or_404(id)
    
    try:
        # Soft delete - just deactivate
        teacher.is_active = False
        db.session.commit()
        flash(f'Teacher {teacher.full_name} deactivated successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deactivating teacher: {str(e)}', 'danger')
    
    return redirect(url_for('admin.teachers'))

@admin_bp.route('/teacher/<int:id>/assign-class', methods=['POST'])
@login_required
@admin_required
def assign_class_to_teacher(id):
    """Assign class to teacher"""
    teacher = User.query.get_or_404(id)
    class_id = request.form.get('class_id')
    
    try:
        class_obj = Class.query.get(class_id)
        if class_obj:
            class_obj.teacher_id = teacher.id
            db.session.commit()
            flash(f'Class {class_obj.name}-{class_obj.section} assigned to {teacher.full_name}!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error assigning class: {str(e)}', 'danger')
    
    return redirect(url_for('admin.teachers'))

@admin_bp.route('/teacher/<int:id>/assign-subject', methods=['POST'])
@login_required
@admin_required
def assign_subject_to_teacher(id):
    """Assign subject to teacher"""
    teacher = User.query.get_or_404(id)
    subject_id = request.form.get('subject_id')
    
    try:
        subject = Subject.query.get(subject_id)
        if subject:
            subject.teacher_id = teacher.id
            db.session.commit()
            flash(f'Subject {subject.name} assigned to {teacher.full_name}!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error assigning subject: {str(e)}', 'danger')
    
    return redirect(url_for('admin.teachers'))

@admin_bp.route('/teacher/<int:id>/timetable')
@login_required
@admin_required
def teacher_timetable(id):
    """View teacher's timetable"""
    teacher = User.query.get_or_404(id)
    timetable = Timetable.query.filter_by(teacher_id=id).order_by(Timetable.day_of_week, Timetable.period).all()
    
    return render_template('admin/teacher_timetable.html', teacher=teacher, timetable=timetable)

@admin_bp.route('/student/<int:id>/generate-qr')
@login_required
@admin_required
def generate_qr(id):
    """Generate QR code for student"""
    student = Student.query.get_or_404(id)
    
    try:
        qr_path = generate_student_qr(student)
        student.qr_code = qr_path
        db.session.commit()
        flash(f'QR code generated for {student.full_name}!', 'success')
    except Exception as e:
        flash(f'Error generating QR code: {str(e)}', 'danger')
    
    return redirect(url_for('admin.students'))

@admin_bp.route('/student/<int:id>/id-card')
@login_required
@admin_required
def generate_student_id_card(id):
    """Generate ID card for student"""
    student = Student.query.get_or_404(id)
    
    try:
        card_path = generate_id_card(student)
        student.student_photo = card_path
        db.session.commit()
        
        # Return the image
        from flask import send_file
        full_path = os.path.join(current_app.config['UPLOAD_FOLDER'], card_path)
        return send_file(full_path, as_attachment=True, download_name=f'ID_Card_{student.admission_number}.png')
    except Exception as e:
        flash(f'Error generating ID card: {str(e)}', 'danger')
        return redirect(url_for('admin.students'))

@admin_bp.route('/transport')
@login_required
@admin_required
def transport():
    """Transport management"""
    routes = TransportRoute.query.all()
    return render_template('admin/transport.html', routes=routes)

@admin_bp.route('/transport/add', methods=['POST'])
@login_required
@admin_required
def add_transport_route():
    """Add new transport route"""
    try:
        route = TransportRoute(
            route_name=request.form.get('route_name'),
            route_number=request.form.get('route_number'),
            area_coverage=request.form.get('area_coverage'),
            vehicle_number=request.form.get('vehicle_number'),
            vehicle_type=request.form.get('vehicle_type'),
            vehicle_capacity=request.form.get('vehicle_capacity', type=int),
            driver_name=request.form.get('driver_name'),
            driver_phone=request.form.get('driver_phone'),
            monthly_fee=request.form.get('monthly_fee', type=float)
        )
        db.session.add(route)
        db.session.commit()
        flash('Transport route added!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    
    return redirect(url_for('admin.transport'))

@admin_bp.route('/send-sms', methods=['POST'])
@login_required
@admin_required
def send_bulk_sms():
    """Send bulk SMS to parents"""
    from utils.sms_helper import sms_helper  # YAHAN IMPORT KARO
    
    try:
        recipients = request.form.get('recipients')  # 'all', 'class', 'individual'
        message = request.form.get('message')
        
        if recipients == 'all':
            students = Student.query.all()
        elif recipients == 'class':
            class_id = request.form.get('class_id')
            students = Student.query.filter_by(class_id=class_id).all()
        else:
            student_ids = request.form.getlist('student_ids')
            students = Student.query.filter(Student.id.in_(student_ids)).all()
        
        success_count = 0
        for student in students:
            if student.guardian_phone:
                success, msg_id = sms_helper.send_sms(
                    student.guardian_phone, 
                    message
                )
                if success:
                    success_count += 1
        
        if success_count > 0:
            flash(f'SMS sent to {success_count} parents! (Mock mode - check console)', 'success')
        else:
            flash('No SMS sent. Check if parents have phone numbers.', 'warning')
    except Exception as e:
        flash(f'Error sending SMS: {str(e)}', 'danger')
    
    return redirect(url_for('admin.dashboard'))