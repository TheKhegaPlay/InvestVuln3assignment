from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import enum

Base = declarative_base()

class RoleEnum(str, enum.Enum):
    """✅ Перечисление ролей (безопаснее чем строка)"""
    PLANNER = "planner"
    MASTER = "master"
    OPERATOR = "operator"

class User(Base):
    """✅ user: только хеш пароля, никогда не plaintext"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)  # ✅ Только bcrypt хеш
    role = Column(Enum(RoleEnum), default=RoleEnum.OPERATOR, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    plans = relationship("ProductionPlan", back_populates="creator", cascade="all, delete-orphan")
    operations = relationship("ProductionOperation", back_populates="performer", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")

class ProductionPlan(Base):
    """Производственный план"""
    __tablename__ = "production_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(50), default="created", nullable=False)  # created, in_progress, completed
    planned_quantity = Column(Integer, nullable=False)
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # ✅ Для BOLA проверки
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    creator = relationship("User", back_populates="plans")
    operations = relationship("ProductionOperation", back_populates="plan", cascade="all, delete-orphan")

class ProductionOperation(Base):
    """Производственная операция"""
    __tablename__ = "production_operations"
    
    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("production_plans.id"), nullable=False)
    operation_name = Column(String(255), nullable=False)
    status = Column(String(50), default="pending", nullable=False)  # pending, in_progress, completed
    planned_hours = Column(Integer, nullable=True)
    performed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # ✅ Для BOLA проверки
    performed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    plan = relationship("ProductionPlan", back_populates="operations")
    performer = relationship("User", back_populates="operations")

class AuditLog(Base):
    """✅ ОБЯЗАТЕЛЬНЫЙ AUDIT LOG - логируем ВСЕ критичные действия"""
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(100), nullable=False)  # CREATE, UPDATE, DELETE, CHANGE_STATUS
    resource_type = Column(String(50), nullable=False)  # plan, operation
    resource_id = Column(Integer, nullable=False)
    details = Column(Text, nullable=True)  # JSON или описание что изменилось
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    
    user = relationship("User", back_populates="audit_logs")
    
    def __repr__(self):
        return f"<AuditLog {self.action} {self.resource_type}#{self.resource_id} by user#{self.user_id} at {self.timestamp}>"
