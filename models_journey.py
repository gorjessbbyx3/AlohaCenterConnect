"""
Client Journey Tracking System
This module provides models for tracking the complete client experience
from booking to post-treatment follow-up.
"""
from datetime import datetime
import json
from app import db
from models import Client, Appointment, User

# Client Journey model
class ClientJourney(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='active')  # active, completed, abandoned
    notes = db.Column(db.Text)
    goals = db.Column(db.Text)  # JSON string of client goals
    initial_assessment = db.Column(db.Text)  # Initial assessment findings
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    client = db.relationship('Client', backref='journeys')
    creator = db.relationship('User', foreign_keys=[created_by])
    touchpoints = db.relationship('JourneyTouchpoint', backref='journey', lazy=True, 
                                cascade='all, delete-orphan', order_by='JourneyTouchpoint.touchpoint_time')
    
    def get_goals(self):
        """Get goals as a list of dictionaries"""
        if self.goals:
            return json.loads(self.goals)
        return []
    
    def set_goals(self, goals):
        """Set goals from a list of dictionaries"""
        self.goals = json.dumps(goals)
    
    def add_touchpoint(self, touchpoint_type, description, user_id=None):
        """
        Add a new touchpoint to the journey
        
        Args:
            touchpoint_type (str): Type of touchpoint
            description (str): Description of the touchpoint
            user_id (int, optional): ID of staff member who created the touchpoint
            
        Returns:
            JourneyTouchpoint: The created touchpoint
        """
        touchpoint = JourneyTouchpoint(
            journey_id=self.id,
            touchpoint_type=touchpoint_type,
            description=description,
            staff_id=user_id,
            touchpoint_time=datetime.utcnow()
        )
        db.session.add(touchpoint)
        db.session.commit()
        return touchpoint

# Journey Touchpoint model
class JourneyTouchpoint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    journey_id = db.Column(db.Integer, db.ForeignKey('client_journey.id'), nullable=False)
    touchpoint_type = db.Column(db.String(50), nullable=False)  # appointment, call, email, form, note, etc.
    description = db.Column(db.Text)
    touchpoint_time = db.Column(db.DateTime, default=datetime.utcnow)
    related_id = db.Column(db.Integer)  # ID of related entity (appointment, email, etc.)
    related_type = db.Column(db.String(50))  # Type of related entity
    staff_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    notes = db.Column(db.Text)
    outcome = db.Column(db.String(50))  # positive, negative, neutral, none
    follow_up_needed = db.Column(db.Boolean, default=False)
    follow_up_date = db.Column(db.DateTime)
    follow_up_type = db.Column(db.String(50))  # call, email, appointment, etc.
    follow_up_completed = db.Column(db.Boolean, default=False)
    follow_up_notes = db.Column(db.Text)
    
    # Relationships
    staff = db.relationship('User', foreign_keys=[staff_id])

# Journey Milestone model
class JourneyMilestone(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    journey_id = db.Column(db.Integer, db.ForeignKey('client_journey.id'), nullable=False)
    milestone_type = db.Column(db.String(50), nullable=False)  # assessment, goal-reached, completion, etc.
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    achieved_date = db.Column(db.DateTime, default=datetime.utcnow)
    staff_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    notes = db.Column(db.Text)
    
    # Relationships
    journey = db.relationship('ClientJourney', backref='milestones')
    staff = db.relationship('User', foreign_keys=[staff_id])

# Journey Template model
class JourneyTemplate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    default_goals = db.Column(db.Text)  # JSON string of suggested goals
    touchpoint_schedule = db.Column(db.Text)  # JSON string of scheduled touchpoints
    milestone_schedule = db.Column(db.Text)  # JSON string of scheduled milestones
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    creator = db.relationship('User', foreign_keys=[created_by])
    
    def get_default_goals(self):
        """Get default goals as a list of dictionaries"""
        if self.default_goals:
            return json.loads(self.default_goals)
        return []
    
    def set_default_goals(self, goals):
        """Set default goals from a list of dictionaries"""
        self.default_goals = json.dumps(goals)
        
    def get_touchpoint_schedule(self):
        """Get touchpoint schedule as a list of dictionaries"""
        if self.touchpoint_schedule:
            return json.loads(self.touchpoint_schedule)
        return []
    
    def set_touchpoint_schedule(self, schedule):
        """Set touchpoint schedule from a list of dictionaries"""
        self.touchpoint_schedule = json.dumps(schedule)
        
    def get_milestone_schedule(self):
        """Get milestone schedule as a list of dictionaries"""
        if self.milestone_schedule:
            return json.loads(self.milestone_schedule)
        return []
    
    def set_milestone_schedule(self, schedule):
        """Set milestone schedule from a list of dictionaries"""
        self.milestone_schedule = json.dumps(schedule)

# Automated Follow-up model
class FollowUpTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    journey_id = db.Column(db.Integer, db.ForeignKey('client_journey.id'))
    touchpoint_id = db.Column(db.Integer, db.ForeignKey('journey_touchpoint.id'))
    follow_up_type = db.Column(db.String(50), nullable=False)  # email, call, sms, appointment
    subject = db.Column(db.String(200))
    message = db.Column(db.Text)
    scheduled_date = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(50), default='pending')  # pending, sent, failed, canceled
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sent_date = db.Column(db.DateTime)
    error_message = db.Column(db.Text)
    
    # Relationships
    client = db.relationship('Client', backref='follow_ups')
    journey = db.relationship('ClientJourney')
    touchpoint = db.relationship('JourneyTouchpoint')
    creator = db.relationship('User', foreign_keys=[created_by])

# Client Journey Feedback model
class JourneyFeedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    journey_id = db.Column(db.Integer, db.ForeignKey('client_journey.id'))
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id'))
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    feedback_type = db.Column(db.String(50), nullable=False)  # satisfaction, nps, experience, suggestion
    rating = db.Column(db.Integer)  # 1-10 or 1-5 scale
    comments = db.Column(db.Text)
    submitted_date = db.Column(db.DateTime, default=datetime.utcnow)
    staff_reviewed = db.Column(db.Boolean, default=False)
    review_notes = db.Column(db.Text)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    reviewed_date = db.Column(db.DateTime)
    
    # Relationships
    journey = db.relationship('ClientJourney')
    appointment = db.relationship('Appointment')
    client = db.relationship('Client', backref='feedback')
    reviewer = db.relationship('User', foreign_keys=[reviewed_by])