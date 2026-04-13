from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from app_config import AppSettings, application_dir, data_dir, default_config_path, load_settings, save_settings
from app_metadata import APP_NAME, APP_VERSION


class SettingsApp:
    def __init__(self, config_path: str | None = None) -> None:
        self._settings, self._config_path = load_settings(config_path)
        self._root = tk.Tk()
        self._root.title(f"{APP_NAME} - Configuracao")
        self._root.geometry("760x430")
        self._root.resizable(False, False)
        self._configure_styles()

        self._watch_dir_var = tk.StringVar(value=self._settings.watch_dir)
        self._scan_interval_var = tk.StringVar(value=str(self._settings.scan_interval))
        self._state_file_var = tk.StringVar(value=self._settings.state_file)
        self._log_file_var = tk.StringVar(value=self._settings.log_file)
        self._status_var = tk.StringVar(value=f"Config: {self._config_path}")

        self._build_layout()

    def _configure_styles(self) -> None:
        style = ttk.Style(self._root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        self._root.configure(bg="#f4f7fb")
        style.configure("Root.TFrame", background="#f4f7fb")
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("Header.TLabel", background="#f4f7fb", foreground="#0b1f33", font=("Segoe UI", 20, "bold"))
        style.configure("Subheader.TLabel", background="#f4f7fb", foreground="#526277", font=("Segoe UI", 10))
        style.configure("Body.TLabel", background="#ffffff", foreground="#243447", font=("Segoe UI", 10))
        style.configure("Meta.TLabel", background="#ffffff", foreground="#607086", font=("Segoe UI", 9))
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"))
        style.configure("Secondary.TButton", font=("Segoe UI", 10))

    def _build_layout(self) -> None:
        frame = ttk.Frame(self._root, padding=24, style="Root.TFrame")
        frame.pack(fill=tk.BOTH, expand=True)
        frame.columnconfigure(0, weight=1)

        header = ttk.Frame(frame, style="Root.TFrame")
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text=APP_NAME, style="Header.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text=(
                "Configure a pasta de exportacao, revise onde o sistema guarda logs e estado local "
                "e inicie o monitor com um clique."
            ),
            style="Subheader.TLabel",
            wraplength=680,
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Label(header, text=f"Versao {APP_VERSION}", style="Subheader.TLabel").grid(
            row=2, column=0, sticky="w", pady=(6, 0)
        )

        card = ttk.Frame(frame, padding=20, style="Card.TFrame")
        card.grid(row=1, column=0, sticky="nsew", pady=(18, 0))
        card.columnconfigure(1, weight=1)

        ttk.Label(card, text="Pasta monitorada", style="Body.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))
        ttk.Entry(card, textvariable=self._watch_dir_var, width=68).grid(
            row=0, column=1, sticky="ew", pady=(0, 8)
        )
        ttk.Button(card, text="Selecionar", command=self._select_watch_dir, style="Secondary.TButton").grid(
            row=0, column=2, padx=(12, 0), pady=(0, 8)
        )

        ttk.Label(
            card,
            text="Escolha a pasta onde o sistema externo cria novas pastas de tomografia.",
            style="Meta.TLabel",
            wraplength=520,
        ).grid(row=1, column=1, columnspan=2, sticky="w")

        ttk.Label(card, text="Intervalo de verificacao (segundos)", style="Body.TLabel").grid(
            row=2, column=0, sticky="w", pady=(18, 8)
        )
        ttk.Entry(card, textvariable=self._scan_interval_var, width=12).grid(
            row=2, column=1, sticky="w", pady=(18, 8)
        )

        ttk.Label(card, text="Arquivo de estado", style="Body.TLabel").grid(row=3, column=0, sticky="w", pady=8)
        ttk.Entry(card, textvariable=self._state_file_var, state="readonly", width=68).grid(
            row=3, column=1, columnspan=2, sticky="ew", pady=8
        )

        ttk.Label(card, text="Arquivo de log", style="Body.TLabel").grid(row=4, column=0, sticky="w", pady=8)
        ttk.Entry(card, textvariable=self._log_file_var, state="readonly", width=68).grid(
            row=4, column=1, columnspan=2, sticky="ew", pady=8
        )

        actions = ttk.Frame(card, style="Card.TFrame")
        actions.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(18, 0))
        for index in range(5):
            actions.columnconfigure(index, weight=1)

        ttk.Button(actions, text="Salvar", command=self._save, style="Secondary.TButton").grid(
            row=0, column=0, padx=(0, 8), sticky="ew"
        )
        ttk.Button(actions, text="Salvar e iniciar", command=self._save_and_launch, style="Primary.TButton").grid(
            row=0, column=1, padx=8, sticky="ew"
        )
        ttk.Button(actions, text="Abrir pasta de dados", command=self._open_data_dir, style="Secondary.TButton").grid(
            row=0, column=2, padx=8, sticky="ew"
        )
        ttk.Button(actions, text="Abrir log", command=self._open_log_file, style="Secondary.TButton").grid(
            row=0, column=3, padx=8, sticky="ew"
        )
        ttk.Button(actions, text="Fechar", command=self._root.destroy, style="Secondary.TButton").grid(
            row=0, column=4, padx=(8, 0), sticky="ew"
        )

        footer = ttk.Frame(frame, style="Root.TFrame")
        footer.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        ttk.Label(footer, textvariable=self._status_var, style="Subheader.TLabel").grid(row=0, column=0, sticky="w")

    def _select_watch_dir(self) -> None:
        selected = filedialog.askdirectory(title="Selecione a pasta de exportacao")
        if selected:
            self._watch_dir_var.set(selected)

    def _save(self) -> bool:
        try:
            settings = self._collect_settings()
        except ValueError as error:
            messagebox.showerror("Configuracao invalida", str(error))
            return False

        path = save_settings(settings, self._config_path)
        self._status_var.set(f"Configuracao salva em {path}")
        messagebox.showinfo("Configuracao salva", "As configuracoes foram salvas com sucesso.")
        return True

    def _save_and_launch(self) -> None:
        if not self._save():
            return
        self._launch_monitor()

    def _open_data_dir(self) -> None:
        target = data_dir()
        target.mkdir(parents=True, exist_ok=True)
        open_path(target)

    def _open_log_file(self) -> None:
        log_path = Path(self._log_file_var.get())
        log_path.parent.mkdir(parents=True, exist_ok=True)
        if log_path.exists():
            open_path(log_path)
            return
        open_path(log_path.parent)

    def _collect_settings(self) -> AppSettings:
        watch_dir = self._watch_dir_var.get().strip()
        if not watch_dir:
            raise ValueError("Selecione a pasta que sera monitorada.")

        watch_path = Path(watch_dir).expanduser()
        if not watch_path.exists() or not watch_path.is_dir():
            raise ValueError("A pasta selecionada nao existe ou nao e um diretorio valido.")

        scan_interval_text = self._scan_interval_var.get().strip()
        if not scan_interval_text.isdigit() or int(scan_interval_text) <= 0:
            raise ValueError("Informe um intervalo de varredura valido em segundos.")

        return AppSettings(
            watch_dir=str(watch_path),
            state_file=self._state_file_var.get(),
            log_file=self._log_file_var.get(),
            scan_interval=int(scan_interval_text),
        )

    def _launch_monitor(self) -> None:
        command = monitor_command(self._config_path)
        subprocess.Popen(command)
        self._status_var.set("Monitor iniciado com a configuracao salva.")

    def run(self) -> None:
        self._root.mainloop()


def monitor_command(config_path) -> list[str]:
    if getattr(sys, "frozen", False):
        executable = application_dir() / "RadioralMonitor.exe"
        return [str(executable), "--config", str(config_path)]
    return [sys.executable, str(application_dir() / "tray_app.py"), "--config", str(config_path)]


def open_path(target: Path) -> None:
    if sys.platform.startswith("win"):
        os.startfile(target)  # type: ignore[attr-defined]
        return
    subprocess.Popen(["xdg-open", str(target)])


def main() -> None:
    parser = argparse.ArgumentParser(description="Interface de configuracao do Radioral Monitor.")
    parser.add_argument("--config", help="Arquivo de configuracao a ser aberto.")
    args = parser.parse_args()
    default_config_path().parent.mkdir(parents=True, exist_ok=True)
    SettingsApp(config_path=args.config).run()


if __name__ == "__main__":
    main()