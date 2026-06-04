import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

if __name__ == "__main__":
    from entry import App, global_exception_handler
    sys.excepthook = global_exception_handler
    app = App()
    app.mainloop()
