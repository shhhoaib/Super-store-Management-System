CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    description TEXT,
    icon        TEXT DEFAULT 'package',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS suppliers (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_code  TEXT UNIQUE,
    name           TEXT NOT NULL,
    contact_person TEXT,
    phone          TEXT,
    email          TEXT,
    address        TEXT,
    business_type  TEXT DEFAULT '',
    gst_number     TEXT DEFAULT '',
    notes          TEXT,
    opening_balance     REAL DEFAULT 0,
    total_purchases     REAL DEFAULT 0,
    total_payments_received REAL DEFAULT 0,
    total_payments_given    REAL DEFAULT 0,
    outstanding_balance    REAL DEFAULT 0,
    advance_balance       REAL DEFAULT 0,
    last_transaction_date DATETIME,
    last_payment_date     DATETIME,
    is_active       INTEGER DEFAULT 1,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT NOT NULL,
    category_id    INTEGER REFERENCES categories(id),
    supplier_id    INTEGER REFERENCES suppliers(id),
    barcode        TEXT UNIQUE,
    sku            TEXT UNIQUE,
    purchase_price REAL NOT NULL DEFAULT 0,
    selling_price  REAL NOT NULL DEFAULT 0,
    quantity       REAL NOT NULL DEFAULT 0,
    min_stock      REAL NOT NULL DEFAULT 5,
    unit           TEXT DEFAULT 'pcs',
    description    TEXT,
    is_active      INTEGER DEFAULT 1,
    created_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at     DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK(role IN ('admin','manager','cashier')),
    full_name     TEXT,
    phone         TEXT,
    is_active     INTEGER DEFAULT 1,
    last_login    DATETIME,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sales (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number TEXT NOT NULL UNIQUE,
    cashier_id     INTEGER REFERENCES users(id),
    customer_id    INTEGER REFERENCES customers(id),
    customer_name  TEXT DEFAULT '',
    subtotal       REAL NOT NULL DEFAULT 0,
    discount       REAL NOT NULL DEFAULT 0,
    tax_rate       REAL NOT NULL DEFAULT 0,
    tax_amount     REAL NOT NULL DEFAULT 0,
    total_amount   REAL NOT NULL DEFAULT 0,
    paid_amount    REAL NOT NULL DEFAULT 0,
    change_amount  REAL NOT NULL DEFAULT 0,
    payment_method TEXT DEFAULT 'cash',
    special_message TEXT DEFAULT '',
    notes          TEXT,
    created_at     DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sale_items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id     INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
    product_id  INTEGER NOT NULL REFERENCES products(id),
    product_name TEXT NOT NULL,
    quantity    REAL NOT NULL,
    unit_price  REAL NOT NULL,
    subtotal    REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS stock_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id      INTEGER REFERENCES products(id),
    product_name    TEXT,
    change_type     TEXT NOT NULL CHECK(change_type IN ('sale','restock','adjustment','damage','return')),
    quantity_before REAL,
    quantity_change REAL NOT NULL,
    quantity_after  REAL,
    note            TEXT,
    user_id         INTEGER REFERENCES users(id),
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS customers (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_code TEXT UNIQUE,
    name          TEXT NOT NULL,
    phone         TEXT,
    email         TEXT,
    address       TEXT,
    is_premium    INTEGER DEFAULT 0,
    discount_rate REAL DEFAULT 0,
    total_spent   REAL DEFAULT 0,
    total_visits  INTEGER DEFAULT 0,
    notes         TEXT,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS supplier_payment_recipients (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_id INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    name        TEXT NOT NULL,
    phone       TEXT,
    designation TEXT DEFAULT '',
    cnic        TEXT DEFAULT '',
    relationship TEXT DEFAULT '',
    remarks     TEXT DEFAULT '',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS supplier_ledger (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_id       INTEGER NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    transaction_date  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    transaction_type  TEXT NOT NULL CHECK(transaction_type IN (
                        'opening_balance','purchase_invoice','payment_received',
                        'payment_given','debit_adjustment','credit_adjustment'
                      )),
    reference_number  TEXT DEFAULT '',
    description       TEXT DEFAULT '',
    debit             REAL DEFAULT 0,
    credit            REAL DEFAULT 0,
    running_balance   REAL DEFAULT 0,
    recipient_id      INTEGER REFERENCES supplier_payment_recipients(id),
    created_by        INTEGER REFERENCES users(id),
    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_supplier_ledger_supplier ON supplier_ledger(supplier_id);
CREATE INDEX IF NOT EXISTS idx_supplier_ledger_date  ON supplier_ledger(transaction_date);
CREATE INDEX IF NOT EXISTS idx_supplier_ledger_type  ON supplier_ledger(transaction_type);
CREATE INDEX IF NOT EXISTS idx_supplier_payment_recipients_supplier ON supplier_payment_recipients(supplier_id);

CREATE TABLE IF NOT EXISTS audit_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER REFERENCES users(id),
    action      TEXT NOT NULL,
    entity_type TEXT,
    entity_id   INTEGER,
    details     TEXT,
    ip_address  TEXT DEFAULT 'localhost',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_products_barcode ON products(barcode);
CREATE INDEX IF NOT EXISTS idx_products_name ON products(name);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(created_at);
CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id);
