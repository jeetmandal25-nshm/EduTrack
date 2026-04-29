from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()

def init_db(app):
    """Initialize the database with the Flask app"""
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    
    # Import all models here to ensure they are registered with SQLAlchemy
    from models.user import User
    from models.student import Student
    from models.class_model import Class, Subject
    from models.attendance import Attendance
    from models.timetable import Timetable
    from models.marks import Marks, Exam
    from models.assignment import Assignment
    from models.notice import Notice
    from models.library import Book, BookIssue, LibraryMember
    from models.fee import FeeStructure, FeePayment, FeeDue
    from models.exam_schedule import ExamSchedule
    from models.transport import TransportRoute, RouteStop
    from models.exam_online import OnlineExam, Question, ExamAttempt, StudentAnswer
    from models.homework import Homework, HomeworkSubmission
    from models.chat import ChatRoom, ChatParticipant, ChatMessage
    
    with app.app_context():
        db.create_all()
        print("All database tables created successfully!")