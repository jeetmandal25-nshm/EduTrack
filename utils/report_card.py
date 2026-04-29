import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from models import db
from models.student import Student
from models.marks import Marks
from models.attendance import Attendance

def generate_report_card(student_id, exam_id, term):
    """Generate comprehensive report card PDF"""
    
    student = Student.query.get(student_id)
    if not student:
        return None
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=28,
        textColor=colors.HexColor('#4f46e5'),
        alignment=TA_CENTER,
        spaceAfter=30
    )
    
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Heading2'],
        fontSize=18,
        textColor=colors.HexColor('#666666'),
        alignment=TA_CENTER,
        spaceAfter=20
    )
    
    # School Header
    school_name = Paragraph("EDUTRACK SCHOOL", title_style)
    story.append(school_name)
    
    report_title = Paragraph(f"Progress Report - {term}", subtitle_style)
    story.append(report_title)
    story.append(Spacer(1, 20))
    
    # Student Information
    student_info_data = [
        ['Student Name:', student.full_name],
        ['Admission No:', student.admission_number],
        ['Class:', f"{student.class_.name} - {student.section}" if student.class_ else 'N/A'],
        ['Roll Number:', str(student.roll_number)],
        ['Date of Birth:', student.date_of_birth.strftime('%B %d, %Y')],
        ['Gender:', student.gender],
    ]
    
    info_table = Table(student_info_data, colWidths=[1.5*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#666666')),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 30))
    
    # Academic Performance
    marks_data = Marks.query.filter_by(
        student_id=student_id,
        exam_id=exam_id
    ).all()
    
    if marks_data:
        academic_header = Paragraph("Academic Performance", styles['Heading2'])
        story.append(academic_header)
        story.append(Spacer(1, 10))
        
        marks_table_data = [['Subject', 'Theory', 'Practical', 'Total', 'Grade', 'Remarks']]
        total_marks = 0
        max_marks_total = 0
        
        for mark in marks_data:
            marks_table_data.append([
                mark.subject.name,
                f"{mark.theory_marks:.1f}",
                f"{mark.practical_marks:.1f}",
                f"{mark.total_marks:.1f}" if mark.total_marks else '-',
                mark.grade or '-',
                mark.remarks or '-'
            ])
            if mark.total_marks:
                total_marks += mark.total_marks
            max_marks_total += mark.subject.max_marks
        
        marks_table = Table(marks_table_data, colWidths=[2*inch, 0.8*inch, 0.8*inch, 0.8*inch, 0.7*inch, 1.5*inch])
        marks_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4f46e5')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        story.append(marks_table)
        story.append(Spacer(1, 10))
        
        percentage = (total_marks / max_marks_total * 100) if max_marks_total > 0 else 0
        summary_text = Paragraph(
            f"<b>Total Marks:</b> {total_marks:.1f} / {max_marks_total} | "
            f"<b>Percentage:</b> {percentage:.2f}% | "
            f"<b>Overall Grade:</b> {calculate_grade(percentage)}",
            styles['Normal']
        )
        story.append(summary_text)
    
    story.append(Spacer(1, 30))
    
    # Attendance Summary
    attendance_percentage = Attendance.calculate_percentage(student_id)
    attendance_text = Paragraph(
        f"<b>Attendance Percentage:</b> {attendance_percentage}%",
        styles['Normal']
    )
    story.append(attendance_text)
    
    story.append(Spacer(1, 40))
    
    # Teacher's Remarks
    remarks_text = Paragraph(
        "<b>Teacher's Remarks:</b> ___________________________________________",
        styles['Normal']
    )
    story.append(remarks_text)
    story.append(Spacer(1, 20))
    
    # Signatures
    signature_table = Table([
        ['_____________________', '_____________________', '_____________________'],
        ['Class Teacher', 'Principal', 'Parent/Guardian']
    ], colWidths=[2*inch, 2*inch, 2*inch])
    signature_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
    ]))
    story.append(signature_table)
    
    # Build PDF
    doc.build(story)
    buffer.seek(0)
    
    return buffer

def calculate_grade(percentage):
    if percentage >= 90: return 'A+'
    elif percentage >= 80: return 'A'
    elif percentage >= 70: return 'B+'
    elif percentage >= 60: return 'B'
    elif percentage >= 50: return 'C'
    elif percentage >= 40: return 'D'
    else: return 'F'