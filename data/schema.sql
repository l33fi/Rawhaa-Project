-- Rawhaa Database

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS support_tickets;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS services;
DROP TABLE IF EXISTS admins;
DROP TABLE IF EXISTS clients;

-- Clients Table
CREATE TABLE IF NOT EXISTS clients (
    client_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    phone         TEXT    NOT NULL,
    business_type TEXT,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Admins Table
CREATE TABLE IF NOT EXISTS admins (
    admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT    NOT NULL,
    role     TEXT    NOT NULL,
    email    TEXT    NOT NULL UNIQUE
);

-- Services Table
CREATE TABLE IF NOT EXISTS services (
    service_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    category    TEXT    NOT NULL,
    price       REAL    NOT NULL CHECK (price >= 0),
    description TEXT
);

-- Orders Table
CREATE TABLE IF NOT EXISTS orders (
    order_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id    INTEGER NOT NULL,
    service_id   INTEGER NOT NULL,
    order_date   TEXT    NOT NULL DEFAULT (datetime('now')),
    status       TEXT    NOT NULL DEFAULT 'Pending'
                         CHECK (status IN ('Pending', 'In Progress', 'Completed', 'Cancelled')),
    total_amount REAL    NOT NULL CHECK (total_amount >= 0),
    FOREIGN KEY (client_id)  REFERENCES clients(client_id)   ON DELETE CASCADE,
    FOREIGN KEY (service_id) REFERENCES services(service_id) ON DELETE RESTRICT
);

-- Payments Table
CREATE TABLE IF NOT EXISTS payments (
    payment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id     INTEGER NOT NULL UNIQUE, 
    amount       REAL    NOT NULL CHECK (amount >= 0),
    promo_code   TEXT,
    payment_date TEXT    NOT NULL DEFAULT (datetime('now')),
    status       TEXT    NOT NULL DEFAULT 'Paid'
                         CHECK (status IN ('Pending', 'Paid', 'Refunded', 'Failed')),
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE
);

-- Support Tickets Table
CREATE TABLE IF NOT EXISTS support_tickets (
    ticket_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id         INTEGER NOT NULL,
    admin_id          INTEGER, 
    issue_description TEXT    NOT NULL,
    status            TEXT    NOT NULL DEFAULT 'Open'
                              CHECK (status IN ('Open', 'In Progress', 'Resolved', 'Closed')),
    created_at        TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (client_id) REFERENCES clients(client_id) ON DELETE CASCADE,
    FOREIGN KEY (admin_id)  REFERENCES admins(admin_id)   ON DELETE SET NULL
);
