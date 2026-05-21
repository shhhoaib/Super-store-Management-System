import threading


class BarcodeScanner:
    def __init__(self):
        self.available = False
        self._stop_event = threading.Event()
        try:
            import cv2
            from pyzbar import pyzbar
            self._cv2 = cv2
            self._pyzbar = pyzbar
            self.available = True
        except ImportError:
            pass

    def scan_from_camera(self, callback: callable, camera_index: int = 0):
        if not self.available:
            return
        self._stop_event.clear()

        def _scan():
            cap = self._cv2.VideoCapture(camera_index)
            while not self._stop_event.is_set():
                ret, frame = cap.read()
                if not ret:
                    break
                barcodes = self._pyzbar.decode(frame)
                for barcode in barcodes:
                    data = barcode.data.decode("utf-8")
                    if data:
                        callback(data)
                        self._stop_event.set()
                        break
            cap.release()

        thread = threading.Thread(target=_scan, daemon=True)
        thread.start()

    def scan_from_image(self, image_path: str):
        if not self._available:
            return None
        try:
            from PIL import Image
            img = Image.open(image_path)
            barcodes = self._pyzbar.decode(img)
            if barcodes:
                return barcodes[0].data.decode("utf-8")
        except Exception:
            pass
        return None

    def stop_scanning(self):
        self._stop_event.set()

    def is_available(self) -> bool:
        return self.available
