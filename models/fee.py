from models import db
from datetime import datetime

class FeeStructure(db.Model):
    __tablename__ = 'fee_structures'
    
    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey('classes.id'), nullable=False)
    academic_year = db.Column(db.String(20), nullable=False)
    term = db.Column(db.String(20))  # Term 1, Term 2, Annual
    tuition_fee = db.Column(db.Float, default=0)
    admission_fee = db.Column(db.Float, default=0)
    exam_fee = db.Column(db.Float, default=0)
    library_fee = db.Column(db.Float, default=0)
    sports_fee = db.Column(db.Float, default=0)
    transport_fee = db.Column(db.Float, default=0)
    other_fees = db.Column(db.Float, default=0)
    total_fee = db.Column(db.Float)
    due_date = db.Column(db.Date)
    late_fee = db.Column(db.Float, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    class_ = db.relationship('Class', backref='fee_structures')
    
    def calculate_total(self):
        self.total_fee = (self.tuition_fee + self.admission_fee + self.exam_fee + 
                         self.library_fee + self.sports_fee + self.transport_fee + 
                         self.other_fees)
        return self.total_fee

class FeePayment(db.Model):
    __tablename__ = 'fee_payments'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    fee_structure_id = db.Column(db.Integer, db.ForeignKey('fee_structures.id'))
    
    amount_paid = db.Column(db.Float, nullable=False)
    payment_date = db.Column(db.DateTime, default=datetime.utcnow)
    payment_method = db.Column(db.String(50))  # Cash, Card, Online, Cheque
    transaction_id = db.Column(db.String(100))
    receipt_number = db.Column(db.String(50), unique=True)
    
    # Payment status
    status = db.Column(db.String(20), default='completed')  # pending, completed, failed
    
    # Late fee if applicable
    late_fee_charged = db.Column(db.Float, default=0)
    discount_applied = db.Column(db.Float, default=0)
    
    remarks = db.Column(db.Text)
    collected_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    student = db.relationship('Student', backref='fee_payments')
    fee_structure = db.relationship('FeeStructure', backref='payments')
    collector = db.relationship('User', backref='fee_collections')
    
    @staticmethod
    def generate_receipt_number():
        import random
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        random_num = str(random.randint(1000, 9999))
        return f"RCP-{timestamp}-{random_num}"

class FeeDue(db.Model):
    __tablename__ = 'fee_dues'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    fee_structure_id = db.Column(db.Integer, db.ForeignKey('fee_structures.id'))
    
    total_amount = db.Column(db.Float, nullable=False)
    amount_paid = db.Column(db.Float, default=0)
    balance_due = db.Column(db.Float)
    late_fee_accrued = db.Column(db.Float, default=0)
    
    due_date = db.Column(db.Date)
    status = db.Column(db.String(20), default='pending')  # pending, partial, paid, overdue
    
    last_reminder_sent = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    student = db.relationship('Student', backref='fee_dues')
    fee_structure = db.relationship('FeeStructure', backref='dues')
    
    def calculate_balance(self):
        self.balance_due = self.total_amount - self.amount_paid + self.late_fee_accrued
        if self.balance_due <= 0:
            self.status = 'paid'
        elif self.amount_paid > 0:
            self.status = 'partial'
        return self.balance_due