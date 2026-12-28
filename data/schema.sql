-- Enable foreign key constraints and concurrent read/write mode (WAL)
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- 1. D1: Clients
CREATE TABLE IF NOT EXISTS clients (
    client_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name     TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    phone         TEXT,
    business_type TEXT,
    password_hash TEXT NOT NULL,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 2. D2: Internal Staff (Admins)
CREATE TABLE IF NOT EXISTS admins (
    admin_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name     TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('admin', 'specialist', 'support', 'manager')),
    department    TEXT NOT NULL CHECK (department IN ('management', 'design', 'marketing', 'content', 'feasibility', 'technical_support')),
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 3. D3: Services
CREATE TABLE IF NOT EXISTS services (
    service_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    title         TEXT NOT NULL,
    category      TEXT NOT NULL CHECK (category IN ('design', 'marketing', 'content', 'feasibility')),
    price         REAL NOT NULL CHECK (price >= 0),
    description   TEXT,
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 4. D4: Promo Codes
CREATE TABLE IF NOT EXISTS promo_codes (
    promo_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    code             TEXT NOT NULL UNIQUE,
    discount_percent REAL NOT NULL CHECK (discount_percent > 0 AND discount_percent <= 100),
    expiry_date      DATE,
    is_active        INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_by       INTEGER,
    created_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES admins(admin_id) ON DELETE SET NULL
);

-- 5. D5: Orders
CREATE TABLE IF NOT EXISTS orders (
    order_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id            INTEGER NOT NULL,
    service_id           INTEGER NOT NULL,
    assigned_to          INTEGER,
    order_date           DATETIME DEFAULT CURRENT_TIMESTAMP,
    status               TEXT NOT NULL DEFAULT 'pending'
                         CHECK (status IN ('pending', 'in_progress', 'delivered', 'completed', 'cancelled')),
    total_amount         REAL NOT NULL CHECK (total_amount >= 0),
    is_feasibility_study INTEGER NOT NULL DEFAULT 0 CHECK (is_feasibility_study IN (0, 1)),
    delivery_link        TEXT,
    updated_at           DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (client_id)   REFERENCES clients(client_id)   ON DELETE CASCADE,
    FOREIGN KEY (service_id)  REFERENCES services(service_id) ON DELETE RESTRICT,
    FOREIGN KEY (assigned_to) REFERENCES admins(admin_id)     ON DELETE SET NULL
);

-- 6. D6: Payments (1 : 0..1 relationship with orders)
CREATE TABLE IF NOT EXISTS payments (
    payment_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id        INTEGER NOT NULL UNIQUE,
    promo_id        INTEGER,
    amount_paid     REAL NOT NULL CHECK (amount_paid >= 0),
    payment_method  TEXT NOT NULL,
    payment_status  TEXT NOT NULL DEFAULT 'pending'
                    CHECK (payment_status IN ('pending', 'paid', 'failed', 'refunded')),
    transaction_ref TEXT,
    payment_date    DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (order_id) REFERENCES orders(order_id)      ON DELETE CASCADE,
    FOREIGN KEY (promo_id) REFERENCES promo_codes(promo_id) ON DELETE SET NULL
);

-- 7. D7: Support Tickets
CREATE TABLE IF NOT EXISTS support_tickets (
    ticket_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id       INTEGER NOT NULL,
    order_id        INTEGER,
    assigned_to     INTEGER,
    category        TEXT NOT NULL CHECK (category IN ('technical', 'service')),
    issue_subject   TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'open'
                    CHECK (status IN ('open', 'in_progress', 'resolved', 'closed')),
    resolution_note TEXT,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (client_id)   REFERENCES clients(client_id) ON DELETE CASCADE,
    FOREIGN KEY (order_id)    REFERENCES orders(order_id)   ON DELETE SET NULL,
    FOREIGN KEY (assigned_to) REFERENCES admins(admin_id)   ON DELETE SET NULL
);
