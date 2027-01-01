# ============================================
# attendance.py - Real-Time Face Recognition
# ============================================
# Usage:
#   python attendance.py
#
# Press 'q' to quit
# Press 's' to take a snapshot
# ============================================

import os
import cv2
import torch
import numpy as np
from PIL import Image
from datetime import datetime

try:
    from facenet_pytorch import InceptionResnetV1, MTCNN
except ImportError:
    print("ERROR: pip install facenet-pytorch")
    exit(1)

from config import (
    EMBEDDINGS_FILE, RECOGNITION_THRESHOLD,
    FACE_IMAGE_SIZE, CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT
)
from db import mark_attendance

# ── Colors (BGR for OpenCV) ──────────────────────────────────────────────────
COLOR_GREEN  = (0, 220, 80)
COLOR_RED    = (0, 60, 220)
COLOR_YELLOW = (0, 200, 255)
COLOR_WHITE  = (255, 255, 255)
COLOR_DARK   = (20, 20, 20)


def load_models():
    """Load MTCNN detector and FaceNet model."""
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"[INFO] Device: {device}")
    mtcnn = MTCNN(
        image_size=FACE_IMAGE_SIZE,
        keep_all=True,
        min_face_size=60,
        device=device
    )
    model = InceptionResnetV1(pretrained='vggface2').eval().to(device)
    return mtcnn, model, device


def load_embeddings():
    """Load stored face embeddings."""
    if not os.path.exists(EMBEDDINGS_FILE):
        print(f"[ERROR] '{EMBEDDINGS_FILE}' not found.")
        print("Run: python generate_embeddings.py")
        exit(1)
    embeddings = torch.load(EMBEDDINGS_FILE, map_location='cpu')
    print(f"[INFO] Loaded {len(embeddings)} person(s): {list(embeddings.keys())}")
    return embeddings


def recognize_face(face_tensor, known_embeddings, model, device):
    """
    Compare face embedding against known embeddings.
    Returns (name, distance) — name is 'Unknown' if no match found.
    """
    with torch.no_grad():
        emb = model(face_tensor.unsqueeze(0).to(device)).cpu()

    min_dist = float('inf')
    best_name = "Unknown"

    for name, known_emb in known_embeddings.items():
        dist = torch.dist(emb, known_emb).item()
        if dist < min_dist:
            min_dist = dist
            best_name = name

    if min_dist > RECOGNITION_THRESHOLD:
        return "Unknown", min_dist

    return best_name, min_dist


def draw_overlay(frame, boxes, names, distances, marked_today):
    """Draw bounding boxes and labels on the frame."""
    if boxes is None:
        return frame

    for box, name, dist in zip(boxes, names, distances):
        x1, y1, x2, y2 = [int(v) for v in box]

        # Color based on recognition
        if name == "Unknown":
            color = COLOR_RED
        elif name in marked_today:
            color = COLOR_YELLOW   # Already marked
        else:
            color = COLOR_GREEN    # New recognition

        # Bounding box
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        # Label background
        label = f"{name} ({dist:.2f})"
        (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        cv2.rectangle(frame, (x1, y1 - h - 10), (x1 + w + 6, y1), color, -1)
        cv2.putText(frame, label, (x1 + 3, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, COLOR_DARK, 2)

    return frame


def draw_status_bar(frame, marked_today, total_known):
    """Draw a status bar at the bottom of the frame."""
    h, w = frame.shape[:2]
    bar_h = 40
    cv2.rectangle(frame, (0, h - bar_h), (w, h), (30, 30, 30), -1)

    now_str = datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
    cv2.putText(frame, now_str, (10, h - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (180, 180, 180), 1)

    count_str = f"Marked: {len(marked_today)}/{total_known}   [Q] Quit  [S] Snapshot"
    cv2.putText(frame, count_str, (w // 2 - 150, h - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, COLOR_GREEN, 1)

    return frame


def main():
    print("=" * 50)
    print("  Smart Attendance System — Live Camera")
    print("=" * 50)

    mtcnn, model, device = load_models()
    known_embeddings = load_embeddings()

    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    if not cap.isOpened():
        print(f"[ERROR] Cannot open camera index {CAMERA_INDEX}")
        return

    marked_today = set()
    snapshot_count = 0

    print("\n[INFO] Camera started. Press 'Q' to quit, 'S' for snapshot.")
    print("[INFO] Waiting for faces...\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Failed to read frame.")
            break

        # Convert to PIL for MTCNN
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(img_rgb)

        names_detected = []
        distances_detected = []
        boxes_detected = None

        try:
            boxes, probs = mtcnn.detect(img_pil)

            if boxes is not None:
                boxes_detected = boxes
                face_tensors = mtcnn(img_pil)

                if face_tensors is not None:
                    # Handle single face (tensor) vs multiple (list)
                    if face_tensors.dim() == 3:
                        face_tensors = face_tensors.unsqueeze(0)

                    for i, face_tensor in enumerate(face_tensors):
                        name, dist = recognize_face(
                            face_tensor, known_embeddings, model, device
                        )
                        names_detected.append(name)
                        distances_detected.append(dist)

                        # Mark attendance
                        if name != "Unknown" and name not in marked_today:
                            success = mark_attendance(name)
                            if success:
                                marked_today.add(name)
                                print(f"  ✓ MARKED: {name} at {datetime.now().strftime('%H:%M:%S')}")
                            else:
                                marked_today.add(name)  # Already in DB today

        except Exception as e:
            pass  # Skip frame on error

        # Draw UI
        frame = draw_overlay(
            frame, boxes_detected,
            names_detected, distances_detected, marked_today
        )
        frame = draw_status_bar(frame, marked_today, len(known_embeddings))

        cv2.imshow("Smart Attendance System", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q'):
            break
        elif key == ord('s') or key == ord('S'):
            snapshot_count += 1
            fname = f"snapshot_{snapshot_count:03d}.jpg"
            cv2.imwrite(fname, frame)
            print(f"  📸 Snapshot saved: {fname}")

    cap.release()
    cv2.destroyAllWindows()

    print(f"\n[INFO] Session ended.")
    print(f"[INFO] Marked today: {list(marked_today)}")


if __name__ == "__main__":
    main()
