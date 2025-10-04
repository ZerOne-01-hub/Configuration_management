import os
import socket
import tkinter as tk
from tkinter import ttk
import argparse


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

        self.vfs_path = vfs_path
        if vfs_path:
            if os.path.isdir(vfs_path):
                print(f"Отладка VFS загружен из: {vfs_path}")
            else:
                print(f"Ошибка VFS путь не существует: {vfs_path}")
                self.vfs_path = None
        else:
            print("Отладка VFS не задан — используется виртуальное окружение")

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

        if command in ("ls", "cd"):
            args_str = ", ".join(args) if args else "(нет аргументов)"
            self._writeln(f"Команда: {command}, аргументы: {args_str}")
        elif command == "exit":
            self._writeln("Выход.")
            self.after(50, self.destroy)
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
                self._write(self._prompt())
                continue

            command, *args = parts

            if command in ("ls", "cd"):
                args_str = ", ".join(args) if args else "(нет аргументов)"
                self._writeln(f"Команда: {command}, аргументы: {args_str}")
            elif command == "exit":
                self._writeln("Выход.")
                self.after(1000, self.destroy)
                return
            else:
                self._writeln(f"Неизвестная команда: {command}")

        self._writeln("=== Скрипт выполнен ===")
        self._write(self._prompt())
        self.entry.focus_set()


def main():
    parser = argparse.ArgumentParser(description="Эмулятор оболочки с поддержкой VFS и скриптов")
    parser.add_argument("-vfs", type=str, help="Путь к виртуальной файловой системе")
    parser.add_argument("-script", type=str, help="Путь к стартовому скрипту")

    args = parser.parse_args()

    app = ShellEmulatorGUI(vfs_path=args.vfs, script_path=args.script)
    app.mainloop()


if __name__ == "__main__":
    main()
