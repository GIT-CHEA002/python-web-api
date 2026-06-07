import cv2
import time
import queue
import threading
import requests
import base64
from datetime import datetime

from services.api.camera_service import CameraService
from services.api.face_service   import FaceService
from services.api.info_service   import InfoService
from services.utils.draw_utils    import draw_results, draw_status


# ── Configuration ─────────────────────────────────────────────────────────────
# Camera Source Options:
#   "esp32"            - ESP32-CAM via HTTP
#   "built_in_webcam"  - Built-in laptop/computer webcam
#   "external_webcam"  - External USB or plugged-in camera
CAMERA_SOURCE = "external_webcam"

CAMERA_CONFIG = {
    "esp32_url":      "http://10.240.24.116/capture",
    "built_in_index": 0,   # Usually 0 for built-in
    "external_index": 1,   # Usually 1 for external USB camera
}

DATABASE_DIR    = r"D:\PythonIOT\database"
CAPTURE_FPS     = 30   # Display FPS — recognition runs independently

MODEL_NAME      = "ArcFace"
DETECTOR        = "retinaface"   # swap to "opencv" or "ssd" for faster (less accurate)
DISTANCE_METRIC = "cosine"
THRESHOLD       = 0.6

API_URL = "http://127.0.0.1:5000/api/recognition"
# ──────────────────────────────────────────────────────────────────────────────


def post_to_api(results, frame):
    """Send recognition results + captured image to the Flask API server."""
    _, buffer  = cv2.imencode(".jpg", frame)
    image_b64  = base64.b64encode(buffer).decode("utf-8")

    payload = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "image":     image_b64,
        "faces": [
            {
                "name":       r["name"],
                "confidence": r["confidence"],
                "distance":   r.get("distance", None),
            }
            for r in results
        ],
    }
    try:
        requests.post(API_URL, json=payload, timeout=3)
    except Exception as e:
        print(f"[app] API post error: {e}")


def recognition_worker(face_service, in_queue, out_queue, stop_event):
    """
    Consumer thread: pulls frames from in_queue, runs DeepFace recognition,
    pushes (frame, results) to out_queue.
    Completely decoupled from the capture loop — recognition latency
    never blocks camera reads or display updates.
    """
    while not stop_event.is_set():
        try:
            frame = in_queue.get(timeout=1.0)
        except queue.Empty:
            continue

        results = face_service.recognize(frame)

        # Always publish latest result; evict stale entry if full
        try:
            out_queue.put_nowait((frame, results))
        except queue.Full:
            try:
                out_queue.get_nowait()
                out_queue.put_nowait((frame, results))
            except queue.Empty:
                pass


def main():
    # ── Initialize services ───────────────────────────────────────────────────
    camera = CameraService(
        source=CAMERA_SOURCE,
        esp_url=CAMERA_CONFIG["esp32_url"],
        built_in_index=CAMERA_CONFIG["built_in_index"],
        external_index=CAMERA_CONFIG["external_index"],
    )

    available_cameras = camera.list_available_cameras()
    print(f"[app] Available cameras: {available_cameras}")
    print(f"[app] Current source: {camera.get_source_info()}")

    if CAMERA_SOURCE != "esp32":
        camera.set_webcam_properties(width=640, height=480, fps=30)

    faces = FaceService(
        database_root=DATABASE_DIR,
        model_name=MODEL_NAME,
        detector_backend=DETECTOR,
        distance_metric=DISTANCE_METRIC,
        threshold=THRESHOLD,
    )

    info = InfoService(log_path="data/log.json", save_to_file=True)

    # ── Warm up DeepFace / TensorFlow ─────────────────────────────────────────
    # Loads model weights into memory NOW so the first real frame isn't slow.
    print("[app] Warming up DeepFace model — please wait...")
    faces.warmup()
    print("[app] Model ready.")

    # ── Shared queues ─────────────────────────────────────────────────────────
    # maxsize=1: stale frames are dropped so recognition always sees the
    # latest available frame, not a backlog.
    frame_queue  = queue.Queue(maxsize=1)   # capture  → recognition
    result_queue = queue.Queue(maxsize=1)   # recognition → display

    stop_event = threading.Event()

    # ── Start recognition thread ──────────────────────────────────────────────
    recog_thread = threading.Thread(
        target=recognition_worker,
        args=(faces, frame_queue, result_queue, stop_event),
        daemon=True,
        name="RecognitionWorker",
    )
    recog_thread.start()
    print("[app] Recognition thread started.")

    print("Face Recognition started — press Q to quit.")
    print("Press E for ESP32 | B for Built-in Webcam | X for External Webcam")

    latest_results = []
    latest_annotated_frame = None
    interval = 1.0 / CAPTURE_FPS
    t0 = time.time()

    # ── Main loop: capture at full FPS, display at full FPS ───────────────────
    for stream in camera.get_stream():
        loop_start = time.time()

        # Feed latest frame to recognition thread (non-blocking, drops stale)
        try:
            frame_queue.put_nowait(stream)
        except queue.Full:
            try:
                frame_queue.get_nowait()
                frame_queue.put_nowait(stream)
            except queue.Empty:
                pass

        # Check for new recognition results (non-blocking)
        try:
            rec_frame, latest_results = result_queue.get_nowait()
            if latest_results:
                info.record(latest_results)
                post_to_api(latest_results, rec_frame)
        except queue.Empty:
            pass   # No new result yet — keep showing previous bounding boxes

        # Annotate the CURRENT (freshest) frame with last-known results
        annotated  = draw_results(stream.copy(), latest_results)
        fps_actual = 1.0 / max(time.time() - t0, 1e-6)
        t0         = time.time()

        source_info = camera.get_source_info()
        draw_status(
            annotated,
            f"Source: {source_info}  |  FPS: {fps_actual:.1f}  |  Faces: {len(latest_results)}",
        )

        cv2.imshow("Face Recognition — Multi-Camera Support", annotated)

        # ── Keyboard input ────────────────────────────────────────────────────
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("e"):
            camera.switch_source("esp32")
            print(f"[app] Switched to: {camera.get_source_info()}")
        elif key == ord("b"):
            camera.switch_source("built_in_webcam")
            print(f"[app] Switched to: {camera.get_source_info()}")
        elif key == ord("x"):
            camera.switch_source("external_webcam")
            print(f"[app] Switched to: {camera.get_source_info()}")

        # Throttle display loop if running faster than target FPS
        elapsed = time.time() - loop_start
        if elapsed < interval:
            time.sleep(interval - elapsed)

    # ── Cleanup ───────────────────────────────────────────────────────────────
    stop_event.set()
    recog_thread.join(timeout=3.0)
    camera.release()
    cv2.destroyAllWindows()

    print("\n── Session Summary ──")
    for entry in info.summary():
        print(f"  {entry['timestamp']}  {entry['name']}  ({entry['confidence']:.1%})")

if __name__ == "__main__":
    main()