"""
API endpoints for Product management
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/products", tags=["products"])


@router.post("/", response_model=schemas.Product, status_code=201)
def create_product(
    product: schemas.ProductCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new product
    
    - **name**: Product name (required)
    - **category**: Product category (required)
    - **price**: Product price (must be > 0)
    - **stock_quantity**: Initial stock quantity (must be >= 0)
    """
    return crud.create_product(db=db, product=product)


@router.get("/", response_model=List[schemas.Product])
def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    category: Optional[str] = None,
    name: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get list of all products with optional filters
    
    - **skip**: Number of products to skip (for pagination)
    - **limit**: Maximum number of products to return
    - **category**: Filter by category (optional)
    - **name**: Search by name (partial match, optional)
    """
    products = crud.get_products(
        db=db, 
        skip=skip, 
        limit=limit, 
        category=category,
        name_search=name
    )
    return products


@router.get("/low-stock", response_model=List[schemas.LowStockProduct])
def get_low_stock_alert(
    threshold: int = Query(10, ge=0),
    db: Session = Depends(get_db)
):
    """
    Get products with stock below threshold
    
    - **threshold**: Stock quantity threshold (default: 10)
    
    Returns list of products that need restocking
    """
    products = crud.get_low_stock_products(db=db, threshold=threshold)
    
    return [
        schemas.LowStockProduct(
            id=p.id,
            name=p.name,
            category=p.category,
            current_stock=p.stock_quantity,
            price=p.price
        )
        for p in products
    ]


@router.get("/{product_id}", response_model=schemas.Product)
def get_product(
    product_id: int,
    db: Session = Depends(get_db)
):
    """
    Get a specific product by ID
    
    - **product_id**: Product ID
    """
    db_product = crud.get_product(db=db, product_id=product_id)
    if db_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return db_product


@router.put("/{product_id}", response_model=schemas.Product)
def update_product(
    product_id: int,
    product: schemas.ProductUpdate,
    db: Session = Depends(get_db)
):
    """
    Update a product
    
    - **product_id**: Product ID
    - All fields are optional
    """
    db_product = crud.update_product(db=db, product_id=product_id, product_update=product)
    if db_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return db_product


@router.delete("/{product_id}", status_code=204)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete a product
    
    - **product_id**: Product ID
    """
    db_product = crud.get_product(db=db, product_id=product_id)
    if db_product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    
    db.delete(db_product)
    db.commit()
    return None
