import qrcode
import io
import os
from datetime import datetime
from flask import current_app

def generate_student_qr(student):
    """Generate unique QR code for student"""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    
    # Encode student ID with timestamp for uniqueness
    data = f"EDUTRACK|STUDENT|{student.id}|{student.admission_number}|{datetime.now().timestamp()}"
    qr.add_data(data)
    qr.make(fit=True)
    
    # Create image
    img = qr.make_image(fill_color="#4f46e5", back_color="white")
    
    # Save to file
    qr_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'qr_codes')
    os.makedirs(qr_path, exist_ok=True)
    
    filename = f"qr_{student.admission_number}.png"
    filepath = os.path.join(qr_path, filename)
    img.save(filepath)
    
    # Return relative path
    return f"qr_codes/{filename}"

def verify_qr_attendance(qr_data):
    """Verify QR code and return student ID"""
    try:
        parts = qr_data.split('|')
        if parts[0] == 'EDUTRACK' and parts[1] == 'STUDENT':
            student_id = int(parts[2])
            admission_number = parts[3]
            return student_id, admission_number
    except Exception as e:
        print(f"QR verification error: {e}")
    
    return None, None

def generate_id_card(student):
    """Generate student ID card as image"""
    from PIL import Image, ImageDraw, ImageFont
    
    # Create blank card (standard ID card size)
    width, height = 600, 380
    card = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(card)
    
    # School header (top band)
    draw.rectangle([(0, 0), (width, 80)], fill='#4f46e5')
    
    # School name
    try:
        font_large = ImageFont.truetype("arial.ttf", 24)
        font_medium = ImageFont.truetype("arial.ttf", 16)
        font_small = ImageFont.truetype("arial.ttf", 12)
    except:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    # Add text to card
    draw.text((20, 15), "EDUTRACK INTERNATIONAL SCHOOL", fill='white', font=font_large)
    draw.text((20, 50), "Student Identity Card", fill='white', font=font_medium)
    
    # Student details
    y_pos = 100
    details = [
        ("Name:", student.full_name),
        ("Class:", f"{student.class_.name if student.class_ else 'N/A'} - {student.section}"),
        ("Roll No:", str(student.roll_number or 'N/A')),
        ("Admission No:", student.admission_number),
        ("DOB:", student.date_of_birth.strftime('%d-%m-%Y') if student.date_of_birth else 'N/A'),
        ("Blood Group:", student.blood_group or 'N/A'),
        ("Address:", student.address or 'N/A'),
        ("Phone:", student.guardian_phone or 'N/A'),
    ]
    
    for label, value in details:
        draw.text((30, y_pos), label, fill='#4f46e5', font=font_medium)
        draw.text((200, y_pos), value, fill='#333333', font=font_medium)
        y_pos += 25
    
    # Save card
    cards_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'id_cards')
    os.makedirs(cards_path, exist_ok=True)
    
    filename = f"id_card_{student.admission_number}.png"
    filepath = os.path.join(cards_path, filename)
    card.save(filepath)
    
    return f"id_cards/{filename}"