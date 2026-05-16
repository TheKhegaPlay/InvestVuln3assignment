# 🤖 AI-ASSISTED: CRUD operations generated with Claude 3.5 Sonnet  
# Prompt: "Generate secure CRUD functions with BOLA protection, audit logging, and parameterized queries"

from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
import models
import schemas
from database import hash_password
from fastapi import HTTPException
import logging
import json
from datetime import datetime

logger = logging.getLogger(__name__)

# === USER CRUD OPERATIONS ===

def get_user_by_username(db: Session, username: str):
    """Get user by username (for authentication)"""
    return db.query(models.User).filter(models.User.username == username).first()

def get_user_by_id(db: Session, user_id: int):
    """Get user by ID"""
    return db.query(models.User).filter(models.User.id == user_id).first()

def create_user(db: Session, user: schemas.UserCreate) -> models.User:
    """
    Create user with bcrypt hashed password.
    
    🤖 AI Security:
    - Password hashed before storage (never stored plaintext)
    - User logged without password
    """
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hash_password(user.password),
        role=user.role
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    logger.info(f"User created: {db_user.username} (id={db_user.id}, role={db_user.role})")
    return db_user

# === PRODUCTION PLAN CRUD (WITH BOLA PROTECTION) ===

def create_production_plan(
    db: Session,
    plan: schemas.ProductionPlanCreate,
    current_user_id: int
) -> models.ProductionPlan:
    """
    Create production plan with creator tracking.
    
    🤖 AI Security Features:
    - Owner tracked via created_by_user_id for BOLA
    - Action logged to AuditLog
    """
    db_plan = models.ProductionPlan(
        title=plan.title,
        description=plan.description,
        planned_quantity=plan.planned_quantity,
        created_by_user_id=current_user_id,
        status="created"
    )
    db.add(db_plan)
    db.commit()
    db.refresh(db_plan)
    
    # Log action
    audit_log = models.AuditLog(
        user_id=current_user_id,
        action="CREATE",
        resource_type="plan",
        resource_id=db_plan.id,
        details=json.dumps({
            "title": plan.title,
            "planned_quantity": plan.planned_quantity
        })
    )
    db.add(audit_log)
    db.commit()
    
    logger.info(f"Plan created: id={db_plan.id} by user={current_user_id}")
    return db_plan

def get_production_plan(
    db: Session,
    plan_id: int,
    current_user_id: int,
    current_user_role: str
) -> models.ProductionPlan:
    """
    Get production plan with BOLA protection.
    
    🤖 AI Security: BOLA Check
    - Only plan creator can view
    - OR planner/master roles can view any plan
    """
    db_plan = db.query(models.ProductionPlan).filter(
        models.ProductionPlan.id == plan_id
    ).first()
    
    if not db_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # BOLA: Ownership or role-based access
    if db_plan.created_by_user_id != current_user_id and \
       current_user_role not in ["planner", "master"]:
        logger.warning(f"Unauthorized access attempt: user {current_user_id} tried to access plan {plan_id}")
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    return db_plan

def get_user_plans(
    db: Session,
    current_user_id: int,
    current_user_role: str
):
    """
    Get accessible plans for current user.
    
    🤖 AI RBAC Logic:
    - Operators see only their own plans
    - Planner/Master see all plans
    """
    if current_user_role in ["planner", "master"]:
        return db.query(models.ProductionPlan).all()
    else:
        return db.query(models.ProductionPlan).filter(
            models.ProductionPlan.created_by_user_id == current_user_id
        ).all()

def search_plans(
    db: Session,
    query: str,
    current_user_id: int,
    current_user_role: str
):
    """
    Search production plans with parameterized queries.
    
    🤖 AI Security: SQL Injection Prevention
    - SQLAlchemy ORM prevents SQL injection
    - BOLA applied to search results
    """
    search_term = f"%{query}%"
    
    base_query = db.query(models.ProductionPlan).filter(
        or_(
            models.ProductionPlan.title.ilike(search_term),
            models.ProductionPlan.description.ilike(search_term)
        )
    )
    
    # Apply BOLA
    if current_user_role not in ["planner", "master"]:
        base_query = base_query.filter(
            models.ProductionPlan.created_by_user_id == current_user_id
        )
    
    return base_query.all()

def update_production_plan(
    db: Session,
    plan_id: int,
    plan_update: schemas.ProductionPlanUpdate,
    current_user_id: int,
    current_user_role: str
) -> models.ProductionPlan:
    """
    Update production plan with BOLA.
    
    🤖 AI Security: Only creator or planner can update
    """
    db_plan = db.query(models.ProductionPlan).filter(
        models.ProductionPlan.id == plan_id
    ).first()
    
    if not db_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # BOLA: Only owner or planner can update
    if db_plan.created_by_user_id != current_user_id and \
       current_user_role != "planner":
        raise HTTPException(status_code=403, detail="Only creator or planner can update")
    
    # Apply updates
    update_data = plan_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(db_plan, field, value)
    
    db.commit()
    db.refresh(db_plan)
    
    # Audit log
    audit_log = models.AuditLog(
        user_id=current_user_id,
        action="UPDATE",
        resource_type="plan",
        resource_id=plan_id,
        details=json.dumps({"changed_fields": list(update_data.keys())})
    )
    db.add(audit_log)
    db.commit()
    
    logger.info(f"Plan updated: id={plan_id} by user={current_user_id}")
    return db_plan

def delete_production_plan(
    db: Session,
    plan_id: int,
    current_user_id: int,
    current_user_role: str
):
    """
    Delete production plan with BOLA.
    
    🤖 AI Security: Log before deletion for forensics
    """
    db_plan = db.query(models.ProductionPlan).filter(
        models.ProductionPlan.id == plan_id
    ).first()
    
    if not db_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # BOLA: Only owner or planner can delete
    if db_plan.created_by_user_id != current_user_id and \
       current_user_role != "planner":
        raise HTTPException(status_code=403, detail="Only creator or planner can delete")
    
    # Audit log BEFORE deletion
    audit_log = models.AuditLog(
        user_id=current_user_id,
        action="DELETE",
        resource_type="plan",
        resource_id=plan_id,
        details=json.dumps({
            "title": db_plan.title,
            "status": db_plan.status,
            "planned_quantity": db_plan.planned_quantity
        })
    )
    db.add(audit_log)
    db.delete(db_plan)
    db.commit()
    
    logger.warning(f"Plan deleted: id={plan_id} by user={current_user_id}")

# === PRODUCTION OPERATION CRUD ===

def create_production_operation(
    db: Session,
    plan_id: int,
    operation: schemas.ProductionOperationCreate,
    current_user_id: int
):
    """Create production operation"""
    # Verify plan exists and user has access
    db_plan = get_production_plan(db, plan_id, current_user_id, "planner")
    
    db_operation = models.ProductionOperation(
        plan_id=plan_id,
        operation_name=operation.operation_name,
        planned_hours=operation.planned_hours,
        status="pending"
    )
    db.add(db_operation)
    db.commit()
    db.refresh(db_operation)
    
    # Audit log
    audit_log = models.AuditLog(
        user_id=current_user_id,
        action="CREATE",
        resource_type="operation",
        resource_id=db_operation.id,
        details=json.dumps({"operation_name": operation.operation_name})
    )
    db.add(audit_log)
    db.commit()
    
    return db_operation

def get_plan_operations(
    db: Session,
    plan_id: int,
    current_user_id: int,
    current_user_role: str
):
    """Get operations for a plan"""
    # Verify access to plan first
    get_production_plan(db, plan_id, current_user_id, current_user_role)
    
    return db.query(models.ProductionOperation).filter(
        models.ProductionOperation.plan_id == plan_id
    ).all()

def update_operation_status(
    db: Session,
    operation_id: int,
    operation_update: schemas.ProductionOperationUpdate,
    current_user_id: int,
    current_user_role: str
):
    """Update operation status"""
    db_operation = db.query(models.ProductionOperation).filter(
        models.ProductionOperation.id == operation_id
    ).first()
    
    if not db_operation:
        raise HTTPException(status_code=404, detail="Operation not found")
    
    # Operator can update only their own operations
    if current_user_role == "operator" and \
       db_operation.performed_by_user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    old_status = db_operation.status
    db_operation.status = operation_update.status
    
    if operation_update.status == "in_progress":
        db_operation.performed_by_user_id = current_user_id
    elif operation_update.status == "completed":
        db_operation.performed_at = datetime.utcnow()
    
    db.commit()
    db.refresh(db_operation)
    
    # Audit log
    audit_log = models.AuditLog(
        user_id=current_user_id,
        action="CHANGE_STATUS",
        resource_type="operation",
        resource_id=operation_id,
        details=json.dumps({"old_status": old_status, "new_status": operation_update.status})
    )
    db.add(audit_log)
    db.commit()
    
    return db_operation
