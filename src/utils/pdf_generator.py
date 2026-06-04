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
                cust_code = invoice_data.get("customer_code", "")
                if not cust_code and customer_id:
                    cust_code = f"CUS-{customer_id:05d}"
                cid_str = f"  [{cust_code}]" if cust_code else ""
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


def _num_to_words(num):
    if num == 0:
        return "Zero"
    ones = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
            "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
            "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
    def _convert(n):
        if n < 20:
            return ones[n]
        elif n < 100:
            return tens[n // 10] + (" " + ones[n % 10] if n % 10 else "")
        elif n < 1000:
            return ones[n // 100] + " Hundred" + (" " + _convert(n % 100) if n % 100 else "")
        elif n < 100000:
            return _convert(n // 1000) + " Thousand" + (" " + _convert(n % 1000) if n % 1000 else "")
        else:
            return _convert(n // 100000) + " Lakh" + (" " + _convert(n % 100000) if n % 100000 else "")
    return _convert(int(num))


def generate_payment_receipt(txn, supplier, filepath, config):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm

        store_name = config.get("store_name", "My Superstore")
        store_address = config.get("store_address", "")
        store_phone = config.get("store_phone", "")
        store_email = config.get("store_email", "")
        sym = config.get("currency_symbol", "Rs.")
        footer_msg = config.get("receipt_footer", "Thank you for your business!")

        doc = SimpleDocTemplate(filepath, pagesize=A4,
                                topMargin=15*mm, bottomMargin=15*mm,
                                leftMargin=18*mm, rightMargin=18*mm)
        styles = getSampleStyleSheet()
        cs = ParagraphStyle("cs", parent=styles["Normal"], fontSize=10, leading=14)

        W = A4[0] - 36*mm
        elements = []

        # ── HEADER: Logo + Store Info ──
        addr_lines = [f"<b>{store_name}</b>"]
        if store_address:
            addr_lines.append(store_address)
        if store_phone:
            addr_lines.append(f"Phone: {store_phone}")
        if store_email:
            addr_lines.append(f"Email: {store_email}")
        right_header = Paragraph("<br/>".join(addr_lines),
            ParagraphStyle("haddr", parent=cs, fontSize=9, textColor=colors.HexColor("#5A5A7A"), alignment=2))

        logo_path = config.get("store_logo_path", "")
        left_header = Paragraph(store_name, ParagraphStyle("hname", parent=cs,
            fontSize=16, textColor=colors.HexColor("#1A1A2E"), fontName="Helvetica-Bold"))
        if logo_path and os.path.exists(logo_path):
            try:
                from reportlab.lib.utils import ImageReader
                from reportlab.platypus import Image as RLImage
                img = ImageReader(logo_path)
                iw, ih = img.getSize()
                max_h = 30*mm
                ratio = min(max_h/ih, 1)
                left_header = RLImage(logo_path, width=iw*ratio, height=ih*ratio)
            except Exception:
                pass

        header_data = [[left_header, right_header]]

        hdr_table = Table(header_data, colWidths=[55*mm, W - 55*mm])
        hdr_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        elements.append(hdr_table)
        elements.append(Spacer(1, 4))
        elements.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#6C63FF")))
        elements.append(Spacer(1, 8))

        # ── TITLE BANNER ──
        title_data = [[Paragraph("PAYMENT RECEIPT",
            ParagraphStyle("rtitle", parent=cs, fontSize=16, textColor=colors.white,
                           fontName="Helvetica-Bold", alignment=1))]]
        title_tbl = Table(title_data, colWidths=[W])
        title_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#6C63FF")),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ]))
        elements.append(title_tbl)
        elements.append(Spacer(1, 6))

        # Receipt meta
        bold_meta = ParagraphStyle("bold_meta", parent=cs, fontSize=9,
                                   textColor=colors.HexColor("#5A5A7A"), fontName="Helvetica-Bold")
        rcp_info = [
            [Paragraph(f"Receipt #: PAY-{txn.get('id', 0):04d}", bold_meta),
             Paragraph(f"Date: {str(txn.get('transaction_date', ''))[:19]}", bold_meta)],
        ]
        rcp_tbl = Table(rcp_info, colWidths=[W/2, W/2])
        rcp_tbl.setStyle(TableStyle([
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ]))
        elements.append(rcp_tbl)
        elements.append(Spacer(1, 10))

        # ── SUPPLIER INFORMATION SECTION ──
        elements.append(Paragraph("<b>SUPPLIER INFORMATION</b>",
            ParagraphStyle("sec_h", parent=cs, fontSize=11,
                           textColor=colors.HexColor("#1A1A2E"), spaceAfter=4)))
        code = supplier.get("supplier_code", f"SPL-{supplier['id']:05d}")
        sup_data = [
            [Paragraph("<b>Supplier Code</b>", cs), code,
             Paragraph("<b>Name</b>", cs), supplier['name']],
            [Paragraph("<b>Contact</b>", cs), supplier.get("contact_person", "") or "-",
             Paragraph("<b>Phone</b>", cs), supplier.get("phone", "") or "-"],
        ]
        if supplier.get("address"):
            sup_data.append([
                Paragraph("<b>Address</b>", cs),
                Paragraph(supplier["address"], ParagraphStyle("addr", parent=cs, fontSize=9)),
                "", ""])
        sup_tbl = Table(sup_data, colWidths=[W*0.12, W*0.38, W*0.12, W*0.38])
        sup_tbl.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1A1A2E")),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("GRID", (0, 0), (-1, -2), 0.5, colors.HexColor("#E0E0F0")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8F8FF")),
        ]))
        elements.append(sup_tbl)
        elements.append(Spacer(1, 10))

        # ── PAYMENT DETAILS SECTION ──
        elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E0E0F0")))
        elements.append(Spacer(1, 4))
        elements.append(Paragraph("<b>PAYMENT DETAILS</b>",
            ParagraphStyle("sec_h", parent=cs, fontSize=11,
                           textColor=colors.HexColor("#1A1A2E"), spaceAfter=4)))

        txn_type = txn.get("transaction_type", "").replace("_", " ").title()
        amt = txn.get('debit') or txn.get('credit') or 0
        amt_words = _num_to_words(amt)

        header_row = ["Description", "Details"]
        pay_rows = [
            ["Transaction Type", txn_type],
            ["Reference #", txn.get("reference_number", "") or "-"],
            ["Description", txn.get("description", "") or "-"],
        ]
        pay_data = [header_row] + pay_rows
        pay_tbl = Table(pay_data, colWidths=[W*0.3, W*0.7])
        pay_tbl.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1A1A2E")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6C63FF")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E0E0F0")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F8FF")]),
        ]))
        elements.append(pay_tbl)
        elements.append(Spacer(1, 8))

        # ── AMOUNT BOX ──
        amount_data = [
            ["Total Amount", f"{sym} {amt:.2f}"],
            ["In Words", f"{sym} {amt_words} Only"],
        ]
        amt_tbl = Table(amount_data, colWidths=[W*0.25, W*0.75])
        amt_tbl.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (0, 0), "Helvetica-Bold"),
            ("FONTNAME", (1, 0), (1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Oblique"),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F0F0FF")),
            ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#FAFAFA")),
            ("TEXTCOLOR", (1, 0), (1, 0), colors.HexColor("#6C63FF")),
            ("FONTSIZE", (1, 0), (1, 0), 14),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D0D0E8")),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ]))
        elements.append(amt_tbl)
        elements.append(Spacer(1, 10))

        # ── BALANCE BREAKDOWN ──
        elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E0E0F0")))
        elements.append(Spacer(1, 4))
        elements.append(Paragraph("<b>BALANCE SUMMARY</b>",
            ParagraphStyle("sec_h", parent=cs, fontSize=11,
                           textColor=colors.HexColor("#1A1A2E"), spaceAfter=4)))

        amt = txn.get('debit') or txn.get('credit') or 0
        is_debit = txn.get('debit', 0) > 0
        running = txn.get('running_balance', 0)
        prev_bal = running - (txn.get('debit', 0) or 0) + (txn.get('credit', 0) or 0)
        minus = "\u2212"
        plus = "+"

        bal_rows = [
            [Paragraph("Previous Balance", ParagraphStyle("bl", parent=cs, fontSize=10)),
             Paragraph(f"{sym} {prev_bal:.2f}", ParagraphStyle("br", parent=cs, fontSize=10, alignment=2))],
            [Paragraph(f"This {txn_type}", ParagraphStyle("bl", parent=cs, fontSize=10,
                       textColor=colors.HexColor("#E74C3C") if is_debit else colors.HexColor("#27AE60"))),
             Paragraph(f"{plus if is_debit else minus} {sym} {amt:.2f}", ParagraphStyle("br", parent=cs,
                       fontSize=10, alignment=2, fontName="Helvetica-Bold",
                       textColor=colors.HexColor("#E74C3C") if is_debit else colors.HexColor("#27AE60")))],
        ]
        out = supplier.get("outstanding_balance", 0)
        bal_color = colors.HexColor("#FF5252") if out > 0 else (
                    colors.HexColor("#6C63FF") if out < 0 else colors.HexColor("#27AE60"))
        if out > 0:
            rem_label = "Remaining Outstanding"
        elif out < 0:
            rem_label = "Advance Balance"
        else:
            rem_label = "Balance Settled"
        bal_rows.append([
            Paragraph(f"<b>{rem_label}</b>", ParagraphStyle("blb", parent=cs, fontSize=11,
                       fontName="Helvetica-Bold", textColor=bal_color)),
            Paragraph(f"<b>{sym} {running:.2f}</b>", ParagraphStyle("brb", parent=cs, fontSize=11,
                       alignment=2, fontName="Helvetica-Bold", textColor=bal_color)),
        ])

        bal_tbl = Table(bal_rows, colWidths=[W*0.55, W*0.45])
        bal_tbl.setStyle(TableStyle([
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("LINEABOVE", (2, 2), (2, 2), 1, colors.HexColor("#D0D0E8")),
            ("LINEBELOW", (0, 1), (-1, 1), 0.5, colors.HexColor("#E0E0F0")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#FAFAFA")),
            ("BACKGROUND", (0, 2), (-1, 2), colors.HexColor("#F5F5FF")),
        ]))
        elements.append(bal_tbl)
        elements.append(Spacer(1, 15))

        # ── SIGNATURE ──
        sig_data = [
            ["", "", ""],
            ["", "", Paragraph(f"<b>Authorized Signature</b>",
                 ParagraphStyle("sig", parent=cs, fontSize=10, alignment=2))],
        ]
        sig_tbl = Table(sig_data, colWidths=[W*0.4, W*0.2, W*0.4])
        sig_tbl.setStyle(TableStyle([
            ("LINEABOVE", (2, 1), (2, 1), 1, colors.HexColor("#1A1A2E")),
            ("TOPPADDING", (0, 1), (-1, -1), 4),
        ]))
        elements.append(sig_tbl)

        # ── FOOTER ──
        elements.append(Spacer(1, 8))
        elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E0E0F0")))
        elements.append(Spacer(1, 4))
        elements.append(Paragraph(footer_msg,
            ParagraphStyle("ftr", parent=cs, fontSize=9,
                           textColor=colors.HexColor("#999"), alignment=1)))
        elements.append(Paragraph("This is a computer-generated receipt.",
            ParagraphStyle("ftr2", parent=cs, fontSize=8,
                           textColor=colors.HexColor("#BBB"), alignment=1)))

        doc.build(elements)
        return True
    except Exception:
        return False


def generate_supplier_statement(stmt, filepath, config):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm

        supplier = stmt["supplier"]
        store_name = config.get("store_name", "My Superstore")
        sym = config.get("currency_symbol", "Rs.")

        doc = SimpleDocTemplate(filepath, pagesize=A4,
                                topMargin=15*mm, bottomMargin=15*mm,
                                leftMargin=15*mm, rightMargin=15*mm)
        styles = getSampleStyleSheet()
        cs = ParagraphStyle("cs", parent=styles["Normal"], fontSize=9, leading=13)

        elements = []
        elements.append(Paragraph(store_name, ParagraphStyle("title", parent=cs, fontSize=18,
                           textColor=colors.HexColor("#1A1A2E"), fontName="Helvetica-Bold",
                           alignment=1)))
        elements.append(Spacer(1, 6))
        elements.append(Paragraph("<b>Account Statement</b>", ParagraphStyle("sub", parent=cs,
                           fontSize=12, textColor=colors.HexColor("#6C63FF"), alignment=1)))
        elements.append(Spacer(1, 10))

        info_style = ParagraphStyle("info", parent=cs, fontSize=9, textColor=colors.HexColor("#5A5A7A"))
        code = supplier.get("supplier_code", f"SPL-{supplier['id']:05d}")
        elements.append(Paragraph(f"Supplier: <b>{code} - {supplier['name']}</b>", info_style))
        if supplier.get("contact_person"):
            elements.append(Paragraph(f"Contact: {supplier['contact_person']}", info_style))
        if supplier.get("phone"):
            elements.append(Paragraph(f"Phone: {supplier['phone']}", info_style))
        if supplier.get("address"):
            elements.append(Paragraph(f"Address: {supplier['address']}", info_style))
        elements.append(Spacer(1, 6))

        open_bal = supplier.get("opening_balance", 0)
        summary_data = [
            ["Opening Balance", f"{sym} {open_bal:.2f}",
             "Closing Balance", f"{sym} {stmt['closing_balance']:.2f}"],
            ["Total Debit", f"{sym} {stmt['total_debit']:.2f}",
             "Total Credit", f"{sym} {stmt['total_credit']:.2f}"],
        ]
        t = Table(summary_data, colWidths=[100, 90, 100, 90])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F5F5FF")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1A1A2E")),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D0D0E8")),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ]))
        elements.append(t)
        elements.append(Spacer(1, 10))

        elements.append(Paragraph("<b>Transaction Details</b>", ParagraphStyle("sec", parent=cs,
                           fontSize=10, textColor=colors.HexColor("#6C63FF"))))
        elements.append(Spacer(1, 4))

        header = ["Date", "Type", "Ref #", "Description", "Debit", "Credit", "Balance"]
        data = [header]
        for e in stmt["entries"]:
            data.append([
                e.get("transaction_date", "")[:10],
                e["transaction_type"].replace("_", " ").title(),
                e.get("reference_number", ""),
                e.get("description", "")[:40],
                f"{sym} {e['debit']:.2f}" if e["debit"] else "",
                f"{sym} {e['credit']:.2f}" if e["credit"] else "",
                f"{sym} {e['running_balance']:.2f}",
            ])
        col_w = [65, 80, 65, 150, 65, 65, 65]
        t = Table(data, colWidths=col_w, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6C63FF")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D5D8DC")),
            ("ALIGN", (4, 1), (-1, -1), "RIGHT"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F8FC")]),
        ]))
        elements.append(t)
        elements.append(Spacer(1, 10))

        out = stmt["closing_balance"]
        out_text = f"Outstanding: {sym} {out:.2f}" if out > 0 else f"Advance: {sym} {abs(out):.2f}"
        elements.append(Paragraph(out_text, ParagraphStyle("out", parent=cs, fontSize=11,
                           textColor=colors.HexColor("#FF5252") if out > 0 else colors.HexColor("#6C63FF"),
                           fontName="Helvetica-Bold", alignment=2)))

        doc.build(elements)
        return True
    except Exception:
        return False
