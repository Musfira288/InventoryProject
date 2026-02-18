"""
Main FastAPI application
Inventory Management System for Retail Electronics Store
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from .api import products, orders, forecasting
import os

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="Inventory Management System",
    description="Backend API for retail electronics store inventory and order management with ML-based demand forecasting",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(forecasting.router)


@app.get("/", tags=["root"])
def read_root():
    """
    Root endpoint - API health check
    """
    return {
        "message": "Inventory Management System API",
        "status": "running",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "products": "/products",
            "orders": "/orders",
            "forecasting": "/forecast"
        }
    }


@app.get("/health", tags=["root"])
def health_check():
    """
    Health check endpoint
    """
    return {
        "status": "healthy",
        "database": "connected"
    }


# Startup event
@app.on_event("startup")
async def startup_event():
    """
    Application startup tasks
    """
    print("=" * 50)
    print("Inventory Management System Started")
    print("=" * 50)
    print("API Documentation: http://localhost:8000/docs")
    print("=" * 50)


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """
    Application shutdown tasks
    """
    print("Shutting down Inventory Management System...")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
