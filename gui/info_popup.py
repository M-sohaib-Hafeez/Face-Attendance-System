
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import os

import theme

FIELD_LABELS = [
    ("roll_no", "Roll No."),
    ("father_name", "Father Name"),
    ("gender", "Gender"),
    ("dob", "Date of Birth"),
    ("phone", "Phone"),
    ("email", "Email"),
    ("address", "Address"),
]


class InfoPopup(tk.Toplevel):
    def __init__(self, parent, display_name, student=None, photo_path=None):
        super().__init__(parent)
        self.title(display_name)
        self.resizable(False, False)
        self.configure(padx=18, pady=18, bg=theme.CARD_BG)

        header = tk.Frame(self, bg=theme.CARD_BG)
        header.pack(fill="x")

        if photo_path and os.path.exists(photo_path):
            try:
                img = Image.open(photo_path)
                img.thumbnail((110, 110))
                self._photo_ref = ImageTk.PhotoImage(img)
                tk.Label(header, image=self._photo_ref, bg=theme.CARD_BG).pack(side="left", padx=(0, 14))
            except Exception:
                pass

        name_frame = tk.Frame(header, bg=theme.CARD_BG)
        name_frame.pack(side="left", anchor="n")
        tk.Label(name_frame, text=display_name, font=(theme.FONT_FAMILY, 15, "bold"),
                 bg=theme.CARD_BG, fg=theme.PRIMARY_DARK).pack(anchor="w")

        if not student:
            tk.Label(
                name_frame,
                text="No matching student record on file\n(added manually, not from the roster).",
                bg=theme.CARD_BG, fg=theme.TEXT_MUTED, justify="left",
            ).pack(anchor="w", pady=(4, 0))

        if student:
            ttk.Separator(self).pack(fill="x", pady=12)
            grid = tk.Frame(self, bg=theme.CARD_BG)
            grid.pack(fill="both")
            row = 0
            for key, label in FIELD_LABELS:
                value = student.get(key)
                if not value:
                    continue
                tk.Label(grid, text=f"{label}:", font=(theme.FONT_FAMILY, 9, "bold"),
                         bg=theme.CARD_BG, fg=theme.PRIMARY_DARK).grid(
                    row=row, column=0, sticky="ne", padx=(0, 10), pady=3
                )
                tk.Label(grid, text=str(value), wraplength=280, justify="left",
                         bg=theme.CARD_BG, fg=theme.TEXT).grid(
                    row=row, column=1, sticky="nw", pady=3
                )
                row += 1

        ttk.Button(self, text="Close", style="Primary.TButton", command=self.destroy).pack(pady=(16, 0))
        self.transient(parent)
        self.grab_set()
