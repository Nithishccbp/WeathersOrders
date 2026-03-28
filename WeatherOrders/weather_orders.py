"""
Weather-Aware Order Delay Script
--------------------------------
This script reads customer orders from orders.json, fetches current weather
for each order's city using OpenWeatherMap API concurrently, and updates
order status if weather conditions cause delays.

Features:
- Async concurrent API calls with aiohttp + asyncio
- Weather-aware personalized apology messages
- Graceful handling of invalid cities (logged, not crashing)
- API key securely loaded from .env file
- Updates orders.json with new statuses
"""

import asyncio
import aiohttp
import json
import logging
import os
from dotenv import load_dotenv

# ----------------------------
# Setup
# ----------------------------
load_dotenv()  # Load environment variables from .env
API_KEY = os.getenv("OPENWEATHER_API_KEY")

if not API_KEY:
    raise ValueError("Missing API key! Please set OPENWEATHER_API_KEY in your .env file.")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

ORDERS_FILE = "orders.json"
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

# ----------------------------
# Helper Functions
# ----------------------------
async def fetch_weather(session, city):
    """Fetch current weather for a given city using OpenWeatherMap API."""
    params = {"q": city, "appid": API_KEY}
    try:
        async with session.get(BASE_URL, params=params) as response:
            if response.status == 200:
                data = await response.json()
                return data
            else:
                logging.error(f"Failed to fetch weather for {city}. Status: {response.status}")
                return None
    except Exception as e:
        logging.error(f"Error fetching weather for {city}: {e}")
        return None


def generate_apology(order, weather_desc):
    """Generate personalized weather-aware apology message."""
    return (
        f"Hi {order['customer']}, your order to {order['city']} "
        f"is delayed due to {weather_desc.lower()}. We appreciate your patience!"
    )


async def process_orders(orders):
    """Process all orders concurrently, updating status if delayed."""
    async with aiohttp.ClientSession() as session:
        tasks = [fetch_weather(session, order["city"]) for order in orders]
        results = await asyncio.gather(*tasks)

        for order, weather_data in zip(orders, results):
            if weather_data and "weather" in weather_data:
                main_weather = weather_data["weather"][0]["main"]
                description = weather_data["weather"][0]["description"]

                if main_weather in ["Rain", "Snow", "Extreme"]:
                    order["status"] = "Delayed"
                    apology = generate_apology(order, description)
                    logging.info(apology)
            else:
                logging.warning(f"No valid weather data for city: {order['city']}")

    return orders


def load_orders():
    """Load orders from JSON file."""
    with open(ORDERS_FILE, "r") as f:
        return json.load(f)


def save_orders(orders):
    """Save updated orders back to JSON file."""
    with open(ORDERS_FILE, "w") as f:
        json.dump(orders, f, indent=2)


# ----------------------------
# Main Execution
# ----------------------------
if __name__ == "__main__":
    orders = load_orders()
    updated_orders = asyncio.run(process_orders(orders))
    save_orders(updated_orders)
    logging.info("Orders updated successfully!")