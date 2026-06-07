import numpy as np
from deepface import DeepFace


class FaceService:
    """
    Wraps DeepFace for face recognition against a local database.

    Key addition over the original:
      warmup() pre-loads the TF/Keras model weights into memory before
      the capture loop starts, so the first real frame doesn't pay the
      cold-start penalty (which can be 3-10 seconds on first inference).
    """

    def __init__(
        self,
        database_root="./database",
        model_name="ArcFace",
        detector_backend="retinaface",
        distance_metric="cosine",
        threshold=0.1,
    ):
        self.database_root    = database_root
        self.model_name       = model_name
        self.detector_backend = detector_backend
        self.distance_metric  = distance_metric
        self.threshold        = threshold
        self._distance_col    = None   # resolved lazily on first result

    # ── Public API ────────────────────────────────────────────────────────────

    def warmup(self):
        """
        Run a dummy inference to force DeepFace / TensorFlow to:
          - download model weights (if not cached)
          - compile the graph / JIT-trace the model
          - allocate GPU/CPU memory

        This turns a 3-10 s first-frame stall into a one-time startup cost
        before the display loop opens, so the user never sees a frozen window.
        """
        dummy = np.zeros((112, 112, 3), dtype=np.uint8)
        try:
            DeepFace.represent(
                img_path=dummy,
                model_name=self.model_name,
                detector_backend="skip",    # skip face detection for warmup
                enforce_detection=False,
            )
            print(f"[FaceService] Warmup complete ({self.model_name})")
        except Exception as e:
            # Non-fatal — recognition will still work, just slower on frame 1
            print(f"[FaceService] Warmup warning: {e}")

    def recognize(self, frame):
        """
        Run face recognition on a BGR numpy frame.

        Returns a list of dicts:
          {
            "name":       str,    # matched identity or "Unknown"
            "confidence": float,  # 0.0–1.0
            "distance":   float,  # raw distance score
            "location":   (top, right, bottom, left)
          }
        Returns [] when no faces are detected or on error.
        """
        try:
            df_list = DeepFace.find(
                img_path=frame,
                db_path=self.database_root,
                model_name=self.model_name,
                detector_backend=self.detector_backend,
                distance_metric=self.distance_metric,
                enforce_detection=False,
                silent=True,
            )
        except Exception as e:
            print(f"[FaceService] Recognition error: {e}")
            return []

        results = []

        for face_df in df_list:
            if face_df is None or face_df.empty:
                continue

            # ── Resolve distance column name (varies across DeepFace versions) ──
            # Possible names: "ArcFace_cosine", "distance", "VGG-Face_cosine", etc.
            dist_col = self._resolve_distance_column(face_df)
            if dist_col is None:
                print(f"[FaceService] Could not find distance column. Columns: {list(face_df.columns)}")
                continue

            best     = face_df.sort_values(dist_col).iloc[0]
            distance = float(best[dist_col])

            if distance <= self.threshold:
                identity   = str(best["identity"])
                # Database folder structure: database/<name>/image.jpg
                # Normalise separators for Windows/Linux compatibility
                parts = identity.replace("\\", "/").split("/")
                name  = parts[-2] if len(parts) >= 2 else parts[-1].split(".")[0]
                confidence = max(0.0, 1.0 - distance / self.threshold)
            else:
                name       = "Unknown"
                confidence = 0.0

            # ── Resolve face location (column names also vary by version) ──
            location = self._resolve_location(best, frame)

            results.append(
                {
                    "name":       name,
                    "confidence": confidence,
                    "distance":   distance,
                    "location":   location,
                }
            )

        return results

    # ── Private helpers ───────────────────────────────────────────────────────

    def _resolve_distance_column(self, df):
        """
        DeepFace changed its output column names across versions:
          - Old:  "ArcFace_cosine",  "VGG-Face_euclidean", etc.
          - New:  "distance"  (flat name regardless of model/metric)
        We try the versioned name first, then fall back to "distance".
        """
        if self._distance_col and self._distance_col in df.columns:
            return self._distance_col

        # Try versioned name  (model_metric)
        versioned = f"{self.model_name}_{self.distance_metric}"
        if versioned in df.columns:
            self._distance_col = versioned
            return versioned

        # Try flat "distance" column (newer DeepFace)
        if "distance" in df.columns:
            self._distance_col = "distance"
            return "distance"

        # Last resort: find any column that looks like a distance score
        for col in df.columns:
            if self.distance_metric in col.lower() or "distance" in col.lower():
                self._distance_col = col
                return col

        return None

    def _resolve_location(self, row, frame):
        """
        Extract bounding box from a DeepFace result row.

        DeepFace has used several column naming conventions:
          - source_x / source_y / source_w / source_h   (older)
          - facial_area.x / .y / .w / .h                (dict in some versions)
          - x / y / w / h                               (newer flat columns)

        Returns (top, right, bottom, left) matching face_recognition convention
        used by draw_utils.
        """
        h_frame, w_frame = frame.shape[:2]

        # ── Try source_x/y/w/h ──
        try:
            sx = int(row["source_x"])
            sy = int(row["source_y"])
            sw = int(row["source_w"])
            sh = int(row["source_h"])
            return (sy, sx + sw, sy + sh, sx)   # top, right, bottom, left
        except (KeyError, TypeError, ValueError):
            pass

        # ── Try flat x/y/w/h ──
        try:
            sx = int(row["x"])
            sy = int(row["y"])
            sw = int(row["w"])
            sh = int(row["h"])
            return (sy, sx + sw, sy + sh, sx)
        except (KeyError, TypeError, ValueError):
            pass

        # ── Try facial_area dict embedded in the row ──
        try:
            fa = row["facial_area"]
            if isinstance(fa, dict):
                sx = int(fa["x"])
                sy = int(fa["y"])
                sw = int(fa["w"])
                sh = int(fa["h"])
                return (sy, sx + sw, sy + sh, sx)
        except (KeyError, TypeError, ValueError):
            pass

        # ── Fallback: full frame ──
        print("[FaceService] Could not resolve face location — using full frame.")
        return (0, w_frame, h_frame, 0)