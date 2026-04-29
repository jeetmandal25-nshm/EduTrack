import os
import pickle
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from datetime import datetime, timedelta

SCOPES = ['https://www.googleapis.com/auth/calendar']

class GoogleCalendarIntegration:
    def __init__(self):
        self.service = None
        self.credentials = None
    
    def authenticate(self):
        """Authenticate with Google Calendar API"""
        creds = None
        
        # Token file stores user's access and refresh tokens
        token_path = os.path.join(os.path.dirname(__file__), '..', 'token.pickle')
        credentials_path = os.path.join(os.path.dirname(__file__), '..', 'credentials.json')
        
        if os.path.exists(token_path):
            with open(token_path, 'rb') as token:
                creds = pickle.load(token)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            
            with open(token_path, 'wb') as token:
                pickle.dump(creds, token)
        
        self.service = build('calendar', 'v3', credentials=creds)
        return self.service
    
    def create_event(self, summary, description, start_time, end_time, location=None, attendees=None):
        """Create an event in Google Calendar"""
        if not self.service:
            self.authenticate()
        
        event = {
            'summary': summary,
            'location': location,
            'description': description,
            'start': {
                'dateTime': start_time.isoformat(),
                'timeZone': 'Asia/Kolkata',
            },
            'end': {
                'dateTime': end_time.isoformat(),
                'timeZone': 'Asia/Kolkata',
            },
            'attendees': [{'email': email} for email in attendees] if attendees else [],
            'reminders': {
                'useDefault': False,
                'overrides': [
                    {'method': 'email', 'minutes': 24 * 60},
                    {'method': 'popup', 'minutes': 30},
                ],
            },
        }
        
        event = self.service.events().insert(calendarId='primary', body=event).execute()
        return event.get('htmlLink')
    
    def sync_exam_schedule(self, exam_schedules):
        """Sync exam schedules with Google Calendar"""
        for schedule in exam_schedules:
            summary = f"Exam: {schedule.subject.name} - {schedule.class_.name}"
            description = f"Exam for {schedule.class_.name} - Section {schedule.class_.section}\n"
            description += f"Subject: {schedule.subject.name}\n"
            description += f"Room: {schedule.room_number}\n"
            description += f"Max Marks: {schedule.max_marks}"
            
            start_datetime = datetime.combine(schedule.exam_date, schedule.start_time)
            end_datetime = datetime.combine(schedule.exam_date, schedule.end_time)
            
            try:
                event_link = self.create_event(
                    summary=summary,
                    description=description,
                    start_time=start_datetime,
                    end_time=end_datetime,
                    location=schedule.room_number
                )
                print(f"Event created: {event_link}")
            except Exception as e:
                print(f"Error creating event: {e}")

# Singleton instance
calendar_integration = GoogleCalendarIntegration()