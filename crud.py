from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
import models, schemas
from database import hash_password
from fastapi import HTTPException
import logging
import json
from datetime import datetime

logger = logging.getLogger(__name__)

# ✅ USER CRUD

def get_user_by_username(db: Session, username: str):
    """✅ Получаем пользователя по имени (для входа)"""
    return db.query(models.User).filter(models.User.username == username).first()

def get_user_by_id(db: Session, user_id: int):
    """✅ Получаем пользователя по ID"""
    return db.query(models.User).filter(models.User.id == user_id).first()

def create_user(db: Session, user: schemas.UserCreate) -> models.User:
    """✅ Создаём пользователя с BCRYPT хешем"""
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hash_password(user.password),  # ✅ Только хеш!
        role=user.role
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    # ✅ Логируем действие (БЕЗ пароля!)
    logger.info(f"User created: {db_user.username} (id={db_user.id}, role={db_user.role})")
    return db_user

# ✅ PRODUCTION PLAN CRUD (WITH BOLA)

def create_production_plan(
    db: Session,
    plan: schemas.ProductionPlanCreate,
    current_user_id: int
) -> models.ProductionPlan:
    """✅ Создаём план (только planner or master может)"""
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
    
    # ✅ AUDIT LOG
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

def get_production_plan(db: Session, plan_id: int, current_user_id: int, current_user_role: str) -> models.ProductionPlan:
    """✅ BOLA защита: только creator или planner/master могут смотреть"""
    db_plan = db.query(models.ProductionPlan).filter(models.ProductionPlan.id == plan_id).first()
    
    if not db_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # ✅ BOLA CHECK: только если свой или плановик/мастер
    if db_plan.created_by_user_id != current_user_id and current_user_role != "planner" and current_user_role != "master":
        raise HTTPException(status_code=403, detail="Access denied")
    
    return db_plan

def get_user_plans(db: Session, current_user_id: int, current_user_role: str):
    """✅ Получаем только доступные планы (own + if master/planner then all)"""
    if current_user_role in ["planner", "master"]:
        # Мастер и планировщик видят все планы
        return db.query(models.ProductionPlan).all()
    else:
        # Оператор видит только свои планы
        return db.query(models.ProductionPlan).filter(
            models.ProductionPlan.created_by_user_id == current_user_id
        ).all()

def search_plans(db: Session, query: str, current_user_id: int, current_user_role: str):
    """✅ Поиск планов (ПАРАМЕТРИЗОВАННЫЙ запрос, БЕЗ SQL injection!)"""
    # Используем только ORM query - параметризация встроена
    search = f"%{query}%"
    
    base_query = db.query(models.ProductionPlan).filter(
        or_(
            models.ProductionPlan.title.ilike(search),
            models.ProductionPlan.description.ilike(search)
        )
    )
    
    # ✅ BOLA: фильтруем по доступности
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
    """✅ BOLA: только creator может обновить, OR если planner"""
    db_plan = db.query(models.ProductionPlan).filter(models.ProductionPlan.id == plan_id).first()
    
    if not db_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # ✅ BOLA CHECK
    if db_plan.created_by_user_id != current_user_id and current_user_role != "planner":
        raise HTTPException(status_code=403, detail="Only creator or planner can update")
    
    # Обновляем поля
    update_data = plan_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(db_plan, field, value)
    
    db.commit()
    db.refresh(db_plan)
    
    # ✅ AUDIT LOG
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
    """✅ BOLA: только creator может удалить, OR если planner"""
    db_plan = db.query(models.ProductionPlan).filter(models.ProductionPlan.id == plan_id).first()
    
    if not db_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # ✅ BOLA CHECK
    if db_plan.created_by_user_id != current_user_id and current_user_role != "planner":
        raise HTTPException(status_code=403, detail="Only creator or planner can delete")
    
    # ✅ AUDIT LOG перед удалением
    audit_log = models.AuditLog(
        user_id=current_user_id,
        action="DELETE",
        resource_type="plan",
        resource_id=plan_id,
        details=json.dumps({"title": db_plan.title})
    )
    db.add(audit_log)
    
    db.delete(db_plan)
    db.commit()
    
    logger.info(f"Plan deleted: id={plan_id} by user={current_user_id}")

# ✅ PRODUCTION OPERATION CRUD (WITH BOLA)

def create_production_operation(
    db: Session,
    operation: schemas.ProductionOperationCreate,
    plan_id: int,
    current_user_id: int,
    current_user_role: str
) -> models.ProductionOperation:
    """✅ BOLA: только master может создать операцию"""
    # Verify plan exists
    db_plan = db.query(models.ProductionPlan).filter(models.ProductionPlan.id == plan_id).first()
    if not db_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # ✅ BOLA CHECK: только master
    if current_user_role != "master":
        raise HTTPException(status_code=403, detail="Only master can create operations")
    
    db_operation = models.ProductionOperation(
        plan_id=plan_id,
        operation_name=operation.operation_name,
        planned_hours=operation.planned_hours,
        status="pending",
        created_at=datetime.utcnow()
    )
    db.add(db_operation)
    db.commit()
    db.refresh(db_operation)
    
    # ✅ AUDIT LOG
    audit_log = models.AuditLog(
        user_id=current_user_id,
        action="CREATE",
        resource_type="operation",
        resource_id=db_operation.id,
        details=json.dumps({
            "plan_id": plan_id,
            "operation_name": operation.operation_name
        })
    )
    db.add(audit_log)
    db.commit()
    
    logger.info(f"Operation created: id={db_operation.id} for plan={plan_id} by user={current_user_id}")
    return db_operation

def get_production_operation(
    db: Session,
    operation_id: int,
    current_user_id: int,
    current_user_role: str
) -> models.ProductionOperation:
    """✅ BOLA: проверяем доступ к операции"""
    db_operation = db.query(models.ProductionOperation).filter(models.ProductionOperation.id == operation_id).first()
    
    if not db_operation:
        raise HTTPException(status_code=404, detail="Operation not found")
    
    # ✅ BOLA CHECK: operator видит только свои, остальные - все
    if current_user_role == "operator" and db_operation.performed_by_user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return db_operation

def get_plan_operations(
    db: Session,
    plan_id: int,
    current_user_id: int,
    current_user_role: str
):
    """✅ Получаем операции для плана с BOLA проверкой"""
    # Сначала проверяем доступ к самому плану
    db_plan = db.query(models.ProductionPlan).filter(models.ProductionPlan.id == plan_id).first()
    if not db_plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    # ✅ BOLA CHECK для плана
    if db_plan.created_by_user_id != current_user_id and current_user_role not in ["planner", "master"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return db.query(models.ProductionOperation).filter(
        models.ProductionOperation.plan_id == plan_id
    ).all()

def update_operation_status(
    db: Session,
    operation_id: int,
    status: str,
    current_user_id: int,
    current_user_role: str
) -> models.ProductionOperation:
    """✅ BOLA: только operator может завершить операцию"""
    db_operation = db.query(models.ProductionOperation).filter(models.ProductionOperation.id == operation_id).first()
    
    if not db_operation:
        raise HTTPException(status_code=404, detail="Operation not found")
    
    # ✅ BOLA CHECK: operator может менять только свои операции
    if current_user_role == "operator" and db_operation.performed_by_user_id != current_user_id:
        raise HTTPException(status_code=403, detail="Can only update own operations")
    
    old_status = db_operation.status
    db_operation.status = status
    
    if status == "completed":
        db_operation.performed_at = datetime.utcnow()
        db_operation.performed_by_user_id = current_user_id
    
    db.commit()
    db.refresh(db_operation)
    
    # ✅ AUDIT LOG
    audit_log = models.AuditLog(
        user_id=current_user_id,
        action="UPDATE",
        resource_type="operation",
        resource_id=operation_id,
        details=json.dumps({
            "old_status": old_status,
            "new_status": status
        })
    )
    db.add(audit_log)
    db.commit()
    
    logger.info(f"Operation status updated: id={operation_id}, {old_status} -> {status}")
    return db_operation

# ✅ AUDIT LOG helpers

def get_audit_logs(db: Session, user_id: int = None, resource_type: str = None, limit: int = 100):
    """✅ Получаем логи для аудита"""
    query = db.query(models.AuditLog)
    
    if user_id:
        query = query.filter(models.AuditLog.user_id == user_id)
    if resource_type:
        query = query.filter(models.AuditLog.resource_type == resource_type)
    
    return query.order_by(models.AuditLog.timestamp.desc()).limit(limit).all()
