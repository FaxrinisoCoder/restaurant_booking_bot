import json
import os
from data import restaurant_data

BOOKINGS_FILE = "bookings.json"


def load_bookings():
    if not os.path.exists(BOOKINGS_FILE):
        return []

    try:
        with open(BOOKINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []


def save_bookings(bookings):
    with open(BOOKINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(bookings, f, ensure_ascii=False, indent=4)


def add_booking(booking):
    bookings = load_bookings()
    bookings.append(booking)
    save_bookings(bookings)


def get_reserved_count(date, time, table_type):
    bookings = load_bookings()
    count = 0

    for booking in bookings:
        if (
            booking["date"] == date
            and booking["time"] == time
            and booking["table_type"] == table_type
        ):
            count += 1

    return count


def get_available_tables(date, time):
    result = {}

    for table_name, table_info in restaurant_data["tables"].items():
        total_count = table_info["count"]
        reserved_count = get_reserved_count(date, time, table_name)
        available_count = total_count - reserved_count

        result[table_name] = {
            "available": available_count,
            "price": table_info["price"]
        }

    return result