# 🤖 AI-ASSISTED: Pydantic schemas generated with Claude 3.5 Sonnet
# Prompt: "Generate strict Pydantic models with field validators for password complexity, email validation, and OWASP compliance"

from pydantic import BaseModel, Field, EmailStr, field_validator
from typing import Optional, List
from datetime import datetime
import re

# === USER SCHEMAS ===

class UserBase(BaseModel):
    """Base user schema with common fields"""
    username: str = Field(..., min_length=3, max_length=50, description="Username")
    email: EmailStr = Field(..., description="Email address")
    role: str = Field(default="operator", pattern="^(planner|master|operator)$", description="User role")

class UserCreate(UserBase):
    """
    User creation schema with password validation.
    
    🤖 AI Security: Claude generated password complexity validator
    requiring uppercase, digit, and special character
    """
    password: str = Field(..., min_length=8, max_length=128, description="Password")
    
    @field_validator('password')
    @classmethod
    def validate_password_strength(cls, v):
        """
        Enforce OWASP password complexity requirements.
        
        🤖 AI Generated: Strong password validation covering:
        - Minimum 8 characters
        - At least one uppercase letter
        - At least one digit
        - At least one special character
        """
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        if not any(c in '@$!%*?&-_' for c in v):
            raise ValueError('Password must contain special character (@$!%*?&-_)')
        return v

class UserResponse(BaseModel):
    """
    User response model WITHOUT sensitive fields.
    
    🤖 AI Security: Separate response model prevents data leakage
    (hashed_password never exposed in API responses)
    """
    id: int
    username: str
    email: str
    role: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    """User login credentials"""
    username: str
    password: str

class TokenResponse(BaseModel):
    """JWT token response"""
    access_token: str
    token_type: str = "bearer"
    user_id: int
    role: str
    expires_in: int

# === PRODUCTION PLAN SCHEMAS ===

class ProductionPlanCreate(BaseModel):
    """
    Production plan creation schema with strict validation.
    
    🤖 AI Enhancements:
    - String length limits prevent buffer overflows
    - Positive quantity constraint prevents invalid business logic
    - Description optional but bounded
    """
    title: str = Field(..., min_length=3, max_length=255, description="Plan title")
    description: Optional[str] = Field(None, max_length=2000, description="Plan description")
    planned_quantity: int = Field(..., ge=1, le=1000000, description="Planned quantity")

class ProductionPlanUpdate(BaseModel):
    """Production plan update schema"""
    title: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    status: Optional[str] = Field(None, pattern="^(created|in_progress|completed)$")

class ProductionPlanResponse(BaseModel):
    """Production plan response model"""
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

# === PRODUCTION OPERATION SCHEMAS ===

class ProductionOperationCreate(BaseModel):
    """Production operation creation schema"""
    operation_name: str = Field(..., min_length=3, max_length=255)
    planned_hours: Optional[int] = Field(None, ge=1, le=8)

class ProductionOperationUpdate(BaseModel):
    """Production operation update schema"""
    status: str = Field(..., pattern="^(pending|in_progress|completed)$")
    performed_by_user_id: Optional[int] = None

class ProductionOperationResponse(BaseModel):
    """Production operation response model"""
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

# === AUDIT LOG SCHEMAS ===

class AuditLogResponse(BaseModel):
    """Audit log response model"""
    id: int
    user_id: Optional[int]
    action: str
    resource_type: str
    resource_id: int
    details: Optional[str]
    timestamp: datetime
    
    class Config:
        from_attributes = True
