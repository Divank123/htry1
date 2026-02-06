# backend/src/app/models/security_event.py
from sqlalchemy import Column, String, Text, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class SecurityEvent(BaseModel):
    __tablename__ = 'security_events'
    
    # Event Information
    event_type = Column(String(100), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey('users.id'), nullable=True, index=True)
    ip_address = Column(String(45))
    description = Column(Text)
    
    # Metadata
    meta_data = Column(JSON, default={})
    severity = Column(String(20))  # info, warning, error, critical
    
    # Relationships
    user = relationship("User")
    
    def __repr__(self):
        return f"<SecurityEvent(type='{self.event_type}', severity='{self.severity}')>"