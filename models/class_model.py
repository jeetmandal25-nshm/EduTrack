from models import db

class Class(db.Model):
    __tablename__ = 'classes'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    section = db.Column(db.String(10), nullable=False)
    academic_year = db.Column(db.String(20), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    room_number = db.Column(db.String(20))
    capacity = db.Column(db.Integer)
    is_active = db.Column(db.Boolean, default=True)
    
    students = db.relationship('Student', backref='class_', lazy=True, foreign_keys='Student.class_id')
    subjects = db.relationship('Subject', backref='class_', lazy=True)
    timetable_entries = db.relationship('Timetable', backref='class_', lazy=True)

class Subject(db.Model):
    __tablename__ = 'subjects'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.Text)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'))
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    max_marks = db.Column(db.Integer, default=100)
    passing_marks = db.Column(db.Integer, default=40)
    
    marks_entries = db.relationship('Marks', backref='subject', lazy=True)