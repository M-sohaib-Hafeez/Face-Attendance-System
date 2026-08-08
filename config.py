
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
PHOTOS_DIR = os.path.join(DATA_DIR, "photos")           # saved face crops
UNKNOWN_DIR = os.path.join(PHOTOS_DIR, "unknown")
KNOWN_DIR = os.path.join(PHOTOS_DIR, "known")

DB_PATH = os.path.join(DATA_DIR, "attendance.db")

# Default location of the student biodata workbook. You can also import a
# different file at any time from the "Manage Students" section of the app.
EXCEL_PATH = os.path.join(DATA_DIR, "students_biodata.xlsx")

# --- Recognition tuning -----------------------------------------------
# face_recognition returns a "distance" between two face encodings.
# Lower distance = more similar. 0.6 is the library default; we use a
# slightly stricter value to cut down on false positives in a classroom
# setting where many faces may be visible at once.
RECOGNITION_THRESHOLD = 0.50

# How much to shrink each webcam frame before running detection. Face
# detection is the slowest step in the pipeline, so working on a smaller
# frame makes live recognition run smoothly on a laptop CPU.
FRAME_RESIZE_SCALE = 0.25

# Only run the (expensive) detection+recognition pipeline on every Nth
# frame; the frames in between just redraw the last known boxes. This
# keeps the webcam preview feeling responsive even on modest hardware.
PROCESS_EVERY_N_FRAMES = 3

CAMERA_INDEX = 0

# Don't log the same person again within this many seconds, so standing
# in front of the camera doesn't spam the attendance log every frame.
ATTENDANCE_COOLDOWN_SECONDS = 60

# When an unknown face is spotted, don't queue a near-duplicate capture
# again within this many seconds.
UNKNOWN_CAPTURE_COOLDOWN_SECONDS = 15

for _dir in (DATA_DIR, PHOTOS_DIR, UNKNOWN_DIR, KNOWN_DIR):
    os.makedirs(_dir, exist_ok=True)
