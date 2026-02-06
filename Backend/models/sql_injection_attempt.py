# Backend/models/sql_injection_attempt.py
from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class SQLInjectionAttempt(BaseModel):
    __tablename__ = 'sql_injection_attempts'
    
    ip_address = Column(String(45), nullable=False, index=True)
    attempted_query = Column(Text, nullable=False)
    vulnerable_parameter = Column(String(50))
    detected_pattern = Column(String(100))
    payload = Column(Text)
    
    site_identifier = Column(String(50), index=True)
    is_successful = Column(Boolean, default=False)
    
    user_id = Column(String(36), ForeignKey('users.id'), nullable=True)
    
    def __repr__(self):
        return f"<SQLInjectionAttempt(ip='{self.ip_address}')>"