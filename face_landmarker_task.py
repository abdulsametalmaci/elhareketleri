"""
face_landmarker_task.py

Simple demo that loads a MediaPipe Tasks `face_landmarker.task` and runs
a webcam loop showing detected face landmarks. This file intentionally
does not perform face identification — it's a clear first step for using
the Tasks API face landmarker model you mentioned.

Usage:
  python face_landmarker_task.py --model C:\absolute\path\to\face_landmarker.task

Notes:
 - This uses the MediaPipe Tasks Python API (mediapipe package).
 - If you get errors about the Tasks API or ExternalFile, double-check
   the given model path and that the model file is a proper .task bundle.
 - Run this script from an ASCII path or use the ASCII venv (C:\mp_env)
   to avoid native binary path problems on Windows.
"""

import argparse
import os
import sys
import time
import cv2
import numpy as np


def main():
    parser = argparse.ArgumentParser(description='Face Landmarker Tasks demo')
    parser.add_argument('--model', required=True, help='Path to face_landmarker.task')
    parser.add_argument('--camera', type=int, default=0, help='Camera index')
    args = parser.parse_args()

    model_path = args.model
    if not os.path.isabs(model_path):
        model_path = os.path.abspath(model_path)

    if not os.path.exists(model_path):
        print(f"Model not found: {model_path}")
        sys.exit(1)

    # Import Tasks API (defensive)
    try:
        from mediapipe.tasks.python import vision
    except Exception as e:
        print('Could not import MediaPipe Tasks API. Ensure `mediapipe` is installed and supports Tasks API.')
        print('Error:', e)
        sys.exit(1)

    # Build options and create the face landmarker
    try:
        base_options = vision.BaseOptions(model_asset_path=model_path)
        options = vision.FaceLandmarkerOptions(
            base_options=base_options,
            output_face_blendshapes=False,
            output_face_geometry=False,
            num_faces=4,
            min_tracking_confidence=0.5,
            min_recognition_confidence=0.5,
        )
        landmarker = vision.FaceLandmarker.create_from_options(options)
    except Exception as e:
        print('Failed to create FaceLandmarker from model. Error:')
        print(e)
        sys.exit(1)

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        print('Could not open camera index', args.camera)
        landmarker.close()
        sys.exit(1)

    print('Face Landmarker demo running. Press ESC to exit.')
    prev = time.time()
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            # Create a Vision image from numpy array
            mp_image = vision.Image.create_from_array(rgb)
            try:
                result = landmarker.detect(mp_image)
            except Exception as e:
                # If live-mode detection is needed you may have to switch to
                # detect_for_video and provide timestamps. For now we use
                # detect(image) for simplicity.
                print('Detection failed:', e)
                result = None

            if result and getattr(result, 'face_landmarks', None):
                for face in result.face_landmarks:
                    # face is a list of normalized landmarks
                    pts = [(int(p.x * frame.shape[1]), int(p.y * frame.shape[0])) for p in face.landmark]
                    # draw small circles for the first 468 landmarks (if available)
                    for (x, y) in pts:
                        cv2.circle(frame, (x, y), 1, (0, 255, 0), -1)

            now = time.time()
            fps = 1.0 / (now - prev) if now != prev else 0.0
            prev = now
            cv2.putText(frame, f'FPS: {int(fps)}', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)
            cv2.imshow('Face Landmarker (Tasks API)', frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break

    finally:
        cap.release()
        cv2.destroyAllWindows()
        try:
            landmarker.close()
        except Exception:
            pass


if __name__ == '__main__':
    main()
