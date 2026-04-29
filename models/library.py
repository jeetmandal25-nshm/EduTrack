from models import db
from datetime import datetime, timedelta

class Book(db.Model):
    __tablename__ = 'books'
    
    id = db.Column(db.Integer, primary_key=True)
    isbn = db.Column(db.String(20), unique=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(100))
    publisher = db.Column(db.String(100))
    publication_year = db.Column(db.Integer)
    edition = db.Column(db.String(50))
    category = db.Column(db.String(50))
    sub_category = db.Column(db.String(50))
    
    total_copies = db.Column(db.Integer, default=1)
    available_copies = db.Column(db.Integer, default=1)
    
    shelf_location = db.Column(db.String(50))
    price = db.Column(db.Float)
    language = db.Column(db.String(30), default='English')
    
    description = db.Column(db.Text)
    cover_image = db.Column(db.String(500))
    
    added_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    added_on = db.Column(db.DateTime, default=datetime.utcnow)
    updated_on = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    issues = db.relationship('BookIssue', backref='book', lazy=True)
    
    def __repr__(self):
        return f'<Book {self.title}>'

class BookIssue(db.Model):
    __tablename__ = 'book_issues'
    
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    
    # Borrower can be student or teacher
    borrower_type = db.Column(db.String(20))  # 'student' or 'teacher'
    borrower_id = db.Column(db.Integer, nullable=False)
    
    issue_date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    due_date = db.Column(db.Date, nullable=False)
    return_date = db.Column(db.Date)
    
    status = db.Column(db.String(20), default='issued')  # issued, returned, overdue, lost
    fine_amount = db.Column(db.Float, default=0)
    fine_paid = db.Column(db.Boolean, default=False)
    
    issued_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    remarks = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def is_overdue(self):
        if self.status == 'returned':
            return False
        return datetime.utcnow().date() > self.due_date
    
    def calculate_fine(self, fine_per_day=5):
        if self.status == 'returned' or not self.is_overdue:
            return 0
        
        days_overdue = (datetime.utcnow().date() - self.due_date).days
        return days_overdue * fine_per_day

class LibraryMember(db.Model):
    __tablename__ = 'library_members'
    
    id = db.Column(db.Integer, primary_key=True)
    member_type = db.Column(db.String(20))  # 'student' or 'teacher'
    member_id = db.Column(db.Integer, nullable=False)
    
    membership_number = db.Column(db.String(50), unique=True)
    membership_date = db.Column(db.Date, default=datetime.utcnow)
    expiry_date = db.Column(db.Date)
    
    max_books_allowed = db.Column(db.Integer, default=3)
    books_issued = db.Column(db.Integer, default=0)
    
    total_fine = db.Column(db.Float, default=0)
    is_active = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @staticmethod
    def generate_membership_number():
        import random
        timestamp = datetime.now().strftime('%Y%m%d')
        random_num = str(random.randint(1000, 9999))
        return f"LIB-{timestamp}-{random_num}"