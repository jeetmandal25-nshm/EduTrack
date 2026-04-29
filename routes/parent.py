from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db
from models.student import Student
from models.attendance import Attendance
from models.marks import Marks, Exam
from models.assignment import Assignment
from models.timetable import Timetable
from models.notice import Notice
from models.class_model import Subject
from utils.decorators import parent_required
from utils.helpers import get_attendance_trends, calculate_overall_grade
from datetime import datetime, date, timedelta

parent_bp = Blueprint('parent', __name__)

@parent_bp.route('/dashboard')
@login_required
@parent_required
def dashboard():
    children = Student.query.filter_by(parent_id=current_user.id, is_active=True).all()
    notices = Notice.query.order_by(Notice.created_at.desc()).limit(5).all()
    timetables = {}
    attendance_summary = {}
    
    for child in children:
        if child.class_id:
            today = datetime.now().weekday()
            timetable = Timetable.query.filter_by(class_id=child.class_id, day_of_week=today).order_by(Timetable.period).all()
            timetables[child.id] = timetable
        
        attendance_pct = Attendance.calculate_percentage(child.id, date.today().replace(day=1), date.today())
        attendance_summary[child.id] = attendance_pct
    
    return render_template('parent/dashboard.html',
                         children=children,
                         notices=notices,
                         timetables=timetables,
                         attendance_summary=attendance_summary)

@parent_bp.route('/attendance/<int:student_id>')
@login_required
@parent_required
def attendance(student_id):
    student = Student.query.filter_by(id=student_id, parent_id=current_user.id, is_active=True).first_or_404()
    month = request.args.get('month', datetime.now().month, type=int)
    year = request.args.get('year', datetime.now().year, type=int)
    
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(year, month + 1, 1) - timedelta(days=1)
    
    records = Attendance.query.filter(
        Attendance.student_id == student_id,
        Attendance.date >= start_date,
        Attendance.date <= end_date
    ).order_by(Attendance.date.desc()).all()
    
    total_days = len(records)
    present_days = sum(1 for r in records if r.status == 'present')
    absent_days = sum(1 for r in records if r.status == 'absent')
    late_days = sum(1 for r in records if r.status == 'late')
    attendance_pct = Attendance.calculate_percentage(student_id, start_date, end_date)
    dates, statuses = get_attendance_trends(student_id, days=30)
    
    return render_template('parent/attendance.html',
                         student=student, attendance_records=records,
                         attendance_percentage=attendance_pct,
                         total_days=total_days, present_days=present_days,
                         absent_days=absent_days, late_days=late_days,
                         month=month, year=year, dates=dates, statuses=statuses)

@parent_bp.route('/marks/<int:student_id>')
@login_required
@parent_required
def marks(student_id):
    student = Student.query.filter_by(id=student_id, parent_id=current_user.id, is_active=True).first_or_404()
    exams = Exam.query.all()
    marks_data = {}
    
    for exam in exams:
        marks_list = Marks.query.filter_by(student_id=student_id, exam_id=exam.id).all()
        if marks_list:
            total = sum(m.total_marks or 0 for m in marks_list)
            max_total = sum(m.exam.max_marks or 100 for m in marks_list if m.exam)
            pct = (total / max_total * 100) if max_total > 0 else 0
            marks_data[exam.id] = {
                'exam': exam, 'marks': marks_list, 'total': total,
                'max': max_total, 'percentage': round(pct, 1),
                'grade': calculate_overall_grade(pct)
            }
    
    return render_template('parent/marks.html', student=student, marks_data=marks_data)

@parent_bp.route('/timetable/<int:student_id>')
@login_required
@parent_required
def timetable(student_id):
    student = Student.query.filter_by(id=student_id, parent_id=current_user.id, is_active=True).first_or_404()
    if not student.class_id:
        flash('Student not assigned to any class.', 'info')
        return redirect(url_for('parent.dashboard'))
    
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    timetable_by_day = {}
    
    for i, day in enumerate(days):
        entries = Timetable.query.filter_by(class_id=student.class_id, day_of_week=i).order_by(Timetable.period).all()
        timetable_by_day[day] = entries
    
    return render_template('parent/timetable.html', student=student, timetable_by_day=timetable_by_day)

@parent_bp.route('/progress/<int:student_id>')
@login_required
@parent_required
def progress(student_id):
    student = Student.query.filter_by(id=student_id, parent_id=current_user.id, is_active=True).first_or_404()
    
    attendance_pct = Attendance.calculate_percentage(student_id, date.today().replace(month=1, day=1), date.today())
    
    latest_exam = Exam.query.order_by(Exam.id.desc()).first()
    marks_data = []
    if latest_exam:
        marks_list = Marks.query.filter_by(student_id=student_id, exam_id=latest_exam.id).all()
        for m in marks_list:
            marks_data.append({
                'subject': m.subject.name if m.subject else 'N/A',
                'marks': int(m.total_marks or 0),
                'max': int(m.exam.max_marks if m.exam else 100)
            })
    
    # Fee pending
    fee_pending = 0
    try:
        from models.fee import FeeDue
        dues = FeeDue.query.filter_by(student_id=student_id).filter(FeeDue.balance_due > 0).all()
        fee_pending = int(sum(d.balance_due for d in dues))
    except:
        pass
    
    # Homework rate
    hw_rate = 0
    try:
        from models.homework import Homework, HomeworkSubmission
        total = Homework.query.filter_by(class_id=student.class_id).count()
        submitted = HomeworkSubmission.query.filter_by(student_id=student_id).count()
        hw_rate = int((submitted / total * 100)) if total > 0 else 0
    except:
        pass
    
    return render_template('parent/progress.html',
                         student=student, attendance_pct=attendance_pct,
                         marks_data=marks_data, fee_pending=fee_pending,
                         hw_rate=hw_rate)

@parent_bp.route('/fees/<int:student_id>')
@login_required
@parent_required
def fees(student_id):
    student = Student.query.filter_by(id=student_id, parent_id=current_user.id, is_active=True).first_or_404()
    
    total_paid = 0
    total_due = 0
    payments = []
    dues = []
    
    try:
        from models.fee import FeePayment, FeeDue
        payments = FeePayment.query.filter_by(student_id=student_id).order_by(FeePayment.payment_date.desc()).all()
        dues = FeeDue.query.filter_by(student_id=student_id).filter(FeeDue.status.in_(['pending', 'partial'])).all()
        total_paid = int(sum(p.amount_paid for p in payments))
        total_due = int(sum(d.balance_due or 0 for d in dues))
    except:
        pass
    
    return render_template('parent/fees.html',
                         student=student, payments=payments,
                         dues=dues, total_paid=total_paid, total_due=total_due)

@parent_bp.route('/homework/<int:student_id>')
@login_required
@parent_required
def homework(student_id):
    student = Student.query.filter_by(id=student_id, parent_id=current_user.id, is_active=True).first_or_404()
    
    current_hw = []
    submissions = []
    
    try:
        from models.homework import Homework, HomeworkSubmission
        current_hw = Homework.query.filter_by(class_id=student.class_id, status='active').order_by(Homework.due_date.asc()).all()
        submissions = HomeworkSubmission.query.filter_by(student_id=student_id).order_by(HomeworkSubmission.submitted_date.desc()).limit(10).all()
    except:
        pass
    
    return render_template('parent/homework.html',
                         student=student, current_homework=current_hw, submissions=submissions)

@parent_bp.route('/api/attendance-chart/<int:student_id>')
@login_required
@parent_required
def attendance_chart_data(student_id):
    Student.query.filter_by(id=student_id, parent_id=current_user.id).first_or_404()
    dates, statuses = get_attendance_trends(student_id, days=30)
    return jsonify({'dates': dates, 'statuses': statuses})