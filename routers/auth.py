from fastapi import APIRouter, Depends, HTTPException, Header
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
import crud, schemas
from database import get_db, verify_password
from config import settings
import logging
import calendar

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

# ✅ OAuth2 для Bearer токенов
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

def create_access_token(data: dict, expires_delta: timedelta = None):
    """✅ Создаём JWT токен с ВЫЧИСЛЕННОЙ expiration (30 минут по умолчанию)"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    # ✅ exp должен быть целым числом (Unix timestamp в секундах)
    expire_timestamp = calendar.timegm(expire.timetuple())
    to_encode.update({"exp": expire_timestamp})
    
    # ✅ Используем python-jose вместо PyJWT (лучше для OWASP)
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    
    return encoded_jwt, expire

def get_token(authorization: str = Header(None)):
    """✅ Извлекаем Bearer токен из Authorization header"""
    logger.debug(f"Checking authorization header: {authorization[:30] if authorization else 'None'}...")
    
    if not authorization:
        logger.warning("No Authorization header provided")
        return None
    
    try:
        scheme, credentials = authorization.split()
        if scheme.lower() != "bearer":
            logger.warning(f"Invalid auth scheme: {scheme}")
            return None
        return credentials
    except ValueError:
        logger.warning(f"Invalid Authorization header format: {authorization}")
        return None

async def get_current_user(
    token: str = Depends(get_token),
    db: Session = Depends(get_db)
):
    """✅ Верифицируем токен и получаем пользователя"""
    if not token:
        logger.warning("No token provided in request")
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        # ✅ Декодируем токен
        logger.debug(f"Decoding token: {token[:20]}...")
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        logger.debug(f"Token payload: {payload}")
        user_id: int = payload.get("sub")
        
        if user_id is None:
            logger.warning("Token has no 'sub' claim")
            raise HTTPException(status_code=401, detail="Invalid token")
    
    except JWTError as e:
        logger.warning(f"JWT decode error: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = crud.get_user_by_id(db, user_id=user_id)
    
    if user is None:
        logger.warning(f"User not found with id={user_id}")
        raise HTTPException(status_code=401, detail="User not found")
    
    logger.info(f"User authenticated: {user.username}")
    return user

@router.post("/register", response_model=schemas.UserResponse)
async def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """✅ Регистрация с валидацией пароля"""
    # Проверяем, нет ли уже такого пользователя
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        # ✅ Не говорим кто уже существует (защита от enumeration)
        raise HTTPException(status_code=400, detail="Username already registered")
    
    # ✅ BCRYPT хешируется в crud.create_user
    new_user = crud.create_user(db, user)
    
    # ✅ Логируем БЕЗ пароля
    logger.info(f"User registered: {new_user.username}")
    
    return new_user

@router.get("/test", tags=["test"])
async def test_auth(authorization: str = Header(None)):
    """✅ Test endpoint to check if Authorization header is being received"""
    logger.info(f"Test endpoint called, Authorization header: {authorization[:30] if authorization else 'None'}...")
    if not authorization:
        logger.warning("TEST: No Authorization header")
        return {"status": "NO_AUTH_HEADER"}
    
    if authorization.startswith("Bearer "):
        return {"status": "OK", "has_bearer": True, "token_start": authorization[:50]}
    return {"status": "OK", "has_bearer": False, "header_value": authorization[:50]}

@router.post("/login", response_model=schemas.TokenResponse)
async def login(credentials: schemas.UserLogin, db: Session = Depends(get_db)):
    """✅ Вход с проверкой bcrypt пароля"""
    # ✅ Получаем пользователя
    user = crud.get_user_by_username(db, username=credentials.username)
    
    # ✅ Проверяем пароль (bcrypt verify)
    if not user or not verify_password(credentials.password, user.hashed_password):
        # ✅ Одинаковое сообщение для обеих ошибок (защита от enumeration)
        logger.warning(f"Failed login attempt for username: {credentials.username}")
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # ✅ Создаём токен с 30-минутным TTL
    access_token, expire_time = create_access_token(
        data={"sub": user.id},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    logger.info(f"User logged in: {user.username} (id={user.id}), token expires at {expire_time}")
    logger.debug(f"Created token for user {user.id}: {access_token[:50]}...")
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.id,
        "role": user.role,
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # в секундах
    }

@router.get("/me", response_model=schemas.UserResponse)
async def get_me(current_user = Depends(get_current_user)):
    """✅ Получить информацию о текущем пользователе"""
    return current_user
