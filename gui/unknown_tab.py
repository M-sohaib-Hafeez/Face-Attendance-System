
import os
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk

import theme
import database


class UnknownTab(ttk.Frame):
    def __init__(self, parent, on_resolved=None):
        super().__init__(parent, padding=20, style="TFrame")
        self.on_resolved = on_resolved
        self.pending = []
        self.selected = None
        self._search_results = []
        self.thumb_cache = {}

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        ttk.Label(self, text="Unknown Faces", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self, text="Faces the camera couldn't match yet - name them to teach the system.",
                   style="SubHeading.TLabel").pack(anchor="w", pady=(2, 14))

        container = ttk.Frame(self, style="TFrame")
        container.pack(fill="both", expand=True)

        left = ttk.LabelFrame(container, text="  Pending unknown faces  ", padding=14)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))

        ttk.Button(left, text="\u21bb  Refresh", style="Primary.TButton", command=self.refresh).pack(
            anchor="w", pady=(0, 8)
        )
        self.queue_list = tk.Listbox(left, height=16, width=32, bg="white", relief="flat",
                                       highlightthickness=1, highlightbackground=theme.BORDER,
                                       selectbackground=theme.WARNING, selectforeground="#3F2D00")
        self.queue_list.pack(fill="both", expand=True)
        self.queue_list.bind("<<ListboxSelect>>", self._on_select)

        right = ttk.LabelFrame(container, text="  Name this person  ", padding=14)
        right.pack(side="left", fill="both", expand=True)

        self.preview_canvas = tk.Canvas(right, width=200, height=200, bg="#1F2937", highlightthickness=0)
        self.preview_canvas.pack(pady=(0, 12))

        ttk.Label(right, text="Match to a roster student:", style="Card.TLabel").pack(anchor="w")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._on_search())
        ttk.Entry(right, textvariable=self.search_var).pack(fill="x")

        self.results_list = tk.Listbox(right, height=6, bg="white", relief="flat",
                                         highlightthickness=1, highlightbackground=theme.BORDER,
                                         selectbackground=theme.PRIMARY, selectforeground="white")
        self.results_list.pack(fill="x", pady=(6, 12))
        self.results_list.bind("<<ListboxSelect>>", self._on_pick_student)

        self.picked_var = tk.StringVar(value="No student picked.")
        ttk.Label(right, textvariable=self.picked_var, style="CardMuted.TLabel", wraplength=280).pack(anchor="w")

        ttk.Label(right, text="...or give a custom name instead:", style="Card.TLabel").pack(anchor="w", pady=(12, 3))
        self.custom_name_var = tk.StringVar()
        ttk.Entry(right, textvariable=self.custom_name_var).pack(fill="x")

        btn_row = ttk.Frame(right, style="Card.TFrame")
        btn_row.pack(fill="x", pady=(14, 0))
        ttk.Button(btn_row, text="\u2713  Confirm & Save", style="Success.TButton",
                    command=self._confirm).pack(side="left")
        ttk.Button(btn_row, text="\u2715  Discard", style="Danger.TButton",
                    command=self._discard).pack(side="left", padx=(8, 0))

        self._picked_student = None

    # ------------------------------------------------------------------

    def refresh(self):
        self.pending = database.get_pending_unknown_faces()
        self.queue_list.delete(0, "end")
        for row in self.pending:
            ts = row["captured_at"].replace("T", " ")
            self.queue_list.insert("end", f"#{row['id']}  {ts}")
        self.selected = None
        self.preview_canvas.delete("all")

    def _on_select(self, _event):
        sel = self.queue_list.curselection()
        if not sel:
            return
        self.selected = self.pending[sel[0]]
        self._show_preview(self.selected["photo_path"])
        self._picked_student = None
        self.picked_var.set("No student picked.")
        self.custom_name_var.set("")

    def _show_preview(self, photo_path):
        self.preview_canvas.delete("all")
        if not photo_path or not os.path.exists(photo_path):
            self.preview_canvas.create_text(100, 100, text="(no photo saved)", fill="#9CA3AF")
            return
        img = Image.open(photo_path)
        img.thumbnail((200, 200))
        self.thumb_cache["current"] = ImageTk.PhotoImage(img)
        self.preview_canvas.create_image(0, 0, image=self.thumb_cache["current"], anchor="nw")

    def _on_search(self):
        query = self.search_var.get().strip()
        self.results_list.delete(0, "end")
        self._search_results = database.search_students(query) if query else []
        for s in self._search_results:
            self.results_list.insert("end", f"{s['name']}  ({s['roll_no'] or 'no roll no.'})")

    def _on_pick_student(self, _event):
        sel = self.results_list.curselection()
        if not sel:
            return
        self._picked_student = self._search_results[sel[0]]
        self.picked_var.set(f"Picked: {self._picked_student['name']} ({self._picked_student['roll_no']})")
        self.custom_name_var.set("")

    def _confirm(self):
        if not self.selected:
            messagebox.showwarning("Nothing selected", "Pick an unknown face from the list first.")
            return

        if self._picked_student:
            name = self._picked_student["name"]
            student_id = self._picked_student["id"]
        else:
            name = self.custom_name_var.get().strip()
            student_id = None
            if not name:
                messagebox.showwarning("Name needed", "Pick a roster student or type a custom name.")
                return

        database.resolve_unknown_face(self.selected["id"], name, student_id=student_id)
        messagebox.showinfo("Saved", f"{name} moved into known faces.")
        if self.on_resolved:
            self.on_resolved()
        self.refresh()

    def _discard(self):
        if not self.selected:
            return
        database.discard_unknown_face(self.selected["id"])
        if self.on_resolved:
            self.on_resolved()
        self.refresh()
