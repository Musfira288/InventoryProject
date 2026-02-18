"""
CRUD operations for database with concurrency handling
"""
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc
from . import models, schemas
from typing import List, Optional
from datetime import datetime, timedelta


# ========== Product CRUD ==========

def create_product(db: Session, product: schemas.ProductCreate) -> models.Product:
    """Create a new product"""
    db_product = models.Product(**product.dict())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


def get_product(db: Session, product_id: int) -> Optional[models.Product]:
    """Get a product by ID"""
    return db.query(models.Product).filter(models.Product.id == product_id).first()


def get_products(
    db: Session, 
    skip: int = 0, 
    limit: int = 100,
    category: Optional[str] = None,
    name_search: Optional[str] = None
) -> List[models.Product]:
    """Get all products with optional filters"""
    query = db.query(models.Product)
    
    if category:
        query = query.filter(models.Product.category == category)
    
    if name_search:
        query = query.filter(models.Product.name.ilike(f"%{name_search}%"))
    
    return query.offset(skip).limit(limit).all()


def update_product(
    db: Session, 
    product_id: int, 
    product_update: schemas.ProductUpdate
) -> Optional[models.Product]:
    """Update a product"""
    db_product = get_product(db, product_id)
    if not db_product:
        return None
    
    update_data = product_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_product, field, value)
    
    db_product.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_product)
    return db_product


def get_low_stock_products(db: Session, threshold: int = 10) -> List[models.Product]:
    """Get products with stock below threshold"""
    return db.query(models.Product).filter(
        models.Product.stock_quantity <= threshold
    ).all()


# ========== Order CRUD with Concurrency Handling ==========

def create_order(db: Session, order: schemas.OrderCreate) -> models.Order:
    """
    Create an order with atomic stock deduction
    Uses database row-level locking to prevent race conditions
    """
    try:
        # Start by validating and locking all required products
        total_amount = 0
        product_locks = []
        
        for item in order.items:
            # Lock the product row for update (prevents concurrent modifications)
            product = db.query(models.Product).filter(
                models.Product.id == item.product_id
            ).with_for_update().first()
            
            if not product:
                db.rollback()
                raise ValueError(f"Product with ID {item.product_id} not found")
            
            # Check stock availability
            if product.stock_quantity < item.quantity:
                db.rollback()
                raise ValueError(
                    f"Insufficient stock for {product.name}. "
                    f"Available: {product.stock_quantity}, Requested: {item.quantity}"
                )
            
            product_locks.append((product, item))
            total_amount += product.price * item.quantity
        
        # All validations passed, now deduct stock and create order
        db_order = models.Order(
            customer_name=order.customer_name,
            total_amount=total_amount,
            status="completed"
        )
        db.add(db_order)
        db.flush()  # Get the order ID
        
        # Deduct stock and create order items
        for product, item in product_locks:
            product.stock_quantity -= item.quantity
            
            order_item = models.OrderItem(
                order_id=db_order.id,
                product_id=product.id,
                quantity=item.quantity,
                price_at_order=product.price
            )
            db.add(order_item)
        
        db.commit()
        db.refresh(db_order)
        return db_order
        
    except Exception as e:
        db.rollback()
        # Re-create order with failed status for tracking
        failed_order = models.Order(
            customer_name=order.customer_name,
            status="failed",
            total_amount=0
        )
        db.add(failed_order)
        db.commit()
        raise e


def get_order(db: Session, order_id: int) -> Optional[models.Order]:
    """Get an order by ID"""
    return db.query(models.Order).filter(models.Order.id == order_id).first()


def get_orders(
    db: Session, 
    skip: int = 0, 
    limit: int = 100,
    status: Optional[str] = None
) -> List[models.Order]:
    """Get all orders with optional status filter"""
    query = db.query(models.Order)
    
    if status:
        query = query.filter(models.Order.status == status)
    
    return query.order_by(desc(models.Order.order_date)).offset(skip).limit(limit).all()


# ========== Reporting Functions ==========

def get_sales_report(db: Session, days: int = 30) -> List[dict]:
    """Get sales report for last N days"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    results = db.query(
        models.OrderItem.product_id,
        models.Product.name,
        func.sum(models.OrderItem.quantity).label('total_quantity'),
        func.sum(models.OrderItem.quantity * models.OrderItem.price_at_order).label('total_revenue')
    ).join(
        models.Product, models.OrderItem.product_id == models.Product.id
    ).join(
        models.Order, models.OrderItem.order_id == models.Order.id
    ).filter(
        and_(
            models.Order.order_date >= start_date,
            models.Order.status == "completed"
        )
    ).group_by(
        models.OrderItem.product_id, models.Product.name
    ).all()
    
    return [
        {
            "product_id": r.product_id,
            "product_name": r.name,
            "total_quantity_sold": r.total_quantity,
            "total_revenue": float(r.total_revenue)
        }
        for r in results
    ]


def get_order_history_for_product(db: Session, product_id: int, days: int = 90) -> List[dict]:
    """Get order history for a specific product (for ML forecasting)"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    results = db.query(
        models.Order.order_date,
        models.OrderItem.quantity
    ).join(
        models.OrderItem, models.Order.id == models.OrderItem.order_id
    ).filter(
        and_(
            models.OrderItem.product_id == product_id,
            models.Order.status == "completed",
            models.Order.order_date >= start_date
        )
    ).order_by(models.Order.order_date).all()
    
    return [
        {
            "order_date": r.order_date,
            "quantity": r.quantity
        }
        for r in results
    ]
