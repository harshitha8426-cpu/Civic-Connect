"""Complaint routes for CivicConnect."""

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from typing import List, Any

from ..db.session import get_db
from ..models.models import Complaint, ComplaintCategory, User
from ..schemas.schemas import ComplaintCreate, ComplaintResponse, ComplaintUpdate
from ..core.config import settings
import uuid
import os
from datetime import datetime

router = APIRouter(prefix="/complaints", tags=["Complaints"])


@router.post(
    "/", response_model=ComplaintResponse, status_code=201, summary="Submit new complaint"
)
async def create_complaint(
    title: str = Form(...),
    description: str = Form(...),
    category_id: int = Form(None),
    priority: str = Form("medium"),
    location_lat: float = Form(None),
    location_lon: float = Form(None),
    address: str = Form(None),
    images: List[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    current_user: User = Depends(lambda: None),  # Placeholder - would use auth
) -> Any:
    """Submit a new complaint with optional images and location."""
    
    # Validate category if provided
    category = None
    if category_id:
        from ..models.models import ComplaintCategory
        category = db.query(ComplaintCategory).filter(
            ComplaintCategory.id == category_id
        ).first()
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")
    
    # Generate unique reference number
    reference_number = f"CC-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
    
    # Create complaint
    from geoalchemy2 import WKTElement
    location = None
    if location_lat is not None and location_lon is not None:
        from sqlalchemy.dialects.postgresql import Geography
        location = WKTElement(
            f"SRID=4326;POINT({location_lon} {location_lat})",
            srid=4326,
        )
    
    new_complaint = Complaint(
        id=uuid.uuid4(),
        title=title,
        description=description,
        category_id=category_id,
        priority=priority,
        location=location,
        address=address,
        reporter_id=getattr(current_user, 'id', None) if current_user else None,
        reference_number=reference_number,
        status="submitted",
    )
    
    db.add(new_complaint)
    db.commit()
    db.refresh(new_complaint)
    
    # Process uploaded images
    if images:
        from ..models.models import ComplaintImage
        for idx, image in enumerate(images):
            # Basic validation
            if not image.content_type.startswith("image/"):
                continue  # Skip non-image files
            
            # Read and validate image size
            content = await image.read()
            if len(content) > settings.MAX_UPLOAD_SIZE:
                continue  # Skip oversized files
            
            # Generate storage key
            storage_key = f"complaints/{new_complaint.id}/{uuid.uuid4().hex}_{image.filename}"
            
            # Save image (in production would use S3 or similar)
            image_data = await image.read()
            
            image_record = ComplaintImage(
                id=uuid.uuid4(),
                complaint_id=new_complaint.id,
                storage_key=storage_key,
                storage_type=settings.STORAGE_TYPE,
                original_filename=image.filename,
                mime_type=image.content_type,
                size_bytes=len(image_data),
                is_primary=(idx == 0),  # First image is primary
            )
            
            db.add(image_record)
        
        db.commit()
    
    # TODO: Trigger AI classification if enabled
    # if settings.ENABLE_AI_CLASSIFICATION:
    #     await trigger_ai_analysis(new_complaint.id)
    
    return new_complaint


@router.get("/", response_model=List[ComplaintResponse], summary="List complaints")
async def list_complaints(
    skip: int = 0,
    limit: int = 100,
    status: str = None,
    category_id: int = None,
    db: Session = Depends(get_db),
) -> Any:
    """List complaints with optional filtering."""
    query = db.query(Complaint)
    
    if status:
        query = query.filter(Complaint.status == status)
    if category_id:
        query = query.filter(Complaint.category_id == category_id)
    
    return query.offset(skip).limit(limit).all()


@router.get("/{complaint_id}", response_model=ComplaintResponse, summary="Get complaint details")
async def get_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
) -> Any:
    """Get complaint by ID."""
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    return complaint


@router.put("/{complaint_id}", response_model=ComplaintResponse, summary="Update complaint")
async def update_complaint(
    complaint_id: int,
    complaint_update: ComplaintUpdate,
    db: Session = Depends(get_db),
) -> Any:
    """Update complaint details."""
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    
    update_data = complaint_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(complaint, field, value)
    
    db.commit()
    db.refresh(complaint)
    return complaint