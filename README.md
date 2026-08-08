# Face Recognition Attendance System

A desktop app (Python + Tkinter) that recognizes students from a webcam
feed and logs attendance automatically — built for the BSCS 2024F Sec A2
class roster, but works with any class roster in the same format.

## What this is, and why it was made

Taking attendance by roll call every lecture is slow and easy to fake
(mark a friend present). This project automates it: point a webcam at
the room, and anyone the system already knows gets logged the moment
they're recognized — no manual roll call needed. It was built as a
BSCS coursework project to explore practical computer vision (face
detection + recognition with `dlib`/`face_recognition`) combined with a
real desktop GUI and a real dataset (an actual class biodata sheet)
rather than a toy demo.

It's intentionally a *local, single-machine* tool: everything (the
database, captured face photos, and the roster itself) stays on your
laptop. There's no server, no cloud upload, and no network dependency
once it's installed — which matters here because the roster contains
real students' personal contact details.

## Features

- Left-hand navigation with a live camera view, enrollment flow, an
  unknown-face review queue, an attendance log, and roster management
- Live webcam face detection & recognition with color-coded bounding
  boxes (green = known, red = unknown)
- Click the small **ⓘ** icon on a recognized face to see that student's
  details (roll no., father's name, gender, DOB, phone, email, address)
- Unknown faces are automatically queued for review; name them (matched
  to a roster student, or as a custom guest name) and they're recognized
  like anyone else from then on
- "Add Person" flow to proactively enroll someone from the roster
- Attendance log with date filtering, and one-click export of a clean
  attendance sheet (student name, roll no., date) to **Excel or PDF**
- Roster management: import/re-import from any biodata `.xlsx`

## Project layout

```
face_attendance_system/
├── main.py                 # entry point - run this
├── config.py                # all paths & tunable settings
├── theme.py                  # shared color palette / ttk styling
├── database.py                 # SQLite schema + all queries
├── face_engine.py                # face_recognition wrapper (detect/encode/match)
├── requirements.txt
├── README.md
├── data/
│   ├── students_biodata.xlsx      # your roster (auto-imported on first run) <- put your file here
│   ├── attendance.db                # created automatically, don't create by hand
│   └── photos/                        # saved face crops (known/ and unknown/)
└── gui/
    ├── app.py               # main window - sidebar navigation, ties pages together
    ├── live_tab.py            # webcam recognition + attendance logging
    ├── add_person_tab.py        # enroll a face for someone
    ├── unknown_tab.py              # review & name queued unknown faces
    ├── logs_tab.py                   # attendance log viewer + Excel/PDF export
    ├── students_tab.py                 # roster viewer + Excel import
    └── info_popup.py                     # the "more info" popup window
```

Put every file exactly where its path shows above, relative to the
`face_attendance_system/` project root — the `gui/` files go inside a
`gui/` subfolder, everything else sits at the top level next to
`main.py`. `data/` and its contents are created automatically the first
time you run the app, except `students_biodata.xlsx`, which you provide
(see below).

## 1. Prepare your roster spreadsheet

Put your class biodata workbook at:

```
data/students_biodata.xlsx
```

The importer only reads these fields — anything else in your sheet
(CNIC, admission date, SSC/HSSC marks, etc.) is fine to leave in, it's
just ignored. Your header row must contain a column for each of these,
with **exactly this header text** (matching is case-insensitive, so
`roll no` or `ROLL NO.` both work fine):

| Column header    | Field           | Required? |
|-------------------|-----------------|-----------|
| `Student Name`      | Full name          | **Yes** |
| `Roll No.`            | Roll number          | **Yes** |
| `Father Name`           | Father's name          | optional |
| `Gender`                  | Gender                   | optional |
| `Date of Birth`             | Date of birth              | optional |
| `Phone Number`                 | Phone number                  | optional |
| `Email`                           | Email address                    | optional |
| `Mailing Address`                    | Address                             | optional |

**Recommended column order** (left to right), for readability — the
app doesn't actually care what order they're in, it matches by header
text, not position:

```
S.No. | Student Name | Father Name | Gender | Roll No. | Date of Birth | Phone Number | Email | Mailing Address
```

The header row can be anywhere in the first 20 rows of the sheet (so a
title row or two above it is fine) — the app auto-detects it by
scanning for a row containing both `Student Name` and `Roll No.`. Every
row below the header is treated as one student; a row with a blank name
is treated as the end of the data.

Once the file is in place, either:
- just launch the app — it auto-imports on first run if the roster is
  empty, or
- use **Manage Students → Import / Re-import from Excel...** any time
  you update the sheet (it upserts by roll number, so re-importing
  won't create duplicates).

## 2. Install dependencies

Open a terminal **inside the `face_attendance_system` project folder**,
create and activate a virtual environment, then install everything.

`face_recognition` and `dlib` are installed as their own separate step,
deliberately never listed inside `requirements.txt` — pip re-validates
every package's full dependency tree on every `-r requirements.txt` run,
and since it doesn't recognize `dlib-bin` as satisfying `face_recognition`'s
`dlib` requirement, adding it back to that file causes pip to try
(and fail) to compile real `dlib` from source, even after you've already
installed a working prebuilt version. Always do this step first, on its
own, and don't merge it back into the requirements file.

**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip

python -m pip install dlib-bin
python -m pip install --no-deps face_recognition
python -m pip install Click face_recognition_models

python -m pip install -r requirements.txt
```

**Fedora (your KDE side of the dual-boot) / Linux**
```bash
sudo dnf install cmake gcc-c++ python3-devel boost-devel   # or apt equivalents on Debian/Ubuntu
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip

python -m pip install dlib
python -m pip install --no-deps face_recognition
python -m pip install Click face_recognition_models

python -m pip install -r requirements.txt
```

**macOS**
```bash
brew install cmake
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Then verify the install actually worked, **before** trying to launch
the app:

```
python -c "import face_recognition; print('face_recognition OK')"
```

### If that verification step fails

These are the exact issues we hit getting this running — check them in
order, they cover basically everything that can go wrong here:

1. **`ModuleNotFoundError: No module named 'face_recognition'` even
   though pip said "Successfully installed"** — `pip` and `python` are
   pointing at two different environments (common on Windows when a
   global Python install is also on PATH). Confirm with:
   ```powershell
   python -c "import sys; print(sys.executable)"
   pip -V
   ```
   If those two don't point at the same `.venv` folder, always use
   `python -m pip install ...` instead of bare `pip install ...` from
   now on — that forces pip to install into whichever Python is
   actually running.

2. **`python -m pip install dlib-bin` works, but `pip install -r
   requirements.txt` still tries to compile real `dlib` and fails** —
   this is expected; `face_recognition`'s own metadata lists `dlib` as
   a dependency, and pip doesn't know `dlib-bin` already satisfies it
   under a different package name. Always install `face_recognition`
   with `--no-deps` after `dlib-bin` (see the Windows steps above) — the
   warning `face-recognition requires dlib, which is not installed` that
   pip prints afterwards is harmless and can be ignored.

3. **`No module named pip` when running `python -m pip`** — the venv's
   pip is missing or corrupted. Fix with:
   ```powershell
   python -m ensurepip --upgrade
   python -m pip install --upgrade pip
   ```
   If that doesn't work, delete and recreate the venv:
   ```powershell
   deactivate
   rmdir /s /q .venv
   python -m venv .venv
   .venv\Scripts\activate
   ```

4. **`Please install face_recognition_models with this command...`**
   even though it's already installed — this message is misleading;
   `face_recognition` prints it for *any* internal error, not just a
   missing package. Get the real error with:
   ```
   python -c "import face_recognition_models"
   ```
   If that shows `ModuleNotFoundError: No module named 'pkg_resources'`,
   it's because `setuptools` 82+ removed `pkg_resources` entirely, which
   `face_recognition_models` still depends on. Fix:
   ```
   python -m pip install "setuptools<82"
   ```

5. **`pip install -r requirements.txt` tries to build `dlib` from source
   again, even though `face_recognition` already installed and worked
   fine in a previous step** — this happens if `face_recognition` (or
   `dlib`) ever ends up listed as a line inside `requirements.txt`. pip
   re-checks the full dependency tree of every package in that file on
   every run, regardless of what's already installed. Keep both out of
   `requirements.txt` entirely (this project's copy already does) and
   only ever install them via the standalone commands in step 2 above.

6. **The app runs fine from a plain terminal, but fails or behaves
   differently when launched from your IDE's "Run" button** — some IDEs
   (or tools like `uv`) execute your script inside their own managed
   environment rather than the `.venv` you set up by hand, even if the
   displayed path looks like `.venv\Scripts\python.exe`. If in doubt,
   always launch with `python main.py` from the terminal where you ran
   the install commands above, or point your IDE's interpreter setting
   directly at `.venv\Scripts\python.exe` (Windows) /
   `.venv/bin/python` (Linux/macOS).

## 3. Run it

```
python main.py
```

On first launch it creates `data/attendance.db` and imports
`data/students_biodata.xlsx` automatically — watch for a console line
like `Imported roster: 44 added, 0 updated.`

> **Upgrading from an older copy of this project?** The student table's
> columns changed (trimmed down to the fields listed above). Delete
> `data/attendance.db` before running the new version so it can create
> the table fresh — nothing meaningful is lost, since that file only
> holds imported bio data (re-imported automatically) and logs, not any
> enrolled face data tied to it in a way you'd need to redo.

## 4. Typical workflow

1. **Manage Students** — confirm the roster imported correctly.
2. **Add Person** — for each student, search their name, open the
   camera, center their face, and click **Capture & Enroll**. (You can
   also skip this and just let people show up on camera — anyone not
   yet known lands in the Unknown Faces queue instead.)
3. **Live Recognition** — click **Start Camera**. Known faces get a
   green box with their name and a confidence %; unfamiliar faces get a
   red "Unknown" box and are quietly saved for review.
4. **Unknown Faces** — pick a queued capture, match it to the correct
   roster student (or type a custom name for a guest), and hit
   **Confirm & Save**. They'll be recognized from then on.
5. **Attendance Logs** — filter by date, then **Export to Excel** or
   **Export to PDF** for a clean attendance sheet (name, roll no., date)
   ready to hand in.

## Notes & tuning

- Only one process can hold the webcam at a time — stop the camera on
  the *Live Recognition* page before opening it on *Add Person*, and
  vice versa.
- `config.py` has a few knobs worth knowing about:
  - `RECOGNITION_THRESHOLD` (default `0.50`) — lower = stricter
    matching, fewer false positives but more people mis-flagged as
    "Unknown". Raise it slightly if real students keep getting missed.
  - `PROCESS_EVERY_N_FRAMES` — how often (in frames) the app actually
    runs detection; the rest just redraw. Raise this if the live feed
    feels laggy on your ThinkPad's integrated graphics.
  - `ATTENDANCE_COOLDOWN_SECONDS` — how long before the same person can
    be logged again, so standing in frame doesn't spam the log.
- `theme.py` holds every color used in the UI in one place if you want
  to restyle it.
- The roster sheet still contains personal contact details (phone,
  email, address). `data/` is meant to stay local — `.gitignore` already
  excludes `data/attendance.db`, `data/photos/`, and any `.xlsx` in
  `data/` from git, so double-check that stays intact before pushing.