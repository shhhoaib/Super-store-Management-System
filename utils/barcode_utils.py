from io import BytesIO
from barcode import Code128
from barcode.writer import ImageWriter


def generate_barcode(data: str, width: int = 300, height: int = 80):
    try:
        rv = Code128(data, writer=ImageWriter())
        img = rv.render()
        img = img.resize((width, height))
        return img
    except Exception:
        return None


def generate_barcode_bytes(data: str):
    try:
        rv = Code128(data, writer=ImageWriter())
        buf = BytesIO()
        rv.write(buf)
        buf.seek(0)
        return buf
    except Exception:
        return None
