"""Notification routes for CivicConnect."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Any

from ..db.session import get_db
from ..models.models import Notification
from ..schemas.schemas import NotificationCreate, NotificationResponse


router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.post(
    "/", response_model=NotificationResponse, status_code=201, summary="Create notification"
)
async def create_notification(
    notification_data: NotificationCreate,
    db: Session = Depends(get_db),
) -> Any:
    """Create a new notification."""
    new_notification = Notification(
        user_id=notification_data.user_id,
        title=notification_data.title,
        message=notification_data.message,
        notification_type=notification_data.notification_type,
        action_url=notification_data.action_url,
    )
    
    db.add(new_notification)
    db.commit()
    db.refresh(new_notification)
    
    return new_notification


@router.get("/user/{user_id}", response_model=List[NotificationResponse], summary="Get user notifications")
async def get_user_notifications(
    user_id: str,
    skip: int = 0,
    limit: int = 100,
    unread_only: bool = False,
    db: Session = Depends(get_db),
) -> Any:
    """Get notifications for a specific user."""
    query = db.query(Notification).filter(Notification.user_id == user_id)
    
    if unread_only:
        query = query.filter(Notification.is_read == False)
    
    return query.offset(skip).limit(limit).all()


@router.put("/{notification_id}/read", response_model=NotificationResponse, summary="Mark notification as read")
async def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
) -> Any:
    """Mark a notification as read."""
    notification = db.query(Notification).filter(
        Notification.id == notification_id
    ).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    notification.is_read = True
    db.commit()
    db.refresh(notification)
    return notification


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete notification")
async def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db),
) -> Any:
    """Delete a notification."""
    notification = db.query(Notification).filter(
        Notification.id == notification_id
    ).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    db.delete(notification)
    db.commit()