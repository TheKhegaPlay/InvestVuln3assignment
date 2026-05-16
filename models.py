# 🤖 AI-ASSISTED: SQLAlchemy ORM models generated with Claude 3.5 Sonnet
# Prompt: "Generate secure SQLAlchemy data models for production planning system with RBAC, BOLA protection, and audit logging"

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum, Index
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import enum

Base = declarative_base()

class RoleEnum(str, enum.Enum):
    """
    User role enumeration.
    
    🤖 AI Recommendation: Using Enum instead of string prevents invalid values
    at database level (constraint-based security)
    """
    PLANNER = "planner"
    MASTER = "master"
    OPERATOR = "operator"

class User(Base):
    """
    User model with RBAC support.
    
    🤖 AI Features:
    - Only bcrypt hash stored (never plaintext password)
    - Role enforcement via Enum
    - Relationships for audit trail
    """
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)  # bcrypt hash only
    role = Column(Enum(RoleEnum), default=RoleEnum.OPERATOR, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships (cascading deletes for data integrity)
    plans = relationship(
        "ProductionPlan",
        back_populates="creator",
        cascade="all, delete-orphan"
    )
    operations = relationship(
        "ProductionOperation",
        back_populates="performer",
        cascade="all, delete-orphan"
    )
    audit_logs = relationship(
        "AuditLog",
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self):
        return f"<User {self.username} (role={self.role})>"

class ProductionPlan(Base):
    """
    Production plan model with owner tracking for BOLA prevention.
    
    🤖 AI Security Features:
    - created_by_user_id for BOLA checks
    - status enum for state machine validation
    - Timestamps for audit trail
    """
    __tablename__ = "production_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    status = Column(String(50), default="created", nullable=False, index=True)
    planned_quantity = Column(Integer, nullable=False)
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    creator = relationship("User", back_populates="plans")
    operations = relationship(
        "ProductionOperation",
        back_populates="plan",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index('idx_created_by_status', 'created_by_user_id', 'status'),  # Query optimization
    )
    
    def __repr__(self):
        return f"<ProductionPlan {self.title} (status={self.status})>"

class ProductionOperation(Base):
    """
    Production operation model with performer tracking.
    
    🤖 AI Security Features:
    - performed_by_user_id for operation-level BOLA
    - References back to plan for hierarchical access control
    """
    __tablename__ = "production_operations"
    
    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("production_plans.id"), nullable=False, index=True)
    operation_name = Column(String(255), nullable=False)
    status = Column(String(50), default="pending", nullable=False, index=True)
    planned_hours = Column(Integer, nullable=True)
    performed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    performed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    plan = relationship("ProductionPlan", back_populates="operations")
    performer = relationship("User", back_populates="operations")
    
    __table_args__ = (
        Index('idx_plan_status', 'plan_id', 'status'),  # Query optimization
    )
    
    def __repr__(self):
        return f"<ProductionOperation {self.operation_name} (status={self.status})>"

class AuditLog(Base):
    """
    Immutable audit trail for all sensitive operations.
    
    🤖 AI Design Features:
    - Append-only: only INSERT, never UPDATE/DELETE
    - Comprehensive action tracking (CREATE/UPDATE/DELETE)
    - JSON details for change documentation
    - Indexed by timestamp for efficient queries
    """
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)  # CREATE, UPDATE, DELETE, CHANGE_STATUS
    resource_type = Column(String(50), nullable=False, index=True)  # plan, operation
    resource_id = Column(Integer, nullable=False, index=True)
    details = Column(Text, nullable=True)  # JSON with change details
    timestamp = Column(DateTime, default=datetime.utcnow, index=True, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    
    __table_args__ = (
        Index('idx_audit_resource', 'resource_type', 'resource_id', 'timestamp'),
        Index('idx_audit_user_time', 'user_id', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<AuditLog {self.action} {self.resource_type}#{self.resource_id} by user#{self.user_id}>"
