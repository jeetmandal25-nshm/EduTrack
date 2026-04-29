from models import db
from datetime import datetime, time

class ExamSchedule(db.Model):
    __tablename__ = 'exam_schedules'
    
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    
    exam_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    room_number = db.Column(db.String(50))
    max_marks = db.Column(db.Integer, default=100)
    passing_marks = db.Column(db.Integer, default=40)
    
    # Invigilator
    invigilator_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Status
    is_completed = db.Column(db.Boolean, default=False)
    remarks = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    exam = db.relationship('Exam', backref='schedules')
    class_ = db.relationship('Class', backref='exam_schedules')
    subject = db.relationship('Subject', backref='exam_schedules')
    invigilator = db.relationship('User', backref='invigilated_exams')
    
    __table_args__ = (
        db.UniqueConstraint('exam_id', 'class_id', 'subject_id', name='unique_exam_schedule'),
    )

class ExamTimetable(db.Model):
    __tablename__ = 'exam_timetables'
    
    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    
    # JSON field to store the complete schedule
    schedule_data = db.Column(db.Text)  # JSON string
    
    published = db.Column(db.Boolean, default=False)
    published_at = db.Column(db.DateTime)
    published_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    class_ = db.relationship('Class', backref='exam_timetables')
    exam = db.relationship('Exam', backref='timetables')