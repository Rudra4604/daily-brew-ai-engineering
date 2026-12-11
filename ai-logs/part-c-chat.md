Create part-c-order-support/ with:

orders.csv containing the 4 provided sample orders (DB10231–DB10234) plus ~996 realistic synthetic Daily Brew orders (total ~1,000 rows) with columns order_id,customer_phone,customer_name,created_at,status,courier,awb,pincode,items,total (valid statuses: packed, shipped, delivered, returned, including some orders shipped >7 days ago with status shipped and some repeat customers).

tickets.csv containing the 2 provided sample tickets (T501, T502) plus a few extra tickets so at least one customer has >1 open ticket, with columns ticket_id,customer_phone,created_at,channel,message,status.

generate_data.py to generate/top up the synthetic data deterministically while preserving the sample rows.

order_support.py (an interactive CLI tool) that:

Searches by order_id, customer_phone, or awb and shows all orders for that customer sorted newest first (created_at descending).

Lists open tickets with the customer's latest order and a tailored suggested reply (packed / shipped / delivered / returned), allowing the user to edit/override the reply text before confirming send.

Displays flag reports for (a) orders shipped >7 days ago and still not delivered, and (b) customers with >1 open ticket.
Run generate_data.py and verify order_support.py imports and runs cleanly. Keep changes minimal and root files untouched.

Created part-c-order-support/ with all requested data, generator, and interactive CLI tool, leaving root files untouched:


  
generate_data.py: Deterministically generates (seed=42) and tops up orders.csv and tickets.csv while preserving existing/sample rows.

  
orders.csv: 1,000 rows (DB10231–DB10234 sample orders + 996 synthetic Daily Brew orders across packed, shipped, delivered, and returned, including repeat customers and 44 orders shipped >7 days ago still in shipped status).

  
tickets.csv: 7 rows (T501, T502 sample tickets + T503–T507, including two customers with >1 open ticket: +919876543210 and +919811122233).

  
order_support.py: Interactive CLI supporting:
  
  

  
Searching by order_id, customer_phone, or awb and displaying all orders for the matched customer sorted newest first (created_at descending).

  
Listing open tickets with the customer's latest order, generating a status-tailored suggested reply (packed, shipped, delivered, returned), and allowing reply edits/overrides before confirming send.

  
Flag reports for (a) orders shipped >7 days ago and not delivered, and (b) customers with >1 open ticket.

  

  

Verified by running generate_data.py, importing and testing order_support.py functions (1000 orders, 7 tickets, 44 delayed shipments, 2 multi-open-ticket customers), and running the interactive CLI flow (exit code 0).

Edit only part-c-order-support/generate_data.py and part-c-order-support/order_support.py (do not touch other folders):

In generate_data.py, keep these exact starter rows untouched at the top of orders.csv and tickets.csv:

DB10231,9876500011,Asha R,2026-11-20T10:12:00,shipped,Delhivery,DL883201,560034,"Cold Brew 6-pack x1",540

DB10232,9876500022,Rohit K,2026-11-21T14:40:00,delivered,BlueDart,BD772110,400050,"Beans 250g x2",798

DB10233,9876500011,Asha R,2026-11-25T09:05:00,packed,,,560034,"Instant Coffee x3",747

DB10234,9876500033,Meera S,2026-11-18T18:22:00,returned,Delhivery,DL883355,110017,"Cold Brew 6-pack x1",540

T501,9876500011,2026-11-26T11:00:00,whatsapp,"where is my order??",open

T502,9876500033,2026-11-26T12:30:00,email,"I never got my coffee, refund please",open
Generate ~996 extra synthetic orders (starting from DB10235) to reach 1,000 total rows and extra tickets (T503+) so at least one customer has >1 open ticket.

In order_support.py, compute the actual elapsed days dynamically from the order's created_at date for suggested replies (no hardcoded "10 days ago"), and normalize phone lookups so 10-digit and +91 numbers both match.
Re-run generate_data.py once and verify with a quick print check.

Updated generate_data.py and order_support.py without touching any other folders:


  
generate_data.py:
  
  

  
Preserves the exact starter rows DB10231–DB10234 at the top of orders.csv and T501–T502 at the top of tickets.csv.

  
Generates 996 synthetic orders (DB10235–DB11230, 1,000 total) and extra tickets (T503–T506, 6 total, with 9876500011 and 9876500033 each having 2 open tickets).

  

  
order_support.py:
  
  

  
Uses datetime.fromisoformat in parse_dt and computes elapsed days dynamically from created_at in suggested_reply (also handling empty courier/awb on packed orders).

  
Normalizes phone numbers via normalize_phone across search_orders, get_latest_order_by_phone, get_multi_open_ticket_customers, and handle_open_tickets so both 10-digit and +91 formats match.

  

  

Verified by re-running generate_data.py (1000 orders, 6 tickets) and running a quick Python check:


  
9876500011 and +919876500011 both matched 5 orders.

  
suggested_reply for DB10231 dynamically reported shipped 20 days ago.

  
get_multi_open_ticket_customers reported 9876500011: ['T501', 'T503'] and 9876500033: ['T502', 'T505'].