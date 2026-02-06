# Backend/models/notification.py
from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class Notification(BaseModel):
    __tablename__ = 'notifications'
    
    user_id = Column(String(36), ForeignKey('users.id'), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(50), default='info')
    
    related_type = Column(String(50))
    related_id = Column(String(36))
    
    is_read = Column(Boolean, default=False, index=True)
    action_url = Column(Text)
    
    def __repr__(self):
        return f"<Notification(title='{self.title}', type='{self.type}')>"