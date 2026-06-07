import cv2
import queue
import threading
import requests
import numpy as np


class CameraService:
    """
    Fetch frames from multiple camera sources:
      - esp32           : ESP32-CAM via HTTP snapshot
      - built_in_webcam : Built-in laptop/computer webcam
      - external_webcam : External USB or plugged-in camera

    Key improvement over the original:
      get_stream() is a plain generator that yields frames as fast as the
      camera produces them.  Use get_stream_threaded() when you need the
      capture loop to run independently from downstream processing (e.g.
      face recognition) so that slow consumers never stall the camera read.
    """

    def __init__(
        self,
        source="esp32",
        esp_url="http://10.240.24.116/capture",
        built_in_index=0,
        external_index=1,
    ):
        """
        Args:
            source:          "esp32", "built_in_webcam", or "external_webcam"
            esp_url:         URL for ESP32-CAM HTTP snapshot endpoint
            built_in_index:  cv2.VideoCapture index for built-in webcam (usually 0)
            external_index:  cv2.VideoCapture index for external USB webcam
        """
        self.source         = source
        self.esp_url        = esp_url
        self.built_in_index = built_in_index
        self.external_index = external_index
        self._cap           = None
        self._current_index = None

    # ── Public API ────────────────────────────────────────────────────────────

    def get_frame(self):
        """Return a single BGR numpy array, or None on failure."""
        if self.source == "esp32":
            return self._fetch_esp32()
        elif self.source == "built_in_webcam":
            return self._fetch_webcam(self.built_in_index)
        elif self.source == "external_webcam":
            return self._fetch_webcam(self.external_index)
        else:
            print(f"[CameraService] Unknown source: {self.source}")
            return None

    def get_stream(self):
        """
        Yield frames continuously from the current source.
        This is a blocking generator — each yield waits for the next frame.
        Suitable for direct display loops but NOT for pairing with slow
        downstream processing.  Use get_stream_threaded() for that.
        """
        if self.source == "esp32":
            yield from self._stream_esp32()
        elif self.source == "built_in_webcam":
            yield from self._stream_webcam(self.built_in_index)
        elif self.source == "external_webcam":
            yield from self._stream_webcam(self.external_index)
        else:
            print(f"[CameraService] Unknown source: {self.source}")

    def get_stream_threaded(self):
        """
        Yield frames from a background capture thread.

        A dedicated thread reads from the camera as fast as possible and
        places each frame into a size-1 queue, evicting stale frames when
        the consumer is slow.  The main thread (this generator) pulls from
        that queue, so it always receives the freshest available frame.

        This decouples capture FPS from processing latency, which is the
        root cause of the "fetch instead of stream" feeling when DeepFace
        recognition is running on the main thread.
        """
        frame_queue = queue.Queue(maxsize=1)
        stop_event  = threading.Event()

        def _capture_worker():
            for frame in self.get_stream():
                if stop_event.is_set():
                    break
                # Evict stale frame so the consumer always gets the newest one
                try:
                    frame_queue.put_nowait(frame)
                except queue.Full:
                    try:
                        frame_queue.get_nowait()
                        frame_queue.put_nowait(frame)
                    except queue.Empty:
                        pass

        t = threading.Thread(target=_capture_worker, daemon=True, name="CaptureWorker")
        t.start()

        try:
            while t.is_alive():
                try:
                    yield frame_queue.get(timeout=1.0)
                except queue.Empty:
                    continue
        finally:
            stop_event.set()

    def release(self):
        """Release underlying VideoCapture resources."""
        if self._cap:
            self._cap.release()
            self._cap = None
        self._current_index = None

    def switch_source(self, source, camera_index=None):
        """
        Hot-switch to a different camera source at runtime.
        The current capture is released; the next call to get_frame /
        get_stream will open the new source.
        """
        if source == "esp32":
            self.source = "esp32"
            print("[CameraService] Switched to ESP32-CAM")
        elif source == "built_in_webcam":
            self.source = "built_in_webcam"
            if camera_index is not None:
                self.built_in_index = camera_index
            print(f"[CameraService] Switched to built-in webcam (index {self.built_in_index})")
        elif source == "external_webcam":
            self.source = "external_webcam"
            if camera_index is not None:
                self.external_index = camera_index
            print(f"[CameraService] Switched to external webcam (index {self.external_index})")
        else:
            print(f"[CameraService] Unknown source: {source}")
            return False

        # Release current capture so the next open uses the new index/URL
        if self._cap:
            self._cap.release()
            self._cap = None
        self._current_index = None
        return True

    def set_webcam_properties(self, width=640, height=480, fps=30):
        """
        Apply resolution and FPS hints to the currently open VideoCapture.
        Call AFTER the first frame has been read (which opens the device).
        """
        if self._cap is None:
            # Open the capture first with a dummy read so we have a handle
            index = (
                self.built_in_index
                if self.source == "built_in_webcam"
                else self.external_index
            )
            self._ensure_webcam_open(index)

        if self._cap:
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH,  width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            self._cap.set(cv2.CAP_PROP_FPS,          fps)
            return True
        return False

    def list_available_cameras(self):
        """Scan indices 0-9 and return a list of those that open successfully."""
        available = []
        for idx in range(10):
            cap = cv2.VideoCapture(idx)
            if cap.isOpened():
                available.append(idx)
                cap.release()
        return available

    def get_source_info(self):
        """Return a human-readable description of the current source."""
        if self.source == "esp32":
            return f"ESP32-CAM ({self.esp_url})"
        elif self.source == "built_in_webcam":
            return f"Built-in Webcam (Index {self.built_in_index})"
        elif self.source == "external_webcam":
            return f"External Webcam (Index {self.external_index})"
        return "Unknown"

    # ── Private helpers ───────────────────────────────────────────────────────

    def _fetch_esp32(self):
        try:
            resp = requests.get(self.esp_url, timeout=5)
            resp.raise_for_status()
            arr   = np.frombuffer(resp.content, dtype=np.uint8)
            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            return frame
        except Exception as e:
            print(f"[CameraService] ESP32 error: {e}")
            return None

    def _stream_esp32(self):
        while True:
            frame = self._fetch_esp32()
            if frame is not None:
                yield frame
            else:
                break

    def _ensure_webcam_open(self, index):
        """Open VideoCapture for `index` if not already open for that index."""
        if self._current_index != index:
            if self._cap:
                self._cap.release()
            self._cap = cv2.VideoCapture(index)
            self._current_index = index
            if not self._cap.isOpened():
                print(f"[CameraService] Failed to open webcam (index {index})")
                self._cap = None

    def _fetch_webcam(self, index):
        self._ensure_webcam_open(index)
        if self._cap is None:
            return None
        ok, frame = self._cap.read()
        return frame if ok else None

    def _stream_webcam(self, index):
        self._ensure_webcam_open(index)
        if self._cap is None:
            return

        while True:
            # Detect mid-stream source switch (e.g. user pressed E/B/X)
            target_index = (
                self.built_in_index
                if self.source == "built_in_webcam"
                else self.external_index
                if self.source == "external_webcam"
                else None
            )
            if target_index is not None and target_index != self._current_index:
                self._ensure_webcam_open(target_index)
                if self._cap is None:
                    break

            ok, frame = self._cap.read()
            if ok:
                yield frame
            else:
                print(f"[CameraService] Frame read failed (index {self._current_index})")
                break