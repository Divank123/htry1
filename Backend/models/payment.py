# Backend/models/payment.py
from sqlalchemy import Column, String, Float, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class Payment(BaseModel):
    __tablename__ = 'payments'
    
    user_id = Column(String(36), ForeignKey('users.id'), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default='USD')
    payment_method = Column(String(50))
    transaction_id = Column(String(100), unique=True, index=True)
    status = Column(String(20), default='pending', index=True)
    description = Column(String(200))
    
    meta_data = Column(JSON)
    
    def __repr__(self):
        return f"<Payment(user='{self.user_id}', amount='{self.amount}')>"