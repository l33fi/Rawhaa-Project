import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "DB" / "rawhaa.db"

def get_Connection():
    """ Create a database connection with foreign keeys enabled. """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# Clients
def get_all_clients():
    with get_Connection() as conn:
        return conn.execute("SELECT * FROM clients ORDER BY client_id;").fetchall()

def add_client(name, email, phone=None, business_type=None):
    with get_Connection() as conn:
        cursor = conn.execute(
            """ 
            INSERT INTO Clients (name, email, phone, business_type)
            VALUES (?, ?, ?, ?);
            """, 
            (name, email, phone, business_type)
        )
        return cursor.lastrowid

# Services
def get_all_services():
    with get_Connection() as conn:
        return conn.execute("SELECT * FROM services ORDER BY service_id;").fetchall()

#Orders
def get_all_orders():
    with get_Connection() as conn:
        return conn.execute(
        """
        SELECT o.order_id, c.name AS client_name, s.title AS service_title,
               o.status, o.total_amount, o.order_date
        FROM order o
        JOIN clients c ON o.client_id = c.client_id
        JOIN services s ON o.services_id = s.services_id
        ORDER BY o.order_id DESC;
        """
        ).fetchall()

def add_order(client_id, service_id, total_amount, status='Pending'):
    with get_Connection() as conn:
        cursor = conn.execute(
         """
         INSERT INTO orders (client_id, service_id, status, total_amount)
         VALUES (?, ?, ?, ?);
         """,
         (client_id, service_id, status, total_amount),
        )  
        return cursor.lastrowid

# Support Tickets
def get_all_tickets():
    with get_Connection() as conn:
        return conn.execute(
            """
            SELECT t.ticket_id, c.name AS client_name, t.issue_description,
                   t.status, t.craeted_at
            FROM support_tickets t
            JOIN clients c ON t.client_id = c.client_id
            ORDER BY t.ticket_id DESC;
            """,
        ).fetchall()

# Testing
if __name__ == "__main__":
    clients = get_all_clients()
    print(f"Connected! Found {len (clients)} clients in Rawhaa DB: ")
    for c in clients:
        print(f" - [{c['client_id']}] {c['name']} ({c['email']})")

