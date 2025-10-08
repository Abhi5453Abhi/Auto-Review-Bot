"""
Notification configuration and logging models.
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, JSON
from sqlalchemy.sql import func
from database import Base


class NotificationConfig(Base):
    """Notification channel configurations."""
    __tablename__ = "notification_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Channel info
    name = Column(String(200), nullable=False)
    channel_type = Column(String(50), nullable=False, index=True)  # slack, discord, email, webhook
    
    # Scope
    repo_full_name = Column(String(255), index=True)
    team_slug = Column(String(100), index=True)
    
    # Configuration
    is_active = Column(Boolean, default=True)
    webhook_url = Column(String(500))
    email_recipients = Column(JSON)  # List of email addresses
    
    # Trigger settings
    notify_on_high_severity = Column(Boolean, default=True)
    notify_on_medium_severity = Column(Boolean, default=False)
    notify_on_low_grade = Column(Boolean, default=True)
    min_grade_threshold = Column(Float, default=6.0)
    
    # Message customization
    custom_message_template = Column(Text)
    include_summary = Column(Boolean, default=True)
    include_details = Column(Boolean, default=False)
    
    # Rate limiting
    max_notifications_per_hour = Column(Integer, default=10)
    cooldown_minutes = Column(Integer, default=5)
    
    # Authentication
    auth_token = Column(String(500))
    auth_headers = Column(JSON)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_notification_at = Column(DateTime(timezone=True))
    
    def __repr__(self):
        return f"<NotificationConfig {self.name} - {self.channel_type}>"


class NotificationLog(Base):
    """Log of all notifications sent."""
    __tablename__ = "notification_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Notification details
    config_id = Column(Integer, index=True)
    channel_type = Column(String(50), nullable=False, index=True)
    recipient = Column(String(500))
    
    # Content
    subject = Column(String(500))
    message = Column(Text)
    
    # Context
    repo_full_name = Column(String(255), index=True)
    pr_number = Column(Integer)
    review_id = Column(Integer, index=True)
    
    # Trigger reason
    trigger_reason = Column(String(200))  # high_severity, low_grade, etc.
    severity_level = Column(String(20))
    grade = Column(Float)
    
    # Result
    status = Column(String(50), default="pending")  # pending, sent, failed
    success = Column(Boolean)
    error_message = Column(Text)
    
    # Delivery info
    sent_at = Column(DateTime(timezone=True))
    response_code = Column(Integer)
    response_body = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<NotificationLog {self.channel_type} - {self.status}>"

