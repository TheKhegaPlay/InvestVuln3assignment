from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from passlib.context import CryptContext
from config import settings
from models import Base, User, RoleEnum
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# ✅ BCRYPT CONTEXT - правильное хеширование паролей
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12  # Высокая сложность для защиты от brute-force
)

# Database setup
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
    echo=False  # ✅ echo=False - не логируем SQL запросы (могут содержать пароли!)
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """✅ Dependency для получения сессии БД"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def hash_password(password: str) -> str:
    """✅ Хешируем пароль bcrypt"""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """✅ Проверяем пароль против хеша"""
    return pwd_context.verify(plain_password, hashed_password)

def init_db():
    """✅ Инициализируем БД и создаём тестовых пользователей"""
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Проверяем, есть ли уже пользователи
        existing_user = db.query(User).filter(User.username == "admin").first()
        if not existing_user:
            # ✅ Создаём тестовых пользователей с BCRYPT хешами
            test_users = [
                User(
                    username="admin",
                    email="admin@example.com",
                    hashed_password=hash_password("AdminPass123!"),  # ✅ Bcrypt хеш
                    role=RoleEnum.PLANNER,
                    created_at=datetime.utcnow()
                ),
                User(
                    username="master",
                    email="master@example.com",
                    hashed_password=hash_password("MasterPass123!"),
                    role=RoleEnum.MASTER,
                    created_at=datetime.utcnow()
                ),
                User(
                    username="operator",
                    email="operator@example.com",
                    hashed_password=hash_password("OperatorPass123!"),
                    role=RoleEnum.OPERATOR,
                    created_at=datetime.utcnow()
                ),
            ]
            
            for user in test_users:
                db.add(user)
            
            db.commit()
            logger.info("Database initialized with test users")
        else:
            logger.info("Database already initialized")
    finally:
        db.close()
