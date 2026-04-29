from models import db
from datetime import datetime

class Attendance(db.Model):
    __tablename__ = 'attendance'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.Text)
    marked_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    marked_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('student_id', 'date', name='unique_attendance'),)
    
    @staticmethod
    def calculate_percentage(student_id, start_date=None, end_date=None):
        query = Attendance.query.filter_by(student_id=student_id)
        if start_date:
            query = query.filter(Attendance.date >= start_date)
        if end_date:
            query = query.filter(Attendance.date <= end_date)
        
        total_days = query.count()
        if total_days == 0:
            return 0
        
        present_days = query.filter(Attendance.status == 'present').count()
        half_days = query.filter(Attendance.status == 'half-day').count()
        effective_present = present_days + (half_days * 0.5)
        return round((effective_present / total_days) * 100, 2)