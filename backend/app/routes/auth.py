"""
Authentication routes - Telegram, Google, and Email-based auth with JWT tokens
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.models.models import User, UserRole
from app.config import settings
from app.utils.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
)

router = APIRouter()


# ==================== Schemas ====================

class TelegramAuthRequest(BaseModel):
    telegram_id: str
    username: str
    full_name: str
    phone: Optional[str] = None


class LoginRequest(BaseModel):
    username: str
    password: str


class GoogleAuthRequest(BaseModel):
    google_id: str
    email: str
    full_name: str
    avatar_url: Optional[str] = None


class RegisterRequest(BaseModel):
    username: str
    email: Optional[str] = None
    password: str
    full_name: str
    phone: Optional[str] = None
    role: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    role: str
    full_name: str


class UserResponse(BaseModel):
    id: int
    telegram_id: Optional[str]
    google_id: Optional[str]
    username: str
    email: Optional[str]
    full_name: str
    phone: Optional[str]
    role: str
    is_active: bool
    auth_provider: str
    avatar_url: Optional[str]

    class Config:
        from_attributes = True


# ==================== Endpoints ====================

@router.post("/telegram", response_model=TokenResponse)
async def auth_telegram(request: TelegramAuthRequest, db: Session = Depends(get_db)):
    """Authenticate or register via Telegram"""
    user = db.query(User).filter(User.telegram_id == request.telegram_id).first()

    if not user:
        # Register new user via Telegram
        user = User(
            telegram_id=request.telegram_id,
            username=request.username,
            full_name=request.full_name,
            phone=request.phone,
            role=UserRole.VOLUNTEER,
            auth_provider="telegram",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    # Update last seen
    user.last_seen = datetime.utcnow()
    db.commit()

    # Create JWT token
    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role.value}
    )

    return TokenResponse(
        access_token=access_token,
        user_id=user.id,
        role=user.role.value,
        full_name=user.full_name,
    )


@router.post("/google", response_model=TokenResponse)
async def auth_google(request: GoogleAuthRequest, db: Session = Depends(get_db)):
    """Authenticate or register via Google"""
    # Try to find user by google_id first
    user = db.query(User).filter(User.google_id == request.google_id).first()

    if not user:
        # Try to find by email
        user = db.query(User).filter(User.email == request.email).first()
        if user:
            # Link Google account to existing user
            user.google_id = request.google_id
            user.auth_provider = "google"
            if request.avatar_url:
                user.avatar_url = request.avatar_url
        else:
            # Create new user with Google
            # Generate a unique username from email
            base_username = request.email.split("@")[0]
            username = base_username
            counter = 1
            while db.query(User).filter(User.username == username).first():
                username = f"{base_username}{counter}"
                counter += 1

            user = User(
                google_id=request.google_id,
                email=request.email,
                username=username,
                full_name=request.full_name,
                avatar_url=request.avatar_url,
                role=UserRole.REPORTER,
                auth_provider="google",
            )
            db.add(user)

    # Update last seen
    user.last_seen = datetime.utcnow()
    db.commit()
    db.refresh(user)

    # Create JWT token
    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role.value}
    )

    return TokenResponse(
        access_token=access_token,
        user_id=user.id,
        role=user.role.value,
        full_name=user.full_name,
    )


@router.post("/register", response_model=TokenResponse)
async def register(request: RegisterRequest, db: Session = Depends(get_db)):
    """Register with email and password"""
    # Check if username exists
    existing = db.query(User).filter(User.username == request.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="El nombre de usuario ya existe")

    # Check if email exists
    if request.email:
        existing_email = db.query(User).filter(User.email == request.email).first()
        if existing_email:
            raise HTTPException(status_code=400, detail="El email ya está registrado")

    # Determine role - only allow admin if no admin exists yet, or if explicitly set
    role = UserRole.REPORTER
    if request.role:
        try:
            role = UserRole(request.role)
        except ValueError:
            role = UserRole.REPORTER

    user = User(
        username=request.username,
        email=request.email,
        full_name=request.full_name,
        phone=request.phone,
        hashed_password=hash_password(request.password),
        role=role,
        auth_provider="email",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role.value}
    )

    return TokenResponse(
        access_token=access_token,
        user_id=user.id,
        role=user.role.value,
        full_name=user.full_name,
    )


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    """Login with username and password"""
    user = db.query(User).filter(User.username == request.username).first()

    if not user or not user.hashed_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )

    if not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo",
        )

    # Update last seen
    user.last_seen = datetime.utcnow()
    db.commit()

    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role.value}
    )

    return TokenResponse(
        access_token=access_token,
        user_id=user.id,
        role=user.role.value,
        full_name=user.full_name,
    )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current user info"""
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_me(
    full_name: Optional[str] = None,
    phone: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update current user profile"""
    if full_name:
        current_user.full_name = full_name
    if phone:
        current_user.phone = phone
    db.commit()
    db.refresh(current_user)
    return current_user