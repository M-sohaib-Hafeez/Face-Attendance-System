
from tkinter import ttk

# --- Palette -----------------------------------------------------------
PRIMARY_DARK = "#1E3A8A"    # sidebar background
PRIMARY = "#2563EB"         # active nav item / primary buttons
PRIMARY_LIGHT = "#DBEAFE"   # selection highlight

SUCCESS = "#16A34A"         # start / enroll / save / positive actions
SUCCESS_DARK = "#15803D"

WARNING = "#F59E0B"         # unknown / needs-review states
WARNING_DARK = "#B45309"
WARNING_LIGHT = "#FEF3C7"

DANGER = "#DC2626"          # stop / discard / destructive actions
DANGER_DARK = "#B91C1C"

BG = "#F3F4F6"               # app background (light gray)
CARD_BG = "#FFFFFF"          # panel background
BORDER = "#E5E7EB"
TEXT = "#111827"
TEXT_MUTED = "#6B7280"
SIDEBAR_TEXT = "#CBD5E1"

FONT_FAMILY = "Segoe UI"


def apply_theme(root):
    """Call once on the root Tk window before building any widgets."""
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")  # only clam gives us full color control on Windows

    root.option_add("*Font", (FONT_FAMILY, 10))

    style.configure(".", background=BG, foreground=TEXT, font=(FONT_FAMILY, 10))
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=CARD_BG)

    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Card.TLabel", background=CARD_BG, foreground=TEXT)
    style.configure("Muted.TLabel", background=BG, foreground=TEXT_MUTED)
    style.configure("CardMuted.TLabel", background=CARD_BG, foreground=TEXT_MUTED)
    style.configure("Heading.TLabel", background=BG, foreground=PRIMARY_DARK,
                     font=(FONT_FAMILY, 16, "bold"))
    style.configure("SubHeading.TLabel", background=BG, foreground=TEXT_MUTED,
                     font=(FONT_FAMILY, 10))

    style.configure("TLabelframe", background=CARD_BG, bordercolor=BORDER, relief="solid")
    style.configure("TLabelframe.Label", background=CARD_BG, foreground=PRIMARY_DARK,
                     font=(FONT_FAMILY, 10, "bold"))

    style.configure("TEntry", fieldbackground="white", padding=5)
    style.configure("TRadiobutton", background=CARD_BG, foreground=TEXT)
    style.configure("TCheckbutton", background=CARD_BG, foreground=TEXT)

    def _button_style(name, bg, fg, active_bg):
        style.configure(name, background=bg, foreground=fg, padding=(14, 9),
                         borderwidth=0, font=(FONT_FAMILY, 10, "bold"))
        style.map(name,
                   background=[("active", active_bg), ("disabled", BORDER)],
                   foreground=[("disabled", TEXT_MUTED)])

    _button_style("TButton", PRIMARY, "white", PRIMARY_DARK)
    _button_style("Primary.TButton", PRIMARY, "white", PRIMARY_DARK)
    _button_style("Success.TButton", SUCCESS, "white", SUCCESS_DARK)
    _button_style("Warning.TButton", WARNING, "#3F2D00", WARNING_DARK)
    _button_style("Danger.TButton", DANGER, "white", DANGER_DARK)

    style.configure("Treeview", background="white", fieldbackground="white",
                     foreground=TEXT, rowheight=27, borderwidth=0, font=(FONT_FAMILY, 10))
    style.configure("Treeview.Heading", background=PRIMARY, foreground="white",
                     font=(FONT_FAMILY, 10, "bold"), padding=6)
    style.map("Treeview",
               background=[("selected", PRIMARY_LIGHT)],
               foreground=[("selected", TEXT)])
