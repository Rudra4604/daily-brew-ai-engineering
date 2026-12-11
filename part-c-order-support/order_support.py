import csv
import os
import re
from collections import Counter, defaultdict
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ORDERS_PATH = os.path.join(BASE_DIR, "orders.csv")
TICKETS_PATH = os.path.join(BASE_DIR, "tickets.csv")

TICKET_FIELDS = [
    "ticket_id",
    "customer_phone",
    "created_at",
    "channel",
    "message",
    "status",
]


def parse_dt(value):
    return datetime.fromisoformat(value.strip())


def normalize_phone(phone):
    digits = "".join(ch for ch in phone if ch.isdigit())
    return digits[-10:] if len(digits) >= 10 else digits


def load_orders(path=ORDERS_PATH):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_tickets(path=TICKETS_PATH):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save_tickets(tickets, path=TICKETS_PATH):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=TICKET_FIELDS)
        writer.writeheader()
        writer.writerows(tickets)


def search_orders(query, orders):
    """Search by order_id, customer_phone, or awb and return all orders for matched customers (newest first)."""
    q = query.strip()
    if not q:
        return []
    q_upper = q.upper()
    q_phone = normalize_phone(q)

    matched_phones = set()
    for o in orders:
        if (
            o["order_id"].upper() == q_upper
            or (o["awb"] and o["awb"].upper() == q_upper)
            or (q_phone and normalize_phone(o["customer_phone"]) == q_phone)
        ):
            matched_phones.add(normalize_phone(o["customer_phone"]))

    customer_orders = [o for o in orders if normalize_phone(o["customer_phone"]) in matched_phones]
    customer_orders.sort(key=lambda o: parse_dt(o["created_at"]), reverse=True)
    return customer_orders


def get_latest_order_by_phone(orders):
    latest = {}
    for o in orders:
        phone = normalize_phone(o["customer_phone"])
        if phone not in latest or parse_dt(o["created_at"]) > parse_dt(latest[phone]["created_at"]):
            latest[phone] = o
    return latest


def resolve_ticket_order(ticket, orders_by_id, latest_by_phone):
    """Return the referenced order (matching DB\\d+ and owned by customer), else customer's latest order."""
    cust_phone = normalize_phone(ticket["customer_phone"])
    for oid in re.findall(r"\bDB\d+\b", ticket["message"], re.IGNORECASE):
        order = orders_by_id.get(oid.upper())
        if order and normalize_phone(order["customer_phone"]) == cust_phone:
            return order
    return latest_by_phone.get(cust_phone)


def suggested_reply(ticket, order, now=None):
    """Build a tailored suggested reply based on the customer's latest order status."""
    now = now or datetime.now()
    if not order:
        return (
            "Hi! Thanks for reaching out to Daily Brew support. Could you share your order ID "
            "so we can look into this for you right away?"
        )

    oid = order["order_id"]
    name = order["customer_name"].split()[0]
    status = order["status"].strip().lower()
    courier = order["courier"]
    awb = order["awb"]

    if status == "packed":
        dispatch_note = f" via {courier} (AWB: {awb})" if courier and awb else ""
        return (
            f"Hi {name}, your order {oid} ({order['items']}) is packed and ready for dispatch. "
            f"It will ship{dispatch_note} within 1-2 business days."
        )
    if status == "shipped":
        days = (now - parse_dt(order["created_at"])).days
        if days > 7:
            return (
                f"Hi {name}, we sincerely apologize for the delay on order {oid} (shipped {days} days ago "
                f"via {courier}, AWB: {awb}). We are escalating this with {courier} and will update you shortly."
            )
        return (
            f"Hi {name}, your order {oid} has been shipped via {courier} (AWB: {awb}). "
            f"Standard delivery takes 3-7 business days depending on your pin code."
        )
    if status == "delivered":
        return (
            f"Hi {name}, order {oid} shows as delivered via {courier} (AWB: {awb}). "
            f"If anything arrived damaged or incorrect, please share a photo within 48 hours for a free replacement or refund."
        )
    if status == "returned":
        return (
            f"Hi {name}, order {oid} is marked as returned ({courier}, AWB: {awb}). "
            f"Please confirm if you'd prefer a full refund or a free re-shipment."
        )
    return f"Hi {name}, our support team is reviewing your order {oid} and will get back to you shortly."


def get_delayed_shipments(orders, days_threshold=7, now=None):
    now = now or datetime.now()
    delayed = []
    for o in orders:
        if o["status"].strip().lower() == "shipped":
            age_days = (now - parse_dt(o["created_at"])).days
            if age_days > days_threshold:
                delayed.append((age_days, o))
    delayed.sort(key=lambda item: (-item[0], item[1]["order_id"]))
    return delayed


def get_multi_open_ticket_customers(tickets):
    by_phone = defaultdict(list)
    for t in tickets:
        if t["status"].strip().lower() == "open":
            by_phone[normalize_phone(t["customer_phone"])].append(t)
    return {p: tlist for p, tlist in by_phone.items() if len(tlist) > 1}


def print_orders(orders):
    if not orders:
        print("No matching orders found.")
        return
    print(f"\nFound {len(orders)} order(s) (newest first):")
    for o in orders:
        print(
            f"  {o['order_id']} | {o['created_at']} | {o['status']:9s} | "
            f"{o['customer_name']} ({o['customer_phone']}) | {o['courier']} {o['awb']} | "
            f"₹{o['total']} | {o['items']}"
        )


def handle_open_tickets(orders, tickets):
    orders_by_id = {o["order_id"].upper(): o for o in orders}
    latest_map = get_latest_order_by_phone(orders)
    open_tickets = [t for t in tickets if t["status"].strip().lower() == "open"]
    if not open_tickets:
        print("\nNo open tickets.")
        return

    print(f"\nOpen Tickets ({len(open_tickets)}):")
    for idx, t in enumerate(open_tickets, start=1):
        target = resolve_ticket_order(t, orders_by_id, latest_map)
        order_info = f"{target['order_id']} ({target['status']})" if target else "No orders"
        print(f"  [{idx}] {t['ticket_id']} | {t['customer_phone']} | {t['channel']} | Order: {order_info}")
        print(f"      Msg: {t['message']}")

    choice = input("\nSelect ticket # to reply (or Enter to go back): ").strip()
    if not choice.isdigit() or not (1 <= int(choice) <= len(open_tickets)):
        return

    ticket = open_tickets[int(choice) - 1]
    target = resolve_ticket_order(ticket, orders_by_id, latest_map)
    draft = suggested_reply(ticket, target)
    print(f"\nSuggested reply for {ticket['ticket_id']}:\n  {draft}")
    override = input("\nPress Enter to keep, or type a custom reply:\n> ").strip()
    final_reply = override if override else draft

    print(f"\nFinal reply:\n  {final_reply}")
    confirm = input("Confirm send and close ticket? (y/n): ").strip().lower()
    if confirm == "y":
        ticket["status"] = "closed"
        save_tickets(tickets)
        print(f"Sent reply and closed {ticket['ticket_id']}.")
    else:
        print("Cancelled; ticket left open.")


def handle_flag_reports(orders, tickets):
    delayed = get_delayed_shipments(orders)
    print(f"\n--- Flag Report (a): Orders shipped >7 days ago & not delivered ({len(delayed)}) ---")
    for days, o in delayed[:15]:
        print(
            f"  {o['order_id']} | {days}d ago ({o['created_at']}) | {o['customer_name']} "
            f"({o['customer_phone']}) | {o['courier']} {o['awb']}"
        )
    if len(delayed) > 15:
        print(f"  ... and {len(delayed) - 15} more.")

    multi = get_multi_open_ticket_customers(tickets)
    print(f"\n--- Flag Report (b): Customers with >1 open ticket ({len(multi)}) ---")
    for phone, tlist in multi.items():
        ids = ", ".join(t["ticket_id"] for t in tlist)
        print(f"  {phone} | {len(tlist)} open tickets: {ids}")


def main():
    orders = load_orders()
    tickets = load_tickets()
    while True:
        print("\n=== Daily Brew Order Support CLI ===")
        print("1. Search orders (order_id / customer_phone / awb)")
        print("2. View open tickets & send reply")
        print("3. View flag reports")
        print("4. Exit")
        choice = input("Choose [1-4]: ").strip()

        if choice == "1":
            q = input("Enter order_id, customer_phone, or awb: ")
            print_orders(search_orders(q, orders))
        elif choice == "2":
            handle_open_tickets(orders, tickets)
        elif choice == "3":
            handle_flag_reports(orders, tickets)
        elif choice in ("4", "q", "quit", "exit"):
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
