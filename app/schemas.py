"""
Pydantic schemas for request/response validation
"""
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import datetime


# ========== Product Schemas ==========

class ProductBase(BaseModel):
    """Base schema for Product"""
    name: str = Field(..., min_length=1, max_length=200)
    category: str = Field(..., min_length=1, max_length=100)
    price: float = Field(..., gt=0)
    stock_quantity: int = Field(..., ge=0)


class ProductCreate(ProductBase):
    """Schema for creating a new product"""
    pass


class ProductUpdate(BaseModel):
    """Schema for updating a product"""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    category: Optional[str] = Field(None, min_length=1, max_length=100)
    price: Optional[float] = Field(None, gt=0)
    stock_quantity: Optional[int] = Field(None, ge=0)


class Product(ProductBase):
    """Schema for product response"""
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ========== Order Schemas ==========

class OrderItemCreate(BaseModel):
    """Schema for creating order item"""
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)


class OrderItemResponse(BaseModel):
    """Schema for order item response"""
    id: int
    product_id: int
    quantity: int
    price_at_order: float
    
    class Config:
        from_attributes = True


class OrderCreate(BaseModel):
    """Schema for creating a new order"""
    customer_name: str = Field(..., min_length=1, max_length=200)
    items: List[OrderItemCreate] = Field(..., min_items=1)
    
    @validator('items')
    def validate_items(cls, v):
        """Ensure items list is not empty"""
        if not v:
            raise ValueError('Order must contain at least one item')
        return v


class Order(BaseModel):
    """Schema for order response"""
    id: int
    customer_name: str
    order_date: datetime
    status: str
    total_amount: Optional[float]
    items: List[OrderItemResponse]
    
    class Config:
        from_attributes = True


# ========== Report Schemas ==========

class LowStockProduct(BaseModel):
    """Schema for low stock report"""
    id: int
    name: str
    category: str
    current_stock: int
    price: float
    
    class Config:
        from_attributes = True


class SalesReportItem(BaseModel):
    """Schema for sales report"""
    product_id: int
    product_name: str
    total_quantity_sold: int
    total_revenue: float


# ========== Forecasting Schemas ==========

class ForecastRequest(BaseModel):
    """Schema for forecast request"""
    product_id: int = Field(..., gt=0)
    days_ahead: int = Field(default=7, ge=1, le=30)


class ForecastResponse(BaseModel):
    """Schema for forecast response"""
    product_id: int
    product_name: str
    current_stock: int
    predicted_demand: float
    recommended_restock: int
    confidence: str
    forecast_period_days: int


class RestockRecommendation(BaseModel):
    """Schema for restock recommendations"""
    product_id: int
    product_name: str
    category: str
    current_stock: int
    predicted_demand_7days: float
    recommended_restock_quantity: int
    priority: str  # high, medium, low
