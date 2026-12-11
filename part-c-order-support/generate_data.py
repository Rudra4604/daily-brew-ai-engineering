import csv
import os
import random
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ORDERS_PATH = os.path.join(BASE_DIR, "orders.csv")
TICKETS_PATH = os.path.join(BASE_DIR, "tickets.csv")

ORDER_FIELDS = [
    "order_id",
    "customer_phone",
    "customer_name",
    "created_at",
    "status",
    "courier",
    "awb",
    "pincode",
    "items",
    "total",
]

TICKET_FIELDS = [
    "ticket_id",
    "customer_phone",
    "created_at",
    "channel",
    "message",
    "status",
]

STARTER_ORDERS = [
    {
        "order_id": "DB10231",
        "customer_phone": "9876500011",
        "customer_name": "Asha R",
        "created_at": "2026-11-20T10:12:00",
        "status": "shipped",
        "courier": "Delhivery",
        "awb": "DL883201",
        "pincode": "560034",
        "items": "Cold Brew 6-pack x1",
        "total": "540",
    },
    {
        "order_id": "DB10232",
        "customer_phone": "9876500022",
        "customer_name": "Rohit K",
        "created_at": "2026-11-21T14:40:00",
        "status": "delivered",
        "courier": "BlueDart",
        "awb": "BD772110",
        "pincode": "400050",
        "items": "Beans 250g x2",
        "total": "798",
    },
    {
        "order_id": "DB10233",
        "customer_phone": "9876500011",
        "customer_name": "Asha R",
        "created_at": "2026-11-25T09:05:00",
        "status": "packed",
        "courier": "",
        "awb": "",
        "pincode": "560034",
        "items": "Instant Coffee x3",
        "total": "747",
    },
    {
        "order_id": "DB10234",
        "customer_phone": "9876500033",
        "customer_name": "Meera S",
        "created_at": "2026-11-18T18:22:00",
        "status": "returned",
        "courier": "Delhivery",
        "awb": "DL883355",
        "pincode": "110017",
        "items": "Cold Brew 6-pack x1",
        "total": "540",
    },
]

STARTER_TICKETS = [
    {
        "ticket_id": "T501",
        "customer_phone": "9876500011",
        "created_at": "2026-11-26T11:00:00",
        "channel": "whatsapp",
        "message": "where is my order??",
        "status": "open",
    },
    {
        "ticket_id": "T502",
        "customer_phone": "9876500033",
        "created_at": "2026-11-26T12:30:00",
        "channel": "email",
        "message": "I never got my coffee, refund please",
        "status": "open",
    },
]

CATALOG = [
    ("Cold Brew 6-pack", 540),
    ("Hazelnut Cold Brew 6-pack", 600),
    ("Beans 250g", 399),
    ("Beans 500g", 749),
    ("Instant Coffee", 249),
]

FIRST_NAMES = [
    "Aarav", "Aditi", "Ananya", "Arjun", "Diya", "Ishaan", "Kavya", "Meera",
    "Neha", "Nikhil", "Priya", "Rahul", "Riya", "Rohan", "Sanya", "Siddharth",
    "Sneha", "Tanvi", "Varun", "Vikram", "Zoya", "Karan", "Pooja", "Dev",
]

LAST_INITIALS = list("ABCDEFGHJKLMNPRSTV")

COURIERS = [
    ("Delhivery", "DL"),
    ("BlueDart", "BD"),
    ("Xpressbees", "XB"),
    ("DTDC", "DT"),
]

PINCODES = [
    "560034", "560001", "400050", "400001", "110017", "110001",
    "380001", "500001", "600001", "411001", "700001", "302001",
]


def _ts(now, days_ago, hours=0):
    return (now - timedelta(days=days_ago, hours=hours)).strftime("%Y-%m-%dT%H:%M:%S")


def generate_orders(target_total=1000, seed=42):
    rng = random.Random(seed)
    now = datetime(2026, 12, 10, 17, 0, 0)

    starter_ids = {r["order_id"] for r in STARTER_ORDERS}
    used_phones = {r["customer_phone"] for r in STARTER_ORDERS}

    customers = []
    for _ in range(650):
        while True:
            phone = str(rng.randint(7000000000, 9999999999))
            if phone not in used_phones:
                used_phones.add(phone)
                break
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_INITIALS)}"
        pincode = rng.choice(PINCODES)
        customers.append((phone, name, pincode))

    for s in STARTER_ORDERS:
        customers.append((s["customer_phone"], s["customer_name"], s["pincode"]))

    synthetic = []
    next_num = 10235
    while len(STARTER_ORDERS) + len(synthetic) < target_total:
        order_id = f"DB{next_num}"
        next_num += 1
        if order_id in starter_ids:
            continue

        phone, name, pincode = rng.choice(customers)
        roll = rng.random()
        if roll < 0.04:
            status = "shipped"
            days_ago = rng.randint(8, 22)
        elif roll < 0.19:
            status = "packed"
            days_ago = rng.randint(0, 2)
        elif roll < 0.34:
            status = "shipped"
            days_ago = rng.randint(1, 6)
        elif roll < 0.93:
            status = "delivered"
            days_ago = rng.randint(4, 45)
        else:
            status = "returned"
            days_ago = rng.randint(5, 40)

        if status == "packed":
            courier_name, awb = "", ""
        else:
            courier_name, prefix = rng.choice(COURIERS)
            awb = f"{prefix}{800000 + next_num}"

        item_name, price = rng.choice(CATALOG)
        qty = rng.choice([1, 1, 1, 2, 3])
        synthetic.append(
            {
                "order_id": order_id,
                "customer_phone": phone,
                "customer_name": name,
                "created_at": _ts(now, days_ago, rng.randint(0, 23)),
                "status": status,
                "courier": courier_name,
                "awb": awb,
                "pincode": pincode,
                "items": f"{item_name} x{qty}",
                "total": str(price * qty),
            }
        )

    rows = list(STARTER_ORDERS) + synthetic
    with open(ORDERS_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ORDER_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return rows


def generate_tickets(orders):
    now = datetime(2026, 12, 10, 17, 0, 0)
    extra_tickets = [
        {
            "ticket_id": "T503",
            "customer_phone": "9876500011",
            "created_at": _ts(now, 1, 4),
            "channel": "email",
            "message": "Still waiting for an update on DB10231!",
            "status": "open",
        },
        {
            "ticket_id": "T504",
            "customer_phone": "9876500022",
            "created_at": _ts(now, 2, 1),
            "channel": "whatsapp",
            "message": "Received DB10232, can I get a GST invoice?",
            "status": "open",
        },
        {
            "ticket_id": "T505",
            "customer_phone": "9876500033",
            "created_at": _ts(now, 0, 5),
            "channel": "whatsapp",
            "message": "Any update on my refund for DB10234?",
            "status": "open",
        },
        {
            "ticket_id": "T506",
            "customer_phone": orders[10]["customer_phone"],
            "created_at": _ts(now, 3, 2),
            "channel": "email",
            "message": "Need to change delivery address",
            "status": "closed",
        },
    ]

    rows = list(STARTER_TICKETS) + extra_tickets
    with open(TICKETS_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TICKET_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main():
    orders = generate_orders(target_total=1000, seed=42)
    tickets = generate_tickets(orders)
    print(f"Generated {len(orders)} orders -> {ORDERS_PATH}")
    print(f"Generated {len(tickets)} tickets -> {TICKETS_PATH}")


if __name__ == "__main__":
    main()
