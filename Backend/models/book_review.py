# backend/src/app/models/book_review.py
from sqlalchemy import Column, String, Text, Boolean, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class BookReview(BaseModel):
    __tablename__ = 'book_reviews'
    
    # Review Information
    user_id = Column(String(36), ForeignKey('users.id'), nullable=False, index=True)
    book_id = Column(String(36), ForeignKey('books.id'), nullable=False, index=True)
    rating = Column(Integer)  # 1-5 stars
    review_text = Column(Text)
    
    # Moderation
    is_approved = Column(Boolean, default=True)
    
    # Relationships
    user = relationship("User", back_populates="reviews")
    book = relationship("Book", back_populates="reviews")
    
    def __repr__(self):
        return f"<BookReview(user='{self.user_id}', book='{self.book_id}', rating='{self.rating}')>"