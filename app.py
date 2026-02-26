import time
import math
import os
import cv2
import numpy as np
import tempfile
import atexit
import hashlib
import re
import argparse
try:
    import msvcrt
except Exception:
    msvcrt = None
try:
    import fcntl
except Exception:
    fcntl = None

# Simple hand-only demo using MediaPipe solutions.hands
# This file intentionally excludes any face detection/recognition and
# removes Tasks API / TFLite helpers. It draws colored hand hulls,
# fingertip labels and a small HUD.

show_indices = False

# Feature flags advertised by this script. If a copy of the script does
# not advertise 'labels': True then the script will refuse to run — this
# prevents older/corrupt copies that don't draw finger names from starting.
FEATURE_FLAGS = {
    'labels': True,
}

try:
    import mediapipe as mp
    SOLUTIONS_AVAILABLE = True
except Exception:
    SOLUTIONS_AVAILABLE = False

# Help PyInstaller detect serial.tools.list_ports when packaging so the
# auto-detection below still works in the frozen executable.
try:
    from serial.tools import list_ports as _serial_list_ports
except Exception:
    _serial_list_ports = None


def _is_ascii_only(text):
    try:
        text.encode('ascii')
        return True
    except Exception:
        return False


def is_thumb_up(norm_landmarks, handedness='Right'):
    # Heuristic: thumb extended if tip is laterally away from IP depending on handedness
    # and thumb tip is sufficiently far from wrist.
    # handedness: 'Right' or 'Left'
    if not norm_landmarks or len(norm_landmarks) < 5:
        return False
    try:
        tip_x, tip_y = norm_landmarks[4]
        ip_x, ip_y = norm_landmarks[3]
        wrist_x, wrist_y = norm_landmarks[0]
        # lateral check depending on handedness
        if handedness == 'Right':
            lateral = tip_x > ip_x
        else:
            lateral = tip_x < ip_x

        # distance from wrist
        dx = tip_x - wrist_x
        dy = tip_y - wrist_y
        dist = (dx*dx + dy*dy) ** 0.5

        return lateral and (dist > 0.045)
    except Exception:
        return False


def _show_mediapipe_path_fix_help(exc):
    msg = str(exc)
    if 'The path does not exist:' not in msg:
        return False

    m = re.search(r'The path does not exist:\s*(.*)', msg)
    missing_path = m.group(1).strip() if m else ''
    path_exists = bool(missing_path) and os.path.exists(missing_path)

    if path_exists:
        print('\nMediaPipe dosyayı bulduğunu düşünüyor ama native katmanda yol açılamıyor.')
        print('Bu genelde Windows\'ta Türkçe/Unicode karakterli dizinlerden kaynaklanır.')
        print('Çözüm: ASCII bir klasörde venv oluşturun (ör: C:\\mp_env) ve oradan çalıştırın.')
        print('Hazır script: .\\setup_venv_and_install.ps1')
        return True

    if missing_path:
        print('\nMediaPipe graph dosyası bulunamadı:')
        print(missing_path)
        print('Ortamı yeniden kurun: .\\setup_venv_and_install.ps1')
        return True

    return False


def _is_finger_up(norm_landmarks, tip_idx, pip_idx):
    # landmark: list of (x,y) normalized coords
    try:
        tip_y = norm_landmarks[tip_idx][1]
        pip_y = norm_landmarks[pip_idx][1]
        return tip_y < pip_y
    except Exception:
        return False


def is_index_only_up(norm_landmarks):
    # Improved heuristic for index-only-up gesture.
    # - index finger tip above its PIP and MCP
    # - middle/ring/pinky tips below their PIP joints
    # - index tip sufficiently far from wrist to avoid noise
    # tip indices: thumb=4, index=8, middle=12, ring=16, pinky=20
    if not norm_landmarks or len(norm_landmarks) < 21:
        return False
    try:
        wrist_y = norm_landmarks[0][1]
        index_tip_y = norm_landmarks[8][1]
        index_pip_y = norm_landmarks[6][1]
        index_mcp_y = norm_landmarks[5][1]

        index_up = (index_tip_y < index_pip_y) and (index_tip_y < index_mcp_y)

        middle_tip_y = norm_landmarks[12][1]
        middle_pip_y = norm_landmarks[10][1]
        ring_tip_y = norm_landmarks[16][1]
        ring_pip_y = norm_landmarks[14][1]
        pinky_tip_y = norm_landmarks[20][1]
        pinky_pip_y = norm_landmarks[18][1]

        others_down = (middle_tip_y > middle_pip_y) and (ring_tip_y > ring_pip_y) and (pinky_tip_y > pinky_pip_y)

        # vertical distance from wrist to index tip (normalized coord). Require noticeable extension.
        vertical_extent = wrist_y - index_tip_y

        return index_up and others_down and (vertical_extent > 0.04)
    except Exception:
        return False


def draw_hand_landmarks_colorized(image, landmarks, connections=None, color=(0,255,0), alpha=0.35):
    h, w = image.shape[:2]
    pts = [(int(x * w), int(y * h)) for x, y in landmarks]

    if len(pts) >= 3:
        hull = cv2.convexHull(np.array(pts))
        overlay = image.copy()
        cv2.fillConvexPoly(overlay, hull, color)
        cv2.addWeighted(overlay, alpha, image, 1 - alpha, 0, image)

    for i, (x, y) in enumerate(pts):
        cv2.circle(image, (x, y), 4, (0,0,0), -1)
        cv2.circle(image, (x, y), 3, color, -1)

    if connections:
        for a, b in connections:
            if a < len(pts) and b < len(pts):
                cv2.line(image, pts[a], pts[b], (0,0,0), 2)
                cv2.line(image, pts[a], pts[b], color, 1)


def label_fingers(image, landmarks, color=(255,255,255)):
    if not landmarks:
        return
    h, w = image.shape[:2]
    tip_indices = [4, 8, 12, 16, 20]
    labels = ['Basparmak', 'Isaret', 'Orta', 'Yuzuk', 'Serce']
    # Larger, bolder labels for visibility
    for idx, lbl in zip(tip_indices, labels):
        if idx < len(landmarks):
            x = int(landmarks[idx][0] * w)
            y = int(landmarks[idx][1] * h)
            font_scale = 0.85
            thickness = 3
            (tw, th), _ = cv2.getTextSize(lbl, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)
            rx, ry = x + 6, max(6, y - 26)
            overlay = image.copy()
            # solid black rectangle background for contrast
            cv2.rectangle(overlay, (rx, ry), (rx + tw + 14, ry + th + 10), (0, 0, 0), -1)
            cv2.addWeighted(overlay, 0.7, image, 0.3, 0, image)
            # white text with thin black outline for readability
            cv2.putText(image, lbl, (x + 8, max(12, y - 8)), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0,0,0), thickness+2, cv2.LINE_AA)
            cv2.putText(image, lbl, (x + 8, max(12, y - 8)), cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, thickness, cv2.LINE_AA)


def draw_landmark_indices(image, landmarks, color=(0,0,0)):
    if not landmarks:
        return
    h, w = image.shape[:2]
    for i, (x, y) in enumerate(landmarks):
        xi = int(x * w)
        yi = int(y * h)
        txt = str(i)
        (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
        cv2.rectangle(image, (xi+2, yi-14), (xi+2+tw+6, yi-14+th+6), (255,255,255), -1)
        cv2.putText(image, txt, (xi+4, yi-6), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)


def draw_hud(image, hands_info):
    if not hands_info:
        return
    h, w = image.shape[:2]
    lines = []
    for i, (hand_label, fingers) in enumerate(hands_info):
        lines.append(f"Hand {i+1} ({hand_label}): {', '.join(fingers)}")

    overlay = image.copy()
    box_w = int(w * 0.45)
    box_h = 20 + 22 * len(lines)
    cv2.rectangle(overlay, (10,10), (10 + box_w, 10 + box_h), (0,0,0), -1)
    cv2.addWeighted(overlay, 0.5, image, 0.5, 0, image)

    for idx, line in enumerate(lines):
        y = 30 + idx * 22
        cv2.putText(image, line, (18, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2, cv2.LINE_AA)


def run_with_solutions_hands(arduino_port=None):
    global show_indices
    if not SOLUTIONS_AVAILABLE:
        print('mediapipe kütüphanesi bulunamadı. Lütfen `pip install -r requirements.txt` çalıştırın.')
        return

    workspace_path = os.path.abspath(os.getcwd())
    if not _is_ascii_only(workspace_path):
        print('Uyarı: Çalışma dizininde ASCII dışı karakter var.')
        print('MediaPipe bazı sistemlerde bu durumda graph dosyalarını açamayabilir.')

    mp_hands = mp.solutions.hands
    cap = cv2.VideoCapture(0)

    # Arduino serial setup (optional)
    serial_conn = None
    serial_ok = False
    led_on = False
    buzzer_on = False
    ring_led_on = False
    thumb_stable_count = 0
    THUMB_DEBOUNCE = 5
    if arduino_port:
        try:
            import serial
            serial_conn = serial.Serial(arduino_port, 9600, timeout=1)
            time.sleep(2)
            serial_ok = True
            print(f'Arduino bağlı: {arduino_port}')
        except Exception as e:
            print('Arduino bağlantısı başarısız:', e)

    try:
        hands_ctx = mp_hands.Hands(static_image_mode=False,
                                   max_num_hands=2,
                                   min_detection_confidence=0.5,
                                   min_tracking_confidence=0.5)
    except FileNotFoundError as e:
        if not _show_mediapipe_path_fix_help(e):
            print('MediaPipe başlatılamadı:', e)
        cap.release()
        return

    with hands_ctx as hands:
        prev = time.time()
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image.flags.writeable = False
            results = hands.process(image)
            image.flags.writeable = True
            image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

            finger_only = False
            thumb_only = False
            ring_only = False
            if results.multi_hand_landmarks:
                hands_info = []
                for hand_landmarks, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
                    label = handedness.classification[0].label
                    color = (0, 128, 255) if label == 'Right' else (0, 255, 128)
                    lm = [(lm.x, lm.y) for lm in hand_landmarks.landmark]
                    connections = [(c[0], c[1]) for c in mp_hands.HAND_CONNECTIONS]
                    draw_hand_landmarks_colorized(image, lm, connections, color=color, alpha=0.35)
                    label_fingers(image, lm, color=(255,255,255))
                    if show_indices:
                        draw_landmark_indices(image, lm, color=(0,0,0))
                    tip_indices = [4, 8, 12, 16, 20]
                    labels = ['Basparmak', 'Isaret', 'Orta', 'Yuzuk', 'Serce']
                    found = [labels[i] for i, idx in enumerate(tip_indices) if idx < len(lm)]
                    hands_info.append((label, found))
                    h0, w0 = image.shape[:2]
                    x0 = int(lm[0][0] * w0)
                    y0 = int(lm[0][1] * h0) - 10
                    cv2.putText(image, label, (x0, max(10, y0)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
                draw_hud(image, hands_info)

                # Gesture: only index finger up?
                # Use the first detected hand for simplicity
                try:
                    first_lm = [(p.x, p.y) for p in results.multi_hand_landmarks[0].landmark]
                    first_label = results.multi_handedness[0].classification[0].label
                    finger_only = is_index_only_up(first_lm)
                    # thumb_only only when thumb is up and all other fingers are down
                    thumb_only = False
                    ring_only = False
                    try:
                        # check other fingers down
                        middle_down = (first_lm[12][1] > first_lm[10][1])
                        ring_down = (first_lm[16][1] > first_lm[14][1])
                        pinky_down = (first_lm[20][1] > first_lm[18][1])
                        index_down = (first_lm[8][1] > first_lm[6][1])
                        if middle_down and ring_down and pinky_down and index_down:
                            thumb_only = is_thumb_up(first_lm, handedness=first_label)
                        # ring_only: ring finger up and others down
                        try:
                            ring_up = (first_lm[16][1] < first_lm[14][1])
                            if ring_up and middle_down and pinky_down and index_down:
                                # ensure thumb not extended
                                if not is_thumb_up(first_lm, handedness=first_label):
                                    ring_only = True
                        except Exception:
                            ring_only = False
                    except Exception:
                        thumb_only = False
                except Exception:
                    finger_only = False
                    thumb_only = False

            now = time.time()
            fps = 1.0 / (now - prev) if now != prev else 0.0
            prev = now
            cv2.putText(image, f"FPS: {int(fps)}", (10,30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255,255,255), 2)

            cv2.imshow('Hand Landmarker - solutions.hands', image)
            # Send Arduino signal when index-only gesture detected
            if arduino_port:
                try:
                    # LED control via index-only gesture
                    if finger_only and not led_on:
                        if serial_ok:
                            serial_conn.write(b'1')
                        else:
                            print('LED ON (simulated)')
                        led_on = True
                    if not finger_only and led_on:
                        if serial_ok:
                            serial_conn.write(b'0')
                        else:
                            print('LED OFF (simulated)')
                        led_on = False

                    # Buzzer control via thumb gesture
                    # Debounce thumb-only over THUMB_DEBOUNCE frames
                    if thumb_only:
                        thumb_stable_count = min(THUMB_DEBOUNCE, thumb_stable_count + 1)
                    else:
                        thumb_stable_count = max(0, thumb_stable_count - 1)

                    if thumb_stable_count >= THUMB_DEBOUNCE and not buzzer_on:
                        if serial_ok:
                            serial_conn.write(b'2')
                        else:
                            print('BUZZER ON (simulated)')
                        buzzer_on = True
                    if thumb_stable_count == 0 and buzzer_on:
                        if serial_ok:
                            serial_conn.write(b'3')
                        else:
                            print('BUZZER OFF (simulated)')
                        buzzer_on = False

                    # Ring finger -> pin 10 LED
                    if ring_only and not ring_led_on:
                        if serial_ok:
                            serial_conn.write(b'4')
                        else:
                            print('RING LED ON (simulated)')
                        ring_led_on = True
                    if not ring_only and ring_led_on:
                        if serial_ok:
                            serial_conn.write(b'5')
                        else:
                            print('RING LED OFF (simulated)')
                        ring_led_on = False
                except Exception as e:
                    print('Arduino iletişim hatası:', e)

            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
            if key == ord('i'):
                show_indices = not show_indices

    cap.release()
    cv2.destroyAllWindows()


def main():
    # Single-instance guard: create a small lockfile in the temp dir and lock it.
    def acquire_single_instance_lock():
        # Use a fixed lock filename so all copies of the script try to
        # acquire the same lock (prevents multiple copies from different
        # paths each getting their own lock file).
        lock_path = os.path.join(tempfile.gettempdir(), 'hand_landmarker_single_instance.lock')
        try:
            # Open in r+b if exists else create
            if os.path.exists(lock_path):
                f = open(lock_path, 'r+b')
            else:
                f = open(lock_path, 'w+b')
        except Exception:
            try:
                f = open(lock_path, 'w+b')
            except Exception:
                return None, lock_path
        try:
            if msvcrt:
                try:
                    # Lock whole file non-blocking
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                except OSError:
                    f.close()
                    return None, lock_path
            elif fcntl:
                try:
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    f.close()
                    return None, lock_path
            # write pid for convenience
            try:
                f.seek(0)
                f.truncate()
                f.write(str(os.getpid()).encode('utf-8'))
                f.flush()
            except Exception:
                pass
        except Exception:
            try:
                f.close()
            except Exception:
                pass
            return None, lock_path
        return f, lock_path

    def release_single_instance_lock(fh, lock_path):
        try:
            if fh:
                try:
                    if msvcrt:
                        msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                    elif fcntl:
                        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
                except Exception:
                    pass
                try:
                    fh.close()
                except Exception:
                    pass
            try:
                if os.path.exists(lock_path):
                    os.remove(lock_path)
            except Exception:
                pass
        except Exception:
            pass

    fh, lock_path = acquire_single_instance_lock()
    if not fh:
        print('Başka bir örnek zaten çalışıyor. Çıkılıyor.')
        return
    atexit.register(lambda: release_single_instance_lock(fh, lock_path))

    # Ensure this copy advertises that it draws labels; if not, refuse to run.
    if not FEATURE_FLAGS.get('labels', False):
        print('Bu uygulama parmak isimleri çizmek için yapılandırılmamış — çalıştırılmayacak.')
        release_single_instance_lock(fh, lock_path)
        return

    print('El hareketleri demo başlatılıyor... (ESC ile çıkış)')
    parser = argparse.ArgumentParser(description='Hand landmark demo with optional Arduino output')
    parser.add_argument('--arduino-port', help='Serial port for Arduino (e.g. COM3)')
    args = parser.parse_args()
    def auto_find_arduino_port():
        """Try to find an Arduino-like serial port automatically.

        Returns the port name (e.g. 'COM3') or None if not found.
        """
        # Prefer the top-level detected import to help frozen builds (PyInstaller)
        try:
            if _serial_list_ports:
                ports = _serial_list_ports.comports()
            else:
                from serial.tools import list_ports
                ports = list_ports.comports()
        except Exception:
            return None

        # Debug: print available ports so user can see why detection may fail
        try:
            if ports:
                print('Mevcut seri portlar:')
                for p in ports:
                    print(f"  {p.device} - {p.description} - manuf={getattr(p,'manufacturer',None)} vid={getattr(p,'vid',None)} pid={getattr(p,'pid',None)}")
            else:
                print('Mevcut seri port bulunamadı')
        except Exception:
            pass

        # Common identifiers to look for in description/manufacturer
        id_keywords = ('arduino', 'uno', 'mega', 'nano', 'ch340', 'ftdi', 'cp210x')
        common_vids = {0x2341, 0x1A86, 0x10C4, 0x0403, 0x2A03}

        for p in ports:
            try:
                desc = (p.description or '').lower()
                man = (p.manufacturer or '').lower()
            except Exception:
                desc = ''
                man = ''

            if any(k in desc for k in id_keywords) or any(k in man for k in id_keywords):
                return p.device

            # Also accept ports with common Arduino VID (support both hex and decimal)
            try:
                if hasattr(p, 'vid') and p.vid:
                    if int(p.vid) in common_vids:
                        return p.device
            except Exception:
                try:
                    # sometimes vid reported as decimal-like (e.g., 9025)
                    if int(getattr(p, 'vid', 0)) in common_vids:
                        return p.device
                except Exception:
                    pass

        # fallback: return first COM port if any
        for p in ports:
            if p.device and p.device.lower().startswith('com'):
                return p.device
        return None

    arduino_port = args.arduino_port
    if not arduino_port:
        found = auto_find_arduino_port()
        if found:
            print(f'Bulunan Arduino portu: {found} — otomatik kullanılıyor')
            arduino_port = found
        else:
            print('Arduino portu otomatik bulunamadı; doğrudan devam ediliyor (Arduino yok).')

    try:
        run_with_solutions_hands(arduino_port=arduino_port)
    finally:
        release_single_instance_lock(fh, lock_path)


if __name__ == '__main__':
    main()
