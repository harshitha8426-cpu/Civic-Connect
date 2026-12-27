"""SLA (Service Level Agreement) routes for CivicConnect."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Any, Optional
from datetime import datetime, timedelta

from ..db.session import get_db
from ..models.models import SLA, Complaint
from ..schemas.schemas import SLA_PolicyCreate, SLA_PolicyResponse, SLAViolation


router = APIRouter(prefix="/sla", tags=["SLA Management"])


@router.post(
    "/policies", response_model=SLA_PolicyResponse, status_code=201, summary="Create SLA policy"
)
async def create_sla_policy(
    policy_data: SLA_PolicyCreate,
    db: Session = Depends(get_db),
) -> Any:
    """Create a new SLA policy."""
    from ..models.models import SLA as SLAModel
    
    # Check if policy already exists for this category+priority combo
    existing = db.query(SLAModel).filter(
        SLAModel.name == policy_data.name,
        SLAModel.priority_level == policy_data.priority_level,
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SLA policy already exists with this name and priority",
        )
    
    new_policy = SLAModel(
        name=policy_data.name,
        description=policy_data.description,
        category_id=policy_data.category_id,
        priority_level=policy_data.priority_level,
        max_days=policy_data.max_days,
        escalation_steps=policy_data.escalation_steps,
        notification_template=policy_data.notification_template,
    )
    
    db.add(new_policy)
    db.commit()
    db.refresh(new_policy)
    
    return new_policy


@router.get("/policies", response_model=List[SLA_PolicyResponse], summary="List SLA policies")
async def list_sla_policies(
    priority_level: str = None,
    category_id: int = None,
    db: Session = Depends(get_db),
) -> Any:
    """List SLA policies with optional filtering."""
    query = db.query(SLAModel)
    
    if priority_level:
        query = query.filter(SLAModel.priority_level == priority_level)
    if category_id:
        query = query.filter(SLAModel.category_id == category_id)
    
    return query.all()


@router.get(
    "/policies/{policy_id}",
    response_model=SLA_PolicyResponse,
    summary="Get SLA policy by ID",
)
async def get_sla_policy(
    policy_id: int,
    db: Session = Depends(get_db),
) -> Any:
    """Get SLA policy by ID."""
    policy = db.query(SLAModel).filter(SLAModel.id == policy_id).first()
    if not policy:
        raise HTTPException(status_code=404, detail="SLA policy not found")
    return policy


@router.get(
    "/complaints/{complaint_id}",
    summary="Get SLA status for complaint",
)
async def get_complaint_sla_status(
    complaint_id: str,
    db: Session = Depends(get_db),
) -> Any:
    """Get SLA deadline and overdue status for a complaint."""
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    
    # Find applicable SLA policy
    sla_policy = None
    if complaint.category_id:
        policy = db.query(SLAModel).filter(
            SLAModel.category_id == complaint.category_id,
            SLAModel.priority_level == complaint.priority,
            SLAModel.is_active == True,
        ).first()
        sla_policy = policy
    
    # Calculate overdue status
    is_overdue = False
    days_until_deadline = None
    days_overdue = None
    
    if complaint.sla_deadline:
        now = datetime.utcnow()
        days_until_deadline = (complaint.sla_deadline - now).days
        
        if days_until_deadline < 0:
            is_overdue = True
            days_overdue = abs(days_until_deadline)
    
    return {
        "complaint_id": complaint_id,
        "sla_policy": {
            "name": sla_policy.name if sla_policy else None,
            "max_days": sla_policy.max_days if sla_policy else None,
        } if sla_policy else None,
        "sla_deadline": complaint.sla_deadline,
        "days_until_deadline": days_until_deadline,
        "is_overdue": is_overdue,
        "days_overdue": days_overdue,
    }


@router.post(
    "/check-overdue",
    summary="Check for overdue complaints",
)
async def check_overdue_complaints(
    db: Session = Depends(get_db),
) -> Any:
    """Check all active complaints for SLA violations."""
    now = datetime.utcnow()
    
    # Get all complaints with SLA deadlines
    complaints = db.query(Complaint).filter(
        Complaint.sla_deadline.isnot(None),
        Complaint.status != "resolved",
        Complaint.status != "rejected",
    ).all()
    
    overdue_list = []
    
    for complaint in complaints:
        sla_policy = None
        if complaint.category_id:
            policy = db.query(SLAModel).filter(
                SLAModel.category_id == complaint.category_id,
                SLAModel.priority_level == complaint.priority,
                SLAModel.is_active == True,
            ).first()
            sla_policy = policy
        
        if sla_policy and complaint.sla_deadline:
            days_until_deadline = (complaint.sla_deadline - now).days
            
            if days_until_deadline < 0:
                overdue_list.append({
                    "complaint_id": str(complaint.id),
                    "reference_number": complaint.reference_number,
                    "title": complaint.title,
                    "days_overdue": abs(days_until_deadline),
                    "priority": complaint.priority,
                    "category": complaint.category.name if complaint.category else None,
                    "sla_deadline": complaint.sla_deadline,
                    "department_id": str(complaint.department_id) if complaint.department_id else None,
                })
    
    return {
        "total_checked": len(complaints),
        "overdue_count": len(overdue_list),
        "overdue_complaints": overdue_list,
    }


@router.post(
    "/escalate/{complaint_id}",
    summary="Escalate overdue complaint",
)
async def escalate_complaint(
    complaint_id: str,
    db: Session = Depends(get_db),
) -> Any:
    """Manually escalate a complaint due to SLA violation."""
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    
    # TODO: Implement escalation logic
    # - Send notifications to higher-level officers
    # - Update complaint priority if needed
    # - Log the escalation in audit
    
    # For now, just update status to indicate escalation
    from_status = complaint.status
    complaint.status = "under_review"  # Ensure it's being reviewed
    
    # Create audit log entry
    from ..models.models import AuditLog
    import uuid
    
    audit_entry = AuditLog(
        id=uuid.uuid4(),
        complaint_id=complaint.id,
        user_id=getattr(complaint, 'department_id', None),  # Placeholder
        action="sla_escalation",
        details={
            "escalated_at": datetime.utcnow().isoformat(),
            "previous_status": from_status,
            "reason": "SLA violation - overdue complaint",
        },
    )
    
    db.add(audit_entry)
    db.commit()
    db.refresh(complaint)
    
    return {
        "complaint_id": complaint_id,
        "escalated": True,
        "previous_status": from_status,
        "new_status": complaint.status,
        "message": "Complaint escalated due to SLA violation",
    }