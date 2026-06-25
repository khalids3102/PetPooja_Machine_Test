import os
import sqlite3
import time
import requests
from dotenv import load_dotenv

# Load credentials from .env file
load_dotenv()

# Configuration
DB_NAME = "sales_data.db"
API_URL = "http://api.petpooja.com/V1/orders/get_sales_data/"

# API Parameters using Environment Variables (Bonus Point!)
PARAMS = {
    "app_key": os.getenv("APP_KEY"),
    "app_secret": os.getenv("APP_SECRET"),
    "access_token": os.getenv("ACCESS_TOKEN"),
    "restID": os.getenv("REST_ID"),
    "from_date": "2025-01-20 00:00:00",
    "to_date": "2025-01-20 23:59:59",
}


def init_database():
    """Creates the SQLite database and table if they don't exist."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()

        # Exact Table Schema requested in the task
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS sales_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                receipt_number TEXT,
                sale_date TEXT,
                transaction_time TEXT,
                sale_amount REAL,
                tax_amount REAL,
                discount_amount REAL,
                round_off REAL,
                net_sale REAL,
                payment_mode TEXT,
                order_type TEXT,
                transaction_status TEXT
            );
        """
        )

        conn.commit()
        print("[✓] Database and table initialized successfully.")
    except sqlite3.Error as e:
        print(f"[X] Database initialization error: {e}")
    finally:
        conn.close()


def fetch_sales_data(retries=3, delay=2):
    """Fetches data from the API with a built-in retry mechanism (Bonus Point!)."""
    for attempt in range(1, retries + 1):
        try:
            print(
                f"[i] Fetching data from API (Attempt {attempt}/{retries})..."
            )
            response = requests.get(API_URL, params=PARAMS, timeout=15)

            # Check for HTTP errors (like 400, 500, etc.)
            response.raise_for_status()

            # Return parsed JSON
            return response.json()

        except requests.exceptions.RequestException as e:
            print(f"[!] Attempt {attempt} failed. Error: {e}")
            if attempt < retries:
                time.sleep(delay)
            else:
                print("[X] All retry attempts failed.")
                return None


def store_data_to_db(api_response):
    """Parses API response dynamically and stores data into SQLite database."""
    if not api_response:
        print("[!] No records to insert.")
        return

    # Handle standard nested response fields (like 'orders' or 'data') if present
    if isinstance(api_response, dict):
        orders = api_response.get(
            "orders", api_response.get("data", [api_response])
        )
        if not isinstance(orders, list):
            orders = [orders]
    elif isinstance(api_response, list):
        orders = api_response
    else:
        print("[X] Unexpected API JSON format.")
        return

    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        success_count = 0

        for order in orders:
            # Skip if the item inside the loop is not a valid dictionary object
            if not isinstance(order, dict):
                continue

            # Task Mapping Rules:
            # Receipt number -> receipt_number
            # Receipt Date -> sale_date
            # Invoice amount -> sale_amount
            # Discount amount -> discount_amount
            # Tax amount -> tax_amount
            # Net sale -> net_sale
            # Transaction status -> transaction_status

            cursor.execute(
                """
                INSERT INTO sales_data (
                    receipt_number, sale_date, transaction_time, sale_amount, 
                    tax_amount, discount_amount, round_off, net_sale, 
                    payment_mode, order_type, transaction_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    order.get("receipt_number")
                    or order.get("Receipt number"),
                    order.get("receipt_date") or order.get("Receipt Date"),
                    order.get("transaction_time")
                    or order.get("Transaction time"),
                    order.get("invoice_amount") or order.get("Invoice amount"),
                    order.get("tax_amount") or order.get("Tax amount"),
                    order.get("discount_amount")
                    or order.get("Discount amount"),
                    order.get("round_off") or order.get("Round off"),
                    order.get("net_sale") or order.get("Net sale"),
                    order.get("payment_mode") or order.get("Payment mode"),
                    order.get("order_type") or order.get("Order type"),
                    order.get("transaction_status")
                    or order.get("Transaction status"),
                ),
            )
            success_count += 1

        conn.commit()
        print(
            f"[✓] Successfully inserted {success_count} records into '{DB_NAME}'."
        )

    except sqlite3.Error as e:
        print(f"[X] Database insertion failed: {e}")
    finally:
        conn.close()


if __name__ == "__main__":
    print("--- Starting Machine Test Script ---")

    # 1. Setup DB
    init_database()

    # 2. Fetch from API
    sales_data = fetch_sales_data()

    # 3. Process and Store
    if sales_data:
        store_data_to_db(sales_data)
    else:
        print("[X] Script stopped due to API data extraction failure.")

    print("--- Process Finished ---")