from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import crud, schemas
from database import get_db
from routers.auth import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/operations", tags=["operations"])

@router.post("/{plan_id}", response_model=schemas.ProductionOperationResponse)
async def create_operation(
    plan_id: int,
    operation: schemas.ProductionOperationCreate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """✅ Создать операцию (только master)"""
    db_operation = crud.create_production_operation(
        db, operation, plan_id, current_user.id, current_user.role
    )
    return db_operation

@router.get("/{operation_id}", response_model=schemas.ProductionOperationResponse)
async def get_operation(
    operation_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """✅ Получить операцию"""
    operation = crud.get_production_operation(db, operation_id, current_user.id, current_user.role)
    return operation

@router.put("/{operation_id}/status", response_model=schemas.ProductionOperationResponse)
async def update_operation_status(
    operation_id: int,
    status_update: schemas.ProductionOperationUpdate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """✅ Обновить статус операции (только operator может завершить свою)"""
    operation = crud.update_operation_status(
        db, operation_id, status_update.status, current_user.id, current_user.role
    )
    return operation
