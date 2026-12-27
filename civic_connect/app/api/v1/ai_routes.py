"""AI classification routes for CivicConnect."""

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import Any, List

from ..db.session import get_db
from ..models.models import Complaint, ComplaintImage
from ..schemas.schemas import ComplaintImage


router = APIRouter(prefix="/ai", tags=["AI Classification"])


@router.post(
    "/classify-image/{complaint_id}",
    summary="Classify complaint image using AI",
)
async def classify_image(
    complaint_id: str,
    image_file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> Any:
    """Classify an uploaded complaint image using AI model."""
    # Verify complaint exists
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    
    # Validate file is an image
    if not image_file.content_type or not image_file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400, detail="File must be an image"
        )
    
    # Read image content
    content = await image_file.read()
    
    # TODO: Integrate with actual AI model
    # For now, return mock classification
    # In production, this would call a computer vision model (TensorFlow, PyTorch, etc.)
    
    # Mock AI classification results
    mock_categories = [
        "potholes",
        "water_leakage", 
        "broken_streetlights",
        "garbage_accumulation",
        "road_damage",
        "damaged_public_infrastructure"
    ]
    
    # Simple mock: assign based on image size/hash (in real app, use actual CV)
    import hashlib
    content_hash = hashlib.md5(content).hexdigest()
    
    # Use hash to "deterministically" pick a category for demo
    category_index = int(content_hash[:8], 16) % len(mock_categories)
    suggested_category = mock_categories[category_index]
    confidence = round(0.7 + (int(content_hash[:8], 16) % 30) / 100, 2)  # 0.7 to 1.0
    
    # Extract basic visual info (mock)
    visual_info = {
        "dominant_colors": ["gray", "brown"],  # Mock
        "image_quality": "good",
        "detected_objects": []  # Would be actual objects from CV model
    }
    
    # Update complaint with AI suggestions
    complaint.ai_suggested_category = suggested_category
    complaint.ai_confidence_score = confidence
    complaint.ai_visual_info = visual_info
    
    # Store image record with AI analysis
    from ..models.models import ComplaintImage
    import uuid
    
    storage_key = f"complaints/{complaint_id}/{uuid.uuid4().hex}_{image_file.filename}"
    
    image_record = ComplaintImage(
        id=uuid.uuid4(),
        complaint_id=complaint_id,
        storage_key=storage_key,
        storage_type=settings.STORAGE_TYPE,
        original_filename=image_file.filename,
        mime_type=image_file.content_type,
        size_bytes=len(content),
        ai_analysis_result={
            "suggested_category": suggested_category,
            "confidence": confidence,
            "visual_info": visual_info
        }
    )
    
    db.add(image_record)
    db.commit()
    db.refresh(complaint)
    db.refresh(image_record)
    
    return {
        "complaint_id": complaint_id,
        "suggested_category": suggested_category,
        "confidence_score": confidence,
        "visual_info": visual_info,
        "image_saved": True
    }


@router.get(
    "/status/{complaint_id}",
    summary="Get AI classification status for complaint",
)
async def get_ai_status(
    complaint_id: str,
    db: Session = Depends(get_db),
) -> Any:
    """Get AI classification status for a complaint."""
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    
    return {
        "has_ai_classification": complaint.ai_suggested_category is not None,
        "suggested_category": complaint.ai_suggested_category,
        "confidence_score": complaint.ai_confidence_score,
        "visual_info": complaint.ai_visual_info
    }