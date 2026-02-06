# backend/src/app/models/ip_blacklist.py
from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class IPBlacklist(BaseModel):
    __tablename__ = 'ip_blacklist'
    
    # IP Information
    ip_address = Column(String(45), unique=True, nullable=False, index=True)
    reason = Column(String(200))
    
    # Ban Details
    banned_by = Column(String(36), ForeignKey('users.id'), nullable=True)
    expires_at = Column(DateTime, nullable=True)
    is_permanent = Column(Boolean, default=False)
    
    # Relationships
    banned_by_user = relationship("User")
    
    def __repr__(self):
        return f"<IPBlacklist(ip='{self.ip_address}', permanent='{self.is_permanent}')>"