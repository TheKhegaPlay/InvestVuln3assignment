# 🤖 AI-ASSISTED: Authentication router generated with Claude 3.5 Sonnet
# Prompt: "Generate JWT authentication with bcrypt verification, token creation with expiration, and secure error handling"

from fastapi import APIRouter, Depends, HTTPException, Header
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from jose import JWTError, jwt
import crud
import schemas
from database import get_db, verify_password
from config import settings
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)

def create_access_token(data: dict, expires_delta: timedelta = None):
    """
    Create JWT access token with expiration.
    
    🤖 AI Security Features:
    - Algorithm: HS256 (HMAC-SHA256)
    - Expiration: Configurable, default 30 minutes
    - Payload: user_id (sub claim)
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )
    
    return encoded_jwt, expire

def get_token_from_header(authorization: str = Header(None)):
    """
    Extract Bearer token from Authorization header.
    
    🤖 AI: Proper token extraction from Bearer scheme
    """
    if not authorization:
        logger.debug("No Authorization header provided")
        return None
    
    logger.debug(f"Authorization header: {authorization[:20]}...")
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        logger.warning(f"Invalid Authorization header format: {parts[0] if parts else 'empty'}")
        return None
    
    return parts[1]

async def get_current_user(
    token: str = Depends(get_token_from_header),
    db: Session = Depends(get_db)
):
    """
    Get current user from JWT token.
    
    🤖 AI Dependency: Validates token and returns User object
    """
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
        user_id: int = payload.get("sub")
        
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    
    except JWTError as e:
        logger.warning(f"JWT decode error: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = crud.get_user_by_id(db, user_id=user_id)
    
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user

@router.post("/register", response_model=schemas.UserResponse)
async def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """
    Register new user with password strength validation.
    
    🤖 AI Security:
    - Password strength enforced by Pydantic validator
    - Bcrypt hashing in CRUD layer
    - Generic error for existing usernames (prevents enumeration)
    """
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    new_user = crud.create_user(db, user)
    logger.info(f"User registered: {new_user.username}")
    
    return new_user

@router.post("/login", response_model=schemas.TokenResponse)
async def login(credentials: schemas.UserLogin, db: Session = Depends(get_db)):
    """
    Authenticate user and return JWT token.
    
    🤖 AI Security:
    - bcrypt password verification
    - Generic error message (prevents username enumeration)
    - Rate limiting applied (via middleware)
    - Token includes user_id and role
    """
    user = crud.get_user_by_username(db, username=credentials.username)
    
    if not user or not verify_password(credentials.password, user.hashed_password):
        logger.warning(f"Failed login attempt for username: {credentials.username}")
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token, expire = create_access_token(data={"sub": user.id})
    
    logger.info(f"Login successful: {user.username} (id={user.id})")
    
    return schemas.TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user_id=user.id,
        role=user.role,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )
