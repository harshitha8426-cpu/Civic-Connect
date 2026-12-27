"""Department management routes for CivicConnect."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Any

from ..db.session import get_db
from ..models.models import Department


router = APIRouter(prefix="/departments", tags=["Departments"])


@router.post(
    "/", response_model=DepartmentResponse, status_code=201, summary="Create department"
)
async def create_department(
    department_data: DepartmentCreate,
    db: Session = Depends(get_db),
) -> Any:
    """Create a new department."""
    # Check if department already exists
    existing = db.query(Department).filter(
        (Department.name == department_data.name) |
        (Department.code == department_data.code)
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Department with this name or code already exists",
        )
    
    from ..models.models import Department as DepartmentModel
    new_department = DepartmentModel(
        name=department_data.name,
        code=department_data.code,
        description=department_data.description,
        contact_email=department_data.contact_email,
        phone_number=department_data.phone_number,
    )
    
    db.add(new_department)
    db.commit()
    db.refresh(new_department)
    
    return new_department


@router.get("/", response_model=List[DepartmentResponse], summary="List all departments")
async def list_departments(
    db: Session = Depends(get_db),
) -> Any:
    """List all departments."""
    return db.query(Department).filter(Department.is_deleted == False).all()


@router.get("/{department_id}", response_model=DepartmentResponse, summary="Get department by ID")
async def get_department(
    department_id: str,
    db: Session = Depends(get_db),
) -> Any:
    """Get department by ID."""
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    return department


@router.put("/{department_id}", response_model=DepartmentResponse, summary="Update department")
async def update_department(
    department_id: str,
    department_data: DepartmentCreate,
    db: Session = Depends(get_db),
) -> Any:
    """Update department details."""
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    
    department.name = department_data.name
    department.code = department_data.code
    department.description = department_data.description
    department.contact_email = department_data.contact_email
    department.phone_number = department_data.phone_number
    
    db.commit()
    db.refresh(department)
    return department


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete department")
async def delete_department(
    department_id: str,
    db: Session = Depends(get_db),
) -> Any:
    """Soft delete a department."""
    department = db.query(Department).filter(Department.id == department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    
    # Check if department has active complaints
    active_complaints = db.query(Complaint).filter(
        Complaint.department_id == department_id,
        Complaint.status.in_(["submitted", "under_review", "assigned", "in_progress"])
    ).count()
    
    if active_complaints > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete department: {active_complaints} active complaints assigned",
        )
    
    department.is_deleted = True
    db.commit()