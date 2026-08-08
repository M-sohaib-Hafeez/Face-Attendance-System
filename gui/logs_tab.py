
import datetime as dt
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

import theme
import database


class LogsTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=20, style="TFrame")
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        ttk.Label(self, text="Attendance Logs", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self, text="Browse recognition history and export an attendance sheet.",
                   style="SubHeading.TLabel").pack(anchor="w", pady=(2, 14))

        card = ttk.Frame(self, style="Card.TFrame", padding=16)
        card.pack(fill="both", expand=True)

        toolbar = ttk.Frame(card, style="Card.TFrame")
        toolbar.pack(fill="x", pady=(0, 10))

        ttk.Label(toolbar, text="Date filter (YYYY-MM-DD):", style="Card.TLabel").pack(side="left")
        self.date_var = tk.StringVar()
        ttk.Entry(toolbar, textvariable=self.date_var, width=14).pack(side="left", padx=(6, 8))
        ttk.Button(toolbar, text="Filter", style="Primary.TButton", command=self.refresh).pack(side="left")
        ttk.Button(toolbar, text="Today", style="Primary.TButton", command=self._show_today).pack(
            side="left", padx=(6, 0)
        )
        ttk.Button(toolbar, text="All", style="Primary.TButton", command=self._show_all).pack(
            side="left", padx=(6, 0)
        )

        export_row = ttk.Frame(card, style="Card.TFrame")
        export_row.pack(fill="x", pady=(0, 10))
        ttk.Label(export_row, text="Export attendance sheet:", style="Card.TLabel").pack(side="left")
        ttk.Button(export_row, text="\U0001F4D7  Export to Excel", style="Success.TButton",
                    command=self._export_excel).pack(side="left", padx=(8, 0))
        ttk.Button(export_row, text="\U0001F4C4  Export to PDF", style="Danger.TButton",
                    command=self._export_pdf).pack(side="left", padx=(8, 0))

        columns = ("name", "roll_no", "timestamp", "confidence")
        self.tree = ttk.Treeview(card, columns=columns, show="headings", height=16)
        self.tree.heading("name", text="Name")
        self.tree.heading("roll_no", text="Roll No.")
        self.tree.heading("timestamp", text="Timestamp")
        self.tree.heading("confidence", text="Confidence")
        self.tree.column("name", width=200)
        self.tree.column("roll_no", width=160)
        self.tree.column("timestamp", width=180)
        self.tree.column("confidence", width=100, anchor="center")
        self.tree.pack(fill="both", expand=True)

        self.count_var = tk.StringVar()
        ttk.Label(card, textvariable=self.count_var, style="CardMuted.TLabel").pack(anchor="w", pady=(8, 0))

    def _show_today(self):
        self.date_var.set(dt.date.today().isoformat())
        self.refresh()

    def _show_all(self):
        self.date_var.set("")
        self.refresh()

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        date_filter = self.date_var.get().strip() or None
        rows = database.get_logs_with_roll(date_filter)
        for r in rows:
            confidence = f"{r['confidence']*100:.0f}%" if r["confidence"] is not None else "-"
            self.tree.insert("", "end", values=(
                r["name"], r["roll_no"] or "-", r["timestamp"].replace("T", " "), confidence
            ))
        self.count_var.set(f"{len(rows)} record(s).")

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def _get_export_rows(self):
        date_filter = self.date_var.get().strip() or None
        rows = database.get_logs_with_roll(date_filter)
        if not rows:
            messagebox.showinfo("Nothing to export", "There are no log entries for this filter.")
            return None
        return rows

    def _export_excel(self):
        rows = self._get_export_rows()
        if rows is None:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx", filetypes=[("Excel workbook", "*.xlsx")],
            initialfile="attendance_sheet.xlsx",
        )
        if not path:
            return

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Attendance"
        ws.append(["Student Name", "Roll No.", "Date"])

        header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        for r in rows:
            date_str = r["timestamp"].split("T")[0]
            ws.append([r["name"], r["roll_no"] or "-", date_str])

        for column_cells in ws.columns:
            length = max((len(str(c.value)) for c in column_cells if c.value), default=10)
            ws.column_dimensions[column_cells[0].column_letter].width = length + 4

        wb.save(path)
        messagebox.showinfo("Exported", f"Attendance sheet saved to:\n{path}")

    def _export_pdf(self):
        rows = self._get_export_rows()
        if rows is None:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf", filetypes=[("PDF file", "*.pdf")],
            initialfile="attendance_sheet.pdf",
        )
        if not path:
            return

        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.units import cm
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        except ImportError:
            messagebox.showerror(
                "Missing dependency",
                "PDF export needs the 'reportlab' package. Install it with:\n\n"
                "python -m pip install reportlab",
            )
            return

        title_text = "Attendance Sheet"
        date_filter = self.date_var.get().strip()
        if date_filter:
            title_text += f" \u2014 {date_filter}"

        data = [["#", "Student Name", "Roll No.", "Date"]]
        for i, r in enumerate(rows, start=1):
            date_str = r["timestamp"].split("T")[0]
            data.append([str(i), r["name"], r["roll_no"] or "-", date_str])

        doc = SimpleDocTemplate(path, pagesize=A4, title="Attendance Sheet")
        styles = getSampleStyleSheet()
        elements = [Paragraph(title_text, styles["Title"]), Spacer(1, 14)]

        table = Table(data, colWidths=[1.5 * cm, 7 * cm, 4.5 * cm, 3.5 * cm], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E7EB")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F4F6")]),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(table)
        doc.build(elements)
        messagebox.showinfo("Exported", f"Attendance sheet saved to:\n{path}")
