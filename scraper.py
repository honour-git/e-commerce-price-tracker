# Handles the fetching of the webpage, parsing the price and saving it to the
# database with a timestamp. NOTE: We are scraping books.toscrape.com
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
import requests
from bs4 import BeautifulSoup
import ua_generator

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

DB_PATH = Path("data/price_tracker.db")

def init_db():
    """Initializes the database to track historical price points"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(str(DB_PATH)) as conn:
        cursor = conn.cursor()

        # Table to map product URLs to friendly names
        cursor.execute("""CREATE TABLE IF NOT EXISTS products (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            name TEXT UNIQUE,
                            url TEXT UNIQUE
                       )
                       """)

        # Table to log every price check
        cursor.execute("""CREATE TABLE IF NOT EXISTS price_history (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            product_id INTEGER,
                            price REAL,
                            timestamp TEXT,
                            FOREIGN KEY (product_id) REFERENCES products (id)
                       )
                       """)
        conn.commit()

def add_product(name, url):
    """Adds a product into the database of tracked products"""
    if (name == None):
        ua = ua_generator.generate(device="desktop")
        response = requests.get(url, headers=ua.headers.get(), timeout=10)
        soup = BeautifulSoup(response.content, "html.parser")

        name = soup.find("div", class_="col-sm-6 product_main").find("h1").text

    with sqlite3.connect(str(DB_PATH)) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT OR IGNORE INTO products (name, url) VALUES (?, ?)", (name, url))
            conn.commit()
        except sqlite3.Error as e:
            logging.error(f"DB Error: {e}")

def track_prices():
    """Scrapes the current price for all tracked products and logs them."""
    init_db()
    ua = ua_generator.generate(device="desktop")

    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Get all the items we want to track
        products = cursor.execute("SELECT * FROM products").fetchall()

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for product in products:
            try:
                response = requests.get(product["url"], headers=ua.headers.get(), timeout=10)

                if (response.status_code == 200):
                    soup = BeautifulSoup(response.content, "html.parser")

                    # Targeting the price element
                    price_text = soup.find("p", class_="price_color").text
                    price = float(price_text.replace("£", "").replace("$", "").strip())

                    # Log the current timestamp
                    cursor.execute("""INSERT INTO price_history (product_id, price, timestamp)
                                      VALUES (?, ?, ?)
                                   """, (product["id"], price, timestamp))

            except (requests.RequestException, AttributeError, ValueError) as e:
                logging.error(f"Error tracking {product['name']}: {e}")
        conn.commit()

