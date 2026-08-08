
import tkinter as tk
from tkinter import ttk

import theme
import database
from gui.live_tab import LiveTab
from gui.add_person_tab import AddPersonTab
from gui.unknown_tab import UnknownTab
from gui.logs_tab import LogsTab
from gui.students_tab import StudentsTab

NAV_ITEMS = [
    ("live", "\U0001F3A5  Live Recognition"),
    ("add", "\u2795  Add Person"),
    ("unknown", "\u2753  Unknown Faces"),
    ("logs", "\U0001F9FE  Attendance Logs"),
    ("students", "\U0001F393  Manage Students"),
]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Face Recognition Attendance System")
        self.geometry("1100x720")
        self.minsize(960, 640)
        self.configure(bg=theme.BG)
        theme.apply_theme(self)

        self.nav_buttons = {}
        self.current_page = None

        self._build_sidebar()
        self._build_content_area()

        self.show_page("live")
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------

    def _build_sidebar(self):
        sidebar = tk.Frame(self, bg=theme.PRIMARY_DARK, width=230)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        header = tk.Frame(sidebar, bg=theme.PRIMARY_DARK)
        header.pack(fill="x", pady=(28, 26), padx=16)
        tk.Label(header, text="\U0001F4F7", font=(theme.FONT_FAMILY, 30),
                 bg=theme.PRIMARY_DARK, fg="white").pack()
        tk.Label(header, text="Attendance System", font=(theme.FONT_FAMILY, 13, "bold"),
                 bg=theme.PRIMARY_DARK, fg="white", justify="center", wraplength=180).pack(pady=(8, 0))

        for key, label in NAV_ITEMS:
            btn = tk.Button(
                sidebar, text=label, anchor="w", padx=20, pady=13,
                font=(theme.FONT_FAMILY, 11), bg=theme.PRIMARY_DARK, fg=theme.SIDEBAR_TEXT,
                activebackground=theme.PRIMARY, activeforeground="white",
                bd=0, relief="flat", cursor="hand2", highlightthickness=0,
                command=lambda k=key: self.show_page(k),
            )
            btn.pack(fill="x")
            self.nav_buttons[key] = btn

        tk.Frame(sidebar, bg=theme.PRIMARY_DARK).pack(fill="both", expand=True)  # spacer
        tk.Label(sidebar, text="DUET \u00b7 BSCS", font=(theme.FONT_FAMILY, 8),
                 bg=theme.PRIMARY_DARK, fg="#93A5C9").pack(pady=12)

    def _build_content_area(self):
        content = tk.Frame(self, bg=theme.BG)
        content.pack(side="left", fill="both", expand=True)
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=1)

        self.logs_tab = LogsTab(content)
        self.students_tab = StudentsTab(content)
        self.unknown_tab = UnknownTab(content, on_resolved=self._on_data_changed)
        self.add_person_tab = AddPersonTab(content, on_enrolled=self._on_data_changed)
        self.live_tab = LiveTab(content, on_attendance_logged=self._on_attendance_logged)

        self.pages = {
            "live": self.live_tab,
            "add": self.add_person_tab,
            "unknown": self.unknown_tab,
            "logs": self.logs_tab,
            "students": self.students_tab,
        }
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

    # ------------------------------------------------------------------

    def show_page(self, key):
        for k, btn in self.nav_buttons.items():
            btn.config(bg=theme.PRIMARY if k == key else theme.PRIMARY_DARK)
        self.pages[key].tkraise()
        self.current_page = key

        if key == "unknown":
            self.unknown_tab.refresh()
        elif key == "logs":
            self.logs_tab.refresh()
        elif key == "students":
            self.students_tab.refresh()

    def _on_data_changed(self):
        """A known face was added or an unknown face was resolved - keep everything in sync."""
        self.live_tab.refresh_known_faces()
        self.students_tab.refresh()
        self.unknown_tab.refresh()
        self._update_unknown_badge()

    def _update_unknown_badge(self):
        count = len(database.get_pending_unknown_faces())
        base_label = "\u2753  Unknown Faces"
        self.nav_buttons["unknown"].config(text=f"{base_label}  ({count})" if count else base_label)

    def _on_attendance_logged(self):
        self.logs_tab.refresh()

    def _on_close(self):
        self.live_tab.shutdown()
        self.add_person_tab.shutdown()
        self.destroy()
