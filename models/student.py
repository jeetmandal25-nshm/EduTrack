from models import db
from datetime import datetime

class Student(db.Model):
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    admission_number = db.Column(db.String(50), unique=True, nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(10))
    address = db.Column(db.Text)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'))
    section = db.Column(db.String(10))
    roll_number = db.Column(db.Integer)
    parent_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    guardian_name = db.Column(db.String(100))
    guardian_phone = db.Column(db.String(20))
    guardian_email = db.Column(db.String(120))
    guardian_relation = db.Column(db.String(50))
    emergency_contact = db.Column(db.String(20))
    emergency_relation = db.Column(db.String(50))
    medical_conditions = db.Column(db.Text)
    blood_group = db.Column(db.String(5))
    is_active = db.Column(db.Boolean, default=True)
    enrollment_date = db.Column(db.Date, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    qr_code = db.Column(db.String(500))  # QR code image path
    student_photo = db.Column(db.String(500))  # Student photo path
    transport_route_id = db.Column(db.Integer, db.ForeignKey('transport_routes.id'))
    transport_pickup_point = db.Column(db.String(200))
    fcm_token = db.Column(db.String(500))  # Firebase Cloud Messaging token for push notifications

    transport_route = db.relationship('TransportRoute', backref='students')


    attendance_records = db.relationship('Attendance', backref='student', lazy=True)
    marks = db.relationship('Marks', backref='student', lazy=True)
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"