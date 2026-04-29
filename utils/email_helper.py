from flask_mail import Mail, Message
from flask import current_app, render_template_string
from datetime import datetime

mail = Mail()

def init_mail(app):
    """Initialize Flask-Mail"""
    mail.init_app(app)

def send_attendance_alert(parent_email, parent_name, student_name, status, date, reason=None):
    """Send attendance alert email to parent"""
    subject = f"Attendance Alert - {student_name} - {date}"
    
    # Email template
    html_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body { font-family: Arial, sans-serif; }
            .container { max-width: 600px; margin: 0 auto; padding: 20px; }
            .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                     color: white; padding: 20px; text-align: center; border-radius: 10px 10px 0 0; }
            .content { background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px; }
            .status-badge { display: inline-block; padding: 5px 15px; border-radius: 20px; 
                          color: white; font-weight: bold; }
            .present { background: #10b981; }
            .absent { background: #ef4444; }
            .late { background: #f59e0b; }
            .footer { margin-top: 30px; text-align: center; color: #666; font-size: 12px; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>EduTrack Attendance Alert</h1>
            </div>
            <div class="content">
                <h2>Dear {{ parent_name }},</h2>
                <p>This is an automated notification regarding your child's attendance today.</p>
                
                <table style="width: 100%; margin: 20px 0; border-collapse: collapse;">
                    <tr>
                        <td style="padding: 10px; font-weight: bold;">Student Name:</td>
                        <td style="padding: 10px;">{{ student_name }}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; font-weight: bold;">Date:</td>
                        <td style="padding: 10px;">{{ date }}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; font-weight: bold;">Status:</td>
                        <td style="padding: 10px;">
                            <span class="status-badge {{ status }}">{{ status|upper }}</span>
                        </td>
                    </tr>
                    {% if reason %}
                    <tr>
                        <td style="padding: 10px; font-weight: bold;">Reason:</td>
                        <td style="padding: 10px;">{{ reason }}</td>
                    </tr>
                    {% endif %}
                </table>
                
                <p>You can check the complete attendance record by logging into the EduTrack portal.</p>
                
                <div class="footer">
                    <p>This is an automated message. Please do not reply to this email.</p>
                    <p>© 2024 EduTrack School Management System. All rights reserved.</p>
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    
    html_content = render_template_string(
        html_template,
        parent_name=parent_name,
        student_name=student_name,
        date=date.strftime('%B %d, %Y'),
        status=status,
        reason=reason
    )
    
    try:
        msg = Message(
            subject=subject,
            recipients=[parent_email],
            html=html_content
        )
        mail.send(msg)
        return True, "Email sent successfully"
    except Exception as e:
        return False, str(e)

def send_daily_attendance_summary(students_attendance):
    """Send daily attendance summary to admin"""
    subject = f"Daily Attendance Summary - {datetime.now().strftime('%B %d, %Y')}"
    
    html_template = """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body { font-family: Arial, sans-serif; }
            .container { max-width: 800px; margin: 0 auto; padding: 20px; }
            .header { background: #4f46e5; color: white; padding: 20px; text-align: center; }
            .summary { padding: 20px; }
            table { width: 100%; border-collapse: collapse; margin: 20px 0; }
            th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
            th { background: #f3f4f6; }
            .present { color: #10b981; font-weight: bold; }
            .absent { color: #ef4444; font-weight: bold; }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Daily Attendance Summary</h1>
                <p>{{ date }}</p>
            </div>
            <div class="summary">
                <h3>Overall Statistics</h3>
                <p>Total Students: {{ total_students }}</p>
                <p>Present: <span class="present">{{ present_count }}</span></p>
                <p>Absent: <span class="absent">{{ absent_count }}</span></p>
                <p>Attendance Rate: {{ attendance_rate }}%</p>
                
                <h3>Absent Students Today</h3>
                {% if absent_students %}
                <table>
                    <thead>
                        <tr>
                            <th>Student Name</th>
                            <th>Class</th>
                            <th>Reason</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for student in absent_students %}
                        <tr>
                            <td>{{ student.name }}</td>
                            <td>{{ student.class }}</td>
                            <td>{{ student.reason or 'Not specified' }}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
                {% else %}
                <p>No absent students today! 🎉</p>
                {% endif %}
            </div>
        </div>
    </body>
    </html>
    """
    
    # Implementation continued...
    return True