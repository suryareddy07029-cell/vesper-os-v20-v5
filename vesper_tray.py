"""Windows System-Tray Launcher for VESPER OS v7 (packages cleanly into VesperOS.exe via PyInstaller)."""

import threading
import webbrowser
import uvicorn
from backend.config import settings


def start_server():
    uvicorn.run("backend.server:app", host=settings.HOST, port=settings.PORT, log_level="warning")


def main():
    t = threading.Thread(target=start_server, daemon=True)
    t.start()
    url = f"http://127.0.0.1:{settings.PORT}"
    webbrowser.open(url)
    try:
        import pystray  # type: ignore
        from PIL import Image, ImageDraw  # type: ignore

        img = Image.new("RGB", (64, 64), "#040811")
        d = ImageDraw.Draw(img)
        d.ellipse((10, 10, 54, 54), outline="#00e5ff", width=5)
        menu = pystray.Menu(
            pystray.MenuItem("Open VESPER HUD", lambda: webbrowser.open(url)),
            pystray.MenuItem("Quit VESPER", lambda icon, item: icon.stop()),
        )
        pystray.Icon("VESPER_OS", img, "VESPER OS v7", menu).run()
    except ImportError:
        print(f"VESPER OS v7 running at {url} (install `pystray` and `pillow` for Windows system tray icon).")
        t.join()


if __name__ == "__main__":
    main()
