"""
API endpoints for Order management
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/", response_model=schemas.Order, status_code=201)
def create_order(
    order: schemas.OrderCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new order
    
    - **customer_name**: Name of the customer (required)
    - **items**: List of order items with product_id and quantity
    
    This endpoint automatically:
    - Validates stock availability for all items
    - Deducts stock atomically (prevents overselling)
    - Calculates total amount
    - Returns order with status 'completed' or 'failed'
    
    Returns 400 error if insufficient stock for any item
    """
    try:
        db_order = crud.create_order(db=db, order=order)
        return db_order
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create order: {str(e)}")


@router.get("/", response_model=List[schemas.Order])
def list_orders(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[str] = Query(None, regex="^(pending|completed|failed)$"),
    db: Session = Depends(get_db)
):
    """
    Get list of all orders
    
    - **skip**: Number of orders to skip (for pagination)
    - **limit**: Maximum number of orders to return
    - **status**: Filter by status (pending/completed/failed, optional)
    """
    orders = crud.get_orders(db=db, skip=skip, limit=limit, status=status)
    return orders


@router.get("/{order_id}", response_model=schemas.Order)
def get_order(
    order_id: int,
    db: Session = Depends(get_db)
):
    """
    Get a specific order by ID
    
    - **order_id**: Order ID
    
    Returns order details with all items
    """
    db_order = crud.get_order(db=db, order_id=order_id)
    if db_order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return db_order


@router.get("/reports/sales", response_model=List[schemas.SalesReportItem])
def get_sales_report(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """
    Get sales report for last N days
    
    - **days**: Number of days to include in report (default: 30, max: 365)
    
    Returns aggregated sales data per product
    """
    report = crud.get_sales_report(db=db, days=days)
    return report
