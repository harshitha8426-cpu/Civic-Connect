"""Complaint category routes for CivicConnect."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Any

from ..db.session import get_db
from ..models.models import ComplaintCategory
from ..schemas.schemas import ComplaintCategoryCreate, ComplaintCategoryResponse


router = APIRouter(prefix="/categories", tags=["Categories"])


@router.post(
    "/", response_model=ComplaintCategoryResponse, status_code=201, summary="Create complaint category"
)
async def create_category(
    category_data: ComplaintCategoryCreate,
    db: Session = Depends(get_db),
) -> Any:
    """Create a new complaint category."""
    # Check if category already exists
    existing = db.query(ComplaintCategory).filter(
        ComplaintCategory.name == category_data.name
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category already exists",
        )
    
    from ..models.models import ComplaintCategory as CategoryModel
    new_category = CategoryModel(
        name=category_data.name,
        description=category_data.description,
        color_code=category_data.color_code,
        icon_name=category_data.icon_name,
    )
    
    db.add(new_category)
    db.commit()
    db.refresh(new_category)
    
    return new_category


@router.get("/", response_model=List[ComplaintCategoryResponse], summary="List all categories")
async def list_categories(
    db: Session = Depends(get_db),
) -> Any:
    """List all complaint categories."""
    return db.query(ComplaintCategory).filter(ComplaintCategory.is_deleted == False).all()


@router.get("/{category_id}", response_model=ComplaintCategoryResponse, summary="Get category by ID")
async def get_category(
    category_id: int,
    db: Session = Depends(get_db),
) -> Any:
    """Get complaint category by ID."""
    category = db.query(ComplaintCategory).filter(
        ComplaintCategory.id == category_id
    ).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.put("/{category_id}", response_model=ComplaintCategoryResponse, summary="Update category")
async def update_category(
    category_id: int,
    category_data: ComplaintCategoryCreate,
    db: Session = Depends(get_db),
) -> Any:
    """Update complaint category."""
    category = db.query(ComplaintCategory).filter(
        ComplaintCategory.id == category_id
    ).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    category.name = category_data.name
    category.description = category_data.description
    category.color_code = category_data.color_code
    category.icon_name = category_data.icon_name
    
    db.commit()
    db.refresh(category)
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete category")
async def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
) -> Any:
    """Soft delete a category."""
    category = db.query(ComplaintCategory).filter(
        ComplaintCategory.id == category_id
    ).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    category.is_deleted = True
    db.commit()