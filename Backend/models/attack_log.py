# Backend/models/attack_log.py
from sqlalchemy import Column, String, Text, Boolean, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class AttackLog(BaseModel):
    __tablename__ = 'attack_logs'
    
    attack_type = Column(String(50), nullable=False, index=True)
    ip_address = Column(String(45), nullable=False, index=True)
    user_agent = Column(Text)
    
    request_method = Column(String(10))
    request_path = Column(Text)
    request_params = Column(JSON)
    request_body = Column(Text)
    payload = Column(Text)
    
    severity = Column(String(20), default='medium')
    is_blocked = Column(Boolean, default=False)
    
    site_identifier = Column(String(50), index=True)
    detected_by = Column(String(50))
    
    def __repr__(self):
        return f"<AttackLog(type='{self.attack_type}', ip='{self.ip_address}')>"