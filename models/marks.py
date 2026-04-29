from models import db
from datetime import datetime

class Exam(db.Model):
    __tablename__ = 'exams'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    academic_year = db.Column(db.String(20), nullable=False)
    term = db.Column(db.String(20))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    max_marks = db.Column(db.Integer, default=100)
    weightage = db.Column(db.Float, default=100.0)
    
    marks_entries = db.relationship('Marks', backref='exam', lazy=True)

class Marks(db.Model):
    __tablename__ = 'marks'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subjects.id'), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    theory_marks = db.Column(db.Float, default=0)
    practical_marks = db.Column(db.Float, default=0)
    assignment_marks = db.Column(db.Float, default=0)
    total_marks = db.Column(db.Float)
    grade = db.Column(db.String(5))
    remarks = db.Column(db.Text)
    entered_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    entered_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('student_id', 'subject_id', 'exam_id', name='unique_marks'),)
    
    def calculate_total(self):
        self.total_marks = self.theory_marks + self.practical_marks + self.assignment_marks
        self.calculate_grade()
        return self.total_marks
    
    def calculate_grade(self):
        if not self.total_marks:
            self.calculate_total()
        max_marks = self.exam.max_marks if self.exam else 100
        percentage = (self.total_marks / max_marks) * 100
        
        if percentage >= 90: self.grade = 'A+'
        elif percentage >= 80: self.grade = 'A'
        elif percentage >= 70: self.grade = 'B+'
        elif percentage >= 60: self.grade = 'B'
        elif percentage >= 50: self.grade = 'C'
        elif percentage >= 40: self.grade = 'D'
        else: self.grade = 'F'
        return self.grade