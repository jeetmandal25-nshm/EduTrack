from models import db
from datetime import datetime

class Homework(db.Model):
    __tablename__ = 'homework'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    assigned_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    
    max_marks = db.Column(db.Integer)
    file_path = db.Column(db.String(500))
    file_name = db.Column(db.String(200))
    
    status = db.Column(db.String(20), default='active')  # active, closed
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    class_ = db.relationship('Class', backref='homework_assignments')
    subject = db.relationship('Subject', backref='homework_assignments')
    teacher = db.relationship('User', backref='assigned_homework')
    submissions = db.relationship('HomeworkSubmission', backref='homework', lazy=True)

class HomeworkSubmission(db.Model):
    __tablename__ = 'homework_submissions'
    
    id = db.Column(db.Integer, primary_key=True)
    homework_id = db.Column(db.Integer, db.ForeignKey('homework.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    
    submitted_date = db.Column(db.DateTime, default=datetime.utcnow)
    file_path = db.Column(db.String(500))
    file_name = db.Column(db.String(200))
    student_comment = db.Column(db.Text)
    
    marks_obtained = db.Column(db.Float)
    teacher_comment = db.Column(db.Text)
    graded_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    graded_date = db.Column(db.DateTime)
    
    status = db.Column(db.String(20), default='submitted')  # submitted, graded, late
    
    # Relationships
    student = db.relationship('Student', backref='homework_submissions')
    grader = db.relationship('User', backref='graded_homework')