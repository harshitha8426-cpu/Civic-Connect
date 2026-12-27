"""Database models for CivicConnect application using SQLAlchemy with PostGIS."""

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Boolean,
    Float,
    JSON,
    ForeignKey,
    Index,
    func,
)
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB

from ..core.config import BASE_DIR
from .base import Base


# ------------------------------------------------------------
# Enum-like constants for complaint statuses
# ------------------------------------------------------------
COMPLAINT_STATUSES = [
    "submitted",
    "under_review",
    "assigned",
    "in_progress",
    "resolved",
    "rejected",
]

COMPLAINT_CATEGORIES = [
    "road_damage",
    "potholes",
    "garbage_accumulation",
    "water_leakage",
    "broken_streetlights",
    "damaged_public_infrastructure",
]

DEPARTMENT_TYPES = [
    "public_works",
    "transportation",
    " sanitation",
    "water_utility",
    "electricity",
    "parks_recreation",
]


# ------------------------------------------------------------
# Base class with common fields
# ------------------------------------------------------------
class TimeStampedModel:
    """Base model with created_at and updated_at timestamps."""

    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class SoftDeleteModel:
    """Soft delete support."""

    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime(timezone=True))


# ------------------------------------------------------------
# 1. Users Table
# ------------------------------------------------------------
class User(TimeStampedModel, SoftDeleteModel):
    """User model for citizens, field workers, and officers."""

    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, index=True, default=None)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(String, nullable=False)  # citizen, field_worker, department_officer, admin
    password_hash = Column(String, nullable=False)
    phone_number = Column(String, nullable=True)
    address = Column(String, nullable=True)
    latitude = Column(Float, nullable=True)  # User's default location
    longitude = Column(Float, nullable=True)  # User's default location
    is_email_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    
    # Profile image
    profile_image_url = Column(String, nullable=True)

    # Relationships
    complaints = relationship("Complaint", back_populates="reporter")
    assigned_complaints = relationship(
        "ComplaintAssignment", back_populates="field_worker"
    )
    notifications = relationship("Notification", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates("user"))


# ------------------------------------------------------------
# 2. Departments Table
# ------------------------------------------------------------
class Department(TimeStampedModel):
    """Department model for municipal departments."""

    __tablename__ = "departments"

    id = Column(UUID(as_uuid=True), primary_key=True, index=True, default=None)
    name = Column(String, unique=True, index=True, nullable=False)
    code = Column(String, unique=True, index=True, nullable=False)  # e.g., "PW-01"
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    contact_email = Column(String, nullable=True)
    phone_number = Column(String, nullable=True)

    # Relationships
    complaints = relationship("Complaint", back_populates="department")
    assigned_complaints = relationship(
        "ComplaintAssignment", back_populates="department"
    )


# ------------------------------------------------------------
# 3. Field Workers Table (inherits from Users with extra fields)
# ------------------------------------------------------------
class FieldWorker(User):
    """Field worker model - inherits from User with role='field_worker'."""

    __tablename__ = "field_workers"
    __mapper_args__ = {"polymorphic_identity": "field_worker"}

    # Additional fields specific to field workers
    employee_id = Column(String, unique=True, index=True, nullable=False)
    hire_date = Column(DateTime(timezone=True), nullable=True)
    status = Column(String, default="active")  # active, on_leave, unavailable
    max_daily_complaints = Column(Integer, default=50)


# ------------------------------------------------------------
# 4. Complaint Categories Table
# ------------------------------------------------------------
class ComplaintCategory(TimeStampedModel):
    """Complaint categories for classification."""

    __tablename__ = "complaint_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    color_code = Column(String, nullable=True)  # For UI visualization
    icon_name = Column(String, nullable=True)  # Icon for UI
    parent_category_id = Column(Integer, ForeignKey("complaint_categories.id"), nullable=True)

    # Relationships
    subcategories = relationship("ComplaintCategory", backref="parent")
    complaints = relationship("Complaint", back_populates="category")


# ------------------------------------------------------------
# 5. Complaints Table
# ------------------------------------------------------------
class Complaint(TimeStampedModel):
    """Main complaint model."""

    __tablename__ = "complaints"

    id = Column(UUID(as_uuid=True), primary_key=True, index=True, default=None)
    title = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=False)
    category_id = Column(Integer, ForeignKey("complaint_categories.id"), nullable=True)
    
    # Status tracking
    status = Column(String, default="submitted", nullable=False)  # submitted, under_review, assigned, in_progress, resolved, rejected
    priority = Column(String, default="medium")  # low, medium, high, urgent
    
    # Location data - using PostGIS geometry
    location = Column(
        "geometry", 
        geography=True, 
        nullable=True,
        index=True, 
        using="gist"
    )
    address = Column(String, nullable=True)
    
    # AI classification
    ai_suggested_category = Column(String, nullable=True)
    ai_confidence_score = Column(Float, nullable=True)
    ai_visual_info = Column(JSON, nullable=True)  # Extracted visual information
    
    # Duplicate detection
    is_potential_duplicate = Column(Boolean, default=False)
    duplicate_of_id = Column(UUID(as_uuid=True), nullable=True)
    similarity_score = Column(Float, nullable=True)
    
    # SLA
    sla_deadline = Column(DateTime(timezone=True), nullable=True)
    days_until_deadline = Column(Integer, nullable=True)
    is_sla_overdue = Column(Boolean, default=False)
    
    # Reference number
    reference_number = Column(String, unique=True, index=True, nullable=False)
    
    # Relationships
    reporter_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    resolved_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    category = relationship("ComplaintCategory", back_populates="complaints")
    department = relationship("Department", back_populates="complaints")
    resolver = relationship("User", foreign_keys=[resolved_by_id])
    images = relationship("ComplaintImage", back_populates="complaint")
    assignments = relationship("ComplaintAssignment", back_populates="complaint")
    status_history = relationship(
        "ComplaintStatusHistory", back_populates="complaint", cascade="all, delete-orphan"
    )
    audit_logs = relationship("AuditLog", back_populates("complaint"))

    __table_args__ = (
        Index("ix_complaints_status", "status"),
        Index("ix_complaints_priority", "priority"),
        Index("ix_complaints_category", "category_id"),
        Index("ix_complaints_location", "location", postgresql_using="gist"),
    )


# ------------------------------------------------------------
# 6. Complaint Images Table
# ------------------------------------------------------------
class ComplaintImage(TimeStampedModel):
    """Complaint image storage model."""

    __tablename__ = "complaint_images"

    id = Column(UUID(as_uuid=True), primary_key=True, index=True, default=None)
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False
    )
    # Store path/URL to object storage (S3, local, etc.)
    storage_key = Column(String, nullable=False)  # Path in object storage
    storage_type = Column(String, nullable=False)  # s3, local, gcs
    original_filename = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    size_bytes = Column(Integer, nullable=True)
    width_px = Column(Integer, nullable=True)
    height_px = Column(Integer, nullable=True)
    is_primary = Column(Boolean, default=False)
    is_blur_detected = Column(Boolean, default=False)
    ai_analysis_result = Column(JSON, nullable=True)  # AI classification results
    upload_status = Column(String, default="pending")  # pending, processing, completed, failed

    # Relationships
    complaint = relationship("Complaint", back_populates="images")


# ------------------------------------------------------------
# 7. Complaint Locations Table (historical tracking)
# ------------------------------------------------------------
class ComplaintLocationHistory(TimeStampedModel):
    """Historical location tracking for complaints."""

    __tablename__ = "complaint_locations"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False
    )
    # Current location geometry
    location = Column(
        "geometry",
        geography=True,
        nullable=False,
        index=True,
        using="gist",
    )
    # Accuracy information
    accuracy_meters = Column(Float, nullable=True)
    source = Column(String, nullable=True)  # gps, manual_map, ai_geocoding
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    complaint = relationship("Complaint", back_populates="location_history")


# Add location_history relationship to Complaint
Complaint.location_history = relationship(
    "ComplaintLocationHistory", order_by=ComplaintLocationHistory.timestamp, back_populates="complaint"
)


# ------------------------------------------------------------
# 8. Complaint Assignments Table
# ------------------------------------------------------------
class ComplaintAssignment(TimeStampedModel):
    """Assignment of complaints to field workers/departments."""

    __tablename__ = "complaint_assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, index=True, default=None)
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False
    )
    assigned_to_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    assigned_by_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    assignment_type = Column(String, nullable=False)  # field_worker, department
    status = Column(String, default="active")  # active, completed, cancelled
    notes = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    complaint = relationship("Complaint", back_populates="assignments")
    assigned_to = relationship("User", foreign_keys=[assigned_to_id], back_populates="assigned_complaints")
    assigned_by = relationship("User", foreign_keys=[assigned_by_id])


# ------------------------------------------------------------
# 9. Complaint Status History Table
# ------------------------------------------------------------
class ComplaintStatusHistory(TimeStampedModel):
    """History of complaint status changes."""

    __tablename__ = "complaint_status_history"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False
    )
    from_status = Column(String, nullable=False)
    to_status = Column(String, nullable=False)
    changed_by_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    change_reason = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)

    # Relationships
    complaint = relationship("Complaint", back_populates="status_history")
    changed_by = relationship("User", foreign_keys=[changed_by_id])


# ------------------------------------------------------------
# 10. Duplicate Candidates Table
# ------------------------------------------------------------
class DuplicateCandidate(TimeStampedModel):
    """Potential duplicate complaint records."""

    __tablename__ = "duplicate_candidates"

    id = Column(Integer, primary_key=True, index=True)
    complaint_1_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False
    )
    complaint_2_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False
    )
    similarity_type = Column(String, nullable=False)  # spatial, categorical, visual
    similarity_score = Column(Float, nullable=False)
    is_confirmed_duplicate = Column(Boolean, default=False)
    recommended_action = Column(String, nullable=True)  # merge, keep_separate, investigate
    created_by_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    # Relationships
    complaint_1 = relationship(
        "Complaint", foreign_keys=[complaint_1_id], back_populates="duplicate_candidates_1"
    )
    complaint_2 = relationship(
        "Complaint", foreign_keys=[complaint_2_id], back_populates="duplicate_candidates_2"
    )
    created_by = relationship("User", foreign_keys=[created_by_id])


# Add relationships to Complaint for duplicates
Complaint.duplicate_candidates_1 = relationship(
    "DuplicateCandidate", foreign_keys=[DuplicateCandidate.complaint_1_id]
)
Complaint.duplicate_candidates_2 = relationship(
    "DuplicateCandidate", foreign_keys=[DuplicateCandidate.complaint_2_id]
)


# ------------------------------------------------------------
# 11. Notifications Table
# ------------------------------------------------------------
class Notification(TimeStampedModel):
    """User notifications for complaint updates."""

    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String, nullable=False)  # status_update, assignment, sla_reminder, etc.
    is_read = Column(Boolean, default=False)
    action_url = Column(String, nullable=True)  # URL for user to take action
    related_entity_type = Column(String, nullable=True)  # complaint, assignment
    related_entity_id = Column(UUID(as_uuid=True), nullable=True)

    # Relationships
    user = relationship("User", back_populates="notifications")


# ------------------------------------------------------------
# 12. SLA Policies Table
# ------------------------------------------------------------
class SLA( TimeStampedModel):
    """Service Level Agreement policies."""

    __tablename__ = "sla_policies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    category_id = Column(Integer, ForeignKey("complaint_categories.id"), nullable=True)
    priority_level = Column(String, nullable=False)  # low, medium, high, urgent
    max_days = Column(Integer, nullable=False)  # Maximum resolution time in days
    is_active = Column(Boolean, default=True)
    escalation_steps = Column(JSON, nullable=True)  # Steps if SLA is breached
    notification_template = Column(Text, nullable=True)

    # Relationships
    complaints = relationship("Complaint", back_populates="sla_policy")


# Add sla relationship to Complaint
Complaint.sla_policy = relationship("SLA", back_populates="complaints")


# ------------------------------------------------------------
# 13. Audit Logs Table
# ------------------------------------------------------------
class AuditLog(TimeStampedModel):
    """Audit log for tracking system changes."""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    complaint_id = Column(
        UUID(as_uuid=True), ForeignKey("complaints.id"), nullable=True
    )
    action = Column(String, nullable=False)  # created, updated, assigned, resolved, etc.
    details = Column(JSON, nullable=True)  # Additional context
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)

    # Relationships
    user = relationship("User", back_populates="audit_logs")
    complaint = relationship("Complaint", back_populates="audit_logs")

    # Indexes
    __table_args__ = (
        Index("ix_auditlog_created_at", "created_at"),
        Index("ix_auditlog_user_id", "user_id"),
        Index("ix_auditlog_complaint_id", "complaint_id"),
    )