# SuperStore Management System

A full-featured offline desktop POS (Point of Sale) and inventory management system for small-to-medium retail stores. Built with Python, CustomTkinter, and SQLite.

## Features

### Point of Sale (POS)
- Barcode scanning (USB scanner or camera via OpenCV)
- Product grid with category filtering and search
- Cart with +/− quantity controls and per-item delete
- Discount (percentage), tax, and special messages
- Customer selection with auto-applied discount rates
- Multi-payment support: Cash / Card / Mobile
- Professional receipt with barcode, logo, and discount breakdown
- Print receipt directly or save as PDF

### Inventory & Products
- Full product CRUD with barcode, categories, units
- Low stock alerts with color indicators
- Stock adjustment logging
- Category management

### Dashboard
- Real-time KPIs: today's sales, transactions, products, low stock
- Revenue chart (daily/weekly/monthly/yearly)
- Recent sales and low stock widgets
- One-click data restore button

### Customers & Suppliers
- Customer management with visit tracking and loyalty discounts
- Supplier management with contact details

### Users & Permissions
- Role-based access: Admin, Manager, Cashier
- Password hashing (PBKDF2) with login rate limiting
- User activity audit logging

### Reports
- Sales, profit, inventory, customer, supplier, tax reports
- CSV export with proper column headers and formatting
- PDF report generation

### Settings
- Store profile (name, address, phone, email)
- Logo upload (appears in sidebar, receipts, PDF)
- Tax rate configuration
- Receipt footer and message customization
- Currency symbol (default: Rs.)
- Theme: dark/light with customizable accent color

### Security
- PBKDF2 password hashing (600,000 iterations)
- Login rate limiting: 5 failed attempts → 15 min lockout
- Atomic database transactions for stock operations
- Role-based permission enforcement

## Screenshots

| Screen | Description |
|--------|-------------|
| Login | Attractive login with store logo, hadith rotation, styled inputs |
| Dashboard | KPI cards, revenue chart, recent sales, restore button |
| Billing/POS | Product grid with categories, cart with +/− controls, receipt preview |
| Products | Product management with barcode, prices, stock levels |
| Inventory | Stock view with low stock alerts, adjustment logging |
| History | Sales history with search and detailed invoice view |
| Reports | Sales, profit, inventory, customer, supplier, tax reports |
| Customers | Customer list with loyalty discounts and visit stats |
| Suppliers | Supplier management |
| Users | User management with roles and permissions |
| Settings | Store profile, logo upload, receipt customization, data export |

## Tech Stack

- **Language:** Python 3.10+
- **GUI Framework:** CustomTkinter (modern tkinter)
- **Database:** SQLite3 (offline, zero configuration)
- **PDF:** ReportLab
- **Barcode:** python-barcode (generation), pyzbar + OpenCV (scanning)
- **Charts:** Matplotlib
- **CSV:** Custom professional exporter with UTF-8 BOM

## Project Structure

```
├── database/
│   ├── db_manager.py     # SQLite connection, queries, transactions
│   └── schema.sql        # Full database schema
├── managers/
│   ├── auth_manager.py           # Login, permissions, rate limiting
│   ├── billing_manager.py        # Cart, discounts, sale processing
│   ├── billing_history_manager.py # Sales history lookup
│   ├── category_manager.py       # Category CRUD
│   ├── customer_manager.py       # Customer CRUD
│   ├── inventory_manager.py      # Stock adjustments
│   ├── product_manager.py        # Product CRUD
│   ├── report_manager.py         # Report generation
│   ├── supplier_manager.py       # Supplier CRUD
│   └── user_manager.py           # User CRUD
├── ui/
│   ├── base_screen.py            # Shared UI utilities
│   ├── login_screen.py           # Login with hadiths
│   ├── dashboard.py              # KPI dashboard with charts
│   ├── billing_screen.py         # POS with cart + receipt
│   ├── billing_history_screen.py # Past sales viewer
│   ├── product_screen.py         # Product management
│   ├── category_screen.py        # Category management
│   ├── inventory_screen.py       # Stock view & adjustments
│   ├── customer_screen.py        # Customer management
│   ├── supplier_screen.py        # Supplier management
│   ├── user_screen.py            # User management
│   ├── reports_screen.py         # Reports & CSV export
│   └── settings_screen.py        # Settings & data export
├── utils/
│   ├── config_manager.py   # JSON settings file management
│   ├── hash_utils.py       # PBKDF2 password hashing
│   ├── pdf_generator.py    # Receipt & report PDF generation
│   ├── csv_exporter.py     # Professional CSV export
│   ├── barcode_utils.py    # Barcode image generation
│   ├── barcode_scanner.py  # Camera barcode scanning
│   ├── theme_manager.py    # Dark/light theme switching
│   └── logger.py           # Audit logging
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
└── .gitignore              # Git ignore rules
```

## Default Credentials

- **Username:** `admin`
- **Password:** `admin123`

## License

This project is developed for small-to-medium retail stores. Free to use and modify.
