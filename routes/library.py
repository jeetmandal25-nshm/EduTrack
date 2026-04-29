from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db
from models.library import Book, BookIssue, LibraryMember
from models.student import Student
from models.user import User
from utils.decorators import admin_required
from datetime import datetime, timedelta

library_bp = Blueprint('library', __name__)

@library_bp.route('/books')
@login_required
def books():
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    
    query = Book.query
    
    if search:
        query = query.filter(
            db.or_(
                Book.title.contains(search),
                Book.author.contains(search),
                Book.isbn.contains(search)
            )
        )
    
    if category:
        query = query.filter_by(category=category)
    
    books = query.order_by(Book.title).all()
    categories = db.session.query(Book.category).distinct().all()
    
    return render_template('library/books.html', 
                         books=books, 
                         categories=[c[0] for c in categories if c[0]],
                         search=search,
                         selected_category=category)

@library_bp.route('/book/add', methods=['POST'])
@login_required
@admin_required
def add_book():
    try:
        book = Book(
            isbn=request.form.get('isbn'),
            title=request.form.get('title'),
            author=request.form.get('author'),
            publisher=request.form.get('publisher'),
            publication_year=request.form.get('publication_year', type=int),
            category=request.form.get('category'),
            total_copies=request.form.get('total_copies', 1, type=int),
            available_copies=request.form.get('total_copies', 1, type=int),
            shelf_location=request.form.get('shelf_location'),
            price=request.form.get('price', type=float),
            description=request.form.get('description'),
            added_by=current_user.id
        )
        db.session.add(book)
        db.session.commit()
        flash(f'Book "{book.title}" added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    
    return redirect(url_for('library.books'))

@library_bp.route('/issue', methods=['GET', 'POST'])
@login_required
@admin_required
def issue_book():
    if request.method == 'POST':
        try:
            book_id = request.form.get('book_id')
            borrower_type = request.form.get('borrower_type')
            borrower_id = request.form.get('borrower_id')
            
            # Check if member exists
            member = LibraryMember.query.filter_by(
                member_type=borrower_type,
                member_id=borrower_id,
                is_active=True
            ).first()
            
            if not member:
                # Auto-create membership
                member = LibraryMember(
                    member_type=borrower_type,
                    member_id=borrower_id,
                    membership_number=LibraryMember.generate_membership_number(),
                    expiry_date=datetime.utcnow().date() + timedelta(days=365)
                )
                db.session.add(member)
                db.session.flush()
            
            if member.books_issued >= member.max_books_allowed:
                flash('Maximum books limit reached!', 'danger')
                return redirect(url_for('library.issue_book'))
            
            # Issue book
            issue = BookIssue(
                book_id=book_id,
                borrower_type=borrower_type,
                borrower_id=borrower_id,
                issue_date=datetime.utcnow().date(),
                due_date=datetime.utcnow().date() + timedelta(days=14),
                issued_by=current_user.id
            )
            db.session.add(issue)
            
            # Update book copies
            book = Book.query.get(book_id)
            book.available_copies -= 1
            member.books_issued += 1
            
            db.session.commit()
            flash('Book issued successfully!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'danger')
    
    books = Book.query.filter(Book.available_copies > 0).all()
    students = Student.query.filter_by(is_active=True).all()
    teachers = User.query.filter_by(role='teacher', is_active=True).all()
    recent_issues = BookIssue.query.filter_by(status='issued').order_by(BookIssue.due_date).limit(10).all()
    
    return render_template('library/issue.html',
                         books=books,
                         students=students,
                         teachers=teachers,
                         recent_issues=recent_issues)

@library_bp.route('/return/<int:issue_id>', methods=['POST'])
@login_required
@admin_required
def return_book(issue_id):
    issue = BookIssue.query.get_or_404(issue_id)
    
    try:
        issue.return_date = datetime.utcnow().date()
        issue.status = 'returned'
        
        if issue.is_overdue:
            issue.fine_amount = issue.calculate_fine()
        
        # Update book copies
        book = Book.query.get(issue.book_id)
        book.available_copies += 1
        
        # Update member
        member = LibraryMember.query.filter_by(
            member_type=issue.borrower_type,
            member_id=issue.borrower_id
        ).first()
        if member:
            member.books_issued -= 1
            if issue.fine_amount > 0:
                member.total_fine += issue.fine_amount
        
        db.session.commit()
        flash('Book returned successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    
    return redirect(url_for('library.issue_book'))