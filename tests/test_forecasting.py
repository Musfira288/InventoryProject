"""
Test cases for ML Forecasting API endpoints
"""
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
from datetime import datetime, timedelta

# Create test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_forecast.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


def create_product_with_history():
    """Create a product and simulate order history"""
    # Create product
    product_response = client.post(
        "/products/",
        json={
            "name": "Popular Phone",
            "category": "Phones",
            "price": 799.99,
            "stock_quantity": 100
        }
    )
    product_id = product_response.json()["id"]
    
    # Create multiple orders over time to build history
    for i in range(15):
        order_data = {
            "customer_name": f"Customer {i}",
            "items": [
                {"product_id": product_id, "quantity": 2 + (i % 3)}
            ]
        }
        client.post("/orders/", json=order_data)
    
    return product_id


def test_product_forecast():
    """Test getting forecast for a specific product"""
    product_id = create_product_with_history()
    
    response = client.get(f"/forecast/product/{product_id}?days_ahead=7")
    assert response.status_code == 200
    data = response.json()
    
    assert "product_id" in data
    assert "product_name" in data
    assert "current_stock" in data
    assert "predicted_demand" in data
    assert "recommended_restock" in data
    assert "confidence" in data
    assert data["confidence"] in ["low", "medium", "high"]
    assert data["forecast_period_days"] == 7


def test_forecast_nonexistent_product():
    """Test forecast for non-existent product"""
    response = client.get("/forecast/product/99999")
    assert response.status_code == 404


def test_forecast_product_no_history():
    """Test forecast for product with no order history"""
    # Create product with no orders
    product_response = client.post(
        "/products/",
        json={
            "name": "New Product",
            "category": "Laptops",
            "price": 1299.99,
            "stock_quantity": 50
        }
    )
    product_id = product_response.json()["id"]
    
    response = client.get(f"/forecast/product/{product_id}")
    assert response.status_code == 200
    data = response.json()
    
    # Should still return a forecast (likely with low confidence)
    assert data["confidence"] == "low"
    assert data["predicted_demand"] >= 0


def test_forecast_different_periods():
    """Test forecast with different time periods"""
    product_id = create_product_with_history()
    
    # Test 7-day forecast
    response_7 = client.get(f"/forecast/product/{product_id}?days_ahead=7")
    assert response_7.status_code == 200
    assert response_7.json()["forecast_period_days"] == 7
    
    # Test 30-day forecast
    response_30 = client.get(f"/forecast/product/{product_id}?days_ahead=30")
    assert response_30.status_code == 200
    assert response_30.json()["forecast_period_days"] == 30
    
    # 30-day should predict higher demand than 7-day
    demand_7 = response_7.json()["predicted_demand"]
    demand_30 = response_30.json()["predicted_demand"]
    assert demand_30 >= demand_7


def test_restock_recommendations():
    """Test getting restock recommendations"""
    # Create multiple products with varying stock levels
    for i in range(5):
        client.post(
            "/products/",
            json={
                "name": f"Product {i}",
                "category": "Test",
                "price": 100.0 + i * 10,
                "stock_quantity": i * 2  # 0, 2, 4, 6, 8
            }
        )
    
    response = client.get("/forecast/restock-recommendations?threshold=10")
    assert response.status_code == 200
    data = response.json()
    
    assert isinstance(data, list)
    if len(data) > 0:
        # Check structure
        assert "product_id" in data[0]
        assert "product_name" in data[0]
        assert "current_stock" in data[0]
        assert "predicted_demand_7days" in data[0]
        assert "recommended_restock_quantity" in data[0]
        assert "priority" in data[0]
        
        # Check priority values
        assert all(item["priority"] in ["low", "medium", "high"] for item in data)
        
        # Check that low stock items appear first
        if len(data) > 1:
            # High priority items should come first
            priorities = [item["priority"] for item in data]
            high_indices = [i for i, p in enumerate(priorities) if p == "high"]
            low_indices = [i for i, p in enumerate(priorities) if p == "low"]
            if high_indices and low_indices:
                assert min(high_indices) < max(low_indices)


def test_restock_recommendations_priority():
    """Test that restock recommendations are properly prioritized"""
    # Create products with critical stock levels
    product_ids = []
    
    # Critical stock (should be high priority)
    p1 = client.post(
        "/products/",
        json={
            "name": "Critical Stock Item",
            "category": "Test",
            "price": 99.99,
            "stock_quantity": 0
        }
    )
    product_ids.append(p1.json()["id"])
    
    # Low stock (should be medium/high priority)
    p2 = client.post(
        "/products/",
        json={
            "name": "Low Stock Item",
            "category": "Test",
            "price": 99.99,
            "stock_quantity": 3
        }
    )
    product_ids.append(p2.json()["id"])
    
    # Add some order history
    for pid in product_ids:
        for _ in range(5):
            client.post(
                "/orders/",
                json={
                    "customer_name": "Test Customer",
                    "items": [{"product_id": pid, "quantity": 1}]
                }
            )
    
    response = client.get("/forecast/restock-recommendations?threshold=10")
    assert response.status_code == 200
    data = response.json()
    
    # Find our test products in recommendations
    critical_item = next((item for item in data if item["current_stock"] == 0), None)
    
    if critical_item:
        assert critical_item["priority"] == "high"


def test_forecast_validation():
    """Test forecast endpoint input validation"""
    product_id = create_product_with_history()
    
    # Test invalid days_ahead (too high)
    response = client.get(f"/forecast/product/{product_id}?days_ahead=100")
    assert response.status_code == 422  # Validation error
    
    # Test invalid days_ahead (negative)
    response = client.get(f"/forecast/product/{product_id}?days_ahead=-5")
    assert response.status_code == 422  # Validation error


# Cleanup
def test_cleanup():
    """Clean up test database"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
