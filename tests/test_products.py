"""
Test cases for Product API endpoints
"""
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db

# Create test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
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


def test_create_product():
    """Test creating a new product"""
    response = client.post(
        "/products/",
        json={
            "name": "iPhone 15",
            "category": "Phones",
            "price": 999.99,
            "stock_quantity": 50
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "iPhone 15"
    assert data["price"] == 999.99
    assert "id" in data


def test_get_products():
    """Test getting list of products"""
    response = client.get("/products/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_product_by_id():
    """Test getting a specific product"""
    # First create a product
    create_response = client.post(
        "/products/",
        json={
            "name": "MacBook Pro",
            "category": "Laptops",
            "price": 2499.99,
            "stock_quantity": 20
        }
    )
    product_id = create_response.json()["id"]
    
    # Then get it
    response = client.get(f"/products/{product_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "MacBook Pro"


def test_update_product():
    """Test updating a product"""
    # Create a product
    create_response = client.post(
        "/products/",
        json={
            "name": "AirPods",
            "category": "Accessories",
            "price": 199.99,
            "stock_quantity": 100
        }
    )
    product_id = create_response.json()["id"]
    
    # Update it
    response = client.put(
        f"/products/{product_id}",
        json={"price": 179.99, "stock_quantity": 150}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["price"] == 179.99
    assert data["stock_quantity"] == 150


def test_low_stock_alert():
    """Test low stock alert functionality"""
    # Create products with varying stock
    client.post(
        "/products/",
        json={
            "name": "Low Stock Item",
            "category": "Test",
            "price": 50.0,
            "stock_quantity": 5
        }
    )
    
    response = client.get("/products/low-stock?threshold=10")
    assert response.status_code == 200
    data = response.json()
    assert any(p["current_stock"] <= 10 for p in data)


def test_search_products_by_category():
    """Test searching products by category"""
    response = client.get("/products/?category=Phones")
    assert response.status_code == 200
    data = response.json()
    if len(data) > 0:
        assert all(p["category"] == "Phones" for p in data)


def test_search_products_by_name():
    """Test searching products by name"""
    response = client.get("/products/?name=iPhone")
    assert response.status_code == 200
    data = response.json()
    if len(data) > 0:
        assert all("iphone" in p["name"].lower() for p in data)


# Cleanup
def test_cleanup():
    """Clean up test database"""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
