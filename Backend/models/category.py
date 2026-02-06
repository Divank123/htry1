# backend/src/app/models/category.py
from sqlalchemy import Column, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel

class Category(BaseModel):
    __tablename__ = 'categories'
    
    # Category Information
    name = Column(String(50), unique=True, nullable=False)
    description = Column(Text)
    
    # Hierarchy
    parent_id = Column(String(36), ForeignKey('categories.id'), nullable=True, index=True)
    
    # Relationships
    parent = relationship("Category", remote_side=[id], backref="subcategories")
    
    def __repr__(self):
        return f"<Category(name='{self.name}')>"