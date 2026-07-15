# An interactive client dashboard

# Utitilty modules
import re
import sqlite3
from pathlib import Path
from datetime import datetime

# GUI related modules
import pandas as pd
import streamlit as st

import scraper

DB_PATH = Path("data/price_tracker.db")

def load_data():
    """Fetch and process data for visualisation"""
    with sqlite3.connect(DB_PATH) as conn:
        query = """SELECT p.name as "Product Name", ph.price as "Price (£)", ph.timestamp as "Timestamp"
                   FROM price_history ph
                   JOIN products p ON ph.product_id = p.id
                   ORDER BY ph.timestamp ASC
                """
        return pd.read_sql_query(query, conn)

def verify_url(url):
    """Verifies that the provided url is a valid product url for books.toscrape.com
       Returns True if the url is valid and False otherwise.
    """
    if url:
        if url == '':
            return False
        # ^https?://(www\.)?books\.toscrape\.com/  --> Matches the domain (with/without www, http or https)
        # catalogue/[a-zA-Z0-9-]+_\d+/index\.html$ --> Matches '/catalogue/slug_digits/index.html'
        pattern = r"^https?://(www\.)?books\.toscrape\.com/catalogue/[a-zA-Z0-9-]+_\d+/index\.html$"
        return bool(re.match(pattern, url))
    else:
        return False

def handle_new_product():
    """Handles the newly provided product url and clears text input of the 'Add new product' section"""
    st.session_state.extracted_product_url = st.session_state.new_product_text_key
    st.session_state.new_product_text_key = ""

# Page Layout
st.set_page_config(page_title="Competitor Price Tracker", page_icon="📊", layout="wide")
st.title("📈 E-Commerce Competitor Price Tracker")

# Seed the database if empty
scraper.init_db()
scraper.add_product("A Light in the Attic", "http://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html")
scraper.add_product("Shakespeare's Sonnets", "http://books.toscrape.com/catalogue/shakespeares-sonnets_989/index.html")
scraper.add_product("Set Me Free", "http://books.toscrape.com/catalogue/set-me-free_988/index.html")

# Sidebar controls
st.sidebar.header("Controls")

# Allow for adding a product to track
st.sidebar.subheader("Add New Product (Optional)")

if ("extracted_product_url" not in st.session_state):
    st.session_state.extracted_product_url = ""

st.sidebar.text_input("Enter the product URL",
                       placeholder="http://books.toscrape.com/catalogue/shakespeares-sonnets_989/index.html",
                       key="new_product_text_key",
                       on_change=handle_new_product
                       )

if (verify_url(st.session_state.extracted_product_url)):
    scraper.add_product(None, st.session_state.extracted_product_url)
    st.sidebar.success("Product added successfully")
elif (st.session_state.extracted_product_url):
    st.sidebar.error("Please enter a valid product books.toscrape.com URL")


st.sidebar.subheader("Run Live Price Check")
if st.sidebar.button("RUN", type="primary"):
    with st.spinner("Scraping competitor sites..."):
        scraper.track_prices()
    st.sidebar.success("Prices updated successfully!")

df = load_data()

if not df.empty:
    # Show key metrics for the latest scraped prices
    st.subheader("Current Competitor Pricing")
    latest_prices = df.sort_values("Timestamp").groupby("Product Name").last().reset_index()

    cols = st.columns(len(latest_prices))
    for idx, row in latest_prices.iterrows():
        cols[idx].metric(label=row["Product Name"], value=f"£{row['Price (£)']:.2f}")

    st.markdown("---")

    # Historical Trend Visualization
    st.subheader("Price History Trends")

    # Ensuring Streamlit line_chart can read it cleanly
    #chart_data = df.pivot(index="Timestamp", columns="Product Name", values="Price (£)")
    #st.line_chart(chart_data)

    chart_df = df.copy()
    chart_df["Timestamp"] = pd.to_datetime(chart_df["Timestamp"])
    st.line_chart(data=chart_df, x="Timestamp", y="Price (£)", color="Product Name")

    # Raw Data table with download option
    st.subheader("Audit Logs")
    st.dataframe(df, width="stretch")

    csv = df.to_csv(index=False).encode("utf-8")
    current_date = datetime.now().strftime("%Y_%m_%d")
    st.download_button("📥 Export Logs to CSV", csv, f"price_history_{current_date}.csv", "text/csv")
else:
    st.info("The tracker database is currently empty. Click 'Run Live Price Check' in the sidebar to fetch initial pricing data.")

