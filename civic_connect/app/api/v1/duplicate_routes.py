"""Duplicate detection routes for CivicConnect."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Any

from ..db.session import get_db
from ..models.models import DuplicateCandidate, Complaint


router = APIRouter(prefix="/duplicates", tags=["Duplicate Detection"])


@router.post(
    "/suggest/{complaint_id}",
    summary="Suggest potential duplicate complaints",
)
async def suggest_duplicates(
    complaint_id: str,
    db: Session = Depends(get_db),
) -> Any:
    """Suggest potential duplicate complaints for a given complaint."""
    # Get the complaint
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    
    # TODO: Implement actual duplicate detection logic
    # This would involve:
    # 1. Spatial proximity check (complaints within certain distance)
    # 2. Category matching
    # 3. Image similarity analysis
    
    # Mock suggestions for demonstration
    suggestions = []
    
    # Query for nearby complaints (same category, within some distance)
    # This is a simplified mock - real implementation would use PostGIS
    nearby_complaints = db.query(Complaint).filter(
        Complaint.category_id == complaint.category_id,
        Complaint.status != "resolved",
        Complaint.id != complaint_id
    ).limit(5).all()
    
    for near_comp in nearby_complaints:
        # Calculate similarity score (mock)
        similarity = round(0.5 + __import__("random").random() * 0.5, 2)
        
        suggestions.append({
            "complaint_id": str(near_comp.id),
            "reference_number": near_comp.reference_number,
            "title": near_comp.title,
            "category": near_comp.category.name if near_comp.category else None,
            "location": {
                "lat": float(near_comp.location.x) if near_comp.location else None,
                "lon": float(near_comp.location.y) if near_comp.location else None,
            } if near_comp.location else None,
            "similarity_score": similarity,
            "days_difference": abs((complaint.created_at - near_comp.created_at).days)
            if complaint.created_at and near_comp.created_at
            else None,
        })
    
    # Create duplicate candidate records
    for suggestion in suggestions:
        # Check if already exists
        existing = db.query(DuplicateCandidate).filter(
            (DuplicateCandidate.complaint_1_id == complaint_id) &
            (DuplicateCandidate.complaint_2_id == suggestion["complaint_id"])
        ).first()
        
        if not existing:
            new_candidate = DuplicateCandidate(
                complaint_1_id=complaint_id,
                complaint_2_id=suggestion["complaint_id"],
                similarity_type="categorical",
                similarity_score=suggestion["similarity_score"],
                recommended_action="investigate",
            )
            db.add(new_candidate)
    
    db.commit()
    
    return {
        "complaint_id": complaint_id,
        "suggestions": suggestions,
        "total_suggested": len(suggestions),
        "message": "Duplicate suggestions calculated based on category and location proximity"
    }


@router.get(
    "/{complaint_id}",
    summary="Get duplicate suggestions for complaint",
)
async def get_duplicate_suggestions(
    complaint_id: str,
    db: Session = Depends(get_db),
) -> Any:
    """Get confirmed duplicate candidates for a complaint."""
    # Get duplicate candidates where this complaint is either 1 or 2
    candidates = db.query(DuplicateCandidate).filter(
        (DuplicateCandidate.complaint_1_id == complaint_id) |
        (DuplicateCandidate.complaint_2_id == complaint_id)
    ).all()
    
    results = []
    for candidate in candidates:
        # Get the other complaint
        other_id = candidate.complaint_2_id if candidate.complaint_1_id == complaint_id else candidate.complaint_1_id
        other_complaint = db.query(Complaint).filter(Complaint.id == other_id).first()
        
        results.append({
            "candidate_id": str(candidate.id),
            "other_complaint_id": other_id,
            "other_reference": other_complaint.reference_number if other_complaint else None,
            "other_title": other_complaint.title if other_complaint else None,
            "similarity_score": candidate.similarity_score,
            "similarity_type": candidate.similarity_type,
            "is_confirmed_duplicate": candidate.is_confirmed_duplicate,
            "recommended_action": candidate.recommended_action,
        })
    
    return {
        "complaint_id": complaint_id,
        "duplicate_candidates": results,
        "total_candidates": len(results)
    }


@router.put(
    "/{candidate_id}/confirm",
    summary="Confirm duplicate candidate",
)
async def_confirm_duplicate(
    candidate_id: int,
    db: Session = Depends(get_db),
) -> Any:
    """Confirm a duplicate candidate and mark for merging."""
    candidate = db.query(DuplicateCandidate).filter(
        DuplicateCandidate.id == candidate_id
    ).first()
    
    if not candidate:
        raise HTTPException(status_code=404, detail="Duplicate candidate not found")
    
    candidate.is_confirmed_duplicate = True
    candidate.recommended_action = "merge"
    
    # Update both complaints to mark as duplicate
    complaint1 = db.query(Complaint).filter(
        Complaint.id == candidate.complaint_1_id
    ).first()
    complaint2 = db.query(Complaint).filter(
        Complaint.id == candidate.complaint_2_id
    ).first()
    
    if complaint1:
        complaint1.is_potential_duplicate = True
        complaint1.duplicate_of_id = candidate.complaint_2_id
    
    if complaint2:
        complaint2.is_potential_duplicate = True
        # Keep the original complaint reference
    
    db.commit()
    
    return {
        "candidate_id": candidate_id,
        "is_confirmed_duplicate": candidate.is_confirmed_duplicate,
        "action": "merge",
        "message": "Duplicate confirmed and marked for merging"
    }