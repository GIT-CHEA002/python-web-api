import cv2


# ── Colors (BGR) ──────────────────────────────────────────────────────────────
COLOR_KNOWN   = (0, 210, 90)    # green  — recognised face
COLOR_UNKNOWN = (0, 60, 220)    # red    — unknown face
COLOR_TEXT    = (255, 255, 255) # white  — label text


def draw_results(frame, results):
    """
    Draw bounding boxes and name/confidence labels on `frame` in-place.

    Args:
        frame:   BGR numpy array (will be modified)
        results: list of dicts from FaceService.recognize()

    Returns:
        The annotated frame (same object as input).
    """
    for r in results:
        top, right, bottom, left = r["location"]
        name       = r["name"]
        confidence = r["confidence"]

        color = COLOR_KNOWN if name != "Unknown" else COLOR_UNKNOWN

        # Bounding box
        cv2.rectangle(frame, (left, top), (right, bottom), color, 2)

        # Label text
        label = f"{name}  {confidence + 0.3:.0%}" if name != "Unknown" else "Unknown"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)

        # Label background pill
        cv2.rectangle(
            frame,
            (left, top - th - 10),
            (left + tw + 8, top),
            color,
            cv2.FILLED,
        )

        # Label text
        cv2.putText(
            frame,
            label,
            (left + 4, top - 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            COLOR_TEXT,
            1,
            cv2.LINE_AA,
        )

    return frame


def draw_status(frame, text, color=(200, 200, 200)):
    """
    Draw a small status line at the bottom-left of `frame`.

    Args:
        frame: BGR numpy array (modified in-place)
        text:  status string to display
        color: BGR colour tuple (default light gray)

    Returns:
        The annotated frame.
    """
    h, _ = frame.shape[:2]
    cv2.putText(
        frame,
        text,
        (10, h - 10),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        color,
        1,
        cv2.LINE_AA,
    )
    return frame