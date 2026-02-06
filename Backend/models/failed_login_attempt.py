# backend/src/app/models/failed_login_attempt.py
from sqlalchemy import Column, String, Text, DateTime
from .base import BaseModel

class FailedLoginAttempt(BaseModel):
    __tablename__ = 'failed_login_attempts'
    
    # Attempt Information
    ip_address = Column(String(45), nullable=False, index=True)
    username = Column(String(100), index=True)
    attempted_password = Column(String(255))
    user_agent = Column(Text)
    reason = Column(String(100))  # invalid_password, user_not_found, account_locked
    
    # Source
    site_identifier = Column(String(50))
    
    def __repr__(self):
        return f"<FailedLoginAttempt(ip='{self.ip_address}', username='{self.username}')>"