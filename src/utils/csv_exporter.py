import csv
import os
from datetime import datetime


HEADER_MAP = {
    "id": "ID",
    "name": "Name",
    "category_name": "Category",
    "category_id": "Category ID",
    "supplier_name": "Supplier",
    "supplier_id": "Supplier ID",
    "barcode": "Barcode",
    "sku": "SKU",
    "purchase_price": "Purchase Price",
    "selling_price": "Selling Price",
    "quantity": "Stock Quantity",
    "min_stock": "Min Stock Level",
    "unit": "Unit",
    "description": "Description",
    "is_active": "Active",
    "created_at": "Created Date",
    "updated_at": "Updated Date",
    "invoice_number": "Invoice #",
    "cashier_name": "Cashier",
    "subtotal": "Subtotal",
    "discount": "Discount",
    "tax_rate": "Tax Rate",
    "tax_amount": "Tax Amount",
    "total_amount": "Total Amount",
    "paid_amount": "Paid Amount",
    "change_amount": "Change Amount",
    "payment_method": "Payment Method",
    "product_name": "Product",
    "product_id": "Product ID",
    "unit_price": "Unit Price",
    "item_subtotal": "Subtotal",
    "change_type": "Change Type",
    "quantity_before": "Qty Before",
    "quantity_change": "Qty Change",
    "quantity_after": "Qty After",
    "note": "Note",
    "user_id": "User ID",
    "username": "Username",
    "full_name": "Full Name",
    "role": "Role",
    "phone": "Phone",
    "email": "Email",
    "address": "Address",
    "contact_person": "Contact Person",
    "total_revenue": "Total Revenue",
    "total_cost": "Total Cost",
    "total_profit": "Total Profit",
    "sale_count": "Sales Count",
    "date": "Date",
    "revenue": "Revenue",
    "profit": "Profit",
    "last_login": "Last Login",
    "is_premium": "Premium Customer",
    "discount_rate": "Discount Rate",
    "total_spent": "Total Spent",
    "total_visits": "Total Visits",
    "notes": "Notes",
    "action": "Action",
    "entity_type": "Entity Type",
    "entity_id": "Entity ID",
    "details": "Details",
}


def format_value(key, value):
    if value is None:
        return ""
    if key in ("purchase_price", "selling_price", "subtotal", "discount",
                "tax_amount", "total_amount", "paid_amount", "change_amount",
                "total_revenue", "total_cost", "total_profit", "revenue",
                "profit", "unit_price", "item_subtotal", "total_spent"):
        return f"{float(value):.2f}"
    if key in ("quantity", "quantity_before", "quantity_change", "quantity_after",
               "min_stock", "sale_count", "total_visits"):
        return f"{float(value):.0f}"
    if key in ("created_at", "updated_at", "last_login", "date"):
        if value and isinstance(value, str):
            try:
                return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M")
            except (ValueError, TypeError):
                return str(value)[:19]
    if key in ("tax_rate", "discount_rate"):
        return f"{float(value) * 100:.1f}%"
    if key in ("is_active", "is_premium"):
        return "Yes" if value else "No"
    return str(value)


def export_csv(data, filepath):
    if not data:
        return False
    keys = list(data[0].keys())
    headers = [HEADER_MAP.get(k, k.replace("_", " ").title()) for k in keys]
    try:
        with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for row in data:
                writer.writerow([format_value(k, row.get(k)) for k in keys])
        return True
    except Exception:
        return False


def export_to_excel(headers, rows, filepath, sheet_name="Sheet1"):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        wb = Workbook()
        ws = wb.active
        ws.title = sheet_name[:31]
        header_fill = PatternFill(start_color="6C63FF", end_color="6C63FF", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        thin = Side(style="thin", color="D0D0E0")
        border = Border(bottom=thin)
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_idx, value=h)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")
        for row_idx, row_data in enumerate(rows, 2):
            for col_idx, val in enumerate(row_data, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=val)
                cell.border = border
        for col in ws.columns:
            max_len = max(len(str(c.value or "")) for c in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 3, 40)
        wb.save(filepath)
        return True
    except Exception:
        return False
