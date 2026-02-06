# backend/src/app/models/librarian_request.py
from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class LibrarianRequest(BaseModel):
    __tablename__ = 'librarian_requests'
    
    # Request Information
    user_id = Column(String(36), ForeignKey('users.id'), nullable=False, index=True)
    request_message = Column(Text)
    status = Column(String(20), default='pending', index=True)  # pending, approved, rejected
    review_notes = Column(Text)
    
    # Review Information
    reviewed_by = Column(String(36), ForeignKey('users.id'), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="librarian_requests", foreign_keys=[user_id])
    reviewer = relationship("User", foreign_keys=[reviewed_by])
    
    def __repr__(self):
        return f"<LibrarianRequest(user='{self.user_id}', status='{self.status}')>"