# Inventory Management System

A comprehensive backend system for retail electronics store that manages product inventory, processes customer orders with concurrency handling, and provides ML-based demand forecasting for intelligent restocking decisions.

## 🎯 Project Overview

This system provides:
- **Product Management**: CRUD operations for electronics inventory
- **Order Processing**: Atomic order creation with stock validation and concurrency control
- **Stock Management**: Real-time inventory tracking with low-stock alerts
- **Demand Forecasting**: ML-based predictions for future demand
- **Restock Recommendations**: AI-powered suggestions for inventory replenishment
- **RESTful API**: Well-documented endpoints for all operations

## 🏗️ Architecture & Design Decisions

### Technology Stack
- **Framework**: FastAPI (high-performance async Python framework)
- **Database**: SQLite (development) / PostgreSQL (production)
- **ORM**: SQLAlchemy (for database operations)
- **ML Library**: scikit-learn (for demand forecasting)
- **Testing**: pytest (automated test suite)
- **Containerization**: Docker & Docker Compose

### Key Design Decisions

1. **Concurrency Handling**: 
   - Used database row-level locking (`with_for_update()`) to prevent race conditions
   - Atomic transactions ensure stock is never oversold even with simultaneous orders

2. **ML Approach**:
   - Linear Regression model for demand forecasting
   - Features: historical order quantities, time-based patterns
   - Simple yet effective for small-to-medium retail scenarios
   - Confidence levels based on available historical data

3. **Database Schema**:
   - Normalized design with three main tables: Products, Orders, OrderItems
   - Indexed columns for optimized queries (category, stock_quantity, order_date)
   - Foreign key relationships maintain data integrity

4. **API Design**:
   - RESTful principles with clear resource naming
   - Comprehensive validation using Pydantic schemas
   - Detailed error messages for debugging

## 📁 Project Structure

```
inventory-management/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry point
│   ├── database.py          # Database configuration
│   ├── models.py            # SQLAlchemy ORM models
│   ├── schemas.py           # Pydantic validation schemas
│   ├── crud.py              # Database operations with concurrency handling
│   └── api/
│       ├── __init__.py
│       ├── products.py      # Product endpoints
│       ├── orders.py        # Order endpoints
│       └── forecasting.py   # ML forecasting endpoints
├── tests/
│   ├── __init__.py
│   ├── test_products.py     # Product API tests
│   ├── test_orders.py       # Order API tests (including concurrency)
│   └── test_forecasting.py  # Forecasting tests
├── .github/
│   └── workflows/
│       └── ci.yml           # GitHub Actions CI pipeline
├── Dockerfile               # Container definition
├── docker-compose.yml       # Multi-container orchestration
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables
├── .gitignore              # Git ignore rules
└── README.md               # This file
```

## 🚀 Setup Instructions

### Prerequisites
- Python 3.8 or higher
- Docker & Docker Compose (for containerized setup)
- Git

### Option 1: Local Setup (Without Docker)

1. **Clone the repository**
```bash
git clone <repository-url>
cd inventory-management
```

2. **Create virtual environment**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
```bash
# .env file is already included with SQLite configuration
# No changes needed for local development
```

5. **Run the application**
```bash
uvicorn app.main:app --reload
```

6. **Access the API**
- API Documentation: http://localhost:8000/docs
- API Base URL: http://localhost:8000

### Option 2: Docker Setup (Recommended for Production)

1. **Clone the repository**
```bash
git clone <repository-url>
cd inventory-management
```

2. **Build and run with Docker Compose**
```bash
docker-compose up --build
```

3. **Access the API**
- API Documentation: http://localhost:8000/docs
- API Base URL: http://localhost:8000

4. **Stop the application**
```bash
docker-compose down
```

## 📚 API Endpoints

### Product Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/products/` | Create a new product |
| GET | `/products/` | List all products (with filters) |
| GET | `/products/{id}` | Get specific product |
| PUT | `/products/{id}` | Update product |
| DELETE | `/products/{id}` | Delete product |
| GET | `/products/low-stock` | Get low-stock alerts |

**Example - Create Product:**
```bash
curl -X POST "http://localhost:8000/products/" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "iPhone 15 Pro",
    "category": "Phones",
    "price": 999.99,
    "stock_quantity": 50
  }'
```

### Order Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/orders/` | Create order (with stock validation) |
| GET | `/orders/` | List all orders |
| GET | `/orders/{id}` | Get specific order |
| GET | `/orders/reports/sales` | Get sales report |

**Example - Create Order:**
```bash
curl -X POST "http://localhost:8000/orders/" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "John Doe",
    "items": [
      {"product_id": 1, "quantity": 2},
      {"product_id": 2, "quantity": 1}
    ]
  }'
```

**Example - Order with Insufficient Stock (will fail):**
```bash
curl -X POST "http://localhost:8000/orders/" \
  -H "Content-Type: application/json" \
  -d '{
    "customer_name": "Jane Smith",
    "items": [
      {"product_id": 1, "quantity": 1000}
    ]
  }'
```

### Forecasting Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/forecast/product/{id}` | Get demand forecast for product |
| GET | `/forecast/restock-recommendations` | Get restock recommendations |

**Example - Get Product Forecast:**
```bash
curl "http://localhost:8000/forecast/product/1?days_ahead=7"
```

**Example - Get Restock Recommendations:**
```bash
curl "http://localhost:8000/forecast/restock-recommendations?threshold=20"
```

## 🧪 Running Tests

### Run all tests
```bash
pytest tests/ -v
```

### Run specific test file
```bash
pytest tests/test_products.py -v
```

### Run with coverage
```bash
pytest tests/ --cov=app --cov-report=html
```

### Test Coverage Includes:
- ✅ Product CRUD operations
- ✅ Order creation with validation
- ✅ Insufficient stock handling
- ✅ Concurrent order processing
- ✅ Stock deduction atomicity
- ✅ Low-stock alerts
- ✅ Sales reporting
- ✅ ML forecast predictions
- ✅ Restock recommendations

## 🤖 Machine Learning Approach

### Model Type
**Linear Regression** - Simple yet effective for demand forecasting

### Features Used
1. **Historical Order Quantities**: Past purchase patterns
2. **Time-based Features**: Days since first order
3. **Aggregated Daily Demand**: Sum of orders per day

### How It Works
1. Collects last 90 days of order history for each product
2. Aggregates orders by day
3. Trains linear regression on time vs. quantity
4. Predicts demand for next N days (default: 7)
5. Adds 20-30% safety buffer for restock recommendations

### Confidence Levels
- **High**: 20+ historical orders
- **Medium**: 10-19 historical orders  
- **Low**: < 10 historical orders or insufficient data

### Limitations
- Assumes linear growth pattern
- Does not account for seasonality or trends
- Best for stable, predictable demand
- Requires historical data for accurate predictions

**Future Improvements:**
- ARIMA or Prophet for time series
- Seasonal decomposition
- Category-based forecasting
- External factors (promotions, holidays)

## 🔐 Concurrency & Thread Safety

### Race Condition Prevention
The system uses **database row-level locking** to prevent overselling:

```python
# Lock product rows before checking stock
product = db.query(Product).with_for_update().filter(
    Product.id == product_id
).first()

# Check and deduct stock atomically
if product.stock_quantity >= quantity:
    product.stock_quantity -= quantity
    db.commit()
else:
    db.rollback()
```

This ensures that even with 100 simultaneous orders, stock is never oversold.

## 🗄️ Database Schema

### Products Table
```sql
CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    category VARCHAR(100) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    stock_quantity INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_products_stock ON products(stock_quantity);
```

### Orders Table
```sql
CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    customer_name VARCHAR(200) NOT NULL,
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(50) DEFAULT 'pending',
    total_amount DECIMAL(10, 2)
);

CREATE INDEX idx_orders_date ON orders(order_date);
```

### Order Items Table
```sql
CREATE TABLE order_items (
    id SERIAL PRIMARY KEY,
    order_id INTEGER REFERENCES orders(id),
    product_id INTEGER REFERENCES products(id),
    quantity INTEGER NOT NULL,
    price_at_order DECIMAL(10, 2) NOT NULL
);
```

## 🔄 CI/CD Pipeline

GitHub Actions workflow automatically:
1. ✅ Runs all tests on push/PR
2. ✅ Checks code formatting
3. ✅ Builds Docker image
4. ✅ Tests Docker deployment

## 📝 Assumptions & Simplifications

1. **Authentication**: Not implemented (would add JWT in production)
2. **Payment Processing**: Not included (order creation only)
3. **Inventory Adjustments**: Manual stock updates only
4. **Multi-warehouse**: Single location assumed
5. **Product Variants**: Not supported (SKU-based system would be needed)
6. **Order Cancellation**: Not implemented
7. **ML Model Persistence**: Model trained on-demand (not pre-trained)

## 🐛 Known Limitations

1. SQLite doesn't support true row-level locking (use PostgreSQL in production)
2. ML model retrains on every prediction (cache in production)
3. No rate limiting on API endpoints
4. No pagination on large result sets
5. Limited error logging (would add structured logging)

## 🚧 Future Enhancements

- [ ] User authentication & authorization
- [ ] Product images upload
- [ ] Advanced reporting & analytics dashboard
- [ ] Email notifications for low stock
- [ ] Order history tracking
- [ ] Supplier management
- [ ] Barcode/QR code generation
- [ ] Multi-location inventory
- [ ] Mobile app integration

## 📄 License

This project is for educational purposes as part of an assessment.

## 👤 Author

Created as part of Inventory Management System Assessment

## 📞 Support

For issues or questions, please create an issue in the repository.

---

**Note**: This README assumes familiarity with Python, FastAPI, and Docker. For detailed API usage, visit `/docs` endpoint when the server is running.
