"""Complaint assignment routes for CivicConnect."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Any

from ..db.session import get_db
from ..models.models import ComplaintAssignment, User, Complaint
from ..schemas.schemas import ComplaintAssignmentCreate, ComplaintAssignmentResponse


router = APIRouter(prefix="/assignments", tags=["Assignments"])


@router.post(
    "/", response_model=ComplaintAssignmentResponse, status_code=201, summary="Assign complaint"
)
async def assign_complaint(
    assignment_data: ComplaintAssignmentCreate,
    db: Session = Depends(get_db),
) -> Any:
    """Assign a complaint to a field worker or department."""
    # Verify complaint exists
    complaint = db.query(Complaint).filter(Complaint.id == assignment_data.complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    
    # Verify assignee exists
    assignee = db.query(User).filter(User.id == assignment_data.assigned_to_id).first()
    if not assignee:
        raise HTTPException(status_code=404, detail="Assignee not found")
    
    # Verify assigner exists
    assigner = db.query(User).filter(User.id == assignment_data.assigned_by_id).first()
    if not assigner:
        raise HTTPException(status_code=404, detail="Assigner not found")
    
    # Create assignment
    new_assignment = ComplaintAssignment(
        complaint_id=assignment_data.complaint_id,
        assigned_to_id=assignment_data.assigned_to_id,
        assigned_by_id=assignment_data.assigned_by_id,
        assignment_type=assignment_data.assignment_type,
        status="active",
    )
    
    db.add(new_assignment)
    
    # Update complaint status to "assigned" if it was "submitted"
    if complaint.status == "submitted":
        complaint.status = "assigned"
    
    db.commit()
    db.refresh(new_assignment)
    
    return new_assignment


@router.get("/{assignment_id}", response_model=ComplaintAssignmentResponse, summary="Get assignment by ID")
async def get_assignment(
    assignment_id: str,
    db: Session = Depends(get_db),
) -> Any:
    """Get assignment details by ID."""
    assignment = db.query(ComplaintAssignment).filter(
        ComplaintAssignment.id == assignment_id
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment


@router.get("/complaint/{complaint_id}", response_model=List[ComplaintAssignmentResponse], summary="Get complaints assignments")
async def get_complaint_assignments(
    complaint_id: str,
    db: Session = Depends(get_db),
) -> Any:
    """Get all assignments for a complaint."""
    return db.query(ComplaintAssignment).filter(
        ComplaintAssignment.complaint_id == complaint_id
    ).all()


@router.put("/{assignment_id}/status", response_model=ComplaintAssignmentResponse, summary="Update assignment status")
async def update_assignment_status(
    assignment_id: str,
    status: str = None,
    completed_at: str = None,
    db: Session = Depends(get_db),
) -> Any:
    """Update assignment status (e.g., completed)."""
    assignment = db.query(ComplaintAssignment).filter(
        ComplaintAssignment.id == assignment_id
    ).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    
    if status:
        assignment.status = status
    
    if completed_at:
        from datetime import datetime
        assignment.completed_at = datetime.fromisoformat(completed_at)
    
    # If status is "completed", update complaint status
    if status == "completed":
        complaint = db.query(Complaint).filter(
            Complaint.id == assignment.complaint_id
        ).first()
        if complaint and complaint.status != "resolved":
            complaint.status = "resolved"
    
    db.commit()
    db.refresh(assignment)
    return assignment