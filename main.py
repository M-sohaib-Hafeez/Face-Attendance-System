
import os
import sys

import config
import database


def bootstrap():
    database.init_db()
    if database.student_count() == 0 and os.path.exists(config.EXCEL_PATH):
        try:
            added, updated = database.import_students_from_excel()
            print(f"Imported roster: {added} added, {updated} updated.")
        except Exception as exc:
            print(f"Warning: could not auto-import {config.EXCEL_PATH}: {exc}")


def main():
    bootstrap()
    # Imported here (not at module load time) so that a missing OpenCV/
    # face_recognition install gives a clear error only when you actually
    # try to launch the GUI, not when running e.g. just the DB import.
    from gui.app import App
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
