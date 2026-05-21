import os


class PDFGenerator:
    def __init__(self, config_manager):
        self._config = config_manager
        self._available = True
        try:
            from reportlab.lib import pagesizes
            from reportlab.platypus import SimpleDocTemplate
            self._pagesizes = pagesizes
            self._SimpleDocTemplate = SimpleDocTemplate
        except ImportError:
            self._available = False

    def generate_receipt(self, invoice_data: dict, filepath: str) -> bool:
        if not self._available:
            return False
        try:
            from reportlab.lib.pagesizes import mm
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
            from reportlab.lib.units import mm as mm_unit

            store_name = self._config.get("store_name", "My Superstore")
            store_address = self._config.get("store_address", "")
            store_phone = self._config.get("store_phone", "")
            footer = self._config.get("receipt_footer", "Thank you! Come again.")
            receipt_message = self._config.get("receipt_message", "")
            customer_name = invoice_data.get("customer_name", "")
            customer_id = invoice_data.get("customer_id", "")
            special_message = invoice_data.get("special_message", "")
            sym = self._config.get("currency_symbol", "Rs.")
            inv = invoice_data

            doc = SimpleDocTemplate(
                filepath,
                pagesize=(80 * mm, 300 * mm),
                topMargin=5 * mm,
                bottomMargin=5 * mm,
                leftMargin=5 * mm,
                rightMargin=5 * mm,
            )
            styles = getSampleStyleSheet()
            cs = ParagraphStyle("C", parent=styles["Normal"], alignment=1, fontSize=10, spaceAfter=3)
            ls = ParagraphStyle("L", parent=styles["Normal"], fontSize=9, spaceAfter=1)
            rs = ParagraphStyle("R", parent=styles["Normal"], alignment=2, fontSize=9)
            bold_style = ParagraphStyle("B", parent=cs, fontSize=14, fontName="Helvetica-Bold")
            elements = []

            # ── STORE HEADER ──
            logo_path = self._config.get("store_logo_path", "")
            if logo_path and os.path.exists(logo_path):
                try:
                    from reportlab.lib.utils import ImageReader
                    from reportlab.platypus import Image as RLImage
                    img = ImageReader(logo_path)
                    iw, ih = img.getSize()
                    max_w = 50 * mm_unit
                    ratio = min(max_w / iw, 1)
                    elements.append(Spacer(1, 2))
                    elements.append(RLImage(logo_path, width=iw * ratio, height=ih * ratio))
                    elements.append(Spacer(1, 2))
                except Exception:
                    elements.append(Paragraph(store_name, bold_style))
            else:
                elements.append(Paragraph(store_name, bold_style))
            if store_address:
                elements.append(Paragraph(store_address, cs))
            if store_phone:
                elements.append(Paragraph(f"\u260e  {store_phone}", cs))

            # ── BARCODE ──
            try:
                from utils.barcode_utils import generate_barcode_bytes
                buf = generate_barcode_bytes(inv.get("invoice_number", ""))
                if buf:
                    from reportlab.platypus import Image as RLImage
                    from reportlab.lib.utils import ImageReader
                    from reportlab.lib.units import mm as mm_unit2
                    elements.append(Spacer(1, 2))
                    elements.append(RLImage(buf, width=60 * mm_unit2, height=15 * mm_unit2))
                    elements.append(Spacer(1, 2))
            except Exception:
                pass

            # ── INVOICE INFO CARD ──
            elements.append(Spacer(1, 4))
            info_style = ParagraphStyle("Info", parent=cs, fontSize=8,
                                        textColor=colors.HexColor("#5A5A7A"), alignment=1)
            elements.append(Paragraph(f"<b>INVOICE # {inv.get('invoice_number', '')}</b>",
                                      ParagraphStyle("InvNum", parent=cs, fontSize=9,
                                                     textColor=colors.HexColor("#6C63FF"),
                                                     fontName="Helvetica-Bold")))
            elements.append(Paragraph(f"Date: {inv.get('date', inv.get('created_at', ''))[:19]}", info_style))
            cashier = inv.get('cashier_name', '')
            if cashier:
                elements.append(Paragraph(f"Cashier: {cashier}", info_style))
            if customer_name:
                cid_str = f"  (ID: #{customer_id})" if customer_id else ""
                elements.append(Paragraph(f"Customer: {customer_name}{cid_str}",
                                          ParagraphStyle("Cust", parent=cs, fontSize=9,
                                                         textColor=colors.HexColor("#6C63FF"),
                                                         fontName="Helvetica-Bold")))

            # ── DETAILED BILL ──
            elements.append(Spacer(1, 4))
            sep_style = ParagraphStyle("Sep", parent=cs, fontSize=6, textColor=colors.HexColor("#D0D0E0"))
            elements.append(Paragraph("━" * 42, sep_style))
            elements.append(Paragraph("<b>DETAILED BILL</b>",
                                      ParagraphStyle("DB", parent=cs, fontSize=9,
                                                     textColor=colors.HexColor("#6C63FF"),
                                                     fontName="Helvetica-Bold")))
            col_widths = [95, 20, 35, 42]
            tbl_data = [["Item", "Qty", "Rate", "Total"]]
            for item in inv.get("items", []):
                tbl_data.append([
                    item.get("name", ""),
                    f"{item.get('quantity', 0):.0f}",
                    f"{item.get('unit_price', 0):.2f}",
                    f"{item.get('subtotal', 0):.2f}",
                ])
            t = Table(tbl_data, colWidths=col_widths)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6C63FF")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8F8FC"), colors.white]),
            ]))
            elements.append(t)

            # ── BILL SUMMARY ──
            elements.append(Paragraph("━" * 42, sep_style))
            elements.append(Spacer(1, 2))
            subtotal = inv.get("subtotal", 0)
            discount = inv.get("discount", 0)
            pct = inv.get("discount_percent", 0)
            discounted_amt = subtotal - discount
            tax_amt = inv.get("tax_amount", 0)
            total_amt = inv.get("total_amount", 0)

            bill_data = [["Subtotal", "", f"{sym} {subtotal:.2f}"]]
            if discount > 0:
                bill_data.append(["Discount", f"({pct:.0f}%)", f"{sym} -{discount:.2f}"])
                bill_data.append(["Discounted", "", f"{sym} {discounted_amt:.2f}"])
            bill_data.append(["Tax", "", f"{sym} {tax_amt:.2f}"])
            bill_table = Table(bill_data, colWidths=[85, 30, 77])
            bill_table.setStyle(TableStyle([
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]))
            if discount > 0:
                bill_table.setStyle(TableStyle([
                    ("TEXTCOLOR", (0, 1), (-1, 1), colors.HexColor("#E74C3C")),
                    ("TEXTCOLOR", (0, 2), (-1, 2), colors.HexColor("#00BFA6")),
                    ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
                ]))
            elements.append(bill_table)
            elements.append(Spacer(1, 4))

            # ── TOTAL ──
            elements.append(Paragraph("━" * 42, sep_style))
            total_style = ParagraphStyle("Total", parent=cs, fontSize=14,
                                          fontName="Helvetica-Bold",
                                          textColor=colors.HexColor("#6C63FF"))
            elements.append(Paragraph(f"TOTAL BILL   {sym} {total_amt:.2f}", total_style))
            elements.append(Paragraph("━" * 42, sep_style))

            # ── PAYMENT ──
            pay_s = ParagraphStyle("Pay", parent=cs, fontSize=9, textColor=colors.HexColor("#1A1A2E"))
            elements.append(Paragraph(f"Paid: {sym} {inv.get('paid_amount', 0):.2f}   "
                                      f"Change: {sym} {inv.get('change_amount', 0):.2f}", pay_s))
            elements.append(Paragraph(f"Payment: {inv.get('payment_method', 'cash').upper()}", pay_s))
            elements.append(Spacer(1, 4))

            # ── SPECIAL MESSAGE ──
            if special_message:
                elements.append(Paragraph(special_message,
                                           ParagraphStyle("SM", parent=cs, fontSize=12,
                                                          fontName="Helvetica-Bold",
                                                          textColor=colors.HexColor("#6C63FF"))))
            # ── FOOTER ──
            elements.append(Paragraph(footer,
                                      ParagraphStyle("FT", parent=cs, fontSize=10,
                                                     textColor=colors.HexColor("#00BFA6"),
                                                     fontName="Helvetica-Oblique")))
            if receipt_message:
                elements.append(Paragraph(receipt_message, info_style))

            doc.build(elements)
            return True
        except Exception:
            return False
        except Exception:
            return False

    def generate_sales_report(self, report_data: dict, filepath: str, title: str) -> bool:
        if not self._available:
            return False
        try:
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
            from reportlab.lib.units import mm

            doc = SimpleDocTemplate(filepath, pagesize=landscape(A4),
                                    topMargin=15*mm, bottomMargin=15*mm,
                                    leftMargin=15*mm, rightMargin=15*mm)
            styles = getSampleStyleSheet()
            store_name = self._config.get("store_name", "My Superstore")
            elements = []
            elements.append(Paragraph(f"{store_name} - {title}",
                                      ParagraphStyle("Title", parent=styles["Title"], fontSize=16)))
            elements.append(Spacer(1, 8))
            data = report_data.get("data", [])
            if data:
                table_data = [list(data[0].keys())]
                for row in data:
                    table_data.append([str(v) for v in row.values()])
                t = Table(table_data, repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8F9FA"), colors.white]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D5D8DC")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]))
                elements.append(t)
            doc.build(elements)
            if os.name == "nt":
                os.startfile(filepath)
            return True
        except Exception:
            return False

    def generate_inventory_report(self, products: list, filepath: str) -> bool:
        if not self._available:
            return False
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
            from reportlab.lib.units import mm

            doc = SimpleDocTemplate(filepath, pagesize=A4,
                                    topMargin=15*mm, bottomMargin=15*mm,
                                    leftMargin=15*mm, rightMargin=15*mm)
            styles = getSampleStyleSheet()
            store_name = self._config.get("store_name", "My Superstore")
            elements = []
            elements.append(Paragraph(f"{store_name} - Inventory Report",
                                      ParagraphStyle("Title", parent=styles["Title"], fontSize=16)))
            elements.append(Spacer(1, 8))
            categories = {}
            for p in products:
                cat = p.get("category_name", "Uncategorized")
                if cat not in categories:
                    categories[cat] = []
                categories[cat].append(p)
            for cat_name, cat_products in categories.items():
                elements.append(Paragraph(f"<b>{cat_name}</b>",
                                          ParagraphStyle("Category", fontSize=13, spaceAfter=6, spaceBefore=12)))
                table_data = [["Name", "Barcode", "Buy Price", "Sell Price", "Stock", "Value"]]
                for p in cat_products:
                    value = p.get("quantity", 0) * p.get("purchase_price", 0)
                    table_data.append([
                        p.get("name", ""),
                        p.get("barcode", ""),
                        f"{p.get('purchase_price', 0):.2f}",
                        f"{p.get('selling_price', 0):.2f}",
                        str(p.get("quantity", 0)),
                        f"{value:.2f}",
                    ])
                t = Table(table_data, repeatRows=1, colWidths=[120, 80, 60, 60, 50, 60])
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D5D8DC")),
                ]))
                elements.append(t)
            doc.build(elements)
            if os.name == "nt":
                os.startfile(filepath)
            return True
        except Exception:
            return False
