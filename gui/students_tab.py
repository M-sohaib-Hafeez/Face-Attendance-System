
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import config
import theme
import database


class StudentsTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=20, style="TFrame")
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        ttk.Label(self, text="Manage Students", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self, text="Your class roster, imported from an Excel biodata workbook.",
                   style="SubHeading.TLabel").pack(anchor="w", pady=(2, 14))

        card = ttk.Frame(self, style="Card.TFrame", padding=16)
        card.pack(fill="both", expand=True)

        toolbar = ttk.Frame(card, style="Card.TFrame")
        toolbar.pack(fill="x", pady=(0, 10))
        ttk.Button(toolbar, text="\U0001F4C2  Import / Re-import from Excel...", style="Success.TButton",
                    command=self._import).pack(side="left")
        ttk.Button(toolbar, text="\u21bb  Refresh", style="Primary.TButton", command=self.refresh).pack(
            side="left", padx=(8, 0)
        )

        columns = ("name", "roll_no", "father_name", "gender", "enrolled")
        self.tree = ttk.Treeview(card, columns=columns, show="headings", height=18)
        self.tree.heading("name", text="Name")
        self.tree.heading("roll_no", text="Roll No.")
        self.tree.heading("father_name", text="Father Name")
        self.tree.heading("gender", text="Gender")
        self.tree.heading("enrolled", text="Face Enrolled?")
        self.tree.column("name", width=200)
        self.tree.column("roll_no", width=160)
        self.tree.column("father_name", width=180)
        self.tree.column("gender", width=80, anchor="center")
        self.tree.column("enrolled", width=110, anchor="center")
        self.tree.pack(fill="both", expand=True)

        self.count_var = tk.StringVar()
        ttk.Label(card, textvariable=self.count_var, style="CardMuted.TLabel").pack(anchor="w", pady=(8, 0))

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        students = database.get_all_students()
        enrolled_ids = {f["student_id"] for f in database.get_all_known_faces() if f["student_id"]}
        for s in students:
            enrolled = "Yes" if s["id"] in enrolled_ids else "No"
            self.tree.insert("", "end", values=(
                s["name"], s["roll_no"] or "-", s["father_name"] or "-", s["gender"] or "-", enrolled
            ))
        self.count_var.set(f"{len(students)} student(s) on roster, {len(enrolled_ids)} face(s) enrolled.")

    def _import(self):
        path = filedialog.askopenfilename(
            title="Select student biodata workbook",
            filetypes=[("Excel workbook", "*.xlsx")],
            initialdir=config.DATA_DIR,
        )
        if not path:
            return
        try:
            added, updated = database.import_students_from_excel(path)
        except Exception as exc:
            messagebox.showerror("Import failed", str(exc))
            return
        messagebox.showinfo("Import complete", f"Added {added} new student(s), updated {updated}.")
        self.refresh()
