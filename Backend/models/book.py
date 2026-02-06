# Backend/models/book.py
from sqlalchemy import Column, String, Integer, Text, Boolean, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class Book(BaseModel):
    __tablename__ = 'books'
    
    title = Column(String(200), nullable=False, index=True)
    author = Column(String(150), nullable=False, index=True)
    description = Column(Text)
    cover_url = Column(Text)
    
    genre = Column(String(50), index=True)
    published_year = Column(Integer)
    pages = Column(Integer)
    isbn = Column(String(20), unique=True, index=True)
    language = Column(String(30), default='English')
    
    rating = Column(Float, default=0.0)
    total_ratings = Column(Integer, default=0)
    views_count = Column(Integer, default=0)
    download_count = Column(Integer, default=0)
    
    is_available = Column(Boolean, default=True)
    
    added_by = Column(String(36), ForeignKey('users.id'), nullable=False)
    
    def __repr__(self):
        return f"<Book(title='{self.title}', author='{self.author}')>"