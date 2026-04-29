from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import db
from models.exam_schedule import ExamSchedule, ExamTimetable
from models.marks import Exam
from models.class_model import Class, Subject
from models.user import User
from utils.decorators import admin_required, teacher_required
from datetime import datetime
import json

exam_schedule_bp = Blueprint('exam_schedule', __name__)

@exam_schedule_bp.route('/schedule')
@login_required
@admin_required
def schedule():
    exams = Exam.query.order_by(Exam.start_date.desc()).all()
    classes = Class.query.filter_by(is_active=True).all()
    subjects = Subject.query.all()
    teachers = User.query.filter_by(role='teacher', is_active=True).all()
    schedules = ExamSchedule.query.order_by(ExamSchedule.exam_date).all()
    
    return render_template('exam_schedule/schedule.html',
                         exams=exams,
                         classes=classes,
                         subjects=subjects,
                         teachers=teachers,
                         schedules=schedules)

@exam_schedule_bp.route('/schedule/add', methods=['POST'])
@login_required
@admin_required
def add_schedule():
    try:
        schedule = ExamSchedule(
            exam_id=request.form.get('exam_id'),
            class_id=request.form.get('class_id'),
            subject_id=request.form.get('subject_id'),
            exam_date=datetime.strptime(request.form.get('exam_date'), '%Y-%m-%d'),
            start_time=datetime.strptime(request.form.get('start_time'), '%H:%M').time(),
            end_time=datetime.strptime(request.form.get('end_time'), '%H:%M').time(),
            room_number=request.form.get('room_number'),
            max_marks=request.form.get('max_marks', 100),
            passing_marks=request.form.get('passing_marks', 40),
            invigilator_id=request.form.get('invigilator_id') or None,
            remarks=request.form.get('remarks')
        )
        db.session.add(schedule)
        db.session.commit()
        flash('Exam schedule added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    
    return redirect(url_for('exam_schedule.schedule'))

@exam_schedule_bp.route('/timetable/<int:class_id>/<int:exam_id>')
@login_required
def view_timetable(class_id, exam_id):
    class_obj = Class.query.get_or_404(class_id)
    exam = Exam.query.get_or_404(exam_id)
    schedules = ExamSchedule.query.filter_by(
        class_id=class_id,
        exam_id=exam_id
    ).order_by(ExamSchedule.exam_date, ExamSchedule.start_time).all()
    
    return render_template('exam_schedule/timetable.html',
                         class_obj=class_obj,
                         exam=exam,
                         schedules=schedules)

@exam_schedule_bp.route('/api/schedules')
@login_required
def api_schedules():
    """API endpoint for calendar view"""
    schedules = ExamSchedule.query.all()
    events = []
    
    for s in schedules:
        events.append({
            'id': s.id,
            'title': f"{s.subject.name} - {s.class_.name}",
            'start': f"{s.exam_date.strftime('%Y-%m-%d')}T{s.start_time.strftime('%H:%M')}",
            'end': f"{s.exam_date.strftime('%Y-%m-%d')}T{s.end_time.strftime('%H:%M')}",
            'room': s.room_number,
            'color': '#4f46e5'
        })
    
    return jsonify(events)