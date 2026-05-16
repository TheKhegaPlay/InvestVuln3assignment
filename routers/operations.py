# 🤖 AI-ASSISTED: Operations router generated with Claude 3.5 Sonnet
# Prompt: "Generate FastAPI routes for production operation management with role-based access control"

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import crud
import schemas
from database import get_db
from routers.auth import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/operations", tags=["operations"])

@router.post("/{plan_id}/operations", response_model=schemas.ProductionOperationResponse)
async def create_operation(
    plan_id: int,
    operation: schemas.ProductionOperationCreate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create new operation in production plan.
    
    🤖 AI RBAC: Only planner and master can create operations
    """
    if current_user.role not in ["planner", "master"]:
        raise HTTPException(status_code=403, detail="Only planner or master can create operations")
    
    db_operation = crud.create_production_operation(db, plan_id, operation, current_user.id)
    return db_operation

@router.get("/{operation_id}", response_model=schemas.ProductionOperationResponse)
async def get_operation(
    operation_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific production operation"""
    db_operation = db.query(crud.models.ProductionOperation).filter(
        crud.models.ProductionOperation.id == operation_id
    ).first()
    
    if not db_operation:
        raise HTTPException(status_code=404, detail="Operation not found")
    
    return db_operation

@router.put("/{operation_id}/status", response_model=schemas.ProductionOperationResponse)
async def update_operation_status(
    operation_id: int,
    operation_update: schemas.ProductionOperationUpdate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update operation status.
    
    🤖 AI RBAC: Operators can update their assigned operations
    """
    db_operation = crud.update_operation_status(
        db,
        operation_id,
        operation_update,
        current_user.id,
        current_user.role
    )
    return db_operation
