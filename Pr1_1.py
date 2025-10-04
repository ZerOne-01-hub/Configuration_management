import os
import socket
import tkinter as tk
from tkinter import ttk

class ShellEmulatorGUI(tk.Tk):
    PROMPT_FMT = "{user}@{host}:~$ "

    def __init__(self):
        super().__init__()

        username = os.getenv("USERNAME") or os.getenv("USER") or "user"
        try:
            hostname = socket.gethostname()
        except Exception:
            hostname = "localhost"
        self.title(f"Эмулятор - [{username}@{hostname}]")

        self.username = username
        self.hostname = hostname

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


def main():
    app = ShellEmulatorGUI()
    app.mainloop()


if __name__ == "__main__":
    main()
