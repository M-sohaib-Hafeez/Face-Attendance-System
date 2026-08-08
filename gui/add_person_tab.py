import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import datetime as dt
import re
from PIL import Image, ImageTk

import config
import theme
import database
import face_engine


def _safe_filename(text):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", text.strip())[:40]


class AddPersonTab(ttk.Frame):
    def __init__(self, parent, on_enrolled=None):
        super().__init__(parent, padding=20, style="TFrame")
        self.on_enrolled = on_enrolled

        self.cap = None
        self.running = False
        self.latest_frame = None
        self.photo_image = None
        self.selected_student = None

        self._build_ui()

    def _build_ui(self):
        ttk.Label(self, text="Add Person", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self, text="Enroll someone's face so the system can recognize them.",
                   style="SubHeading.TLabel").pack(anchor="w", pady=(2, 14))

        container = ttk.Frame(self, style="TFrame")
        container.pack(fill="both", expand=True)

        # --- left: roster search -----------------------------------
        left = ttk.LabelFrame(container, text="  1.  Choose who you're enrolling  ", padding=14)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))

        self.mode_var = tk.StringVar(value="roster")
        ttk.Radiobutton(left, text="From class roster (Excel)", variable=self.mode_var,
                         value="roster", command=self._on_mode_change).pack(anchor="w")
        ttk.Radiobutton(left, text="Guest / not on roster (type a name)", variable=self.mode_var,
                         value="guest", command=self._on_mode_change).pack(anchor="w")

        ttk.Label(left, text="Search by name or roll no.:", style="Card.TLabel").pack(anchor="w", pady=(12, 3))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._on_search())
        self.search_entry = ttk.Entry(left, textvariable=self.search_var)
        self.search_entry.pack(fill="x")

        self.results_list = tk.Listbox(left, height=10, bg="white", relief="flat",
                                         highlightthickness=1, highlightbackground=theme.BORDER,
                                         selectbackground=theme.PRIMARY, selectforeground="white")
        self.results_list.pack(fill="both", expand=True, pady=(8, 8))
        self.results_list.bind("<<ListboxSelect>>", self._on_select_result)
        self._search_results = []

        self.guest_name_var = tk.StringVar()
        self.guest_entry = ttk.Entry(left, textvariable=self.guest_name_var)

        self.selected_label = ttk.Label(left, text="No student selected.", style="CardMuted.TLabel", wraplength=260)
        self.selected_label.pack(anchor="w", pady=(4, 0))

        # --- right: camera capture -----------------------------------
        right = ttk.LabelFrame(container, text="  2.  Capture their face  ", padding=14)
        right.pack(side="left", fill="both", expand=True)

        btn_row = ttk.Frame(right, style="Card.TFrame")
        btn_row.pack(fill="x")
        self.start_btn = ttk.Button(btn_row, text="\u25b6  Open Camera", style="Success.TButton",
                                      command=self.start_preview)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(btn_row, text="\u25a0  Close Camera", style="Danger.TButton",
                                     command=self.stop_preview, state="disabled")
        self.stop_btn.pack(side="left", padx=(8, 0))

        self.canvas = tk.Canvas(right, width=400, height=300, bg="#111827", highlightthickness=0)
        self.canvas.pack(pady=10)

        self.capture_btn = ttk.Button(right, text="\u2713  Capture & Enroll", style="Success.TButton",
                                        command=self._capture_and_enroll)
        self.capture_btn.pack(fill="x")

        self.status_var = tk.StringVar(value="Camera closed.")
        ttk.Label(right, textvariable=self.status_var, style="CardMuted.TLabel").pack(anchor="w", pady=(8, 0))

        note = ("Note: only one camera can be used at a time - stop the Live Recognition "
                "camera before opening this one.")
        ttk.Label(right, text=note, style="CardMuted.TLabel", wraplength=380).pack(anchor="w", pady=(10, 0))

    # ------------------------------------------------------------------

    def _on_mode_change(self):
        if self.mode_var.get() == "guest":
            self.search_entry.config(state="disabled")
            self.results_list.config(state="disabled")
            self.guest_entry.pack(fill="x", pady=(0, 6))
            self.selected_student = None
            self.selected_label.config(text="Enrolling as a guest - type a name below.")
        else:
            self.search_entry.config(state="normal")
            self.results_list.config(state="normal")
            self.guest_entry.pack_forget()
            self.selected_label.config(text="No student selected.")

    def _on_search(self):
        query = self.search_var.get().strip()
        self.results_list.delete(0, "end")
        self._search_results = database.search_students(query) if query else database.get_all_students()[:25]
        for s in self._search_results:
            self.results_list.insert("end", f"{s['name']}  ({s['roll_no'] or 'no roll no.'})")

    def _on_select_result(self, _event):
        selection = self.results_list.curselection()
        if not selection:
            return
        self.selected_student = self._search_results[selection[0]]
        s = self.selected_student
        self.selected_label.config(
            text=f"Selected: {s['name']}\nRoll No.: {s['roll_no']}\nFather: {s['father_name'] or '-'}"
        )

    # ------------------------------------------------------------------

    def start_preview(self):
        if self.running:
            return
        self.cap = cv2.VideoCapture(config.CAMERA_INDEX)
        if not self.cap.isOpened():
            messagebox.showerror("Camera error", "Could not open the webcam.")
            self.cap = None
            return
        self.running = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_var.set("Camera running - center one face in the frame.")
        self._update_preview()

    def stop_preview(self):
        self.running = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_var.set("Camera closed.")

    def _update_preview(self):
        if not self.running or self.cap is None:
            return
        ok, frame = self.cap.read()
        if ok:
            frame = cv2.flip(frame, 1)
            self.latest_frame = frame
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb)
            img.thumbnail((400, 300))
            self.photo_image = ImageTk.PhotoImage(image=img)
            self.canvas.config(width=img.width, height=img.height)
            self.canvas.create_image(0, 0, image=self.photo_image, anchor="nw")
        self.after(30, self._update_preview)

    def _capture_and_enroll(self):
        if self.latest_frame is None:
            messagebox.showwarning("No frame", "Open the camera and let it warm up first.")
            return

        mode = self.mode_var.get()
        if mode == "roster":
            if not self.selected_student:
                messagebox.showwarning("No student selected", "Search for and select a student first.")
                return
            display_name = self.selected_student["name"]
            student_id = self.selected_student["id"]
        else:
            display_name = self.guest_name_var.get().strip()
            if not display_name:
                messagebox.showwarning("Name required", "Type a name for this guest.")
                return
            student_id = None

        encoding, bbox = face_engine.encode_single_face(self.latest_frame)
        if encoding is None:
            messagebox.showwarning(
                "Face not detected",
                "Couldn't find exactly one clear face in the frame. Make sure only "
                "the person you're enrolling is visible and try again.",
            )
            return

        crop = face_engine.crop_face(self.latest_frame, bbox)
        filename = f"{config.KNOWN_DIR}/{_safe_filename(display_name)}_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        cv2.imwrite(filename, crop)

        database.add_known_face(display_name, encoding, student_id=student_id, photo_path=filename)
        messagebox.showinfo("Enrolled", f"{display_name} has been added to known faces.")

        if self.on_enrolled:
            self.on_enrolled()

    def shutdown(self):
        self.stop_preview()
