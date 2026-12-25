-- Rawhaa Seed Data

PRAGMA foreign_keys = ON;

-- Clients Seeds
INSERT OR IGNORE INTO clients (name, email, phone, business_type) VALUES
    ('Lina Ahmed',     'lina.ahmed@example.com', '+966500000001', 'Boutique Store'),
    ('Dareen Al-Oufi',   'd.O123@example.com',    '+966500000002', 'Game Development Studio'),
    ('Osama Hussain',  'os.hu123@example.com',   '+966500000003', 'Book Store'),
    ('Adam Noor',      'a.noor@example.com',     '+966500000004', 'Fitness Studio');

-- Clients Seeds
INSERT OR IGNORE INTO admins (name, role, email) VALUES
    ('Sama Safarji',   'Lead Admin',         'sama.admin@rawhaa.example.com'),
    ('Khalid Mansour', 'Support Specialist', 'khalid.support@rawhaa.example.com');

-- Services Seeds
INSERT OR IGNORE INTO services (title, category, price, description) VALUES
    ('Brand Identity Package',   'Branding',    1200.00, 'Logo design, color palette, and brand guidelines.'),
    ('SQLite Database Setup',    'Development', 1500.00, 'Relational schema design, ERD, and local DB setup.'),
    ('Python Automation Script', 'Development',  850.00, 'Custom script for data handling and reporting.'),
    ('Social Media Kit',         'Design',       600.00, 'Canva templates for Instagram and LinkedIn.');

-- Orders Seeds
INSERT OR IGNORE INTO orders (client_id, service_id, status, total_amount) VALUES
    (1, 1, 'Completed',   1200.00),
    (2, 2, 'In Progress', 1500.00),
    (3, 4, 'Pending',      600.00),
    (4, 3, 'Completed',    850.00);

-- Payments Seeds
INSERT OR IGNORE INTO payments (order_id, amount, promo_code, status) VALUES
    (1, 1200.00, NULL,    'Paid'),
    (2, 1350.00, 'RAW10', 'Paid'),
    (3,  600.00, NULL,    'Pending'),
    (4,  850.00, NULL,    'Paid');

-- Support Tickets
INSERT OR IGNORE INTO support_tickets (client_id, admin_id, issue_description, status) VALUES
    (1, 1,    'Need the circular PNG version of the logo.',            'Resolved'),
    (2, 2,    'Question about adding a new column to the orders table.', 'In Progress'),
    (3, NULL, 'Requesting invoice copy for the pending order.',         'Open');
