import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR.parent / "DB" / "rawhaa.db"
SCHEMA_PATH = BASE_DIR.parent / "DB" / "schema.sql"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    # Return rows as dict-like objects to access columns by name, e.g., row["full_name"]
    conn.row_factory = sqlite3.Row
    # Enable foreign keys and prevent immediate locking errors on every new connection
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = get_connection()
    try:
        conn.executescript(schema_sql)
        # Ensure WAL mode is permanently saved inside the rawhaa.db file
        mode = conn.execute("PRAGMA journal_mode = WAL;").fetchone()[0]
        conn.commit() 
        print(f"rawhaa.db and all 7 tables created/updated successfully (journal mode: {mode}). ")
    finally:
        conn.close()

# Services CRUD

def add_service(title, category, price, description=None, is_active=1):
    # Insert a new service and return its generated service_id
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO services (title, category, price, description, is_active)
            VALUES (?, ?, ?, ?, ?)
            """,
            (title.strip(), category.strip().lower(), price, description, is_active),
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_all_services(active_only=True):
    # Fetch all services (or only active ones for the client-facing store)
    conn = get_connection()
    try:
        if active_only:
            rows = conn.execute(
                """
                SELECT service_id, title, category, price, description, is_active, created_at
                FROM services
                WHERE is_active = 1
                ORDER BY service_id
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT service_id, title, category, price, description, is_active, created_at
                FROM services
                ORDER BY service_id
                """
            ).fetchall()
        return rows
    finally:
        conn.close()


def get_service_by_id(service_id):
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT service_id, title, category, price, description, is_active, created_at
            FROM services
            WHERE service_id = ?
            """,
            (service_id,),
        ).fetchone()
    finally:
        conn.close()


def update_service(service_id, title, category, price, description, is_active):
    # Return True if a row was updated, False if service_id was not found
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            UPDATE services
            SET title = ?, category = ?, price = ?, description = ?, is_active = ?
            WHERE service_id = ?
            """,
            (title.strip(), category.strip().lower(), price, description, is_active, service_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def deactivate_service(service_id):
    # Soft delete to preserve order history (orders.service_id uses ON DELETE RESTRICT)
    conn = get_connection()
    try:
        cursor = conn.execute(
            "UPDATE services SET is_active = 0 WHERE service_id = ?",
            (service_id,),
        )
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# Clients CRUD 

def add_client(full_name, email, password_hash, phone=None, business_type=None):
    # Expects password_hash from the caller (keeps database.py focused purely on SQL)
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO clients (full_name, email, password_hash, phone, business_type)
            VALUES (?, ?, ?, ?, ?)
            """,
            (full_name.strip(), email.strip().lower(), password_hash, phone, business_type),
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_client_by_email(email):
    # Includes password_hash so login logic can verify it with check_password_hash
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT client_id, full_name, email, phone, business_type, password_hash, created_at
            FROM clients
            WHERE email = ?
            """,
            (email.strip().lower(),),
        ).fetchone()
    finally:
        conn.close()


def get_client_by_id(client_id):
    # Excludes password_hash for safe profile display
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT client_id, full_name, email, phone, business_type, created_at
            FROM clients
            WHERE client_id = ?
            """,
            (client_id,),
        ).fetchone()
    finally:
        conn.close()


def get_all_clients():
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT client_id, full_name, email, phone, business_type, created_at
            FROM clients
            ORDER BY client_id DESC
            """
        ).fetchall()
    finally:
        conn.close()


# Admins Read Helpers

def get_admin_by_email(email):
    # Includes password_hash for staff login verification
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT admin_id, full_name, email, password_hash, role, department, is_active, created_at
            FROM admins
            WHERE email = ?
            """,
            (email.strip().lower(),),
        ).fetchone()
    finally:
        conn.close()


def get_all_admins(active_only=True):
    # Excludes password_hash for safe dashboard display
    conn = get_connection()
    try:
        if active_only:
            return conn.execute(
                """
                SELECT admin_id, full_name, email, role, department, is_active, created_at
                FROM admins
                WHERE is_active = 1
                ORDER BY admin_id
                """
            ).fetchall()
        return conn.execute(
            """
            SELECT admin_id, full_name, email, role, department, is_active, created_at
            FROM admins
            ORDER BY admin_id
            """
        ).fetchall()
    finally:
        conn.close()

# Promo Codes CRUD

def add_promo_code(code, discount_percent, created_by=None, expiry_date=None, is_active=1):
    # Store promo codes in uppercase so comparisons stay consistent
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO promo_codes (code, discount_percent, expiry_date, is_active, created_by)
            VALUES (?, ?, ?, ?, ?)
            """,
            (code.strip().upper(), discount_percent, expiry_date, is_active, created_by),
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_promo_by_code(code):
    # Look up a promo code during checkout
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT promo_id, code, discount_percent, expiry_date, is_active, created_by
            FROM promo_codes
            WHERE code = ?
            """,
            (code.strip().upper(),),
        ).fetchone()
    finally:
        conn.close()


def get_all_promo_codes(active_only=True):
    conn = get_connection()
    try:
        where_clause = "WHERE p.is_active = 1" if active_only else ""
        return conn.execute(
            f"""
            SELECT p.promo_id, p.code, p.discount_percent, p.expiry_date, p.is_active,
                   p.created_by, a.full_name AS created_by_name
            FROM promo_codes p
            LEFT JOIN admins a ON p.created_by = a.admin_id
            {where_clause}
            ORDER BY p.promo_id DESC
            """
        ).fetchall()
    finally:
        conn.close()


def deactivate_promo_code(promo_id):
    # Soft delete so past payments linked to this promo_id stay intact
    conn = get_connection()
    try:
        cursor = conn.execute(
            "UPDATE promo_codes SET is_active = 0 WHERE promo_id = ?",
            (promo_id,),
        )
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# Orders CRUD

def add_order(client_id, service_id, total_amount, assigned_to=None, is_feasibility_study=0):
    # Omit order_date, status, and updated_at so SQLite applies schema DEFAULT values
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO orders (client_id, service_id, assigned_to, total_amount, is_feasibility_study)
            VALUES (?, ?, ?, ?, ?)
            """,
            (client_id, service_id, assigned_to, total_amount, is_feasibility_study),
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_order_by_id(order_id):
    # Join related tables so Flask/CLI receive readable names along with foreign keys
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT o.order_id, o.client_id, c.full_name AS client_name,
                   o.service_id, s.title AS service_title, s.category AS service_category,
                   o.assigned_to, a.full_name AS assigned_staff_name,
                   o.order_date, o.status, o.total_amount,
                   o.is_feasibility_study, o.delivery_link, o.updated_at
            FROM orders o
            JOIN clients c ON o.client_id = c.client_id
            JOIN services s ON o.service_id = s.service_id
            LEFT JOIN admins a ON o.assigned_to = a.admin_id
            WHERE o.order_id = ?
            """,
            (order_id,),
        ).fetchone()
    finally:
        conn.close()


def get_all_orders(status=None, assigned_to=None):
    # Optional filters allow reuse for the admin dashboard and each specialist's queue
    conditions = []
    params = []

    if status is not None:
        conditions.append("o.status = ?")
        params.append(status.strip().lower())
    if assigned_to is not None:
        conditions.append("o.assigned_to = ?")
        params.append(assigned_to)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    conn = get_connection()
    try:
        return conn.execute(
            f"""
            SELECT o.order_id, o.client_id, c.full_name AS client_name,
                   o.service_id, s.title AS service_title,
                   o.assigned_to, a.full_name AS assigned_staff_name,
                   o.order_date, o.status, o.total_amount,
                   o.is_feasibility_study, o.delivery_link, o.updated_at
            FROM orders o
            JOIN clients c ON o.client_id = c.client_id
            JOIN services s ON o.service_id = s.service_id
            LEFT JOIN admins a ON o.assigned_to = a.admin_id
            {where_clause}
            ORDER BY o.order_id DESC
            """,
            params,
        ).fetchall()
    finally:
        conn.close()


def get_orders_by_client(client_id):
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT o.order_id, o.service_id, s.title AS service_title,
                   o.order_date, o.status, o.total_amount,
                   o.is_feasibility_study, o.delivery_link, o.updated_at
            FROM orders o
            JOIN services s ON o.service_id = s.service_id
            WHERE o.client_id = ?
            ORDER BY o.order_id DESC
            """,
            (client_id,),
        ).fetchall()
    finally:
        conn.close()


def update_order_status(order_id, new_status, delivery_link=None):
    # COALESCE keeps the existing delivery_link if no new link is passed
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            UPDATE orders
            SET status = ?,
                delivery_link = COALESCE(?, delivery_link),
                updated_at = CURRENT_TIMESTAMP
            WHERE order_id = ?
            """,
            (new_status.strip().lower(), delivery_link, order_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def assign_order(order_id, admin_id):
    # Assign or reassign an order to an internal staff member
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            UPDATE orders
            SET assigned_to = ?, updated_at = CURRENT_TIMESTAMP
            WHERE order_id = ?
            """,
            (admin_id, order_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

# Payments CRUD

def add_payment(order_id, amount_paid, payment_method, payment_status, promo_id=None, transaction_ref=None):
    # Omit payment_date so SQLite applies its CURRENT_TIMESTAMP default
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO payments (order_id, promo_id, amount_paid, payment_method, payment_status, transaction_ref)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                order_id,
                promo_id,
                amount_paid,
                payment_method.strip().lower(),
                payment_status.strip().lower(),
                transaction_ref,
            ),
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_payments_by_order(order_id):
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT p.payment_id, p.order_id, p.promo_id, pr.code AS promo_code,
                   p.amount_paid, p.payment_method, p.payment_status,
                   p.transaction_ref, p.payment_date
            FROM payments p
            LEFT JOIN promo_codes pr ON p.promo_id = pr.promo_id
            WHERE p.order_id = ?
            ORDER BY p.payment_id DESC
            """,
            (order_id,),
        ).fetchall()
    finally:
        conn.close()


def get_all_payments():
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT p.payment_id, p.order_id, c.full_name AS client_name,
                   s.title AS service_title, pr.code AS promo_code,
                   p.amount_paid, p.payment_method, p.payment_status,
                   p.transaction_ref, p.payment_date
            FROM payments p
            JOIN orders o ON p.order_id = o.order_id
            JOIN clients c ON o.client_id = c.client_id
            JOIN services s ON o.service_id = s.service_id
            LEFT JOIN promo_codes pr ON p.promo_id = pr.promo_id
            ORDER BY p.payment_id DESC
            """
        ).fetchall()
    finally:
        conn.close()


def update_payment_status(payment_id, payment_status, transaction_ref=None):
    # COALESCE keeps the saved transaction_ref when updating status only
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            UPDATE payments
            SET payment_status = ?,
                transaction_ref = COALESCE(?, transaction_ref)
            WHERE payment_id = ?
            """,
            (payment_status.strip().lower(), transaction_ref, payment_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# Support Tickets CRUD

def add_support_ticket(client_id, category, issue_subject, order_id=None, assigned_to=None):
    # Omit status, resolution_note, and created_at to use schema defaults
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO support_tickets (client_id, order_id, assigned_to, category, issue_subject)
            VALUES (?, ?, ?, ?, ?)
            """,
            (client_id, order_id, assigned_to, category.strip().lower(), issue_subject.strip()),
        )
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_all_tickets(status=None, assigned_to=None):
    conditions = []
    params = []

    if status is not None:
        conditions.append("t.status = ?")
        params.append(status.strip().lower())
    if assigned_to is not None:
        conditions.append("t.assigned_to = ?")
        params.append(assigned_to)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    conn = get_connection()
    try:
        return conn.execute(
            f"""
            SELECT t.ticket_id, t.client_id, c.full_name AS client_name,
                   t.order_id, t.assigned_to, a.full_name AS assigned_staff_name,
                   t.category, t.issue_subject, t.status, t.resolution_note, t.created_at
            FROM support_tickets t
            JOIN clients c ON t.client_id = c.client_id
            LEFT JOIN admins a ON t.assigned_to = a.admin_id
            {where_clause}
            ORDER BY t.ticket_id DESC
            """,
            params,
        ).fetchall()
    finally:
        conn.close()


def get_tickets_by_client(client_id):
    conn = get_connection()
    try:
        return conn.execute(
            """
            SELECT ticket_id, order_id, category, issue_subject, status, resolution_note, created_at
            FROM support_tickets
            WHERE client_id = ?
            ORDER BY ticket_id DESC
            """,
            (client_id,),
        ).fetchall()
    finally:
        conn.close()


def assign_ticket(ticket_id, admin_id):
    conn = get_connection()
    try:
        cursor = conn.execute(
            "UPDATE support_tickets SET assigned_to = ? WHERE ticket_id = ?",
            (admin_id, ticket_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_ticket_status(ticket_id, new_status, resolution_note=None):
    # COALESCE keeps any existing resolution_note if only the status changes
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            UPDATE support_tickets
            SET status = ?,
                resolution_note = COALESCE(?, resolution_note)
            WHERE ticket_id = ?
            """,
            (new_status.strip().lower(), resolution_note, ticket_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
