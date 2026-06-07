"""
debug_recognition.py
--------------------
Run this ONCE against a test image to see exactly what DeepFace returns:
  - column names (so we know which distance column to use)
  - raw distance values (so we can set the right threshold)
  - face location columns

Usage:
    python debug_recognition.py
    python debug_recognition.py --image path/to/test.jpg
    python debug_recognition.py --image path/to/test.jpg --detector opencv
"""

import argparse
import cv2
import numpy as np
from deepface import DeepFace

# ── Match these to your app config ───────────────────────────────────────────
DATABASE_DIR    = r"D:\PythonProject1\database"
MODEL_NAME      = "ArcFace"
DETECTOR        = "retinaface"
DISTANCE_METRIC = "cosine"
YOUR_THRESHOLD  = 0.4          # what your app currently uses
# ─────────────────────────────────────────────────────────────────────────────


def run_debug(image_source, detector):
    # Load image
    if image_source == "webcam":
        print("[debug] Opening webcam — press SPACE to capture, Q to quit...")
        cap = cv2.VideoCapture(1)   # change index if needed
        frame = None
        while True:
            ok, f = cap.read()
            if ok:
                cv2.imshow("Press SPACE to capture", f)
            key = cv2.waitKey(1) & 0xFF
            if key == ord(" ") and ok:
                frame = f.copy()
                break
            elif key == ord("q"):
                cap.release()
                cv2.destroyAllWindows()
                return
        cap.release()
        cv2.destroyAllWindows()
        cv2.imwrite("debug_capture.jpg", frame)
        print("[debug] Captured frame saved to debug_capture.jpg")
    else:
        frame = cv2.imread(image_source)
        if frame is None:
            print(f"[debug] ERROR: Could not load image: {image_source}")
            return
        print(f"[debug] Loaded image: {image_source}  shape={frame.shape}")

    print(f"\n[debug] Running DeepFace.find() ...")
    print(f"        model={MODEL_NAME}  detector={detector}  metric={DISTANCE_METRIC}")
    print(f"        database={DATABASE_DIR}\n")

    try:
        df_list = DeepFace.find(
            img_path=frame,
            db_path=DATABASE_DIR,
            model_name=MODEL_NAME,
            detector_backend=detector,
            distance_metric=DISTANCE_METRIC,
            enforce_detection=False,
            silent=False,
        )
    except Exception as e:
        print(f"[debug] DeepFace.find() raised an exception:\n  {e}")
        return

    if not df_list:
        print("[debug] DeepFace returned an empty list — no faces detected at all.")
        print("        Try switching --detector to 'opencv' or 'ssd' for a less strict detector.")
        return

    print(f"[debug] DeepFace found {len(df_list)} face(s) in the image.\n")

    for face_idx, df in enumerate(df_list):
        print(f"{'='*60}")
        print(f"  Face #{face_idx + 1}")
        print(f"{'='*60}")

        if df is None or df.empty:
            print("  → DataFrame is empty (face detected but no match in database)")
            print("  → This means either:")
            print("      1. The database folder is empty or structured incorrectly")
            print("      2. All distances exceeded the internal DeepFace cutoff")
            continue

        print(f"\n  All columns returned by DeepFace:")
        for col in df.columns:
            print(f"    {col}")

        # Find distance column
        dist_col = None
        for candidate in [
            f"{MODEL_NAME}_{DISTANCE_METRIC}",
            "distance",
            *[c for c in df.columns if "distance" in c.lower()],
        ]:
            if candidate in df.columns:
                dist_col = candidate
                break

        if dist_col is None:
            print("\n  ERROR: Could not find any distance column!")
            continue

        print(f"\n  Distance column being used: '{dist_col}'")

        # Sort by distance and show top 5
        df_sorted = df.sort_values(dist_col)
        print(f"\n  Top matches (sorted by distance — lower = more similar):")
        print(f"  {'Rank':<5} {'Distance':>10}  {'vs Threshold':>14}  {'Result':<10}  Identity")
        print(f"  {'-'*80}")

        for rank, (_, row) in enumerate(df_sorted.head(5).iterrows(), 1):
            dist     = float(row[dist_col])
            identity = str(row["identity"])
            result   = "✅ MATCH" if dist <= YOUR_THRESHOLD else "❌ unknown"
            vs_thresh = f"{dist:.4f} / {YOUR_THRESHOLD}"
            print(f"  {rank:<5} {dist:>10.4f}  {vs_thresh:>14}  {result:<10}  {identity}")

        best_dist = float(df_sorted.iloc[0][dist_col])

        print(f"\n  Best distance:  {best_dist:.4f}")
        print(f"  Your threshold: {YOUR_THRESHOLD}")

        if best_dist <= YOUR_THRESHOLD:
            print(f"  → RESULT: Should recognize correctly ✅")
        else:
            gap = best_dist - YOUR_THRESHOLD
            suggested = round(best_dist + 0.05, 2)
            print(f"  → RESULT: Will show as Unknown ❌")
            print(f"  → The best match is {gap:.4f} ABOVE your threshold.")
            print(f"  → To fix: raise threshold to at least {suggested}")
            print(f"             (recommended range for cosine: 0.20 – 0.40)")

        # Show location columns
        print(f"\n  Face location columns available:")
        loc_cols = [c for c in df.columns if any(
            k in c.lower() for k in ["source_x", "source_y", "source_w", "source_h", "facial_area", " x", " y", " w", " h"]
        )]
        if loc_cols:
            for c in loc_cols:
                print(f"    {c} = {df_sorted.iloc[0][c]}")
        else:
            print("    (none found — will fall back to full-frame bounding box)")

    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    print(f"  DeepFace version:  ", end="")
    try:
        import deepface
        print(deepface.__version__)
    except Exception:
        print("unknown")

    print(f"  Model:             {MODEL_NAME}")
    print(f"  Detector:          {detector}")
    print(f"  Distance metric:   {DISTANCE_METRIC}")
    print(f"  Current threshold: {YOUR_THRESHOLD}")
    print(f"\n  Recommended thresholds for ArcFace:")
    print(f"    cosine:     0.20 – 0.40  (you have {YOUR_THRESHOLD} — likely too strict)")
    print(f"    euclidean:  10 – 15")
    print(f"    euclidean_l2: 0.7 – 1.1")
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Debug DeepFace recognition distances")
    parser.add_argument(
        "--image",
        default="webcam",
        help='Path to a test image, or "webcam" to capture live (default: webcam)',
    )
    parser.add_argument(
        "--detector",
        default=DETECTOR,
        help=f"Detector backend (default: {DETECTOR}). Try opencv or ssd if retinaface misses faces.",
    )
    args = parser.parse_args()
    run_debug(args.image, args.detector)