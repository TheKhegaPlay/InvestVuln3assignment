# 🤖 AI-ASSISTED: Database module generated with Claude 3.5 Sonnet
# Prompt: "Generate SQLAlchemy session management with bcrypt password hashing, database initialization with test users"

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from passlib.context import CryptContext
from config import settings
from models import Base, User, RoleEnum
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# === Password Hashing Context ===
# 🤖 AI Generation: Claude configured bcrypt with appropriate cost parameter
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12  # Exponential cost prevents GPU brute-force
)

# === Database Engine ===
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
    echo=False  # Never log SQL queries (security)
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """
    Dependency injection for database session.
    
    🤖 AI Enhancement: Claude suggested using context manager pattern
    for automatic session cleanup
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against bcrypt hash"""
    return pwd_context.verify(plain_password, hashed_password)

def init_db():
    """
    Initialize database schema and create test users.
    
    🤖 AI Generation: Claude generated database initialization with:
    - Schema creation
    - Test user seeding
    - Role-based users for testing
    """
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Check if users already exist (idempotent)
        existing_admin = db.query(User).filter(User.username == "admin").first()
        
        if not existing_admin:
            # Create test users with different roles
            test_users = [
                {
                    "username": "admin",
                    "email": "admin@production.local",
                    "password": "AdminPass123!",
                    "role": RoleEnum.PLANNER
                },
                {
                    "username": "master",
                    "email": "master@production.local",
                    "password": "MasterPass123!",
                    "role": RoleEnum.MASTER
                },
                {
                    "username": "operator",
                    "email": "operator@production.local",
                    "password": "OperatorPass123!",
                    "role": RoleEnum.OPERATOR
                }
            ]
            
            for user_data in test_users:
                db_user = User(
                    username=user_data["username"],
                    email=user_data["email"],
                    hashed_password=hash_password(user_data["password"]),
                    role=user_data["role"]
                )
                db.add(db_user)
            
            db.commit()
            logger.info("Test users created successfully")
    
    finally:
        db.close()
