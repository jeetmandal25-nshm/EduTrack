from datetime import datetime

class SMSHelper:
    def __init__(self):
        self.configured = False
        self.client = None
        self.from_number = None
    
    def init_app(self, app):
        """Initialize with Flask app context"""
        try:
            from twilio.rest import Client
            account_sid = app.config.get('TWILIO_ACCOUNT_SID', '')
            auth_token = app.config.get('TWILIO_AUTH_TOKEN', '')
            
            if account_sid and account_sid != 'your-twilio-sid':
                self.client = Client(account_sid, auth_token)
                self.from_number = app.config.get('TWILIO_PHONE_NUMBER', '')
                self.configured = True
                print("SMS Service: Configured with Twilio")
            else:
                print("SMS Service: Running in mock mode")
        except ImportError:
            print("SMS Service: Twilio not installed, running in mock mode")
        except Exception as e:
            print(f"SMS Service: Error - {e}, running in mock mode")
    
    def send_sms(self, to_number, message):
        """Send SMS or print in mock mode"""
        if not self.configured or not self.client:
            print(f"[SMS MOCK] To: {to_number}")
            print(f"[SMS MOCK] Message: {message}")
            return True, "mock-sms-id"
        
        try:
            msg = self.client.messages.create(
                body=message,
                from_=self.from_number,
                to=to_number
            )
            return True, msg.sid
        except Exception as e:
            print(f"SMS Error: {e}")
            return False, str(e)
    
    def send_attendance_alert(self, parent_phone, student_name, status, date):
        message = f"EduTrack Alert: {student_name} was marked {status.upper()} on {date}. Check portal for details."
        return self.send_sms(parent_phone, message)
    
    def send_fee_reminder(self, parent_phone, student_name, amount, due_date):
        message = f"Fee Reminder: Rs.{amount} due for {student_name}. Last date: {due_date}. Pay at school portal."
        return self.send_sms(parent_phone, message)
    
    def send_exam_alert(self, parent_phone, student_name, subject, exam_date):
        message = f"Exam Alert: {student_name}'s {subject} exam on {exam_date}."
        return self.send_sms(parent_phone, message)

# Create instance but DON'T initialize yet
sms_helper = SMSHelper()