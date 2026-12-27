"""User management routes for CivicConnect."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Any

from ..db.session import get_db
from ..models.models import User
from ..schemas.schemas import UserResponse, UserCreate, UserUpdate


router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/", response_model=List[UserResponse], summary="List all users")
async def list_users(
    skip: int = 0,
    limit: int = 100,
    role: str = None,
    db: Session = Depends(get_db),
) -> Any:
    """List users with optional filtering by role."""
    query = db.query(User)
    
    if role:
        query = query.filter(User.role == role)
    
    return query.offset(skip).limit(limit).all()


@router.get("/{user_id}", response_model=UserResponse, summary="Get user by ID")
async def get_user(
    user_id: str,
    db: Session = Depends(get_db),
) -> Any:
    """Get user details by ID."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/{user_id}", response_model=UserResponse, summary="Update user")
async def update_user(
    user_id: str,
    user_update: dict,
    db: Session = Depends(get_db),
) -> Any:
    """Update user details."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    for field, value in user_update.items():
        if hasattr(user, field) and field not in ("id", "email", "password_hash", "created_at"):
            setattr(user, field, value)
    
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete user")
async def delete_user(
    user_id: str,
    db: Session = Depends(get_db),
) -> Any:
    """Soft delete a user (set is_deleted flag)."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_deleted = True
    user.deleted_at = datetime.utcnow()
    
    db.commit()