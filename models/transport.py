from models import db
from datetime import datetime

class TransportRoute(db.Model):
    __tablename__ = 'transport_routes'
    
    id = db.Column(db.Integer, primary_key=True)
    route_name = db.Column(db.String(100), nullable=False)
    route_number = db.Column(db.String(20), unique=True)
    area_coverage = db.Column(db.Text)  # Areas covered
    total_distance = db.Column(db.Float)  # in km
    monthly_fee = db.Column(db.Float, default=0)
    
    # Vehicle details
    vehicle_number = db.Column(db.String(20))
    vehicle_type = db.Column(db.String(50))  # Bus, Van, etc.
    vehicle_capacity = db.Column(db.Integer)
    
    # Driver & staff
    driver_name = db.Column(db.String(100))
    driver_phone = db.Column(db.String(20))
    driver_license = db.Column(db.String(50))
    conductor_name = db.Column(db.String(100))
    conductor_phone = db.Column(db.String(20))
    
    # GPS tracking
    gps_device_id = db.Column(db.String(100))
    current_location = db.Column(db.String(200))
    last_updated = db.Column(db.DateTime)
    
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    stops = db.relationship('RouteStop', backref='route', lazy=True)
    
    def __repr__(self):
        return f'<Route {self.route_name}>'

class RouteStop(db.Model):
    __tablename__ = 'route_stops'
    
    id = db.Column(db.Integer, primary_key=True)
    route_id = db.Column(db.Integer, db.ForeignKey('transport_routes.id'), nullable=False)
    stop_name = db.Column(db.String(200), nullable=False)
    stop_order = db.Column(db.Integer)
    pickup_time = db.Column(db.Time)
    drop_time = db.Column(db.Time)
    landmark = db.Column(db.String(200))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)