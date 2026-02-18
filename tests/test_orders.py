"""
Test cases for Order API endpoints including concurrency handling
"""
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
import threading

# Create test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_orders.db"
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


def setup_test_products():
    """Create test products for order testing"""
    products = [
        {
            "name": "Test Phone",
            "category": "Phones",
            "price": 599.99,
            "stock_quantity": 100
        },
        {
            "name": "Test Laptop",
            "category": "Laptops",
            "price": 1299.99,
            "stock_quantity": 50
        },
        {
            "name": "Low Stock Item",
            "category": "Accessories",
            "price": 49.99,
            "stock_quantity": 5
        }
    ]
    
    product_ids = []
    for product in products:
        response = client.post("/products/", json=product)
        product_ids.append(response.json()["id"])
    
    return product_ids


def test_create_order_success():
    """Test creating a successful order"""
    product_ids = setup_test_products()
    
    order_data = {
        "customer_name": "Test Customer",
        "items": [
            {"product_id": product_ids[0], "quantity": 2},
            {"product_id": product_ids[1], "quantity": 1}
        ]
    }
    
    response = client.post("/orders/", json=order_data)
    assert response.status_code == 201
    data = response.json()
    assert data["customer_name"] == "Test Customer"
    assert data["status"] == "completed"
    assert len(data["items"]) == 2
    assert data["total_amount"] > 0


def test_create_order_insufficient_stock():
    """Test order fails when insufficient stock"""
    product_ids = setup_test_products()
    
    # Try to order more than available
    order_data = {
        "customer_name": "Greedy Customer",
        "items": [
            {"product_id": product_ids[2], "quantity": 10}  # Only 5 in stock
        ]
    }
    
    response = client.post("/orders/", json=order_data)
    assert response.status_code == 400
    assert "Insufficient stock" in response.json()["detail"]


def test_create_order_nonexistent_product():
    """Test order fails for non-existent product"""
    order_data = {
        "customer_name": "Test Customer",
        "items": [
            {"product_id": 99999, "quantity": 1}
        ]
    }
    
    response = client.post("/orders/", json=order_data)
    assert response.status_code == 400
    assert "not found" in response.json()["detail"].lower()


def test_order_stock_deduction():
    """Test that stock is properly deducted after order"""
    product_ids = setup_test_products()
    
    # Get initial stock
    initial_response = client.get(f"/products/{product_ids[0]}")
    initial_stock = initial_response.json()["stock_quantity"]
    
    # Place order
    order_data = {
        "customer_name": "Stock Test Customer",
        "items": [
            {"product_id": product_ids[0], "quantity": 10}
        ]
    }
    client.post("/orders/", json=order_data)
    
    # Check stock after order
    final_response = client.get(f"/products/{product_ids[0]}")
    final_stock = final_response.json()["stock_quantity"]
    
    assert final_stock == initial_stock - 10


def test_get_orders():
    """Test getting list of orders"""
    response = client.get("/orders/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_order_by_id():
    """Test getting specific order"""
    product_ids = setup_test_products()
    
    # Create an order
    order_data = {
        "customer_name": "Test Customer",
        "items": [
            {"product_id": product_ids[0], "quantity": 1}
        ]
    }
    create_response = client.post("/orders/", json=order_data)
    order_id = create_response.json()["id"]
    
    # Get the order
    response = client.get(f"/orders/{order_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == order_id
    assert data["customer_name"] == "Test Customer"


def test_filter_orders_by_status():
    """Test filtering orders by status"""
    response = client.get("/orders/?status=completed")
    assert response.status_code == 200
    data = response.json()
    assert all(order["status"] == "completed" for order in data)


def test_sales_report():
    """Test sales report generation"""
    product_ids = setup_test_products()
    
    # Create some orders
    for i in range(3):
        order_data = {
            "customer_name": f"Customer {i}",
            "items": [
                {"product_id": product_ids[0], "quantity": i + 1}
            ]
        }
        client.post("/orders/", json=order_data)
    
    # Get sales report
    response = client.get("/orders/reports/sales?days=30")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    assert all("total_quantity_sold" in item for item in data)
    assert all("total_revenue" in item for item in data)


def test_concurrent_orders():
    """Test that concurrent orders don't cause overselling"""
    # This is a simplified concurrency test
    # In production, you'd use proper concurrency testing tools
    product_ids = setup_test_products()
    
    # Create a product with limited stock
    limited_product = client.post(
        "/products/",
        json={
            "name": "Limited Item",
            "category": "Test",
            "price": 99.99,
            "stock_quantity": 10
        }
    )
    limited_id = limited_product.json()["id"]
    
    # Try to place multiple orders simultaneously
    results = []
    
    def place_order():
        order_data = {
            "customer_name": "Concurrent Customer",
            "items": [
                {"product_id": limited_id, "quantity": 6}
            ]
        }
        response = client.post("/orders/", json=order_data)
        results.append(response.status_code)
    
    threads = [threading.Thread(target=place_order) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    
    # At most 1 order should succeed (stock is 10, each order wants 6)
    successful_orders = sum(1 for code in results if code == 201)
    assert successful_orders <= 1


# Cleanup
def test_cleanup():
    """Clean up test database"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
