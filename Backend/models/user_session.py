# backend/src/app/models/user_session.py
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from .base import BaseModel

class UserSession(BaseModel):
    __tablename__ = 'user_sessions'
    
    # Session Information
    user_id = Column(String(36), ForeignKey('users.id'), nullable=False, index=True)
    session_token = Column(String(255), unique=True, nullable=False, index=True)
    
    # Device & Location
    ip_address = Column(String(45))
    user_agent = Column(Text)
    
    # Validity
    expires_at = Column(DateTime, nullable=False, index=True)
    is_active = Column(Boolean, default=True)
    last_activity = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="sessions")
    
    def __repr__(self):
        return f"<UserSession(user='{self.user_id}', active='{self.is_active}')>"