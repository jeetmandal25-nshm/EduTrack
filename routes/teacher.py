from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file
from flask_login import login_required, current_user
from models import db
from models.student import Student
from models.class_model import Class, Subject
from models.attendance import Attendance
from models.marks import Marks, Exam
from models.assignment import Assignment
from models.timetable import Timetable
from utils.decorators import teacher_required
from utils.helpers import save_file, generate_attendance_pdf, generate_marks_pdf
from datetime import datetime, date, time
from utils.email_helper import send_attendance_alert
import io

teacher_bp = Blueprint('teacher', __name__)

@teacher_bp.route('/dashboard')
@login_required
@teacher_required
def dashboard():
    # Get teacher's classes
    teacher_classes = Class.query.filter_by(teacher_id=current_user.id).all()
    
    # Get today's schedule
    today = datetime.now().weekday()
    today_schedule = Timetable.query.filter_by(
        teacher_id=current_user.id,
        day_of_week=today
    ).order_by(Timetable.period).all()
    
    # Recent assignments
    recent_assignments = Assignment.query.filter_by(
        teacher_id=current_user.id
    ).order_by(Assignment.assigned_date.desc()).limit(5).all()
    
    # Class-wise student count
    class_stats = []
    for class_obj in teacher_classes:
        student_count = Student.query.filter_by(class_id=class_obj.id, is_active=True).count()
        class_stats.append({
            'class': class_obj,
            'student_count': student_count
        })
    
    return render_template('teacher/dashboard.html',
                         teacher_classes=teacher_classes,
                         today_schedule=today_schedule,
                         recent_assignments=recent_assignments,
                         class_stats=class_stats)

@teacher_bp.route('/attendance')
@login_required
@teacher_required
def attendance():
    # Get teacher's classes
    classes = Class.query.filter_by(teacher_id=current_user.id).all()
    
    # Get selected class and date
    class_id = request.args.get('class_id', type=int)
    attendance_date = request.args.get('date', date.today().strftime('%Y-%m-%d'))
    attendance_date = datetime.strptime(attendance_date, '%Y-%m-%d').date()
    
    students = []
    attendance_records = {}
    
    if class_id:
        students = Student.query.filter_by(class_id=class_id, is_active=True).order_by(Student.roll_number).all()
        
        # Get existing attendance records
        records = Attendance.query.filter(
            Attendance.student_id.in_([s.id for s in students]),
            Attendance.date == attendance_date
        ).all()
        
        attendance_records = {r.student_id: r for r in records}
    
    return render_template('teacher/attendance.html',
                         classes=classes,
                         students=students,
                         selected_class_id=class_id,
                         attendance_date=attendance_date,
                         attendance_records=attendance_records)

# Add this import at top
from utils.email_helper import send_attendance_alert

# In mark_attendance() function, after db.session.commit() add:
@teacher_bp.route('/attendance/mark', methods=['POST'])
@login_required
@teacher_required
def mark_attendance():
    try:
        class_id = request.form.get('class_id')
        attendance_date = datetime.strptime(request.form.get('date'), '%Y-%m-%d').date()
        
        students = Student.query.filter_by(class_id=class_id, is_active=True).all()
        email_notifications = []
        
        for student in students:
            status = request.form.get(f'status_{student.id}')
            reason = request.form.get(f'reason_{student.id}', '')
            
            if status:
                attendance = Attendance.query.filter_by(
                    student_id=student.id,
                    date=attendance_date
                ).first()
                
                if attendance:
                    attendance.status = status
                    attendance.reason = reason
                    attendance.marked_by = current_user.id
                else:
                    attendance = Attendance(
                        student_id=student.id,
                        date=attendance_date,
                        status=status,
                        reason=reason,
                        marked_by=current_user.id
                    )
                    db.session.add(attendance)
                
                # Send email notification for absent/late students
                if status in ['absent', 'late'] and student.parent:
                    if student.parent.email:
                        success, msg = send_attendance_alert(
                            parent_email=student.parent.email,
                            parent_name=student.parent.full_name,
                            student_name=student.full_name,
                            status=status,
                            date=attendance_date,
                            reason=reason
                        )
                        if success:
                            email_notifications.append(f"Email sent to {student.parent.full_name}")
        
        db.session.commit()
        
        flash_msg = 'Attendance marked successfully!'
        if email_notifications:
            flash_msg += f' {len(email_notifications)} email notifications sent.'
        flash(flash_msg, 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error marking attendance: {str(e)}', 'danger')
    
    return redirect(url_for('teacher.attendance', 
                          class_id=class_id, 
                          date=attendance_date.strftime('%Y-%m-%d')))

@teacher_bp.route('/attendance/report/<int:student_id>')
@login_required
@teacher_required
def attendance_report(student_id):
    student = Student.query.get_or_404(student_id)
    
    # Get date range
    end_date = date.today()
    start_date = end_date.replace(day=1)  # Start of current month
    
    # Get attendance records
    attendance_records = Attendance.query.filter(
        Attendance.student_id == student_id,
        Attendance.date >= start_date,
        Attendance.date <= end_date
    ).order_by(Attendance.date.desc()).all()
    
    # Calculate statistics
    attendance_percentage = Attendance.calculate_percentage(student_id, start_date, end_date)
    
    return render_template('teacher/attendance_report.html',
                         student=student,
                         attendance_records=attendance_records,
                         attendance_percentage=attendance_percentage,
                         start_date=start_date,
                         end_date=end_date)

@teacher_bp.route('/marks')
@login_required
@teacher_required
def marks():
    # Get teacher's classes and subjects
    classes = Class.query.filter_by(teacher_id=current_user.id).all()
    subjects = Subject.query.filter_by(teacher_id=current_user.id).all()
    exams = Exam.query.all()
    
    # Get selected filters
    class_id = request.args.get('class_id', type=int)
    subject_id = request.args.get('subject_id', type=int)
    exam_id = request.args.get('exam_id', type=int)
    
    students = []
    marks_records = {}
    
    if class_id and subject_id and exam_id:
        students = Student.query.filter_by(class_id=class_id, is_active=True).order_by(Student.roll_number).all()
        
        # Get existing marks
        marks = Marks.query.filter(
            Marks.student_id.in_([s.id for s in students]),
            Marks.subject_id == subject_id,
            Marks.exam_id == exam_id
        ).all()
        
        marks_records = {m.student_id: m for m in marks}
    
    return render_template('teacher/marks.html',
                         classes=classes,
                         subjects=subjects,
                         exams=exams,
                         students=students,
                         marks_records=marks_records,
                         selected_class_id=class_id,
                         selected_subject_id=subject_id,
                         selected_exam_id=exam_id)

@teacher_bp.route('/marks/enter', methods=['POST'])
@login_required
@teacher_required
def enter_marks():
    try:
        class_id = request.form.get('class_id')
        subject_id = request.form.get('subject_id')
        exam_id = request.form.get('exam_id')
        
        students = Student.query.filter_by(class_id=class_id, is_active=True).all()
        
        for student in students:
            theory = request.form.get(f'theory_{student.id}', 0, type=float)
            practical = request.form.get(f'practical_{student.id}', 0, type=float)
            assignment = request.form.get(f'assignment_{student.id}', 0, type=float)
            remarks = request.form.get(f'remarks_{student.id}', '')
            
            # Check if marks already exist
            marks = Marks.query.filter_by(
                student_id=student.id,
                subject_id=subject_id,
                exam_id=exam_id
            ).first()
            
            if marks:
                marks.theory_marks = theory
                marks.practical_marks = practical
                marks.assignment_marks = assignment
                marks.remarks = remarks
                marks.calculate_total()
            else:
                marks = Marks(
                    student_id=student.id,
                    subject_id=subject_id,
                    exam_id=exam_id,
                    theory_marks=theory,
                    practical_marks=practical,
                    assignment_marks=assignment,
                    remarks=remarks,
                    entered_by=current_user.id
                )
                marks.calculate_total()
                db.session.add(marks)
        
        db.session.commit()
        flash('Marks entered successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error entering marks: {str(e)}', 'danger')
    
    return redirect(url_for('teacher.marks',
                          class_id=class_id,
                          subject_id=subject_id,
                          exam_id=exam_id))

@teacher_bp.route('/assignments')
@login_required
@teacher_required
def assignments():
    # Get teacher's classes
    classes = Class.query.filter_by(teacher_id=current_user.id).all()
    subjects = Subject.query.filter_by(teacher_id=current_user.id).all()
    
    # Get assignments
    assignments = Assignment.query.filter_by(
        teacher_id=current_user.id
    ).order_by(Assignment.assigned_date.desc()).all()
    
    return render_template('teacher/assignments.html',
                         classes=classes,
                         subjects=subjects,
                         assignments=assignments)

@teacher_bp.route('/assignment/add', methods=['POST'])
@login_required
@teacher_required
def add_assignment():
    try:
        file_path = None
        file_name = None
        
        if 'file' in request.files:
            file = request.files['file']
            if file.filename:
                file_path, file_name = save_file(file, 'assignments')
        
        assignment = Assignment(
            title=request.form.get('title'),
            description=request.form.get('description'),
            class_id=request.form.get('class_id'),
            subject_id=request.form.get('subject_id'),
            teacher_id=current_user.id,
            due_date=datetime.strptime(request.form.get('due_date'), '%Y-%m-%d'),
            file_path=file_path,
            file_name=file_name,
            max_marks=request.form.get('max_marks', type=int)
        )
        
        db.session.add(assignment)
        db.session.commit()
        flash('Assignment added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding assignment: {str(e)}', 'danger')
    
    return redirect(url_for('teacher.assignments'))

@teacher_bp.route('/timetable')
@login_required
@teacher_required
def timetable():
    # Get teacher's classes
    classes = Class.query.filter_by(teacher_id=current_user.id).all()
    
    selected_class_id = request.args.get('class_id', type=int)
    timetable_entries = []
    
    if selected_class_id:
        timetable_entries = Timetable.query.filter_by(
            class_id=selected_class_id
        ).order_by(Timetable.day_of_week, Timetable.period).all()
    
    subjects = Subject.query.filter_by(teacher_id=current_user.id).all()
    
    return render_template('teacher/timetable.html',
                         classes=classes,
                         selected_class_id=selected_class_id,
                         timetable_entries=timetable_entries,
                         subjects=subjects)

@teacher_bp.route('/timetable/add', methods=['POST'])
@login_required
@teacher_required
def add_timetable_entry():
    try:
        entry = Timetable(
            class_id=request.form.get('class_id'),
            day_of_week=request.form.get('day_of_week', type=int),
            period=request.form.get('period', type=int),
            subject_id=request.form.get('subject_id'),
            teacher_id=current_user.id,
            start_time=datetime.strptime(request.form.get('start_time'), '%H:%M').time(),
            end_time=datetime.strptime(request.form.get('end_time'), '%H:%M').time(),
            room_number=request.form.get('room_number')
        )
        
        db.session.add(entry)
        db.session.commit()
        flash('Timetable entry added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding timetable entry: {str(e)}', 'danger')
    
    return redirect(url_for('teacher.timetable', class_id=request.form.get('class_id')))