from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file
from flask_login import login_required, current_user
from models import db
from models.fee import FeeStructure, FeePayment, FeeDue
from models.student import Student
from models.class_model import Class
from utils.decorators import admin_required, teacher_required, parent_required
from datetime import datetime, date
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

fee_bp = Blueprint('fee', __name__)

@fee_bp.route('/structures')
@login_required
@admin_required
def structures():
    """Manage fee structures"""
    structures = FeeStructure.query.order_by(FeeStructure.academic_year.desc()).all()
    classes = Class.query.filter_by(is_active=True).all()
    return render_template('fee/structures.html', structures=structures, classes=classes)

@fee_bp.route('/structure/add', methods=['POST'])
@login_required
@admin_required
def add_structure():
    try:
        structure = FeeStructure(
            class_id=request.form.get('class_id'),
            academic_year=request.form.get('academic_year'),
            term=request.form.get('term'),
            tuition_fee=float(request.form.get('tuition_fee', 0)),
            admission_fee=float(request.form.get('admission_fee', 0)),
            exam_fee=float(request.form.get('exam_fee', 0)),
            library_fee=float(request.form.get('library_fee', 0)),
            sports_fee=float(request.form.get('sports_fee', 0)),
            transport_fee=float(request.form.get('transport_fee', 0)),
            other_fees=float(request.form.get('other_fees', 0)),
            due_date=datetime.strptime(request.form.get('due_date'), '%Y-%m-%d'),
            late_fee=float(request.form.get('late_fee', 0))
        )
        structure.calculate_total()
        db.session.add(structure)
        db.session.commit()
        flash('Fee structure added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('fee.structures'))

@fee_bp.route('/collect', methods=['GET', 'POST'])
@login_required
@admin_required
def collect_fee():
    students = Student.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        try:
            student_id = request.form.get('student_id')
            amount = float(request.form.get('amount'))
            
            payment = FeePayment(
                student_id=student_id,
                amount_paid=amount,
                payment_method=request.form.get('payment_method'),
                transaction_id=request.form.get('transaction_id'),
                receipt_number=FeePayment.generate_receipt_number(),
                remarks=request.form.get('remarks'),
                collected_by=current_user.id
            )
            db.session.add(payment)
            
            # Update fee due
            fee_due = FeeDue.query.filter_by(
                student_id=student_id,
                status='pending'
            ).first()
            
            if fee_due:
                fee_due.amount_paid += amount
                fee_due.calculate_balance()
            
            db.session.commit()
            flash(f'Fee collected! Receipt: {payment.receipt_number}', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'danger')
        
    return render_template('fee/collect.html', students=students)

@fee_bp.route('/receipt/<int:payment_id>')
@login_required
def download_receipt(payment_id):
    payment = FeePayment.query.get_or_404(payment_id)
    
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    
    # Create receipt PDF
    p.setFont("Helvetica-Bold", 20)
    p.drawString(200, 750, "FEE RECEIPT")
    
    p.setFont("Helvetica", 12)
    p.drawString(50, 700, f"Receipt No: {payment.receipt_number}")
    p.drawString(50, 680, f"Date: {payment.payment_date.strftime('%B %d, %Y')}")
    p.drawString(50, 660, f"Student: {payment.student.full_name}")
    p.drawString(50, 640, f"Class: {payment.student.class_.name if payment.student.class_ else 'N/A'}")
    p.drawString(50, 620, f"Amount Paid: ₹{payment.amount_paid:,.2f}")
    p.drawString(50, 600, f"Payment Method: {payment.payment_method}")
    p.drawString(50, 580, f"Collected By: {payment.collector.full_name}")
    
    p.save()
    buffer.seek(0)
    
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f'receipt_{payment.receipt_number}.pdf',
        mimetype='application/pdf'
    )

@fee_bp.route('/parent-dues')
@login_required
@parent_required
def parent_dues():
    children = Student.query.filter_by(parent_id=current_user.id, is_active=True).all()
    dues_data = []
    
    for child in children:
        dues = FeeDue.query.filter_by(student_id=child.id).order_by(FeeDue.due_date.desc()).all()
        total_due = sum(d.balance_due for d in dues if d.balance_due > 0)
        dues_data.append({
            'student': child,
            'dues': dues,
            'total_due': total_due
        })
    
    return render_template('fee/parent_dues.html', dues_data=dues_data)