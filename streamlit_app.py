"""
Streamlit Frontend for Inventory Management System
Optional interface for easy interaction with the API
"""
import streamlit as st
import requests
import pandas as pd
from datetime import datetime

# API Base URL
API_URL = "http://localhost:8000"

# Page configuration
st.set_page_config(
    page_title="Inventory Management System",
    page_icon="📦",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 2rem;
    }
    .success-box {
        padding: 1rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 5px;
        color: #155724;
    }
    .error-box {
        padding: 1rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        border-radius: 5px;
        color: #721c24;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown('<p class="main-header">📦 Inventory Management System</p>', unsafe_allow_html=True)

# Sidebar navigation
st.sidebar.title("🧭 Navigation")
page = st.sidebar.radio(
    "Go to",
    ["🏠 Home", "📦 Products", "🛒 Orders", "📊 Reports", "🤖 Forecasting"]
)

# Helper functions
def check_api_health():
    """Check if API is running"""
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False

# API Health Check
if not check_api_health():
    st.error("⚠️ API is not running! Please start the backend server first.")
    st.code("uvicorn app.main:app --reload", language="bash")
    st.stop()

# ================== HOME PAGE ==================
if page == "🏠 Home":
    st.header("Welcome to Inventory Management System")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.info("### 📦 Products\nManage your inventory")
    with col2:
        st.info("### 🛒 Orders\nProcess customer orders")
    with col3:
        st.info("### 🤖 AI Forecasting\nPredict demand")
    
    st.markdown("---")
    
    # Quick stats
    st.subheader("📊 Quick Stats")
    
    try:
        products_response = requests.get(f"{API_URL}/products/")
        orders_response = requests.get(f"{API_URL}/orders/")
        low_stock_response = requests.get(f"{API_URL}/products/low-stock")
        
        if products_response.status_code == 200:
            products = products_response.json()
            orders = orders_response.json()
            low_stock = low_stock_response.json()
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Products", len(products))
            with col2:
                st.metric("Total Orders", len(orders))
            with col3:
                st.metric("Low Stock Items", len(low_stock))
            with col4:
                total_stock = sum(p['stock_quantity'] for p in products)
                st.metric("Total Stock Units", total_stock)
    except:
        st.warning("Unable to fetch stats")
    
    st.markdown("---")
    st.info("💡 **Tip**: Use the sidebar to navigate between different sections!")

# ================== PRODUCTS PAGE ==================
elif page == "📦 Products":
    st.header("📦 Product Management")
    
    tab1, tab2, tab3 = st.tabs(["View Products", "Add Product", "Update Product"])
    
    # View Products Tab
    with tab1:
        st.subheader("All Products")
        
        col1, col2 = st.columns(2)
        with col1:
            category_filter = st.text_input("Filter by Category (optional)", "")
        with col2:
            name_filter = st.text_input("Search by Name (optional)", "")
        
        if st.button("🔍 Search Products", key="search_products"):
            try:
                params = {}
                if category_filter:
                    params['category'] = category_filter
                if name_filter:
                    params['name'] = name_filter
                
                response = requests.get(f"{API_URL}/products/", params=params)
                
                if response.status_code == 200:
                    products = response.json()
                    
                    if products:
                        df = pd.DataFrame(products)
                        df = df[['id', 'name', 'category', 'price', 'stock_quantity', 'created_at']]
                        st.dataframe(df, use_container_width=True)
                        
                        # Low stock warning
                        low_stock = df[df['stock_quantity'] < 10]
                        if not low_stock.empty:
                            st.warning(f"⚠️ {len(low_stock)} products have low stock (< 10 units)")
                    else:
                        st.info("No products found")
            except Exception as e:
                st.error(f"Error: {str(e)}")
    
    # Add Product Tab
    with tab2:
        st.subheader("Add New Product")
        
        with st.form("add_product_form"):
            name = st.text_input("Product Name*", placeholder="e.g., iPhone 15 Pro")
            category = st.selectbox(
                "Category*",
                ["Phones", "Laptops", "Tablets", "Accessories", "Headphones", "Smartwatches", "Other"]
            )
            price = st.number_input("Price (USD)*", min_value=0.01, value=100.0, step=0.01)
            stock = st.number_input("Stock Quantity*", min_value=0, value=10, step=1)
            
            submitted = st.form_submit_button("➕ Add Product")
            
            if submitted:
                if name and category and price > 0:
                    try:
                        data = {
                            "name": name,
                            "category": category,
                            "price": float(price),
                            "stock_quantity": int(stock)
                        }
                        
                        response = requests.post(f"{API_URL}/products/", json=data)
                        
                        if response.status_code == 201:
                            st.success(f"✅ Product '{name}' added successfully!")
                            st.json(response.json())
                        else:
                            st.error(f"❌ Error: {response.text}")
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
                else:
                    st.error("Please fill all required fields")
    
    # Update Product Tab
    with tab3:
        st.subheader("Update Product")
        
        product_id = st.number_input("Product ID to Update", min_value=1, step=1)
        
        if st.button("📥 Load Product Details"):
            try:
                response = requests.get(f"{API_URL}/products/{product_id}")
                if response.status_code == 200:
                    st.session_state.product_to_update = response.json()
                    st.success("Product loaded!")
                else:
                    st.error("Product not found")
            except Exception as e:
                st.error(f"Error: {str(e)}")
        
        if 'product_to_update' in st.session_state:
            product = st.session_state.product_to_update
            
            with st.form("update_product_form"):
                st.info(f"Current: {product['name']} - ${product['price']} - Stock: {product['stock_quantity']}")
                
                new_name = st.text_input("New Name (leave empty to keep current)", "")
                new_price = st.number_input("New Price (0 to keep current)", min_value=0.0, value=0.0, step=0.01)
                new_stock = st.number_input("New Stock (leave -1 to keep current)", min_value=-1, value=-1, step=1)
                
                submitted = st.form_submit_button("💾 Update Product")
                
                if submitted:
                    try:
                        update_data = {}
                        if new_name:
                            update_data['name'] = new_name
                        if new_price > 0:
                            update_data['price'] = float(new_price)
                        if new_stock >= 0:
                            update_data['stock_quantity'] = int(new_stock)
                        
                        if update_data:
                            response = requests.put(
                                f"{API_URL}/products/{product_id}",
                                json=update_data
                            )
                            
                            if response.status_code == 200:
                                st.success("✅ Product updated successfully!")
                                st.json(response.json())
                                del st.session_state.product_to_update
                            else:
                                st.error(f"❌ Error: {response.text}")
                        else:
                            st.warning("No changes to update")
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")

# ================== ORDERS PAGE ==================
elif page == "🛒 Orders":
    st.header("🛒 Order Management")
    
    tab1, tab2 = st.tabs(["View Orders", "Create Order"])
    
    # View Orders Tab
    with tab1:
        st.subheader("All Orders")
        
        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "pending", "completed", "failed"]
        )
        
        if st.button("🔍 Load Orders"):
            try:
                params = {}
                if status_filter != "All":
                    params['status'] = status_filter
                
                response = requests.get(f"{API_URL}/orders/", params=params)
                
                if response.status_code == 200:
                    orders = response.json()
                    
                    if orders:
                        for order in orders:
                            with st.expander(f"Order #{order['id']} - {order['customer_name']} - {order['status'].upper()}"):
                                col1, col2 = st.columns(2)
                                
                                with col1:
                                    st.write(f"**Date:** {order['order_date']}")
                                    st.write(f"**Status:** {order['status']}")
                                    st.write(f"**Total:** ${order.get('total_amount', 0):.2f}")
                                
                                with col2:
                                    st.write("**Items:**")
                                    for item in order['items']:
                                        st.write(f"- Product ID {item['product_id']}: {item['quantity']} units @ ${item['price_at_order']}")
                    else:
                        st.info("No orders found")
            except Exception as e:
                st.error(f"Error: {str(e)}")
    
    # Create Order Tab
    with tab2:
        st.subheader("Create New Order")
        
        customer_name = st.text_input("Customer Name*", placeholder="John Doe")
        
        st.markdown("#### Order Items")
        
        # Get available products
        try:
            products_response = requests.get(f"{API_URL}/products/")
            if products_response.status_code == 200:
                products = products_response.json()
                
                if products:
                    product_options = {f"{p['name']} (ID: {p['id']}) - Stock: {p['stock_quantity']}": p['id'] 
                                     for p in products}
                    
                    num_items = st.number_input("Number of different products", min_value=1, max_value=10, value=1)
                    
                    order_items = []
                    
                    for i in range(num_items):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            selected_product = st.selectbox(
                                f"Product {i+1}",
                                options=list(product_options.keys()),
                                key=f"product_{i}"
                            )
                            product_id = product_options[selected_product]
                        
                        with col2:
                            quantity = st.number_input(
                                f"Quantity {i+1}",
                                min_value=1,
                                value=1,
                                key=f"quantity_{i}"
                            )
                        
                        order_items.append({"product_id": product_id, "quantity": quantity})
                    
                    if st.button("🛒 Place Order", type="primary"):
                        if customer_name:
                            try:
                                order_data = {
                                    "customer_name": customer_name,
                                    "items": order_items
                                }
                                
                                response = requests.post(f"{API_URL}/orders/", json=order_data)
                                
                                if response.status_code == 201:
                                    st.success("✅ Order placed successfully!")
                                    order = response.json()
                                    st.json(order)
                                    
                                    st.balloons()
                                else:
                                    error_detail = response.json().get('detail', 'Unknown error')
                                    st.error(f"❌ Order failed: {error_detail}")
                            except Exception as e:
                                st.error(f"❌ Error: {str(e)}")
                        else:
                            st.error("Please enter customer name")
                else:
                    st.warning("No products available. Please add products first.")
        except Exception as e:
            st.error(f"Error loading products: {str(e)}")

# ================== REPORTS PAGE ==================
elif page == "📊 Reports":
    st.header("📊 Reports & Analytics")
    
    tab1, tab2 = st.tabs(["Low Stock Alert", "Sales Report"])
    
    with tab1:
        st.subheader("🚨 Low Stock Alert")
        
        threshold = st.slider("Stock Threshold", min_value=1, max_value=50, value=10)
        
        if st.button("🔍 Check Low Stock"):
            try:
                response = requests.get(f"{API_URL}/products/low-stock?threshold={threshold}")
                
                if response.status_code == 200:
                    low_stock_products = response.json()
                    
                    if low_stock_products:
                        st.warning(f"⚠️ Found {len(low_stock_products)} products with low stock!")
                        
                        df = pd.DataFrame(low_stock_products)
                        st.dataframe(df, use_container_width=True)
                        
                        # Visual chart
                        st.bar_chart(df.set_index('name')['current_stock'])
                    else:
                        st.success("✅ All products have sufficient stock!")
            except Exception as e:
                st.error(f"Error: {str(e)}")
    
    with tab2:
        st.subheader("💰 Sales Report")
        
        days = st.slider("Report Period (days)", min_value=1, max_value=365, value=30)
        
        if st.button("📈 Generate Report"):
            try:
                response = requests.get(f"{API_URL}/orders/reports/sales?days={days}")
                
                if response.status_code == 200:
                    sales_data = response.json()
                    
                    if sales_data:
                        df = pd.DataFrame(sales_data)
                        
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.metric("Total Revenue", f"${df['total_revenue'].sum():.2f}")
                        with col2:
                            st.metric("Total Units Sold", int(df['total_quantity_sold'].sum()))
                        
                        st.dataframe(df, use_container_width=True)
                        
                        # Charts
                        st.subheader("Revenue by Product")
                        st.bar_chart(df.set_index('product_name')['total_revenue'])
                        
                        st.subheader("Units Sold by Product")
                        st.bar_chart(df.set_index('product_name')['total_quantity_sold'])
                    else:
                        st.info("No sales data available for this period")
            except Exception as e:
                st.error(f"Error: {str(e)}")

# ================== FORECASTING PAGE ==================
elif page == "🤖 Forecasting":
    st.header("🤖 AI-Powered Demand Forecasting")
    
    tab1, tab2 = st.tabs(["Product Forecast", "Restock Recommendations"])
    
    with tab1:
        st.subheader("📈 Product Demand Forecast")
        
        col1, col2 = st.columns(2)
        
        with col1:
            product_id = st.number_input("Product ID", min_value=1, step=1)
        with col2:
            days_ahead = st.slider("Forecast Period (days)", min_value=1, max_value=30, value=7)
        
        if st.button("🔮 Get Forecast", type="primary"):
            try:
                response = requests.get(
                    f"{API_URL}/forecast/product/{product_id}?days_ahead={days_ahead}"
                )
                
                if response.status_code == 200:
                    forecast = response.json()
                    
                    st.success("✅ Forecast generated successfully!")
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.metric("Current Stock", forecast['current_stock'])
                    with col2:
                        st.metric("Predicted Demand", f"{forecast['predicted_demand']:.1f} units")
                    with col3:
                        confidence_color = {
                            "high": "🟢",
                            "medium": "🟡",
                            "low": "🔴"
                        }
                        st.metric(
                            "Confidence",
                            f"{confidence_color.get(forecast['confidence'], '⚪')} {forecast['confidence'].upper()}"
                        )
                    
                    st.markdown("---")
                    
                    if forecast['recommended_restock'] > 0:
                        st.warning(f"📦 **Restock Recommendation:** Order {forecast['recommended_restock']} units")
                    else:
                        st.success("✅ Current stock is sufficient for forecasted demand")
                    
                    with st.expander("📊 Full Forecast Details"):
                        st.json(forecast)
                else:
                    st.error(f"Error: {response.json().get('detail', 'Unknown error')}")
            except Exception as e:
                st.error(f"Error: {str(e)}")
    
    with tab2:
        st.subheader("📋 Restock Recommendations")
        
        threshold = st.slider("Stock Threshold for Recommendations", min_value=1, max_value=100, value=20)
        
        if st.button("🎯 Get Recommendations"):
            try:
                response = requests.get(
                    f"{API_URL}/forecast/restock-recommendations?threshold={threshold}"
                )
                
                if response.status_code == 200:
                    recommendations = response.json()
                    
                    if recommendations:
                        st.success(f"✅ Found {len(recommendations)} products needing restock")
                        
                        # Separate by priority
                        high_priority = [r for r in recommendations if r['priority'] == 'high']
                        medium_priority = [r for r in recommendations if r['priority'] == 'medium']
                        low_priority = [r for r in recommendations if r['priority'] == 'low']
                        
                        if high_priority:
                            st.error(f"🔴 **HIGH PRIORITY** ({len(high_priority)} items)")
                            df_high = pd.DataFrame(high_priority)
                            st.dataframe(df_high, use_container_width=True)
                        
                        if medium_priority:
                            st.warning(f"🟡 **MEDIUM PRIORITY** ({len(medium_priority)} items)")
                            df_medium = pd.DataFrame(medium_priority)
                            st.dataframe(df_medium, use_container_width=True)
                        
                        if low_priority:
                            st.info(f"🟢 **LOW PRIORITY** ({len(low_priority)} items)")
                            df_low = pd.DataFrame(low_priority)
                            st.dataframe(df_low, use_container_width=True)
                        
                        # Summary chart
                        st.subheader("📊 Restock Quantities")
                        all_df = pd.DataFrame(recommendations)
                        st.bar_chart(all_df.set_index('product_name')['recommended_restock_quantity'])
                    else:
                        st.success("✅ No products need restocking at this time!")
            except Exception as e:
                st.error(f"Error: {str(e)}")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray;'>
        📦 Inventory Management System | Built with FastAPI + Streamlit | 
        <a href='http://localhost:8000/docs' target='_blank'>API Documentation</a>
    </div>
    """,
    unsafe_allow_html=True
)
