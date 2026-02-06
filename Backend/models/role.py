# backend/src/app/models/role.py
from sqlalchemy import Column, String, JSON
from sqlalchemy.orm import relationship
from .base import BaseModel

class Role(BaseModel):
    __tablename__ = 'roles'
    
    name = Column(String(30), unique=True, nullable=False)
    description = Column(String(200))
    permissions = Column(JSON, default={})
    
    # Relationships
    users = relationship("User", back_populates="role")
    
    def __repr__(self):
        return f"<Role(name='{self.name}')>"