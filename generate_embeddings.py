# ============================================
# generate_embeddings.py
# Run this ONCE after adding new face images
# ============================================
# Usage:
#   python generate_embeddings.py
#
# Folder structure required:
#   known_faces/
#       StudentName1/
#           photo1.jpg
#           photo2.jpg
#       StudentName2/
#           photo1.jpg
# ============================================

import os
import torch
import numpy as np
from PIL import Image

try:
    from facenet_pytorch import InceptionResnetV1, MTCNN
except ImportError:
    print("ERROR: facenet-pytorch not installed.")
    print("Run: pip install facenet-pytorch")
    exit(1)

from config import EMBEDDINGS_FILE, KNOWN_FACES_DIR, FACE_IMAGE_SIZE

def generate_embeddings():
    print("=" * 50)
    print("  Smart Attendance - Embedding Generator")
    print("=" * 50)

    if not os.path.exists(KNOWN_FACES_DIR):
        print(f"\n[ERROR] Folder '{KNOWN_FACES_DIR}/' not found.")
        print("Create it and add subfolders named after each person.")
        return

    # Initialize models
    print("\n[INFO] Loading FaceNet model...")
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"[INFO] Using device: {device}")

    mtcnn = MTCNN(image_size=FACE_IMAGE_SIZE, device=device)
    model = InceptionResnetV1(pretrained='vggface2').eval().to(device)

    embeddings = {}
    persons = [p for p in os.listdir(KNOWN_FACES_DIR)
               if os.path.isdir(os.path.join(KNOWN_FACES_DIR, p))]

    if not persons:
        print(f"\n[ERROR] No subfolders found in '{KNOWN_FACES_DIR}/'")
        print("Add folders like: known_faces/John/photo.jpg")
        return

    print(f"\n[INFO] Found {len(persons)} person(s): {persons}\n")

    for person in persons:
        person_path = os.path.join(KNOWN_FACES_DIR, person)
        image_files = [f for f in os.listdir(person_path)
                       if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]

        if not image_files:
            print(f"  [SKIP] {person} — no images found")
            continue

        print(f"  [PROCESSING] {person} ({len(image_files)} image(s))")
        person_embeddings = []

        for img_file in image_files:
            img_path = os.path.join(person_path, img_file)
            try:
                img = Image.open(img_path).convert('RGB')
                face_tensor = mtcnn(img)

                if face_tensor is None:
                    print(f"    [WARN] No face detected in {img_file}")
                    continue

                with torch.no_grad():
                    emb = model(face_tensor.unsqueeze(0).to(device))
                person_embeddings.append(emb.cpu())
                print(f"    [OK] {img_file}")

            except Exception as e:
                print(f"    [ERROR] {img_file}: {e}")

        if person_embeddings:
            # Average all embeddings for this person
            avg_emb = torch.mean(torch.stack(person_embeddings), dim=0)
            embeddings[person] = avg_emb
            print(f"  [SAVED] {person} — {len(person_embeddings)} face(s) averaged\n")
        else:
            print(f"  [SKIP] {person} — no valid faces found\n")

    if not embeddings:
        print("\n[ERROR] No embeddings generated. Check your images.")
        return

    torch.save(embeddings, r"C:\Users\Divya\embeddings.pt")
    print("=" * 50)
    print(f"  SUCCESS! Saved {len(embeddings)} person(s) to '{EMBEDDINGS_FILE}'")
    print(f"  Registered: {list(embeddings.keys())}")
    print("=" * 50)


if __name__ == "__main__":
    generate_embeddings()
