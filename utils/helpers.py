import os
from datetime import datetime, date
from werkzeug.utils import secure_filename
from flask import current_app
import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config.get('ALLOWED_EXTENSIONS', set())

def save_file(file, subfolder=''):
    """Save uploaded file and return file path"""
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], subfolder)
        os.makedirs(upload_path, exist_ok=True)
        
        file_path = os.path.join(upload_path, filename)
        file.save(file_path)
        
        return file_path, filename
    
    return None, None

def get_attendance_trends(student_id, days=30):
    """Get attendance trends for charts"""
    from models.attendance import Attendance
    from datetime import datetime, timedelta
    
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=days)
    
    attendance_records = Attendance.query.filter(
        Attendance.student_id == student_id,
        Attendance.date >= start_date,
        Attendance.date <= end_date
    ).order_by(Attendance.date).all()
    
    dates = []
    statuses = []
    current_date = start_date
    
    while current_date <= end_date:
        dates.append(current_date.strftime('%Y-%m-%d'))
        record = next((r for r in attendance_records if r.date == current_date), None)
        if record:
            if record.status == 'present':
                statuses.append(100)
            elif record.status == 'half-day':
                statuses.append(50)
            elif record.status == 'late':
                statuses.append(75)
            else:
                statuses.append(0)
        else:
            statuses.append(None)
        current_date += timedelta(days=1)
    
    return dates, statuses

def calculate_overall_grade(percentage):
    """Calculate overall grade based on percentage"""
    if percentage >= 90:
        return 'A+'
    elif percentage >= 80:
        return 'A'
    elif percentage >= 70:
        return 'B+'
    elif percentage >= 60:
        return 'B'
    elif percentage >= 50:
        return 'C'
    elif percentage >= 40:
        return 'D'
    else:
        return 'F'

def generate_attendance_pdf(student, attendance_data, start_date, end_date):
    """Generate PDF report for attendance"""
    buffer = io.BytesIO()
    
    # Create PDF document
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30
    )
    title = Paragraph(f"Attendance Report - {student.full_name}", title_style)
    story.append(title)
    
    # Student Info
    info_data = [
        ['Admission Number:', student.admission_number],
        ['Class:', f"{student.class_.name} - {student.section}" if student.class_ else 'N/A'],
        ['Roll Number:', str(student.roll_number) if student.roll_number else 'N/A'],
        ['Period:', f"{start_date} to {end_date}"]
    ]
    
    info_table = Table(info_data, colWidths=[1.5*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.grey),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 20))
    
    # Attendance Summary
    total_days = len(attendance_data)
    present_days = sum(1 for a in attendance_data if a.status == 'present')
    absent_days = sum(1 for a in attendance_data if a.status == 'absent')
    late_days = sum(1 for a in attendance_data if a.status == 'late')
    
    attendance_percentage = (present_days / total_days * 100) if total_days > 0 else 0
    
    summary_data = [
        ['Total Days:', str(total_days)],
        ['Present Days:', str(present_days)],
        ['Absent Days:', str(absent_days)],
        ['Late Days:', str(late_days)],
        ['Attendance %:', f"{attendance_percentage:.2f}%"]
    ]
    
    summary_table = Table(summary_data, colWidths=[1.5*inch, 4*inch])
    summary_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.black),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 30))
    
    # Detailed Attendance Table
    attendance_table_data = [['Date', 'Day', 'Status', 'Remarks']]
    
    for record in attendance_data[:30]:  # Limit to recent 30 days
        attendance_table_data.append([
            record.date.strftime('%Y-%m-%d'),
            record.date.strftime('%A'),
            record.status.title(),
            record.reason or '-'
        ])
    
    attendance_table = Table(attendance_table_data, colWidths=[1.2*inch, 1.5*inch, 1.2*inch, 3*inch])
    attendance_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
    ]))
    story.append(attendance_table)
    
    # Build PDF
    doc.build(story)
    buffer.seek(0)
    
    return buffer

def generate_marks_pdf(student, marks_data, exam_name):
    """Generate PDF report for marks"""
    buffer = io.BytesIO()
    
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30
    )
    title = Paragraph(f"Progress Report - {student.full_name}", title_style)
    story.append(title)
    
    # Student Info
    info_data = [
        ['Admission Number:', student.admission_number],
        ['Class:', f"{student.class_.name} - {student.section}" if student.class_ else 'N/A'],
        ['Exam:', exam_name],
        ['Academic Year:', '2024-2025']
    ]
    
    info_table = Table(info_data, colWidths=[1.5*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.grey),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 20))
    
    # Marks Table
    marks_table_data = [['Subject', 'Theory', 'Practical', 'Assignment', 'Total', 'Grade']]
    total_marks = 0
    max_possible = 0
    
    for mark in marks_data:
        marks_table_data.append([
            mark.subject.name,
            f"{mark.theory_marks:.1f}",
            f"{mark.practical_marks:.1f}",
            f"{mark.assignment_marks:.1f}",
            f"{mark.total_marks:.1f}" if mark.total_marks else '0.0',
            mark.grade or '-'
        ])
        if mark.total_marks:
            total_marks += mark.total_marks
        max_possible += mark.exam.max_marks if mark.exam else 100
    
    percentage = (total_marks / max_possible * 100) if max_possible > 0 else 0
    
    marks_table = Table(marks_table_data, colWidths=[2*inch, 0.9*inch, 0.9*inch, 1*inch, 0.8*inch, 0.8*inch])
    marks_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
    ]))
    story.append(marks_table)
    story.append(Spacer(1, 20))
    
    # Summary
    summary_data = [
        ['Total Marks:', f"{total_marks:.1f} / {max_possible}"],
        ['Percentage:', f"{percentage:.2f}%"],
        ['Overall Grade:', calculate_overall_grade(percentage)]
    ]
    
    summary_table = Table(summary_data, colWidths=[1.5*inch, 4*inch])
    summary_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 12),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.black),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 15),
        ('TOPPADDING', (0, 0), (-1, -1), 15),
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    story.append(summary_table)
    
    # Build PDF
    doc.build(story)
    buffer.seek(0)
    
    return buffer