from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
import re

# ✅ ЗАЩИЩЁННЫЕ SCHEMAS С ВАЛИДАЦИЕЙ

class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    role: str = Field(default="operator", pattern="^(planner|master|operator)$")

class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)
    
    @field_validator('password')
    @classmethod
    def password_strong(cls, v):
        """✅ Требуем сложный пароль"""
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain uppercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain digit')
        if not any(c in '@$!%*?&' for c in v):
            raise ValueError('Password must contain special character (@$!%*?&)')
        return v

class UserResponse(BaseModel):
    """✅ НЕ возвращаем пароль вообще!"""
    id: int
    username: str
    email: str
    role: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    role: str
    expires_in: int

class ProductionPlanCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    planned_quantity: int = Field(..., ge=1, le=1000000)  # ✅ Положительное число

class ProductionPlanUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    status: Optional[str] = Field(None, pattern="^(created|in_progress|completed)$")

class ProductionPlanResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: str
    planned_quantity: int
    created_by_user_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class ProductionOperationCreate(BaseModel):
    operation_name: str = Field(..., min_length=3, max_length=255)
    planned_hours: Optional[int] = Field(None, ge=1, le=8)

class ProductionOperationUpdate(BaseModel):
    status: str = Field(..., pattern="^(pending|in_progress|completed)$")

class ProductionOperationResponse(BaseModel):
    id: int
    plan_id: int
    operation_name: str
    status: str
    planned_hours: Optional[int]
    performed_by_user_id: Optional[int]
    performed_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True

class AuditLogResponse(BaseModel):
    """Для логирования действий"""
    id: int
    user_id: int
    action: str
    resource_type: str
    resource_id: int
    details: Optional[str]
    timestamp: datetime
    
    class Config:
        from_attributes = True
