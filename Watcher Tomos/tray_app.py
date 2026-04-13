from __future__ import annotations

import logging
import os
from pathlib import Path
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox

from app_config import AppSettings, data_dir, load_settings
from app_metadata import APP_NAME, APP_VERSION
from main import configure_logger
from notifier import AlertService
from state_store import PendingExamRegistry
from watcher import FolderMonitorService

try:
    from PIL import Image, ImageDraw
    import pystray
except ImportError:  # pragma: no cover - optional at development time
    Image = None
    ImageDraw = None
    pystray = None


class TrayMonitorApp:
    def __init__(self, config_path: str | None = None) -> None:
        self._config_path = config_path
        self._icon = None
        self._service: FolderMonitorService | None = None
        self._thread: threading.Thread | None = None
        self._status = "Inicializando"
        self._lock = threading.Lock()

    def run(self) -> None:
        if pystray is None or Image is None or ImageDraw is None:
            raise SystemExit("pystray e pillow sao necessarios para executar o aplicativo de bandeja.")

        self._icon = pystray.Icon(
            "radioral-monitor",
            self._build_icon_image(),
            f"{APP_NAME} {APP_VERSION}",
            menu=pystray.Menu(
                pystray.MenuItem(lambda _: self._status_label(), lambda icon, item: None, enabled=False),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Iniciar monitor", self._start_monitor, enabled=lambda _: not self._is_running()),
                pystray.MenuItem("Parar monitor", self._stop_monitor, enabled=lambda _: self._is_running()),
                pystray.MenuItem("Abrir configuracao", self._open_settings),
                pystray.MenuItem("Abrir pasta de dados", self._open_data_folder),
                pystray.MenuItem("Abrir log", self._open_log_file),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Sair", self._quit),
            ),
        )

        self._try_autostart()
        self._icon.run()

    def _status_label(self) -> str:
        return f"Status: {self._status}"

    def _is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _try_autostart(self) -> None:
        settings, _ = load_settings(self._config_path)
        if not settings.watch_dir or not Path(settings.watch_dir).exists():
            self._status = "Configuracao necessaria"
            self._notify_user(
                "Configuracao inicial",
                "Selecione a pasta monitorada na tela de configuracao para iniciar o sistema.",
            )
            self._open_settings(None, None)
            return
        self._start_monitor(None, None)

    def _start_monitor(self, icon, item) -> None:
        with self._lock:
            if self._is_running():
                self._status = "Monitorando"
                self._refresh_menu()
                return

            settings, config_path = load_settings(self._config_path)
            if not settings.watch_dir or not Path(settings.watch_dir).exists():
                self._status = "Configuracao invalida"
                self._notify_user(
                    "Configuracao invalida",
                    "A pasta monitorada nao existe. Revise a configuracao antes de iniciar.",
                )
                self._open_settings(None, None)
                self._refresh_menu()
                return

            logger = configure_logger(settings.log_file)
            logger.info("Configuracao carregada a partir de %s.", config_path)
            registry = PendingExamRegistry(settings.state_file, logger=logger)
            alert_service = AlertService(logger=logger)
            self._service = FolderMonitorService(
                watch_dir=settings.watch_dir,
                registry=registry,
                alert_service=alert_service,
                logger=logger,
                scan_interval_seconds=settings.scan_interval,
            )

            self._thread = threading.Thread(target=self._run_service, name="radioral-monitor", daemon=True)
            self._thread.start()
            self._status = f"Monitorando {Path(settings.watch_dir).name}"
            self._notify_user(APP_NAME, "Monitor iniciado em segundo plano.")
            self._refresh_menu()

    def _run_service(self) -> None:
        service = self._service
        if service is None:
            return

        try:
            service.start()
        except Exception as error:  # pragma: no cover - defensive runtime path
            self._status = "Erro no monitor"
            logger = logging.getLogger("radioral.monitor")
            logger.exception("Falha no monitor de pastas: %s", error)
            self._notify_user("Erro no monitor", str(error))
        finally:
            self._service = None
            self._thread = None
            if self._status.startswith("Monitorando"):
                self._status = "Parado"
            self._refresh_menu()

    def _stop_monitor(self, icon, item) -> None:
        with self._lock:
            service = self._service
            thread = self._thread
            if service is None:
                self._status = "Parado"
                self._refresh_menu()
                return

            service.stop()
            if thread is not None:
                thread.join(timeout=5)

            self._service = None
            self._thread = None
            self._status = "Parado"
            self._notify_user(APP_NAME, "Monitor interrompido.")
            self._refresh_menu()

    def _open_settings(self, icon, item) -> None:
        subprocess.Popen(settings_command(self._config_path))

    def _open_data_folder(self, icon, item) -> None:
        target = data_dir()
        target.mkdir(parents=True, exist_ok=True)
        open_path(target)

    def _open_log_file(self, icon, item) -> None:
        settings, _ = load_settings(self._config_path)
        target = Path(settings.log_file)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            open_path(target)
            return
        open_path(target.parent)

    def _quit(self, icon, item) -> None:
        self._stop_monitor(icon, item)
        if self._icon is not None:
            self._icon.stop()

    def _refresh_menu(self) -> None:
        if self._icon is not None:
            self._icon.update_menu()

    def _notify_user(self, title: str, message: str) -> None:
        if self._icon is not None:
            try:
                self._icon.notify(message, title)
                return
            except Exception:
                pass

        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo(title, message)
        root.destroy()

    @staticmethod
    def _build_icon_image():
        image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((4, 4, 60, 60), radius=16, fill="#0f4c81")
        draw.rounded_rectangle((10, 10, 54, 54), radius=12, fill="#2f7fbf")
        draw.ellipse((18, 14, 46, 38), fill="#ffffff")
        draw.rounded_rectangle((20, 28, 44, 50), radius=8, fill="#ffffff")
        draw.rectangle((24, 22, 28, 46), fill="#2f7fbf")
        draw.rectangle((36, 22, 40, 46), fill="#2f7fbf")
        return image


def settings_command(config_path: str | None) -> list[str]:
    if getattr(sys, "frozen", False):
        executable = Path(sys.executable).resolve().parent / "RadioralMonitorSettings.exe"
        if config_path:
            return [str(executable), "--config", str(config_path)]
        return [str(executable)]

    command = [sys.executable, str(Path(__file__).resolve().parent / "settings_app.py")]
    if config_path:
        command.extend(["--config", str(config_path)])
    return command


def open_path(target: Path) -> None:
    if sys.platform.startswith("win"):
        os.startfile(target)  # type: ignore[attr-defined]
        return
    subprocess.Popen(["xdg-open", str(target)])


def main() -> None:
    config_path = None
    if len(sys.argv) >= 3 and sys.argv[1] == "--config":
        config_path = sys.argv[2]
    TrayMonitorApp(config_path=config_path).run()


if __name__ == "__main__":
    main()