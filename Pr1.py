import os
import socket
import tkinter as tk
from tkinter import ttk
import argparse
import zipfile
import hashlib
import io


class ShellEmulatorGUI(tk.Tk):
    PROMPT_FMT = "{user}@{host}:{cwd}$ "

    def __init__(self, vfs_path=None, script_path=None):
        super().__init__()
        username = os.getenv("USERNAME") or os.getenv("USER") or "user"
        try:
            hostname = socket.gethostname()
        except Exception:
            hostname = "localhost"
        self.title(f"Эмулятор - {username}@{hostname}")

        self.username = username
        self.hostname = hostname
        self.cwd = "/"  # текущая директория в VFS

        self.vfs_files = {}  # словарь виртуальной файловой системы
        self.vfs_name = None
        self.vfs_hash = None

        if vfs_path and os.path.isfile(vfs_path):
            self._load_vfs(vfs_path)
        elif vfs_path:
            print(f"Ошибка: VFS не найден: {vfs_path}")
        else:
            print("Внимание: VFS не задан, используется пустая файловая система.")

        self.geometry("900x500")
        self.minsize(640, 360)

        root = ttk.Frame(self)
        root.pack(fill=tk.BOTH, expand=True)

        self.out = tk.Text(root, wrap="word",
                           font=("Consolas", 12) if os.name == "nt" else ("Menlo", 12),
                           state=tk.DISABLED)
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

        if script_path and os.path.isfile(script_path):
            self._run_startup_script(script_path)
        elif script_path:
            self._writeln(f"Ошибка: Скрипт не найден: {script_path}")

    def _prompt(self):
        return self.PROMPT_FMT.format(user=self.username, host=self.hostname, cwd=self.cwd)

    def _write(self, s):
        self.out.config(state=tk.NORMAL)
        self.out.insert(tk.END, s)
        self.out.see(tk.END)
        self.out.config(state=tk.DISABLED)

    def _writeln(self, s=""):
        self._write(s + "\n")

    def _load_vfs(self, path):
        self.vfs_name = os.path.basename(path)
        with open(path, "rb") as f:
            data = f.read()
            self.vfs_hash = hashlib.sha256(data).hexdigest()
            with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
                for name in zf.namelist():
                    parts = name.strip("/").split("/")
                    curr = self.vfs_files
                    for i, part in enumerate(parts):
                        if i == len(parts) - 1:
                            if name.endswith("/"):
                                curr[part] = {"type": "dir", "children": {}}
                            else:
                                curr[part] = {"type": "file", "data": zf.read(name).decode("utf-8", errors="ignore")}
                        else:
                            if part not in curr:
                                curr[part] = {"type": "dir", "children": {}}
                            curr = curr[part]["children"]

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
        self._handle_command(command, args)
        self._write(self._prompt())

    def _get_node(self, path_parts):
        node = self.vfs_files
        for part in path_parts:
            if part in node and node[part]["type"] == "dir":
                node = node[part]["children"]
            elif part in node and node[part]["type"] == "file":
                node = node[part]
            else:
                return None
        return node

    def _resolve_path_parts(self, path):
        if path.startswith("/"):
            parts = [p for p in path.strip("/").split("/") if p]
        else:
            cwd_parts = [p for p in self.cwd.strip("/").split("/") if p]
            parts = cwd_parts + [p for p in path.strip("/").split("/") if p]
        return parts

    def _handle_command(self, cmd, args):
        if cmd == "ls":
            path = args[0] if args else ""
            parts = self._resolve_path_parts(path)
            node = self._get_node(parts) or {}
            if isinstance(node, dict):
                items = []
                for key, val in node.items():
                    if val["type"] == "dir":
                        items.append(key + "/")
                    else:
                        items.append(key)
                self._writeln(" ".join(sorted(items)) or "(пусто)")
            else:
                self._writeln("Папка не найдена.")

        elif cmd == "cd":
            path = args[0] if args else "/"
            if path == "/":
                self.cwd = "/"
                return
            parts = self._resolve_path_parts(path)
            node = self.vfs_files
            found = True
            for part in parts:
                if part in node and node[part]["type"] == "dir":
                    node = node[part]["children"]
                else:
                    found = False
                    break
            if found:
                self.cwd = "/" + "/".join(parts)
            else:
                self._writeln("Ошибка: директория не найдена.")

        elif cmd == "cat":
            if not args:
                self._writeln("Ошибка: укажите имя файла.")
                return
            parts = self._resolve_path_parts(args[0])
            *dirs, file_name = parts
            node = self._get_node(dirs) if dirs else self.vfs_files
            if node and file_name in node and node[file_name]["type"] == "file":
                self._writeln(node[file_name]["data"])
            else:
                self._writeln("Ошибка: файл не найден.")

        elif cmd == "mkdir":
            if not args:
                self._writeln("Ошибка: укажите имя папки.")
                return
            parts = self._resolve_path_parts(args[0])
            node = self.vfs_files
            for part in parts[:-1]:
                node = node[part]["children"]
            node[parts[-1]] = {"type": "dir", "children": {}}
            self._writeln(f"Папка создана: {args[0]}")

        elif cmd == "touch":
            if not args:
                self._writeln("Ошибка: укажите имя файла.")
                return
            parts = self._resolve_path_parts(args[0])
            node = self.vfs_files
            for part in parts[:-1]:
                node = node[part]["children"]
            node[parts[-1]] = {"type": "file", "data": ""}
            self._writeln(f"Файл создан: {args[0]}")

        elif cmd == "vfs-info":
            if self.vfs_name:
                self._writeln(f"Имя VFS: {self.vfs_name}")
                self._writeln(f"SHA-256: {self.vfs_hash}")
            else:
                self._writeln("VFS не загружена.")

        elif cmd == "du":
            def size_recursive(node):
                if node["type"] == "file":
                    return len(node["data"])
                return sum(size_recursive(child) for child in node["children"].values())
            total = sum(size_recursive(n) for n in self.vfs_files.values())
            self._writeln(f"Общий размер файлов: {total} байт")

        elif cmd == "who":
            self._writeln(f"Пользователь: {self.username}@{self.hostname}")

        elif cmd == "exit":
            self._writeln("Выход.")
            self.after(100, self.destroy)

        else:
            self._writeln(f"Неизвестная команда: {cmd}")

    def _run_startup_script(self, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except Exception as e:
            self._writeln(f"Ошибка: {e}")
            return
        self._writeln("\n=== Запуск скрипта ===")
        for n, line in enumerate(lines, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            self._write(self._prompt() + line + "\n")
            parts = line.split()
            cmd, *args = parts
            try:
                self._handle_command(cmd, args)
            except Exception as e:
                self._writeln(f"Ошибка в строке {n}: {e}")
        self._writeln("=== Скрипт завершён ===")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-vfs", type=str, help="Путь к VFS (ZIP)")
    parser.add_argument("-script", type=str, help="Путь к стартовому скрипту")
    args = parser.parse_args()

    app = ShellEmulatorGUI(vfs_path=args.vfs, script_path=args.script)
    app.mainloop()


if __name__ == "__main__":
    main()
