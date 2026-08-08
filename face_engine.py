
import cv2
import numpy as np
import face_recognition

import config


def detect_and_encode(frame_bgr, resize_scale=config.FRAME_RESIZE_SCALE):

    small = cv2.resize(frame_bgr, (0, 0), fx=resize_scale, fy=resize_scale)
    rgb_small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

    locations = face_recognition.face_locations(rgb_small, model="hog")
    encodings = face_recognition.face_encodings(rgb_small, locations)

    scale_back = 1.0 / resize_scale
    results = []
    for (top, right, bottom, left), encoding in zip(locations, encodings):
        results.append((
            int(top * scale_back),
            int(right * scale_back),
            int(bottom * scale_back),
            int(left * scale_back),
            encoding,
        ))
    return results


def encode_single_face(frame_bgr):
    """
    For the 'Add Person' flow: expects exactly one face in the frame.
    Returns (encoding, bbox) or (None, None) if zero or >1 faces are found,
    since we don't want to guess which face to enroll.
    """
    faces = detect_and_encode(frame_bgr, resize_scale=1.0)
    if len(faces) != 1:
        return None, None
    top, right, bottom, left, encoding = faces[0]
    return encoding, (top, right, bottom, left)


def best_match(encoding, known_faces, threshold=config.RECOGNITION_THRESHOLD):
    """
    known_faces: list of dicts with an 'encoding' numpy array (see database.py).
    Returns (matched_face_dict_or_None, confidence_float).
    Confidence is a simple 0-1 score derived from face distance, purely for
    display -- not a calibrated probability.
    """
    if not known_faces:
        return None, 0.0

    known_encodings = np.array([f["encoding"] for f in known_faces])
    distances = face_recognition.face_distance(known_encodings, encoding)
    best_idx = int(np.argmin(distances))
    best_distance = float(distances[best_idx])
    confidence = max(0.0, 1.0 - best_distance)

    if best_distance <= threshold:
        return known_faces[best_idx], confidence
    return None, confidence


def crop_face(frame_bgr, bbox, margin=20):
    """Crops a face out of a frame with a small margin, clamped to frame bounds."""
    top, right, bottom, left = bbox
    h, w = frame_bgr.shape[:2]
    top = max(0, top - margin)
    left = max(0, left - margin)
    bottom = min(h, bottom + margin)
    right = min(w, right + margin)
    return frame_bgr[top:bottom, left:right].copy()
