# SUPERSTORE MANAGEMENT & BILLING SYSTEM
## Software Architecture Document (SAD)
**Version:** 1.0.0  
**Date:** 2025-05-20  en
**Target Stack:** Python 3.11+ · CustomTkinter · SQLite3 · Offline Desktop App

---

## TABLE OF CONTENTS

1. [Executive Summary](#1-executive-summary)
2. [System Overview](#2-system-overview)
3. [Architectural Principles](#3-architectural-principles)
4. [Technology Stack](#4-technology-stack)
5. [Project Structure](#5-project-structure)
6. [Database Design](#6-database-design)
7. [Layer Architecture](#7-layer-architecture)
8. [Module Specifications & AI Agent Prompts](#8-module-specifications--ai-agent-prompts)
   - 8.1 Entry Point
   - 8.2 Database Layer
   - 8.3 Authentication
   - 8.4 Product Manager
   - 8.5 Category Manager
   - 8.6 Billing / POS Engine
   - 8.7 Inventory Manager
   - 8.8 Report Manager
   - 8.9 Supplier Manager
   - 8.10 User Manager
   - 8.11 UI — Login Screen
   - 8.12 UI — Dashboard
   - 8.13 UI — Product Screen
   - 8.14 UI — Category Screen
   - 8.15 UI — Billing Screen (POS)
   - 8.16 UI — Inventory Screen
   - 8.17 UI — Reports Screen
   - 8.18 UI — Supplier Screen
   - 8.19 UI — User Management Screen
   - 8.20 UI — Settings Screen
   - 8.21 PDF Generator
   - 8.22 Barcode Scanner
   - 8.23 Theme Manager
   - 8.24 Config Manager
   - 8.25 Logger / Audit Trail
9. [Security Design](#9-security-design)
10. [Error Handling Strategy](#10-error-handling-strategy)
11. [Performance Guidelines](#11-performance-guidelines)
12. [Testing Strategy](#12-testing-strategy)
13. [Deployment & Packaging](#13-deployment--packaging)
14. [Dependencies & requirements.txt](#14-dependencies--requirementstxt)
15. [Development Roadmap](#15-development-roadmap)

---

## 1. EXECUTIVE SUMMARY

This document defines the complete software architecture for a **fully offline Python desktop application** that manages a superstore's products, inventory, billing, and reporting. The system is designed for small-to-medium retail stores (supermarkets, trader stores, grocery shops) and must run without internet connectivity.

**Core Capabilities:**
- Multi-category product management (Trader, Grocery, Dairy, Beverages, Household, Electronics)
- Point-of-sale (POS) billing with receipt printing and PDF export
- Real-time inventory tracking with low-stock alerts
- Sales analytics with charts and CSV/PDF export
- Role-based access control (Admin, Manager, Cashier)
- Supplier and vendor management
- Audit logging for all critical operations

---

## 2. SYSTEM OVERVIEW

```
┌─────────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER (UI)                       │
│  Login → Dashboard → Products / Categories / Billing / Reports  │
├─────────────────────────────────────────────────────────────────┤
│                   BUSINESS LOGIC LAYER                           │
│  AuthManager · ProductManager · BillingManager · ReportManager  │
├─────────────────────────────────────────────────────────────────┤
│                     DATA ACCESS LAYER                            │
│           DatabaseManager · Models · Query Helpers               │
├─────────────────────────────────────────────────────────────────┤
│                     PERSISTENCE LAYER                            │
│              SQLite3 Database (superstore.db)                    │
├─────────────────────────────────────────────────────────────────┤
│                      UTILITY LAYER                               │
│   PDFGenerator · BarcodeScanner · ThemeManager · Logger         │
└─────────────────────────────────────────────────────────────────┘
```

**Architectural Pattern:** Layered Architecture (n-tier) with MVC separation inside the UI layer.

---

## 3. ARCHITECTURAL PRINCIPLES

| Principle | Implementation |
|-----------|---------------|
| **Single Responsibility** | Each class/module has one reason to change |
| **Dependency Injection** | Managers receive DatabaseManager via constructor |
| **Offline-First** | All data stored locally in SQLite; zero network calls |
| **Separation of Concerns** | UI never touches SQL directly |
| **DRY (Don't Repeat Yourself)** | Shared base classes for UI screens and managers |
| **Fail-Safe Defaults** | All DB operations wrapped in try/except with rollback |
| **Auditability** | Every data mutation is logged with user + timestamp |
| **Extensibility** | New product categories and report types can be added without core changes |

---

## 4. TECHNOLOGY STACK

| Component | Technology | Version | Reason |
|-----------|-----------|---------|--------|
| Language | Python | 3.11+ | Stable, rich ecosystem |
| UI Framework | CustomTkinter | 5.2+ | Modern dark/light UI, pure Python |
| Charts | Matplotlib | 3.8+ | Embedded charts in Tkinter |
| Database | SQLite3 | Built-in | Offline, zero-config, file-based |
| PDF Generation | ReportLab | 4.0+ | Receipts and reports |
| Barcode | pyzbar + opencv | Latest | USB/webcam barcode scanning |
| Date Picker | tkcalendar | 1.6+ | Native-looking date selection |
| Packaging | PyInstaller | 6.0+ | Single .exe distribution |
| Icons | Pillow (PIL) | 10.0+ | Image processing for UI assets |

---

## 5. PROJECT STRUCTURE

```
superstore/
│
├── main.py                          # App entry point & window bootstrap
├── requirements.txt                 # All dependencies pinned
├── settings.json                    # Runtime config (theme, store info, tax rate)
├── superstore.db                    # SQLite database (auto-created on first run)
│
├── database/
│   ├── __init__.py
│   ├── db_manager.py                # Connection, CRUD helpers, transaction mgmt
│   └── schema.sql                   # Full DDL — all CREATE TABLE statements
│
├── managers/                        # Business logic layer (no UI imports)
│   ├── __init__.py
│   ├── auth_manager.py              # Login, logout, session, role permissions
│   ├── product_manager.py           # Product CRUD + stock mutation
│   ├── category_manager.py          # Category CRUD
│   ├── billing_manager.py           # Cart, invoice, payment processing
│   ├── inventory_manager.py         # Stock status, stock log, bulk ops
│   ├── report_manager.py            # Analytics queries and data export
│   ├── supplier_manager.py          # Supplier/vendor CRUD
│   └── user_manager.py              # User CRUD (admin only)
│
├── ui/                              # Presentation layer
│   ├── __init__.py
│   ├── base_screen.py               # Abstract base class for all screens
│   ├── login_screen.py              # Authentication UI
│   ├── dashboard.py                 # KPI cards + charts home screen
│   ├── product_screen.py            # Product list, add/edit/delete modal
│   ├── category_screen.py           # Category grid with product sub-view
│   ├── billing_screen.py            # POS / cart / payment UI
│   ├── inventory_screen.py          # Stock view + adjustment UI
│   ├── reports_screen.py            # Charts + export UI
│   ├── supplier_screen.py           # Supplier list + form
│   ├── user_screen.py               # User management (admin only)
│   └── settings_screen.py           # Store config, theme, backup
│
├── utils/                           # Utility / cross-cutting concerns
│   ├── __init__.py
│   ├── pdf_generator.py             # ReportLab receipts and reports
│   ├── barcode_scanner.py           # pyzbar barcode decoding
│   ├── theme_manager.py             # Color palette, widget styling
│   ├── config_manager.py            # Read/write settings.json
│   └── logger.py                    # File + DB audit logger
│
└── assets/
    ├── logo.png                     # Store logo
    ├── icons/                       # PNG icons for sidebar navigation
    └── fonts/                       # Optional custom fonts
```

---

## 6. DATABASE DESIGN

### Entity-Relationship Summary

```
categories ──< products >── suppliers
               products ──< sale_items >── sales
               sales >── users (cashier_id)
               products ──< stock_log
               users (user_manager)
```

### Table Definitions

```sql
-- Categories: Trader, Grocery, Dairy, Beverages, Household, Electronics
CREATE TABLE IF NOT EXISTS categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    description TEXT,
    icon        TEXT DEFAULT 'package',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Suppliers / Vendors
CREATE TABLE IF NOT EXISTS suppliers (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT NOT NULL,
    contact_person TEXT,
    phone          TEXT,
    email          TEXT,
    address        TEXT,
    notes          TEXT,
    created_at     DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Products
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

-- Users (staff accounts)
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

-- Sales / Invoices
CREATE TABLE IF NOT EXISTS sales (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_number TEXT NOT NULL UNIQUE,
    cashier_id     INTEGER REFERENCES users(id),
    subtotal       REAL NOT NULL DEFAULT 0,
    discount       REAL NOT NULL DEFAULT 0,
    tax_rate       REAL NOT NULL DEFAULT 0,
    tax_amount     REAL NOT NULL DEFAULT 0,
    total_amount   REAL NOT NULL DEFAULT 0,
    paid_amount    REAL NOT NULL DEFAULT 0,
    change_amount  REAL NOT NULL DEFAULT 0,
    payment_method TEXT DEFAULT 'cash',
    notes          TEXT,
    created_at     DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Sale Line Items
CREATE TABLE IF NOT EXISTS sale_items (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id     INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
    product_id  INTEGER NOT NULL REFERENCES products(id),
    product_name TEXT NOT NULL,
    quantity    REAL NOT NULL,
    unit_price  REAL NOT NULL,
    subtotal    REAL NOT NULL
);

-- Stock Movement Log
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

-- Application Audit Log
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
```

### Seed Data (Auto-inserted on First Run)
- 6 default categories: Trader, Grocery, Dairy, Beverages, Household, Electronics
- 1 default admin user: username=`admin`, password=`admin123`

---

## 7. LAYER ARCHITECTURE

### UI Layer Rules
- All screens extend `BaseScreen(ctk.CTkFrame)`
- Screens receive manager instances via constructor — never import managers directly
- Screens NEVER execute SQL queries
- All user-facing errors shown via `messagebox` or inline label widgets
- Each screen has a `refresh()` method called after data mutations

### Business Logic Layer Rules
- Managers receive `DatabaseManager` via constructor
- Managers NEVER import tkinter or any UI module
- Managers return plain dicts or lists of dicts — never ORM objects
- All mutating operations (insert/update/delete) also write to `audit_log`
- Validation happens inside managers, not in UI code

### Data Layer Rules
- `DatabaseManager` is a singleton instantiated once in `main.py`
- All queries parameterized (never string-formatted SQL)
- All mutations inside transactions with rollback on exception
- Schema migration handled via `ALTER TABLE` version checks on startup

---

## 8. MODULE SPECIFICATIONS & AI AGENT PROMPTS

> **HOW TO USE THESE PROMPTS:**  
> Copy each prompt below into your AI coding agent (Claude, GPT-4, Cursor, etc.).  
> Each prompt is self-contained and produces one complete, runnable Python file.  
> Run prompts in order — later prompts depend on earlier ones.  
> Replace `[STORE_NAME]` with your actual store name throughout.

---

### 8.1 — `main.py` — Entry Point

**Prompt for AI Agent:**
```
Create main.py for a Python offline superstore management desktop application.

Requirements:
- Use CustomTkinter (ctk) version 5.2+
- Create class App(ctk.CTk) with window title "[STORE_NAME] Management System"
- Window size: 1280x800, minimum size 1024x720, centered on screen
- On startup: instantiate DatabaseManager (from database/db_manager.py), run db.initialize() to create tables and seed data
- Instantiate all managers: AuthManager, ProductManager, CategoryManager, BillingManager, InventoryManager, ReportManager, SupplierManager, UserManager — pass db instance to each
- Instantiate ConfigManager and ThemeManager; apply saved theme from settings.json
- Show LoginScreen first; pass on_login_success callback
- After login success: show main layout with left sidebar + content area
- Left sidebar (200px wide, dark bg): store logo at top, navigation buttons for Dashboard, Products, Categories, Inventory, Billing/POS, Reports, Suppliers, Users, Settings — each with a Pillow icon; active screen highlighted
- Content area: right side, fills remaining space; swap frames when nav button clicked
- Implement switch_screen(screen_name) method
- Bottom status bar: show logged-in user name, role, current date/time (updated every second), app version
- Handle window close event: ask confirmation, then destroy
- Add global exception handler that logs uncaught exceptions via Logger

Imports needed: customtkinter, tkinter.messagebox, pathlib, sys, datetime
All manager and utility imports from local modules.
```

---

### 8.2 — `database/db_manager.py` — Database Manager

**Prompt for AI Agent:**
```
Create database/db_manager.py for a superstore management Python app.

Requirements:
- Class DatabaseManager with __init__(self, db_path="superstore.db")
- self.conn = sqlite3.connect(db_path, check_same_thread=False)
- Enable WAL mode: self.conn.execute("PRAGMA journal_mode=WAL")
- Enable foreign keys: self.conn.execute("PRAGMA foreign_keys=ON")
- Method initialize(): run all CREATE TABLE IF NOT EXISTS statements for these tables: categories, suppliers, products, users, sales, sale_items, stock_log, audit_log (use schema from the database design section)
- After creating tables, call _seed_defaults()
- Method _seed_defaults(): INSERT OR IGNORE into categories: Trader, Grocery, Dairy, Beverages, Household, Electronics with descriptions. INSERT OR IGNORE default admin user with username='admin', password=sha256('admin123'), role='admin', full_name='System Admin'
- Method execute_query(sql, params=()) -> None: executes INSERT/UPDATE/DELETE with commit; raises on error with rollback
- Method fetch_one(sql, params=()) -> dict | None: returns single row as dict
- Method fetch_all(sql, params=()) -> list[dict]: returns all rows as list of dicts
- Method insert(sql, params=()) -> int: executes INSERT, returns lastrowid
- Method execute_many(sql, data: list) -> None: for bulk inserts
- Method close(): close connection
- Row factory: set conn.row_factory = sqlite3.Row so columns accessible by name
- All methods have try/except with logging; mutations rollback on exception

Use only standard library: sqlite3, hashlib, logging, pathlib.
```

---

### 8.3 — `managers/auth_manager.py` — Authentication Manager

**Prompt for AI Agent:**
```
Create managers/auth_manager.py for a Python superstore app.

Class AuthManager(db: DatabaseManager):

PERMISSIONS dict defining what each role can do:
  admin: all actions
  manager: view/add/edit products, categories, inventory, view reports, manage suppliers
  cashier: billing only + view products

Methods:
- _hash_password(password: str) -> str: return hashlib.sha256(password.encode()).hexdigest()
- login(username: str, password: str) -> dict | None:
    query users table, compare hash, check is_active=1
    if valid: store self._current_user = user_dict, update last_login timestamp, return user_dict
    else: return None
- logout(): set self._current_user = None
- get_current_user() -> dict | None: return self._current_user
- is_logged_in() -> bool
- has_permission(action: str) -> bool: check if current user's role has the action in PERMISSIONS
- require_permission(action: str): raise PermissionError if not has_permission(action)

PERMISSIONS example:
  'view_products', 'add_product', 'edit_product', 'delete_product',
  'view_billing', 'process_sale', 'view_reports', 'export_reports',
  'manage_users', 'manage_suppliers', 'manage_categories',
  'view_inventory', 'adjust_stock', 'view_settings', 'edit_settings'

Import: hashlib, datetime, from database.db_manager import DatabaseManager
```

---

### 8.4 — `managers/product_manager.py` — Product Manager

**Prompt for AI Agent:**
```
Create managers/product_manager.py for a Python superstore app.

Class ProductManager(db: DatabaseManager):

Methods:
- get_all_products(category_id=None, active_only=True) -> list[dict]:
    JOIN with categories and suppliers, return name, category_name, supplier_name, all product fields
- get_product_by_id(product_id: int) -> dict | None
- get_product_by_barcode(barcode: str) -> dict | None
- search_products(query: str, category_id=None) -> list[dict]:
    search by name LIKE or barcode exact match
- add_product(name, category_id, selling_price, purchase_price, quantity, min_stock, unit='pcs', barcode=None, sku=None, supplier_id=None, description=None) -> int:
    validate: name not empty, selling_price > 0, purchase_price >= 0, quantity >= 0
    insert into products, log to stock_log with change_type='restock'
    return new product id
- update_product(product_id: int, **fields) -> bool:
    validate fields, build dynamic UPDATE SET clause safely
    update updated_at = CURRENT_TIMESTAMP
    return True on success
- delete_product(product_id: int) -> bool:
    soft delete: set is_active=0, do NOT hard delete (preserve sale history)
- update_stock(product_id: int, quantity_change: float, change_type: str, note: str = '', user_id: int = None) -> bool:
    UPDATE products SET quantity = quantity + quantity_change
    INSERT into stock_log
    raise ValueError if resulting quantity < 0 (prevent negative stock)
- get_low_stock_products() -> list[dict]:
    WHERE quantity <= min_stock AND is_active=1
- get_products_count_by_category() -> list[dict]:
    GROUP BY category_id, return category_name, count, total_value

Validation raises ValueError with descriptive messages.
Import: from database.db_manager import DatabaseManager; datetime
```

---

### 8.5 — `managers/category_manager.py` — Category Manager

**Prompt for AI Agent:**
```
Create managers/category_manager.py for a Python superstore app.

Class CategoryManager(db: DatabaseManager):

Methods:
- get_all_categories() -> list[dict]: return all categories with product_count via subquery
- get_category_by_id(category_id: int) -> dict | None
- add_category(name: str, description: str = '', icon: str = 'package') -> int:
    validate name not empty and unique, INSERT, return new id
- update_category(category_id: int, name: str = None, description: str = None, icon: str = None) -> bool
- delete_category(category_id: int) -> bool:
    check if any active products use this category; if yes raise ValueError('Category has products')
    else DELETE
- get_products_in_category(category_id: int) -> list[dict]:
    return all active products in category with full fields
- get_category_sales_summary(days: int = 30) -> list[dict]:
    JOIN categories > products > sale_items > sales
    return category_name, total_quantity_sold, total_revenue for last N days
```

---

### 8.6 — `managers/billing_manager.py` — Billing / POS Engine

**Prompt for AI Agent:**
```
Create managers/billing_manager.py for a Python superstore app. This is the most critical module.

Class BillingManager(db: DatabaseManager, product_manager: ProductManager):

STATE: self._cart = []  # list of cart item dicts
      self._discount = 0.0  # flat discount amount
      self._tax_rate = 0.0  # percentage e.g. 0.17 for 17%

Cart item dict structure:
  {product_id, name, barcode, quantity, unit_price, subtotal, max_stock, unit}

Methods:
- add_to_cart(product_id: int, quantity: float = 1.0) -> dict:
    fetch product, check quantity > 0 and <= available stock
    if product already in cart, increase quantity (up to stock limit)
    recalculate subtotal
    return updated cart item
- remove_from_cart(product_id: int) -> bool
- update_cart_quantity(product_id: int, new_qty: float) -> bool:
    validate 0 < new_qty <= available stock
    update quantity and subtotal
- clear_cart() -> None
- get_cart() -> list[dict]: return copy of cart
- get_cart_count() -> int: total number of items
- get_subtotal() -> float: sum of all item subtotals
- set_discount(amount: float) -> None: validate 0 <= amount <= subtotal
- set_tax_rate(rate: float) -> None: validate 0 <= rate <= 1
- get_tax_amount() -> float: (subtotal - discount) * tax_rate
- get_total() -> float: subtotal - discount + tax_amount
- get_change(paid_amount: float) -> float: paid_amount - get_total()
- _generate_invoice_number() -> str:
    format: INV-YYYYMMDD-XXXX where XXXX is zero-padded count of today's sales + 1
- process_sale(cashier_id: int, payment_method: str, paid_amount: float) -> dict:
    ATOMIC TRANSACTION:
    1. validate cart not empty, paid_amount >= get_total()
    2. generate invoice number
    3. INSERT into sales table
    4. for each cart item: INSERT into sale_items, call product_manager.update_stock(product_id, -quantity, 'sale')
    5. commit transaction (rollback everything on any error)
    6. clear_cart()
    7. return invoice_dict with all details for receipt
- get_invoice(invoice_number: str) -> dict:
    fetch sale + all sale_items for display/reprint
- get_todays_sales_count() -> int

CRITICAL: process_sale must be fully atomic. Use a single db transaction.
```

---

### 8.7 — `managers/inventory_manager.py` — Inventory Manager

**Prompt for AI Agent:**
```
Create managers/inventory_manager.py for a Python superstore app.

Class InventoryManager(db: DatabaseManager, product_manager: ProductManager):

Methods:
- get_stock_status() -> list[dict]:
    return all active products with fields: id, name, category_name, quantity, min_stock, unit, status
    status logic: 'OUT' if quantity==0, 'LOW' if 0 < quantity <= min_stock, 'OK' otherwise
- get_stock_summary() -> dict:
    return {total_products, out_of_stock, low_stock, ok_stock, total_inventory_value (purchase), total_retail_value (selling)}
- add_stock(product_id: int, quantity: float, note: str = '', user_id: int = None) -> bool:
    validate quantity > 0
    call product_manager.update_stock(product_id, +quantity, 'restock', note, user_id)
- adjust_stock(product_id: int, new_quantity: float, reason: str, user_id: int = None) -> bool:
    calculate difference from current quantity
    call update_stock with change_type='adjustment'
- get_stock_log(product_id: int = None, days: int = 30, change_type: str = None) -> list[dict]:
    filter by product_id and/or days and/or change_type
    JOIN with products and users tables
    ORDER BY created_at DESC
- bulk_price_update(category_id: int, percent_change: float, price_type: str = 'selling') -> int:
    UPDATE selling_price or purchase_price for all active products in category
    price_type in ('selling', 'purchase', 'both')
    return count of updated products
- get_inventory_value_by_category() -> list[dict]:
    GROUP BY category: category_name, product_count, total_purchase_value, total_selling_value, potential_profit
```

---

### 8.8 — `managers/report_manager.py` — Report Manager

**Prompt for AI Agent:**
```
Create managers/report_manager.py for a Python superstore app.

Class ReportManager(db: DatabaseManager):

Methods:
- get_daily_sales(date: str = None) -> dict:
    date format YYYY-MM-DD, default today
    return {date, total_sales_count, total_revenue, total_discount, total_tax, net_revenue, items_sold}
- get_sales_by_range(start_date: str, end_date: str) -> list[dict]:
    return one row per day: {date, sales_count, revenue, discount, tax}
- get_top_products(limit: int = 10, start_date: str = None, end_date: str = None) -> list[dict]:
    JOIN sale_items with products
    return {product_name, category, total_quantity, total_revenue} ORDER BY total_revenue DESC
- get_sales_by_category(start_date: str = None, end_date: str = None) -> list[dict]:
    return {category_name, total_revenue, quantity_sold, sale_count}
- get_revenue_summary(start_date: str = None, end_date: str = None) -> dict:
    return {total_revenue, total_cost (purchase_price * qty_sold), gross_profit, total_tax, total_discount}
- get_hourly_sales(date: str = None) -> list[dict]:
    GROUP BY hour: return {hour (0-23), sale_count, revenue}
- get_cashier_performance(start_date: str, end_date: str) -> list[dict]:
    return {cashier_name, sale_count, total_revenue}
- export_to_csv(data: list[dict], filepath: str) -> bool:
    write list of dicts to CSV using csv.DictWriter, return True on success
- get_payment_methods_summary(start_date: str = None, end_date: str = None) -> list[dict]:
    GROUP BY payment_method: count, total_amount

All date params default to current month if None.
Use parameterized strftime in SQLite for date grouping.
```

---

### 8.9 — `managers/supplier_manager.py` — Supplier Manager

**Prompt for AI Agent:**
```
Create managers/supplier_manager.py for a Python superstore app.

Class SupplierManager(db: DatabaseManager):

Methods:
- get_all_suppliers() -> list[dict]:
    return all suppliers with product_count via subquery
- get_supplier_by_id(supplier_id: int) -> dict | None
- search_suppliers(query: str) -> list[dict]: search name, contact_person, phone
- add_supplier(name, contact_person='', phone='', email='', address='', notes='') -> int:
    validate name not empty
    return new id
- update_supplier(supplier_id: int, **fields) -> bool
- delete_supplier(supplier_id: int) -> bool:
    if supplier has products: SET products.supplier_id = NULL (do not block deletion)
    then DELETE supplier
- get_supplier_products(supplier_id: int) -> list[dict]:
    return all active products for this supplier
- get_supplier_purchase_summary(supplier_id: int) -> dict:
    return {product_count, total_stock_value (purchase price * qty)}
```

---

### 8.10 — `managers/user_manager.py` — User Manager

**Prompt for AI Agent:**
```
Create managers/user_manager.py for a Python superstore app.

Class UserManager(db: DatabaseManager):

Methods:
- get_all_users() -> list[dict]: return all users (exclude password_hash field)
- get_user_by_id(user_id: int) -> dict | None (no password_hash)
- get_user_by_username(username: str) -> dict | None
- add_user(username, password, role, full_name='', phone='') -> int:
    validate username unique, password length >= 6
    hash password with sha256
    return new user id
- update_user(user_id: int, full_name=None, phone=None, role=None, is_active=None) -> bool:
    NOTE: password update is separate method
- change_password(user_id: int, new_password: str) -> bool:
    validate length >= 6, hash and update
- deactivate_user(user_id: int) -> bool: set is_active=0
- activate_user(user_id: int) -> bool: set is_active=1
- delete_user(user_id: int) -> bool:
    prevent deletion of last admin account
    hard delete only if user has no sales history, else deactivate
- get_user_sales_stats(user_id: int) -> dict:
    return {total_sales, total_revenue, last_sale_date}

ROLES: 'admin', 'manager', 'cashier'
Import: hashlib
```

---

### 8.11 — `ui/base_screen.py` + `ui/login_screen.py`

**Prompt for AI Agent:**
```
Create ui/base_screen.py and ui/login_screen.py for a Python CustomTkinter superstore app.

FILE 1 — ui/base_screen.py:
Abstract base class BaseScreen(ctk.CTkFrame):
  __init__(self, parent, managers: dict, **kwargs)
  self.managers = managers  # dict with keys: auth, product, category, billing, inventory, report, supplier, user
  Abstract method: refresh() — called by parent to reload data
  Helper: show_error(message), show_success(message), show_confirm(message) -> bool
  Helper: format_currency(amount) -> str  e.g. "Rs. 1,250.00"
  Helper: format_date(dt) -> str  e.g. "20 May 2025"

FILE 2 — ui/login_screen.py:
Class LoginScreen(ctk.CTkFrame):
  __init__(self, parent, auth_manager, on_success_callback, config_manager)
  Layout: centered card (400x480px) on dark gradient-style background
  Card contents top-to-bottom:
    - Store logo (logo.png from assets/) or fallback text logo
    - Store name in large bold font (from config)
    - "Welcome Back" subtitle in muted color
    - Username CTkEntry with placeholder "Username"
    - Password CTkEntry with show="*", placeholder "Password"
    - Error label (red, hidden by default)
    - "Login" CTkButton full width in accent color
    - App version text at bottom
  Behavior:
    - Bind <Return> on both entries to trigger login
    - On login click: call auth_manager.login(username, password)
    - If success: call on_success_callback(user_dict)
    - If fail: show_error("Invalid username or password"), clear password, focus username
    - Animate: fade in card on load using ctk after() loop adjusting alpha/position
    - Show loading state on Login button while processing

Style: dark theme, accent color #2D9CDB, rounded card with subtle border
```

---

### 8.12 — `ui/dashboard.py` — Dashboard

**Prompt for AI Agent:**
```
Create ui/dashboard.py for a Python CustomTkinter superstore app.

Class DashboardScreen(BaseScreen):
  refresh() loads fresh data from report_manager and product_manager

LAYOUT (top to bottom):
1. Header row: "Dashboard" title + "Refresh" button + current date

2. KPI CARDS ROW (4 cards side by side, equal width):
   Each card: colored left border, large number, metric name, small icon
   - "Today's Sales" → report_manager.get_daily_sales()['total_revenue'] → green
   - "Transactions" → today's sale count → blue
   - "Low Stock Items" → len(product_manager.get_low_stock_products()) → amber/orange
   - "Total Products" → product_manager count → purple
   Use CTkFrame for each card; colored border via configure(border_color=..., border_width=3)

3. CHARTS ROW (two charts side by side):
   Left (60%): Bar chart — last 7 days sales using matplotlib embedded via FigureCanvasTkAgg
     - X axis: date labels Mon/Tue etc, Y axis: revenue
     - Match app dark/light theme colors
   Right (40%): Donut/pie chart — sales by category (top 5 + Other)
     - Use accent palette colors

4. BOTTOM ROW (two panels side by side):
   Left: "Low Stock Alerts" scrollable list
     - Each row: product name + current stock in red + reorder button
     - If empty: green checkmark + "All stock levels OK"
   Right: "Quick Actions" buttons
     - "New Sale" (green), "Add Product" (blue), "View Reports" (purple)
     - Each button calls parent.switch_screen(screen_name)

5. Auto-refresh every 60 seconds using ctk.after(60000, self.refresh)

Use matplotlib with dark background (#1a1a2e) and white text for dark mode.
Match chart colors to KPI card accent colors.
```

---

### 8.13 — `ui/product_screen.py` — Product Manager UI

**Prompt for AI Agent:**
```
Create ui/product_screen.py for a Python CustomTkinter superstore app.

Class ProductScreen(BaseScreen):

LAYOUT:
1. Toolbar row:
   - Search CTkEntry (live search as user types, bind <KeyRelease>)
   - Category filter CTkOptionMenu populated from category_manager.get_all_categories()
   - "Add Product" CTkButton (accent color)
   - "Export CSV" CTkButton

2. Stats bar: total products count, low stock count

3. Main table: ttk.Treeview (fill remaining height)
   Columns: ID | Name | Category | Barcode | Buy Price | Sell Price | Stock | Unit | Supplier | Status
   - Alternating row colors (#1e1e2e, #2a2a3e for dark mode)
   - Status column: colored badge text (OK=green, LOW=amber, OUT=red)
   - Sortable columns on header click (toggle asc/desc)
   - Scrollbar on right
   - Double-click row: open edit dialog
   - Right-click row: context menu (Edit, Delete, View Stock Log, Add Stock)

4. PRODUCT FORM DIALOG (CTkToplevel):
   Opens for both Add and Edit
   Fields in two-column grid:
     Name*, Category* (dropdown), Barcode, SKU
     Purchase Price*, Selling Price*, Quantity*, Min Stock*
     Unit (dropdown: pcs/kg/g/L/mL/box/dozen), Supplier (dropdown)
     Description (multiline)
   Validation: * = required, prices > 0, quantity >= 0
   Inline error messages in red below each invalid field
   Save/Cancel buttons
   On Save: call product_manager.add_product() or update_product(), call refresh()

5. DELETE CONFIRMATION: messagebox with product name
   Soft delete (is_active=0), keep in DB

Implement _load_products(), _apply_filters(), _populate_table(products: list)
```

---

### 8.14 — `ui/category_screen.py` — Category Screen

**Prompt for AI Agent:**
```
Create ui/category_screen.py for a Python CustomTkinter superstore app.

Class CategoryScreen(BaseScreen):

LAYOUT (two-panel):
LEFT PANEL (280px wide):
  - "Categories" header + "Add Category" button
  - Scrollable list of category cards:
    Each card: category icon (emoji or PNG), category name bold, product count badge, total value small text
    Cards: Trader 🏪, Grocery 🛒, Dairy 🥛, Beverages 🥤, Household 🏠, Electronics ⚡
    Clicking card: highlights it and loads products in right panel
    Selected card has accent color border

RIGHT PANEL (fills remaining):
  - Header: selected category name + product count + "Add Product to Category" button
  - Search bar for filtering products in this category
  - Product table: Name | Price | Stock | Status | Actions
  - Each row has quick Edit (pencil icon button) and stock adjust (+ button)
  - Summary footer: total inventory value for category

CATEGORY FORM (CTkToplevel):
  - Name, Description, Icon selection (emoji buttons grid)
  - Save/Cancel

BEHAVIORS:
  - On startup: select first category automatically
  - refresh() reloads both panels
  - "Add Product to Category" pre-fills category in product form dialog
  - Stock warning: if category has > 3 low stock items, show amber badge on category card
```

---

### 8.15 — `ui/billing_screen.py` — POS / Billing UI

**Prompt for AI Agent:**
```
Create ui/billing_screen.py for a Python CustomTkinter superstore app.

This is the most-used screen. Design it for speed and efficiency.

Class BillingScreen(BaseScreen):

LAYOUT (two-column, side by side):

LEFT COLUMN (60% width) — Product Search & Selection:
  - Barcode/Search CTkEntry at top (large, prominent, auto-focused)
    Bind <Return>: if barcode exact match found → add to cart directly
    Otherwise: filter product grid in real-time
  - Category filter tabs (horizontal scrollable pill buttons)
  - Product GRID (scrollable, 3-4 columns):
    Each product card (150px wide): product name, category badge, selling price large
    Stock indicator dot (green/amber/red), "Add" button
    Out of stock products: grayed out, unclickable

RIGHT COLUMN (40% width) — Cart & Payment:
  1. Cart header: item count badge
  2. Cart table (ttk.Treeview, fills ~50% height):
     Columns: Item | Qty | Price | Subtotal | (Remove button)
     Qty column: editable spinbox inline (click to edit)
  3. Order Summary section:
     Subtotal: right-aligned
     Discount: CTkEntry + "Rs." label (flat discount entry)
     Tax: display only (calculated)
     ─────────────────────
     TOTAL: large bold text in accent color
  4. Payment Method: CTkSegmentedButton [Cash] [Card] [Mobile]
  5. Paid Amount: large CTkEntry
  6. Change: calculated in real-time, shown in green
  7. "PROCESS SALE" button: full width, large, green color
  8. "Clear Cart" button: small, red text

RECEIPT DIALOG (after successful sale):
  CTkToplevel 400x600: formatted receipt preview
  Store name/address, invoice number, date/time
  Items table, totals, payment info, thank-you message
  "Print" button (open in default printer via os.startfile or subprocess)
  "Save PDF" button (call pdf_generator.generate_receipt)
  "New Sale" button (close dialog)

BEHAVIORS:
  - Clicking Add on product card: add 1 to cart, flash cart icon
  - Cart total updates immediately on any change
  - Change turns red if paid amount < total
  - Keyboard shortcut F1: focus barcode entry
  - Keyboard shortcut F12: trigger process sale
```

---

### 8.16 — `ui/inventory_screen.py` — Inventory Screen

**Prompt for AI Agent:**
```
Create ui/inventory_screen.py for a Python CustomTkinter superstore app.

Class InventoryScreen(BaseScreen):

LAYOUT:
1. SUMMARY CARDS ROW (3 cards):
   - Total SKUs (blue)
   - Low/Out Stock Alert count (red if > 0, green if 0)
   - Total Inventory Value in Rs. (green)

2. TOOLBAR: category filter, status filter (All/OK/LOW/OUT), search by name, Export CSV

3. TABVIEW (CTkTabview with 2 tabs):

   TAB 1 — "Stock Status":
     ttk.Treeview: Product | Category | Barcode | Qty | Min Stock | Unit | Status | Value
     Status column: colored pill tags (OUT=red bg, LOW=amber bg, OK=green bg)
     Right-click context menu: Add Stock, Set Min Stock, View History
     Double-click: open Quick Add Stock dialog

   TAB 2 — "Stock Log":
     ttk.Treeview: Date/Time | Product | Category | Change Type | Qty Change | Before | After | Note | Staff
     Change type colored: sale=blue, restock=green, adjustment=amber, damage=red, return=purple
     Filter by: date range, change type, product search

4. RIGHT SIDEBAR (200px) — Quick Add Stock:
   Product search/select CTkComboBox
   Quantity CTkEntry (number only)
   Change Type dropdown
   Note CTkEntry
   "Add Stock" CTkButton

5. BULK OPERATIONS DIALOG:
   "Bulk Price Update" button in toolbar
   Opens dialog: select category, enter percentage (+/-), apply to selling/purchase/both
   Preview count of affected products before confirming

refresh() reloads both tabs.
```

---

### 8.17 — `ui/reports_screen.py` — Reports Screen

**Prompt for AI Agent:**
```
Create ui/reports_screen.py for a Python CustomTkinter superstore app.

Class ReportsScreen(BaseScreen):

LAYOUT (sidebar + main):

LEFT SIDEBAR (200px) — Report Type Selector:
  CTkButton list (vertical), each selects a report:
  - Daily Summary
  - Sales by Date Range
  - Top Selling Products
  - Sales by Category
  - Cashier Performance
  - Inventory Value
  - Payment Methods
  Active report button highlighted with accent color

TOP AREA — Filters:
  Date range: From (DateEntry from tkcalendar) To (DateEntry) — shown for range reports
  Single date: DateEntry — shown for daily reports
  "Generate" button, "Export CSV" button, "Export PDF" button

MAIN AREA — Report Display (dynamic based on selected type):

For DAILY SUMMARY:
  KPI row: Total Sales, Revenue, Discount, Tax, Net Revenue
  Bar chart: hourly sales distribution
  Table: all transactions of the day

For DATE RANGE:
  Line chart: revenue trend over date range (matplotlib FigureCanvasTkAgg)
  Summary table below chart

For TOP PRODUCTS:
  Horizontal bar chart (sorted by revenue descending)
  Table with columns: Rank, Product, Category, Qty Sold, Revenue

For CATEGORY SALES:
  Donut/pie chart + legend
  Table: Category, Sales Count, Revenue, % share

All charts: match app dark/light theme
Chart backgrounds transparent or dark (#1a1a2e)

EXPORT:
  CSV: call report_manager.export_to_csv()
  PDF: call pdf_generator.generate_sales_report()
  Show file save dialog using tkinter.filedialog.asksaveasfilename()

refresh() regenerates current report with current filters.
```

---

### 8.18 — `ui/supplier_screen.py` — Supplier Screen

**Prompt for AI Agent:**
```
Create ui/supplier_screen.py for a Python CustomTkinter superstore app.

Class SupplierScreen(BaseScreen):

LAYOUT:
1. Toolbar: Search bar + "Add Supplier" button

2. Supplier LIST (left 40%): CTkScrollableFrame
   Each supplier: card with name, contact person, phone, product count badge
   Click card: loads supplier detail in right panel

3. SUPPLIER DETAIL (right 60%):
   Header: supplier name bold + Edit button + Delete button
   Info grid: contact, phone, email, address
   Stats: product count, total stock value
   Products section: scrollable table of supplier's products (Name | Price | Stock)
   "Add Product for this Supplier" quick button

4. SUPPLIER FORM DIALOG (CTkToplevel):
   Fields: Name*, Contact Person, Phone, Email, Address (multiline), Notes (multiline)
   Save/Cancel

5. Delete: show confirmation with product count warning if supplier has products
   (products will not be deleted, supplier_id set to NULL)

refresh() reloads supplier list.
```

---

### 8.19 — `ui/user_screen.py` — User Management Screen

**Prompt for AI Agent:**
```
Create ui/user_screen.py for a Python CustomTkinter superstore app.
IMPORTANT: This screen is only accessible to users with role='admin'.

Class UserScreen(BaseScreen):

On init: check auth_manager.has_permission('manage_users'), if False show "Access Denied" message frame

LAYOUT:
1. Header: "User Management" + "Add User" button

2. User TABLE (ttk.Treeview):
   Columns: ID | Full Name | Username | Role | Phone | Status | Last Login
   Role column: colored badge (admin=red, manager=blue, cashier=green)
   Status: Active (green) / Inactive (gray)
   Double-click: open edit dialog
   Right-click: Activate/Deactivate, Change Password, Delete

3. ADD/EDIT USER DIALOG (CTkToplevel):
   Fields: Full Name, Username*, Password* (hidden, only on Add), Phone
   Role selector: CTkSegmentedButton [Admin] [Manager] [Cashier]
   On edit: no password field (separate "Change Password" option)
   Save/Cancel

4. CHANGE PASSWORD DIALOG:
   New Password field + Confirm Password field
   Validate: match, length >= 6

5. SELF-PROTECTION: current logged-in user cannot deactivate or delete their own account
   Show warning if trying to delete last admin

refresh() reloads table.
```

---

### 8.20 — `ui/settings_screen.py` — Settings Screen

**Prompt for AI Agent:**
```
Create ui/settings_screen.py for a Python CustomTkinter superstore app.

Class SettingsScreen(BaseScreen):

LAYOUT (tabbed with CTkTabview):

TAB 1 — Store Information:
  Fields: Store Name, Store Address (multiline), Phone, Email, Tax Rate (%)
  Logo: current logo preview + "Change Logo" button (open file dialog, copy to assets/)
  "Save Store Info" button

TAB 2 — Appearance:
  Theme toggle: Dark / Light (CTkSwitch)
  Accent Color: color picker (6 preset color swatches as clickable CTkFrame squares)
  Font Size: Small / Medium / Large (CTkSegmentedButton)
  Preview: mini card showing how current theme looks
  "Apply Theme" button

TAB 3 — Database:
  DB file path display (read-only)
  DB size (calculated live)
  "Backup Database" button: open save dialog, copy .db file
  "Export All Data to CSV" button: export products, sales, inventory to zip
  "Reset to Defaults" button: dangerous, requires typing "RESET" to confirm

TAB 4 — About:
  App name, version, Python version, CTk version
  "Check for Updates" placeholder button (offline, just shows "You have the latest version")
  Credits section

All settings saved to settings.json via config_manager.
```

---

### 8.21 — `utils/pdf_generator.py` — PDF Generator

**Prompt for AI Agent:**
```
Create utils/pdf_generator.py for a Python superstore app using ReportLab.

Class PDFGenerator(config_manager: ConfigManager):

METHOD 1 — generate_receipt(invoice_data: dict, filepath: str) -> bool:
  invoice_data keys: invoice_number, date, cashier_name, items (list of dicts), subtotal, discount, tax_rate, tax_amount, total, payment_method, paid_amount, change
  
  Receipt design (80mm thermal printer style, width ~230pt):
  - Centered store name bold large
  - Store address, phone small centered
  - Horizontal line divider
  - Invoice: {invoice_number}  Date: {date}  Cashier: {cashier_name}
  - Horizontal line
  - Table header: Item | Qty | Price | Total (no borders, just text alignment)
  - Each item row left-aligned
  - Horizontal line
  - Right-aligned: Subtotal, Discount (-), Tax, ═══════, TOTAL bold large
  - Payment method, Paid, Change
  - Horizontal line
  - Centered: "Thank you for shopping at [Store Name]!"
  - Small: Invoice kept for 30 days return policy
  
  Use ReportLab's PLATYPUS SimpleDocTemplate with narrow margins
  Return True on success, False on error

METHOD 2 — generate_sales_report(report_data: dict, filepath: str, title: str) -> bool:
  A4 landscape report with:
  - Header: store name, report title, date range, generated by
  - Summary KPI boxes (4 across top)
  - Data table with alternating row colors, header in dark blue
  - Simple bar chart using ReportLab Drawing (no matplotlib dependency)
  Return True/False

METHOD 3 — generate_inventory_report(products: list, filepath: str) -> bool:
  A4 portrait with products grouped by category
  Each category as section header
  Products table: Name | Barcode | Buy Price | Sell Price | Stock | Value

All PDFs open with os.startfile(filepath) after creation on Windows.
Handle ImportError for reportlab gracefully (show install instructions).
```

---

### 8.22 — `utils/barcode_scanner.py` — Barcode Scanner

**Prompt for AI Agent:**
```
Create utils/barcode_scanner.py for a Python superstore app.

Class BarcodeScanner:

__init__(): initialize; try to import cv2 and pyzbar; set self.available = True/False

METHOD — scan_from_camera(callback: callable, camera_index: int = 0):
  Opens a separate Thread to capture from webcam
  Each frame: use pyzbar.decode() to find barcodes
  On barcode detected: call callback(barcode_string), stop capture
  Run cv2.VideoCapture in a thread; use threading.Event to stop cleanly

METHOD — scan_from_image(image_path: str) -> str | None:
  Open image with PIL, decode with pyzbar
  Return first barcode string found or None

METHOD — stop_scanning(): signal thread to stop

METHOD — is_available() -> bool: return self.available

CLASS BarcodeInputDialog(ctk.CTkToplevel):
  Used when camera not available or user prefers manual entry
  Large CTkEntry auto-focused, "Scan" button, instructions label
  Also shows a camera preview frame (140x140) using CTkLabel with image if camera available
  On barcode found: close dialog, call callback

Graceful degradation: if pyzbar/cv2 not installed, BarcodeScanner.available=False
Billing screen falls back to manual text entry search.
```

---

### 8.23 — `utils/theme_manager.py` — Theme Manager

**Prompt for AI Agent:**
```
Create utils/theme_manager.py for a Python CustomTkinter superstore app.

Class ThemeManager(config_manager: ConfigManager):

PALETTES dict — two themes:
  'dark': {
    'bg_primary': '#0f0f1a',      # darkest background
    'bg_secondary': '#1a1a2e',    # card backgrounds
    'bg_tertiary': '#2a2a3e',     # hover states
    'sidebar_bg': '#12121e',
    'accent': '#2D9CDB',          # primary blue
    'accent_hover': '#1a80c4',
    'success': '#27AE60',
    'warning': '#F39C12',
    'danger': '#E74C3C',
    'text_primary': '#ECF0F1',
    'text_secondary': '#BDC3C7',
    'text_muted': '#7F8C8D',
    'border': '#3d3d5c',
    'treeview_odd': '#1a1a2e',
    'treeview_even': '#222236',
    'treeview_selected': '#2D9CDB',
  }
  'light': {  /* corresponding light palette */ }

Methods:
- apply_theme(mode: str = 'dark'):
    ctk.set_appearance_mode(mode)
    ctk.set_default_color_theme("blue")
    store self.current = palettes[mode]
    save to config
- get(key: str) -> str: return self.current.get(key, '#ffffff')
- style_treeview(tree: ttk.Treeview, show_grid: bool = True):
    Apply theme colors to ttk.Treeview using ttk.Style()
    Set font, rowheight, heading style, alternating row tags
    Return the style object
- get_matplotlib_style() -> dict:
    Return dict of matplotlib rcParams matching current theme
    (figure.facecolor, axes.facecolor, text.color, axes.edgecolor, etc.)
- get_accent() -> str
- toggle_theme(): switch between dark and light
```

---

### 8.24 — `utils/config_manager.py` — Config Manager

**Prompt for AI Agent:**
```
Create utils/config_manager.py for a Python superstore app.

Class ConfigManager(config_path: str = 'settings.json'):

DEFAULT_CONFIG dict:
  store_name: "My Superstore"
  store_address: "123 Main Street, City"
  store_phone: "+92 300 0000000"
  store_email: ""
  tax_rate: 0.0
  theme: "dark"
  accent_color: "#2D9CDB"
  font_size: "medium"
  currency_symbol: "Rs."
  currency_format: "{symbol} {amount:,.2f}"
  receipt_footer: "Thank you! Come again."
  low_stock_alert: true
  db_path: "superstore.db"
  version: "1.0.0"
  app_name: "SuperStore Manager"

Methods:
- _load(): read settings.json, merge with DEFAULT_CONFIG (so new keys get defaults)
- _save(): write self._config to settings.json with indent=2
- get(key: str, default=None): return self._config.get(key, default)
- set(key: str, value): self._config[key] = value; self._save()
- get_all() -> dict: return copy of config
- update(data: dict): update multiple keys, save once
- format_currency(amount: float) -> str: use currency_format template
- reset_to_defaults(): overwrite with DEFAULT_CONFIG, save

Thread-safe: use threading.Lock for read/write operations.
```

---

### 8.25 — `utils/logger.py` — Logger & Audit Trail

**Prompt for AI Agent:**
```
Create utils/logger.py for a Python superstore app.

Class Logger(db: DatabaseManager = None):

Setup Python's built-in logging module:
- File handler: logs/app.log (rotating, max 5MB, keep 3 backups) using RotatingFileHandler
- Console handler: DEBUG level during development
- Format: "[%(asctime)s] %(levelname)s | %(module)s | %(message)s"
- Create logs/ directory if not exists

Methods:
- info(message: str, module: str = '')
- warning(message: str, module: str = '')
- error(message: str, module: str = '', exc_info=False)
- critical(message: str, module: str = '')
- debug(message: str, module: str = '')

- audit(user_id: int, action: str, entity_type: str = None, entity_id: int = None, details: str = None):
    Write to Python logger at INFO level
    Also INSERT into audit_log table if db available
    action examples: 'LOGIN', 'LOGOUT', 'ADD_PRODUCT', 'EDIT_PRODUCT', 'DELETE_PRODUCT',
                     'PROCESS_SALE', 'ADD_STOCK', 'CHANGE_PASSWORD', 'ADD_USER'

- log_exception(exc: Exception, context: str = ''):
    Log full traceback via logging.exception()

MODULE-LEVEL convenience: create a default logger instance
  logger = Logger()  # file-only until DB is ready
  Then call logger.set_db(db) once database is initialized

Import: logging, logging.handlers, os, traceback, datetime
```

---

## 9. SECURITY DESIGN

| Threat | Mitigation |
|--------|-----------|
| Weak passwords | Minimum 6 chars, SHA-256 hashing |
| SQL Injection | 100% parameterized queries — no string formatting in SQL |
| Unauthorized access | Role-based permission checks on every manager method |
| Data loss | WAL mode SQLite, daily backup reminder, manual backup button |
| Audit tampering | audit_log is append-only (no UI to delete log entries) |
| Privilege escalation | Last admin account cannot be deleted or demoted |

> **Note:** This is a local desktop app with no network exposure. Security focuses on multi-user role separation and data integrity rather than network threats.

---

## 10. ERROR HANDLING STRATEGY

```python
# Pattern used consistently across all managers:
def some_operation(self, ...):
    try:
        # ... business logic ...
        return result
    except ValueError as e:
        # User input validation errors — show to user
        raise  # let UI layer catch and show messagebox
    except sqlite3.Error as e:
        logger.error(f"DB error in some_operation: {e}", exc_info=True)
        raise RuntimeError(f"Database error: {e}")
    except Exception as e:
        logger.critical(f"Unexpected error: {e}", exc_info=True)
        raise
```

UI screens catch exceptions and display user-friendly messages via `messagebox.showerror()`. Raw SQL errors never shown to end users.

---

## 11. PERFORMANCE GUIDELINES

- **Lazy loading:** Product grid uses pagination or virtual scrolling for stores with 1000+ products
- **Indexed columns:** Add SQLite indexes on `products.barcode`, `products.name`, `sales.created_at`, `sale_items.sale_id`
- **Chart caching:** Dashboard charts only re-render on refresh button or 60-second timer
- **Search debounce:** Live search triggers query only after 300ms of no typing
- **DB connection:** Single shared connection (not per-query), connection pool not needed for desktop

```sql
-- Add these indexes in db_manager.initialize():
CREATE INDEX IF NOT EXISTS idx_products_barcode ON products(barcode);
CREATE INDEX IF NOT EXISTS idx_products_name ON products(name);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(created_at);
CREATE INDEX IF NOT EXISTS idx_sale_items_sale ON sale_items(sale_id);
```

---

## 12. TESTING STRATEGY

```
tests/
├── test_auth_manager.py
├── test_product_manager.py
├── test_billing_manager.py
├── test_report_manager.py
└── test_db_manager.py
```

**Prompt for AI Agent — Test Suite:**
```
Create tests/test_billing_manager.py using Python's unittest module.

Test class TestBillingManager(unittest.TestCase):
  setUp: create in-memory SQLite DB (db_path=':memory:'), initialize schema, seed data
         create ProductManager(db) and BillingManager(db, product_manager)
         add 3 test products: Milk (qty=50, price=120), Bread (qty=30, price=80), Eggs (qty=0, price=200)

Test cases:
  test_add_to_cart_valid: add Milk qty=2, assert cart has 1 item, subtotal=240
  test_add_to_cart_out_of_stock: add Eggs (qty=0), assert raises ValueError
  test_add_to_cart_exceed_stock: add Milk qty=100 (only 50 in stock), assert raises ValueError
  test_duplicate_product_increases_qty: add Milk twice, assert cart has 1 item, qty=2
  test_remove_from_cart: add then remove, assert cart empty
  test_discount_applied: add Milk 2 (subtotal 240), set_discount(40), assert total=200
  test_discount_exceeds_subtotal: set_discount(500), assert raises ValueError
  test_process_sale_success: add items, process_sale(user_id=1, 'cash', 500), assert invoice_number format, stock decremented
  test_process_sale_insufficient_payment: paid=10 for total=200, assert raises ValueError
  test_cart_cleared_after_sale: after process_sale, assert cart empty
  test_invoice_number_format: assert matches INV-YYYYMMDD-XXXX pattern
```

---

## 13. DEPLOYMENT & PACKAGING

**Prompt for AI Agent — PyInstaller Build:**
```
Create a build script build.py for packaging the superstore app with PyInstaller.

Requirements:
- Use PyInstaller to create a single-folder distribution (--onedir, not --onefile for faster startup)
- Include: assets/ folder, settings.json template (but NOT superstore.db — created on first run)
- Hidden imports: customtkinter, PIL, matplotlib, reportlab, pyzbar, tkcalendar, sqlite3
- Collect all: customtkinter data files using --collect-all customtkinter
- Window mode: --windowed (no console window)
- Icon: assets/logo.ico (create .ico from logo.png using Pillow in the script)
- Output folder: dist/SuperstoreManager/
- Version file: create version_info.txt with FileVersion, ProductVersion, CompanyName, ProductName
- After build: create a ZIP of dist/ folder named SuperstoreManager_v1.0.0_win64.zip

Also create requirements.txt with all pinned versions.
Create a simple installer script install.bat for Windows that:
  - Checks Python version >= 3.11
  - pip install -r requirements.txt
  - Creates desktop shortcut to main.py
```

---

## 14. DEPENDENCIES & requirements.txt

```
# Core UI
customtkinter==5.2.2
Pillow==10.3.0

# Charts
matplotlib==3.8.4

# PDF
reportlab==4.1.0

# Barcode
pyzbar==0.1.9
opencv-python==4.9.0.80

# Date picker
tkcalendar==1.6.1

# Packaging (dev only)
pyinstaller==6.6.0

# Testing (dev only)
pytest==8.2.0
```

---

## 15. DEVELOPMENT ROADMAP

| Phase | Scope | Duration |
|-------|-------|----------|
| **Phase 1** | DB + Auth + Product CRUD + Basic UI shell | Week 1 |
| **Phase 2** | Billing/POS + Receipt PDF | Week 2 |
| **Phase 3** | Inventory + Reports + Charts | Week 3 |
| **Phase 4** | Suppliers + Users + Settings | Week 4 |
| **Phase 5** | Polish UI, Barcode, Packaging | Week 5 |
| **Phase 6** | Testing, bug fixing, deployment | Week 6 |

### Phase 1 Start Order (for AI Agent)
Run these prompts in this exact order:
1. `utils/config_manager.py`
2. `utils/logger.py`
3. `database/db_manager.py`
4. `managers/auth_manager.py`
5. `managers/product_manager.py`
6. `managers/category_manager.py`
7. `utils/theme_manager.py`
8. `ui/base_screen.py` + `ui/login_screen.py`
9. `ui/dashboard.py`
10. `main.py`
11. *(remaining managers and screens)*

---

*End of Software Architecture Document*  
*This document is the single source of truth for all development agents working on this system.*
