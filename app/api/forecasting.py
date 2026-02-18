"""
API endpoints for ML-based demand forecasting
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from .. import crud, schemas
from ..database import get_db
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.linear_model import LinearRegression

router = APIRouter(prefix="/forecast", tags=["forecasting"])


def calculate_demand_forecast(order_history: List[dict], days_ahead: int = 7) -> dict:
    """
    Calculate demand forecast using simple linear regression
    
    Args:
        order_history: List of order records with order_date and quantity
        days_ahead: Number of days to forecast ahead
    
    Returns:
        Dictionary with predicted demand and confidence level
    """
    if len(order_history) < 3:
        # Not enough data for prediction
        return {
            "predicted_demand": 0,
            "confidence": "low",
            "method": "insufficient_data"
        }
    
    # Prepare data
    df = pd.DataFrame(order_history)
    df['order_date'] = pd.to_datetime(df['order_date'])
    df = df.sort_values('order_date')
    
    # Create time-based features
    df['days_since_start'] = (df['order_date'] - df['order_date'].min()).dt.days
    
    # Aggregate by day (sum quantities for same day)
    daily_data = df.groupby('days_since_start')['quantity'].sum().reset_index()
    
    if len(daily_data) < 3:
        return {
            "predicted_demand": sum(df['quantity']) / len(df),
            "confidence": "low",
            "method": "simple_average"
        }
    
    # Train simple linear regression model
    X = daily_data[['days_since_start']].values
    y = daily_data['quantity'].values
    
    model = LinearRegression()
    model.fit(X, y)
    
    # Predict for next N days
    last_day = daily_data['days_since_start'].max()
    future_days = np.array([[last_day + i] for i in range(1, days_ahead + 1)])
    predictions = model.predict(future_days)
    
    # Sum predictions and ensure non-negative
    total_predicted = max(0, sum(predictions))
    
    # Calculate confidence based on data quantity and variance
    if len(order_history) >= 20:
        confidence = "high"
    elif len(order_history) >= 10:
        confidence = "medium"
    else:
        confidence = "low"
    
    return {
        "predicted_demand": round(total_predicted, 2),
        "confidence": confidence,
        "method": "linear_regression"
    }


@router.get("/product/{product_id}", response_model=schemas.ForecastResponse)
def get_product_forecast(
    product_id: int,
    days_ahead: int = Query(7, ge=1, le=30),
    db: Session = Depends(get_db)
):
    """
    Get demand forecast for a specific product
    
    - **product_id**: Product ID
    - **days_ahead**: Number of days to forecast (default: 7, max: 30)
    
    Uses historical order data (last 90 days) to predict future demand
    Returns predicted demand and recommended restock quantity
    """
    # Get product
    product = crud.get_product(db=db, product_id=product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Get order history for this product
    order_history = crud.get_order_history_for_product(db=db, product_id=product_id, days=90)
    
    # Calculate forecast
    forecast = calculate_demand_forecast(order_history, days_ahead)
    
    # Calculate recommended restock quantity
    predicted_demand = forecast['predicted_demand']
    current_stock = product.stock_quantity
    
    # Recommend restocking if predicted demand exceeds current stock
    # Add 20% buffer for safety
    recommended_restock = max(0, int(predicted_demand * 1.2 - current_stock))
    
    return schemas.ForecastResponse(
        product_id=product.id,
        product_name=product.name,
        current_stock=current_stock,
        predicted_demand=predicted_demand,
        recommended_restock=recommended_restock,
        confidence=forecast['confidence'],
        forecast_period_days=days_ahead
    )


@router.get("/restock-recommendations", response_model=List[schemas.RestockRecommendation])
def get_restock_recommendations(
    threshold: int = Query(20, ge=0),
    db: Session = Depends(get_db)
):
    """
    Get restock recommendations for all products
    
    - **threshold**: Only include products with stock below this threshold
    
    Returns prioritized list of products that need restocking
    based on current stock and predicted demand
    """
    # Get low stock products
    low_stock_products = crud.get_low_stock_products(db=db, threshold=threshold)
    
    recommendations = []
    
    for product in low_stock_products:
        # Get order history
        order_history = crud.get_order_history_for_product(db=db, product_id=product.id, days=90)
        
        # Calculate 7-day forecast
        forecast = calculate_demand_forecast(order_history, days_ahead=7)
        predicted_demand = forecast['predicted_demand']
        
        # Calculate recommended restock with 30% buffer
        recommended_quantity = max(0, int(predicted_demand * 1.3 - product.stock_quantity))
        
        # Determine priority
        if product.stock_quantity == 0:
            priority = "high"
        elif product.stock_quantity < predicted_demand * 0.3:
            priority = "high"
        elif product.stock_quantity < predicted_demand * 0.6:
            priority = "medium"
        else:
            priority = "low"
        
        recommendations.append(
            schemas.RestockRecommendation(
                product_id=product.id,
                product_name=product.name,
                category=product.category,
                current_stock=product.stock_quantity,
                predicted_demand_7days=predicted_demand,
                recommended_restock_quantity=recommended_quantity,
                priority=priority
            )
        )
    
    # Sort by priority (high first) and then by recommended quantity
    priority_order = {"high": 0, "medium": 1, "low": 2}
    recommendations.sort(
        key=lambda x: (priority_order[x.priority], -x.recommended_restock_quantity)
    )
    
    return recommendations
