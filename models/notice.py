from models import db
from datetime import datetime

class Notice(db.Model):
    __tablename__ = 'notices'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    notice_type = db.Column(db.String(50))
    target_role = db.Column(db.String(50))
    target_class_id = db.Column(db.Integer, db.ForeignKey('classes.id'))
    is_important = db.Column(db.Boolean, default=False)
    is_pinned = db.Column(db.Boolean, default=False)
    event_date = db.Column(db.Date)
    expiry_date = db.Column(db.Date)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    author = db.relationship('User', backref='notices_created')
    target_class = db.relationship('Class', backref='notices')
    
    @property
    def is_expired(self):
        if not self.expiry_date:
            return False
        return datetime.utcnow().date() > self.expiry_date