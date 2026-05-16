# 🤖 AI-ASSISTED: Production plans router generated with Claude 3.5 Sonnet
# Prompt: "Generate FastAPI routes for production plan CRUD with RBAC and BOLA protection"

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
import crud
import schemas
from database import get_db
from routers.auth import get_current_user
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/plans", tags=["plans"])

@router.post("/", response_model=schemas.ProductionPlanResponse)
async def create_plan(
    plan: schemas.ProductionPlanCreate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create new production plan.
    
    🤖 AI RBAC: Only planner and master can create plans
    """
    if current_user.role not in ["planner", "master"]:
        logger.warning(f"Unauthorized plan creation attempt by {current_user.username}")
        raise HTTPException(status_code=403, detail="Only planner or master can create plans")
    
    db_plan = crud.create_production_plan(db, plan, current_user.id)
    return db_plan

@router.get("/", response_model=list[schemas.ProductionPlanResponse])
async def list_plans(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List accessible production plans.
    
    🤖 AI RBAC + BOLA:
    - Operators see only their own plans
    - Master/Planner see all plans
    """
    plans = crud.get_user_plans(db, current_user.id, current_user.role)
    return plans

@router.get("/search", response_model=list[schemas.ProductionPlanResponse])
async def search_plans(
    q: str = Query(..., min_length=1, max_length=100),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Search production plans by title or description.
    
    🤖 AI Security: Parameterized query prevents SQL injection
    """
    plans = crud.search_plans(db, q, current_user.id, current_user.role)
    return plans

@router.get("/{plan_id}", response_model=schemas.ProductionPlanResponse)
async def get_plan(
    plan_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific production plan with BOLA check"""
    plan = crud.get_production_plan(db, plan_id, current_user.id, current_user.role)
    return plan

@router.put("/{plan_id}", response_model=schemas.ProductionPlanResponse)
async def update_plan(
    plan_id: int,
    plan_update: schemas.ProductionPlanUpdate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update production plan.
    
    🤖 AI BOLA: Only creator or planner can update
    """
    plan = crud.update_production_plan(db, plan_id, plan_update, current_user.id, current_user.role)
    return plan

@router.delete("/{plan_id}")
async def delete_plan(
    plan_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete production plan.
    
    🤖 AI Security: Audit logged before deletion
    """
    crud.delete_production_plan(db, plan_id, current_user.id, current_user.role)
    return {"message": "Plan deleted successfully"}

@router.get("/{plan_id}/operations", response_model=list[schemas.ProductionOperationResponse])
async def get_plan_operations(
    plan_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get operations for a specific plan"""
    operations = crud.get_plan_operations(db, plan_id, current_user.id, current_user.role)
    return operations
