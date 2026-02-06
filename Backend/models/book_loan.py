# backend/src/app/models/book_loan.py
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class BookLoan(BaseModel):
    __tablename__ = 'book_loans'
    
    # Loan Information
    user_id = Column(String(36), ForeignKey('users.id'), nullable=False, index=True)
    book_id = Column(String(36), ForeignKey('books.id'), nullable=False, index=True)
    loan_type = Column(String(20), default='download')  # download, borrow, read_online
    
    # Dates
    loan_date = Column(DateTime, default=datetime.utcnow)
    due_date = Column(DateTime, nullable=True)
    return_date = Column(DateTime, nullable=True)
    
    # Status
    is_returned = Column(Boolean, default=False)
    
    # Payment
    payment_id = Column(String(36), ForeignKey('payments.id'), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="book_loans")
    book = relationship("Book", back_populates="loans")
    payment = relationship("Payment", back_populates="loans")
    
    def __repr__(self):
        return f"<BookLoan(user='{self.user_id}', book='{self.book_id}', type='{self.loan_type}')>"