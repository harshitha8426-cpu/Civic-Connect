"""Pydantic schemas for CivicConnect API requests and responses."""

from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, Field, validator
import re


# ------------------------------------------------------------
# Authentication Schemas
# ------------------------------------------------------------
class UserCreate(BaseModel):
    """Schema for user registration."""
    email: str = Field(..., description="User email address", min_length=1, max_length=255)
    full_name: str = Field(..., description="Full name", min_length=1, max_length=100)
    password: str = Field(..., description="Password", min_length=6, max_length=128)
    role: str = Field(..., description="User role", enum=["citizen", "field_worker", "department_officer", "admin"])
    
    @validator("email")
    def validate_email_format(cls, v):
        """Validate email format."""
        pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        if not re.match(pattern, v):
            raise ValueError("Invalid email format")
        return v


class UserLogin(BaseModel):
    """Schema for user login."""
    email: str = Field(..., description="Email address")
    password: str = Field(..., description="Password")


class Token(BaseModel):
    """Schema for authentication token."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    """Schema for user response."""
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    is_email_verified: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ------------------------------------------------------------
# Complaint Schemas
# ------------------------------------------------------------
class ComplaintCategoryBase(BaseModel):
    """Base schema for complaint category."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, description="Category description")
    color_code: Optional[str] = Field(None, description="Hex color code for UI")
    icon_name: Optional[str] = Field(None, description="Icon name for UI")


class ComplaintCategoryCreate(ComplaintCategoryBase):
    """Schema for creating complaint category."""
    pass


class ComplaintCategoryResponse(ComplaintCategoryBase):
    """Schema for complaint category response."""
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class ComplaintCreate(BaseModel):
    """Schema for creating a complaint."""
    title: str = Field(..., min_length=1, max_length=200, description="Complaint title")
    description: str = Field(..., min_length=1, max_length=2000, description="Complaint description")
    category_id: Optional[int] = Field(None, description="Category ID")
    priority: str = Field("medium", description="Priority level", enum=["low", "medium", "high", "urgent"])
    latitude: Optional[float] = Field(None, ge=-90, le=90, description="GPS latitude")
    longitude: Optional[float] = Field(None, ge=-180, le=180, description="GPS longitude")
    address: Optional[str] = Field(None, max_length=500, description="Street address")
    images: Optional[List[str]] = Field(None, description="Base64 encoded images or URLs")
    
    @validator("title")
    def validate_title_not_only_whitespace(cls, v):
        """Ensure title is not just whitespace."""
        if not v.strip():
            raise ValueError("Title cannot be whitespace only")
        return v
    
    @validator("description")
    def validate_description_not_only_whitespace(cls, v):
        """Ensure description has content."""
        if not v.strip():
            raise ValueError("Description cannot be empty")
        return v


class ComplaintUpdate(BaseModel):
    """Schema for updating a complaint."""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=1, max_length=2000)
    category_id: Optional[int] = Field(None)
    priority: Optional[str] = Field(None, enum=["low", "medium", "high", "urgent"])
    status: Optional[str] = Field(None, description="New status")
    
    @validator("status")
    def validate_status_transition(cls, v):
        """Validate status is a valid status."""
        valid_statuses = ["submitted", "under_review", "assigned", "in_progress", "resolved", "rejected"]
        if v and v not in valid_statuses:
            raise ValueError(f"Invalid status. Must be one of: {valid_statuses}")
        return v


class ComplaintResponse(BaseModel):
    """Schema for complaint response."""
    id: str
    title: str
    description: str
    category: Optional[ComplaintCategoryResponse] = None
    priority: str
    status: str
    reference_number: str
    location: Optional[dict] = None  # GeoJSON or None
    ai_suggested_category: Optional[str] = None
    ai_confidence_score: Optional[float] = None
    reference_number: str
    created_at: datetime
    updated_at: datetime
    
    # Related data
    reporter: Optional[UserResponse] = None
    department: Optional[Any] = None
    images: List[Any] = Field(default_factory=list)
    
    class Config:
        from_attributes = True


class ComplaintListItem(BaseModel):
    """Schema for complaint list item (summary)."""
    id: str
    title: str
    reference_number: str
    status: str
    priority: str
    category: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# ------------------------------------------------------------
# Image Schemas
# ------------------------------------------------------------
class ImageUpload(BaseModel):
    """Schema for image upload."""
    filename: str = Field(..., min_length=1, max_length=255)
    mime_type: str = Field(..., description="MIME type of image")
    size_bytes: int = Field(..., ge=0, description="File size in bytes")
    storage_key: str = Field(..., description="Path in storage")
    is_primary: bool = False
    ai_analysis: Optional[dict] = None


class ImageResponse(BaseModel):
    """Schema for image response."""
    id: str
    filename: str
    storage_key: str
    mime_type: str
    size_mb: float = 0
    is_primary: bool
    uploaded_at: datetime
    ai_category: Optional[str] = None
    ai_confidence: Optional[float] = None
    
    class Config:
        from_attributes = True


# ------------------------------------------------------------
# Assignment Schemas
# ------------------------------------------------------------
class ComplaintAssignmentCreate(BaseModel):
    """Schema for creating complaint assignment."""
    assigned_to_id: str = Field(..., description="User ID to assign to")
    assignment_type: str = Field(..., description="Type of assignment", 
                                    enum=["field_worker", "department"])
    notes: Optional[str] = Field(None, description="Assignment notes")


class ComplaintAssignmentResponse(BaseModel):
    """Schema for assignment response."""
    id: str
    complaint_id: str
    assigned_to: UserResponse
    assignment_type: str
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    notes: Optional[str] = None
    
    class Config:
        from_attributes = True


# ------------------------------------------------------------
# Notification Schemas
# ------------------------------------------------------------
class NotificationCreate(BaseModel):
    """Schema for creating notification."""
    user_id: str = Field(..., description="User ID to notify")
    title: str = Field(..., min_length=1, max_length=200)
    message: str = Field(..., min_length=1, max_length=1000)
    notification_type: str = Field(..., description="Type of notification")
    action_url: Optional[str] = Field(None, max_length=500)


class NotificationResponse(BaseModel):
    """Schema for notification response."""
    id: int
    user_id: str
    title: str
    message: str
    notification_type: str
    is_read: bool
    action_url: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ------------------------------------------------------------
# SLA Schemas
# ------------------------------------------------------------
class SLA warf PolicyCreate(BaseModel):
    """Schema for creating SLA policy."""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None)
    category_id: Optional[int] = Field(None)
    priority_level: str = Field(..., enum=["low", "medium", "high", "urgent"])
    max_days: int = Field(..., ge=1, le=365, description="Maximum resolution days")
    escalation_steps: Optional[List[str]] = Field(None)
    notification_template: Optional[str] = Field(None)


class SLA_PolicyResponse(BaseModel):
    """Schema for SLA policy response."""
    id: int
    name: str
    description: Optional[str]
    category: Optional[ComplaintCategoryResponse] = None
    priority_level: str
    max_days: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ------------------------------------------------------------
# Duplicate Detection Schemas
# ------------------------------------------------------------
class DuplicateCandidateCreate(BaseModel):
    """Schema for duplicate candidate creation."""
    complaint_1_id: str = Field(..., description="First complaint ID")
    complaint_2_id: str = Field(..., description="Second complaint ID")
    similarity_type: str = Field(..., description="Type of similarity", 
                                    enum=["spatial", "categorical", "visual"])
    similarity_score: float = Field(..., ge=0, le=1)
    recommended_action: Optional[str] = Field(
        None, description="Recommended action: merge, keep_separate, investigate"
    )


class DuplicateCandidateResponse(BaseModel):
    """Schema for duplicate candidate response."""
    id: int
    complaint_1_id: str
    complaint_2_id: str
    similarity_type: str
    similarity_score: float
    is_confirmed_duplicate: bool
    recommended_action: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ------------------------------------------------------------
# Department Schemas
# ------------------------------------------------------------
class DepartmentCreate(BaseModel):
    """Schema for creating department."""
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=20, description="Department code (e.g., PW-01)")
    description: Optional[str] = Field(None)
    contact_email: Optional[str] = Field(None)
    phone_number: Optional[str] = Field(None)


class DepartmentResponse(BaseModel):
    """Schema for department response."""
    id: str
    name: str
    code: str
    description: Optional[str]
    is_active: bool
    contact_email: Optional[str]
    phone_number: Optional[str]
    total_complaints: int = 0
    
    class Config:
        from_attributes = True


# ------------------------------------------------------------
# Field Worker Schemas
# ------------------------------------------------------------
class FieldWorkerProfile(BaseModel):
    """Schema for field worker profile."""
    id: str
    employee_id: str
    hire_date: Optional[datetime] = None
    status: str = Field(..., enum=["active", "on_leave", "unavailable"])
    max_daily_complaints: int = 50
    current_daily_count: int = 0


# ------------------------------------------------------------
# Analytics Schemas
# ------------------------------------------------------------
class AnalyticsSummary(BaseModel):
    """Schema for analytics summary."""
    total_complaints: int
    resolved_complaints: int
    average_resolution_time: float  # in days
    complaints_by_category: dict
    complaints_by_location: dict
    overdue_complaints: int
    department_performance: dict


# ------------------------------------------------------------
# Map/Location Schemas
# ------------------------------------------------------------
class LocationSelection(BaseModel):
    """Schema for map location selection."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy: Optional[float] = Field(None, ge=0, description="Accuracy in meters")
    location_name: Optional[str] = Field(None, max_length=255)


class GeoJSONPoint(BaseModel):
    """Schema for GeoJSON point."""
    type: str = "Point"
    coordinates: List[float] = Field(..., min_length=2, max_length=2)  # [lon, lat]