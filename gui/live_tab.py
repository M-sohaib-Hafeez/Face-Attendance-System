
import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import datetime as dt
from PIL import Image, ImageTk
import face_recognition

import config
import theme
import database
import face_engine
from gui.info_popup import InfoPopup

ICON_SIZE = 20

# BGR colors for OpenCV drawing (note: reversed from the RGB hex in theme.py)
_GREEN_BGR = (74, 163, 22)     # theme.SUCCESS
_RED_BGR = (38, 38, 220)       # theme.DANGER
_AMBER_BGR = (11, 158, 245)    # theme.WARNING


class LiveTab(ttk.Frame):
    def __init__(self, parent, on_attendance_logged=None):
        super().__init__(parent, padding=20, style="TFrame")
        self.on_attendance_logged = on_attendance_logged

        self.cap = None
        self.running = False
        self.frame_count = 0
        self.known_faces_cache = []
        self.current_detections = []  # list of dicts describing this frame's boxes
        self.photo_image = None       # keep a reference alive for Tkinter

        self._build_ui()

    def _build_ui(self):
        ttk.Label(self, text="Live Recognition", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self, text="Start the camera to detect and recognize faces in real time.",
                   style="SubHeading.TLabel").pack(anchor="w", pady=(2, 14))

        card = ttk.Frame(self, style="Card.TFrame", padding=16)
        card.pack(fill="both", expand=True)

        toolbar = ttk.Frame(card, style="Card.TFrame")
        toolbar.pack(fill="x", pady=(0, 10))

        self.start_btn = ttk.Button(toolbar, text="\u25b6  Start Camera", style="Success.TButton",
                                      command=self.start_camera)
        self.start_btn.pack(side="left")
        self.stop_btn = ttk.Button(toolbar, text="\u25a0  Stop Camera", style="Danger.TButton",
                                     command=self.stop_camera, state="disabled")
        self.stop_btn.pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text="\u21bb  Refresh Known Faces", style="Primary.TButton",
                    command=self.refresh_known_faces).pack(side="left", padx=(8, 0))

        self.status_var = tk.StringVar(value="Camera stopped.")
        ttk.Label(toolbar, textvariable=self.status_var, style="CardMuted.TLabel").pack(side="right")

        self.canvas = tk.Canvas(card, width=640, height=480, bg="#111827", highlightthickness=0)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._on_canvas_click)

        ttk.Label(
            card,
            text="Tip: click the little \u24d8 icon on a green box to see that student's full details.",
            style="CardMuted.TLabel",
        ).pack(pady=(10, 0))

    # ------------------------------------------------------------------

    def refresh_known_faces(self):
        self.known_faces_cache = database.get_all_known_faces()
        self.status_var.set(f"{len(self.known_faces_cache)} known face(s) loaded.")

    def start_camera(self):
        if self.running:
            return
        self.refresh_known_faces()
        self.cap = cv2.VideoCapture(config.CAMERA_INDEX)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        if not self.cap.isOpened():
            messagebox.showerror("Camera error", "Could not open the webcam. Check CAMERA_INDEX in config.py.")
            self.cap = None
            return
        self.running = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_var.set("Camera running...")
        self._update_frame()

    def stop_camera(self):
        self.running = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_var.set("Camera stopped.")

    # ------------------------------------------------------------------

    def _update_frame(self):
        if not self.running or self.cap is None:
            return
        ok, frame = self.cap.read()
        if ok:
            frame = cv2.flip(frame, 1)  # mirror, feels more natural
            self.frame_count += 1
            if self.frame_count % config.PROCESS_EVERY_N_FRAMES == 0:
                self._process(frame)
            self._draw(frame)
        self.after(15, self._update_frame)

    def _process(self, frame):
        detections = []
        for (top, right, bottom, left, encoding) in face_engine.detect_and_encode(frame):
            match, confidence = face_engine.best_match(encoding, self.known_faces_cache)

            if match is not None:
                student = database.get_student_by_id(match["student_id"]) if match["student_id"] else None
                self._maybe_log_attendance(match, confidence)
                detections.append({
                    "bbox": (top, right, bottom, left),
                    "known": True,
                    "label": match["display_name"],
                    "confidence": confidence,
                    "known_face_id": match["id"],
                    "student": student,
                    "photo_path": match["photo_path"],
                })
            else:
                self._maybe_queue_unknown(frame, (top, right, bottom, left), encoding)
                detections.append({
                    "bbox": (top, right, bottom, left),
                    "known": False,
                    "label": "Unknown",
                    "confidence": confidence,
                })

        self.current_detections = detections

    def _maybe_log_attendance(self, match, confidence):
        last = database.last_logged_at(match["id"])
        now = dt.datetime.now()
        if last is None or (now - last).total_seconds() > config.ATTENDANCE_COOLDOWN_SECONDS:
            database.log_attendance(match["id"], match["display_name"], confidence)
            if self.on_attendance_logged:
                self.on_attendance_logged()

    def _maybe_queue_unknown(self, frame, bbox, encoding):
        recents = database.recent_unknown_encodings(config.UNKNOWN_CAPTURE_COOLDOWN_SECONDS)
        if recents:
            distances = face_recognition.face_distance(recents, encoding)
            if distances.min() < config.RECOGNITION_THRESHOLD:
                return  # near-duplicate of something already queued recently
        crop = face_engine.crop_face(frame, bbox)
        filename = f"{config.UNKNOWN_DIR}/unknown_{dt.datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.jpg"
        cv2.imwrite(filename, crop)
        database.add_unknown_face(encoding, filename)

    def _draw(self, frame):
        for d in self.current_detections:
            top, right, bottom, left = d["bbox"]
            color = _GREEN_BGR if d["known"] else _RED_BGR
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)

            label = d["label"]
            if d["known"]:
                label = f"{label} ({d['confidence']*100:.0f}%)"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
            cv2.rectangle(frame, (left, bottom), (left + tw + 10, bottom + th + 12), color, -1)
            cv2.putText(frame, label, (left + 5, bottom + th + 4), cv2.FONT_HERSHEY_SIMPLEX,
                        0.55, (255, 255, 255), 1, cv2.LINE_AA)

            if d["known"]:
                icon_x1, icon_y1 = right - ICON_SIZE, top
                icon_x2, icon_y2 = right, top + ICON_SIZE
                cv2.rectangle(frame, (icon_x1, icon_y1), (icon_x2, icon_y2), _AMBER_BGR, -1)
                cv2.putText(frame, "i", (icon_x1 + 6, icon_y2 - 5), cv2.FONT_HERSHEY_SIMPLEX,
                            0.6, (255, 255, 255), 2, cv2.LINE_AA)
                d["icon_bbox"] = (icon_x1, icon_y1, icon_x2, icon_y2)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb)
        self.photo_image = ImageTk.PhotoImage(image=img)
        self.canvas.config(width=img.width, height=img.height)
        self.canvas.create_image(0, 0, image=self.photo_image, anchor="nw")

    def _on_canvas_click(self, event):
        for d in self.current_detections:
            icon = d.get("icon_bbox")
            if not icon:
                continue
            x1, y1, x2, y2 = icon
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                InfoPopup(self, d["label"], student=d.get("student"), photo_path=d.get("photo_path"))
                return

    def shutdown(self):
        self.stop_camera()
