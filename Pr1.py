import os
import socket
import tkinter as tk
from tkinter import ttk
import argparse
import zipfile
import hashlib
import io


class ShellEmulatorGUI(tk.Tk):
    PROMPT_FMT = "{user}@{host}:~$ "

    def __init__(self, vfs_path=None, script_path=None):
        super().__init__()

        print("Отладка параметров запуска")
        print(f"VFS путь: {vfs_path or '(не задан)'}")
        print(f"Скрипт: {script_path or '(не задан)'}")

        username = os.getenv("USERNAME") or os.getenv("USER") or "user"
        try:
            hostname = socket.gethostname()
        except Exception:
            hostname = "localhost"
        self.title(f"Эмулятор - {username}@{hostname}")

        self.username = username
        self.hostname = hostname
        self.vfs_name = None
        self.vfs_hash = None
        self.vfs_files = None

        if vfs_path:
            if os.path.isfile(vfs_path):
                self._load_vfs(vfs_path)
            else:
                print(f"Ошибка: VFS файл не найден: {vfs_path}")
                self.vfs_files = None
        else:
            print("Отладка: VFS не задан — используется виртуальное окружение (пустая файловая система)")

        self.geometry("800x480")
        self.minsize(560, 320)

        root = ttk.Frame(self)
        root.pack(fill=tk.BOTH, expand=True)

        self.out = tk.Text(
            root, wrap="word",
            font=("Consolas", 12) if os.name == "nt" else ("Menlo", 12),
            state=tk.DISABLED
        )
        self.out.pack(fill=tk.BOTH, expand=True, padx=8, pady=(8, 4))

        bottom = ttk.Frame(root)
        bottom.pack(fill=tk.X, padx=8, pady=(0, 8))

        self.var = tk.StringVar()
        self.entry = ttk.Entry(bottom, textvariable=self.var)
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.entry.bind("<Return>", self._on_enter)
        self.entry.focus_set()

        ttk.Button(bottom, text="Ввод", command=self._submit).pack(side=tk.LEFT, padx=(8, 0))

        self._write(self._prompt())

        if script_path:
            if os.path.isfile(script_path):
                self._run_startup_script(script_path)
            else:
                self._writeln(f"Ошибка: Скрипт не найден: {script_path}")

    def _prompt(self) -> str:
        return self.PROMPT_FMT.format(user=self.username, host=self.hostname)

    def _write(self, s: str):
        self.out.config(state=tk.NORMAL)
        self.out.insert(tk.END, s)
        self.out.see(tk.END)
        self.out.config(state=tk.DISABLED)

    def _writeln(self, s: str = ""):
        self._write(s + "\n")

    def _load_vfs(self, path: str):
        self.vfs_name = os.path.basename(path)
        try:
            with open(path, "rb") as f:
                data = f.read()
                self.vfs_hash = hashlib.sha256(data).hexdigest()
                with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
                    self.vfs_files = zf.namelist()
            print(f"VFS загружен: {self.vfs_name}, файлов: {len(self.vfs_files)}")
        except Exception as e:
            print(f"Ошибка загрузки VFS: {e}")
            self.vfs_files = None

    def _on_enter(self, _event=None):
        self._submit()

    def _submit(self):
        cmdline = self.var.get()
        self.var.set("")
        self._write(self._prompt() + cmdline + "\n")
        parts = cmdline.strip().split()
        if not parts:
            self._write(self._prompt())
            self.entry.focus_set()
            return
        command, *args = parts
        self._handle_command(command, args)

    def _handle_command(self, command, args):
        if command == "ls":
            args_str = ", ".join(args) if args else "(нет аргументов)"
            self._writeln(f"Команда ls: {args_str}")
        elif command == "cd":
            args_str = ", ".join(args) if args else "(нет аргументов)"
            self._writeln(f"Команда cd: {args_str}")
        elif command == "vfs-info":
            if self.vfs_files is not None:
                self._writeln(f"Имя VFS: {self.vfs_name}")
                self._writeln(f"SHA-256: {self.vfs_hash}")
                self._writeln(f"Количество файлов: {len(self.vfs_files)}")
            else:
                self._writeln("VFS не загружена.")
        elif command == "exit":
            self._writeln("Выход.")
            self.after(100, self.destroy)
            return
        else:
            self._writeln(f"Неизвестная команда: {command}")
        self._write(self._prompt())
        self.entry.focus_set()

    def _run_startup_script(self, script_path: str):
        try:
            with open(script_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except Exception as e:
            self._writeln(f"Ошибка: Не удалось прочитать скрипт: {e}")
            return

        self._writeln("\n=== Запуск стартового скрипта ===")

        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            self._write(self._prompt() + line + "\n")
            parts = line.split()
            if not parts:
                continue
            command, *args = parts
            try:
                self._handle_command(command, args)
            except Exception as e:
                self._writeln(f"Ошибка в строке {line_num}: {e}")

        self._writeln("=== Скрипт выполнен ===")
        self._write(self._prompt())
        self.entry.focus_set()


def main():
    parser = argparse.ArgumentParser(description="Эмулятор оболочки с поддержкой VFS и скриптов")
    parser.add_argument("-vfs", type=str, help="Путь к виртуальной файловой системе (ZIP)")
    parser.add_argument("-script", type=str, help="Путь к стартовому скрипту")
    args = parser.parse_args()

    app = ShellEmulatorGUI(vfs_path=args.vfs, script_path=args.script)
    app.mainloop()


if __name__ == "__main__":
    main()
