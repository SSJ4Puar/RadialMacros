#!/usr/bin/env python3
"""RadialMacros slot file editor."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import re
import os
import math

class Slot:
    def __init__(self, display_type="text", display_value="", action_type="cmd", action_value=""):
        self.display_type = display_type    # text, item, img, none
        self.display_value = display_value  # text string, item id, or img path
        self.action_type = action_type      # cmd, sub, wcmd
        self.action_value = action_value    # the command or sub filename

    def label(self):
        d = self.display_value if self.display_value else "?"
        a = self.action_value if self.action_value else "?"
        return f"[{self.display_type}] {d} → [{self.action_type}] {a}"

    @staticmethod
    def from_lua(line):
        s = Slot()
        pattern = r'(\w+)\s*=\s*(?:"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'|(\d+))'
        for m in re.finditer(pattern, line):
            key = m.group(1)
            if m.group(2) is not None:
                val = m.group(2)
            elif m.group(3) is not None:
                val = m.group(3)
            else:
                val = m.group(4)
            if key == "text":
                s.display_type = "text"
                s.display_value = val
            elif key == "item":
                s.display_type = "item"
                s.display_value = val
            elif key == "img":
                s.display_type = "img"
                s.display_value = val
            elif key == "cmd":
                s.action_type = "cmd"
                s.action_value = val
            elif key == "sub":
                s.action_type = "sub"
                s.action_value = val
            elif key == "wcmd":
                s.action_type = "wcmd"
                s.action_value = val
        return s
    
    def to_lua(self):
        parts = []
        if self.display_type == "text":
            parts.append(f'text = {self._quote(self.display_value)}')
        elif self.display_type == "item":
            parts.append(f'item = {self.display_value}')
        elif self.display_type == "img":
            parts.append(f'img = {self._quote(self.display_value)}')
        if self.action_type == "cmd":
            parts.append(f'cmd = {self._quote(self.action_value)}')
        elif self.action_type == "sub":
            parts.append(f'sub = {self._quote(self.action_value)}')
        elif self.action_type == "wcmd":
            parts.append(f'wcmd = {self._quote(self.action_value)}')
        return "{" + ", ".join(parts) + "}"
    
    def _quote(self, val):
        if '"' in val and "'" not in val:
            return f"'{val}'"
        elif '"' in val and "'" in val:
            return "'" + val.replace("'", "\\'") + "'"
        elif "'" in val and '"' not in val:
            return f'"{val}"'
        elif "'" in val:
            return '"' + val.replace('"', '\\"') + '"'
        else:
            return f'"{val}"'
 
class Editor:
    def __init__(self, root):
        self.root = root
        self.root.title("RadialMacros Editor")
        self.root.geometry("700x500")
        self.slots = []
        self.filename = None
        self.current_sub_path = None  # for sub-wheel editing

        self._build_ui()
        self.history = []  # stack of previously opened file paths

    def _build_ui(self):
        # Top bar
        top = ttk.Frame(self.root, padding=5)
        top.pack(fill="x")

        ttk.Button(top, text="Create Macro", command=self.create_macro).pack(side="left", padx=2)
        ttk.Button(top, text="Save", command=self.save).pack(side="left", padx=2)
        ttk.Button(top, text="Open", command=self.open_file).pack(side="left", padx=2)
        ttk.Button(top, text="Back", command=self.go_back).pack(side="left", padx=2)   

        self.title_label = ttk.Label(top, text="(no file)")
        self.title_label.pack(side="right", padx=5)

        # Slot list
        self.list_frame = ttk.Frame(self.root)
        self.list_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Scrollable
        self.canvas = tk.Canvas(self.list_frame)
        scrollbar = ttk.Scrollbar(self.list_frame, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def refresh(self):
        self.canvas.delete("all")
        n = len(self.slots)
        if n == 0:
            return
    
        cx, cy = 250, 250
        radius = 180
        btn_r = 40  # button radius (approx)
    
        for i, slot in enumerate(self.slots):
            angle = (i / n) * 2 * 3.14159 - 3.14159 / 2  # start at 12 o'clock
            x = cx + radius * math.cos(angle)
            y = cy + radius * math.sin(angle)
            tag = f"slot_{i}"   
 
            # Draw a circle
            self.canvas.create_oval(x - btn_r, y - btn_r, x + btn_r, y + btn_r,
                                    fill="#2a2a4a", outline="#4a4a8a", width=2, tags=tag)
            # Draw the label (truncated)
            label = slot.display_value if slot.display_value else "?"
            if len(label) > 6:
                label = label[:5] + "…"
            self.canvas.create_text(x, y - 5, text=label, fill="white", font=("Arial", 9), tags=tag)
            self.canvas.create_text(x, y + 10, text=f"[{slot.action_type}]", fill="#8888aa", font=("Arial", 8), tags=tag)
    
            # Bind click to the circle
            tag = f"slot_{i}"
            #for item in self.canvas.find_overlapping(x - btn_r, y - btn_r, x + btn_r, y + btn_r):
            #    self.canvas.itemconfig(item, tags=item.tags() + (tag,))
            self.canvas.tag_bind(tag, "<Button-1>", lambda e, idx=i: self.select_macro(idx))

    def create_macro(self):
        self.slots.append(Slot())
        self.refresh()
        self.edit_macro(len(self.slots) - 1)

    def select_macro(self, idx):
        slot = self.slots[idx]
        options = ["Edit", "Delete"]
        if slot.action_type == "sub":
            options.append("Open Sub")

        self._slot_menu(idx, options)

    def _slot_menu(self, idx, options):
        dlg = tk.Toplevel(self.root)
        dlg.title("Slot Options")
        dlg.geometry("250x200")
        dlg.transient(self.root)
        dlg.update_idletasks()
        dlg.grab_set()

        slot = self.slots[idx]
        ttk.Label(dlg, text=f"Slot {idx+1}:\n{slot.label()}").pack(pady=10)

        if "Edit" in options:
            ttk.Button(dlg, text="Edit", command=lambda: self.edit_macro(idx)).pack(pady=3)
        if "Delete" in options:
            ttk.Button(dlg, text="Delete", command=lambda: self.delete_macro(idx)).pack(pady=3)
        if "Open Sub" in options:
            ttk.Button(dlg, text="Open Sub", command=lambda: self.open_sub(idx)).pack(pady=3)

    def edit_macro(self, idx):
        slot = self.slots[idx]
        dlg = tk.Toplevel(self.root)
        dlg.title("Edit Slot")
        dlg.geometry("400x250")
        dlg.transient(self.root)
        dlg.update_idletasks()
        dlg.grab_set()

        row = 0
        ttk.Label(dlg, text="Display Type:").grid(row=row, column=0, sticky="w", padx=5, pady=5)
        d_var = tk.StringVar(value=slot.display_type)
        d_combo = ttk.Combobox(dlg, textvariable=d_var, values=["text", "item", "img", "none"], state="readonly", width=10)
        d_combo.grid(row=row, column=1, padx=5, pady=5)
        row += 1

        ttk.Label(dlg, text="Display Value:").grid(row=row, column=0, sticky="w", padx=5, pady=5)
        d_val = tk.StringVar(value=slot.display_value)
        ttk.Entry(dlg, textvariable=d_val, width=30).grid(row=row, column=1, padx=5, pady=5)
        row += 1

        ttk.Label(dlg, text="Action Type:").grid(row=row, column=0, sticky="w", padx=5, pady=5)
        a_var = tk.StringVar(value=slot.action_type)
        a_combo = ttk.Combobox(dlg, textvariable=a_var, values=["cmd", "sub", "wcmd"], state="readonly", width=10)
        a_combo.grid(row=row, column=1, padx=5, pady=5)
        row += 1

        ttk.Label(dlg, text="Action Value:").grid(row=row, column=0, sticky="w", padx=5, pady=5)
        a_val = tk.StringVar(value=slot.action_value)
        ttk.Entry(dlg, textvariable=a_val, width=30).grid(row=row, column=1, padx=5, pady=5)
        row += 1

        def save_edit():
            slot.display_type = d_var.get()
            slot.display_value = d_val.get()
            slot.action_type = a_var.get()
            slot.action_value = a_val.get()
            self.refresh()
            dlg.destroy()

        ttk.Button(dlg, text="Save", command=save_edit).grid(row=row, column=0, columnspan=2, pady=15)
        dlg.update_idletasks()
        dlg.grab_set()
        dlg.lift()
        dlg.focus_force()

    def delete_macro(self, idx):
        del self.slots[idx]
        self.refresh()

    def go_back(self):
        if self.history:
            prev = self.history.pop()
            self.open_path(prev)   

    def open_sub(self, idx):
        slot = self.slots[idx]
        sub_file = slot.action_value
        path = os.path.join(os.path.dirname(self.filename or "."), sub_file)
        if os.path.exists(path):
            self.open_path(path)
        else:
            # Create new sub file
            self.slots = []
            self.filename = path
            self.current_sub_path = sub_file
            self.title_label.config(text=sub_file + " (new)")
            self.refresh()

    def open_path(self, path):
        if self.filename and self.filename != path:
            self.history.append(self.filename)
        with open(path, "r") as f:
            content = f.read()
        self.slots = []
        for line in content.split("\n"):
            line = line.strip().rstrip(",")
            if line.startswith("{") and line.endswith("}"):
                s = Slot.from_lua(line)
                self.slots.append(s)
        self.filename = path
        self.current_sub_path = None
        self.title_label.config(text=os.path.basename(path))
        self.refresh()

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("Lua files", "*.lua"), ("All files", "*.*")])
        if path:
            self.open_path(path)

    def save(self):
        if not self.filename:
            self.filename = filedialog.asksaveasfilename(
                defaultextension=".lua",
                filetypes=[("Lua files", "*.lua")])
            if not self.filename:
                return

        lines = ["return {"]
        for slot in self.slots:
            lines.append("    " + slot.to_lua() + ",")
        lines.append("}")

        with open(self.filename, "w") as f:
            f.write("\n".join(lines) + "\n")
        messagebox.showinfo("Saved", f"Saved to {self.filename}")

if __name__ == "__main__":
    root = tk.Tk()
    app = Editor(root)
    root.mainloop()
