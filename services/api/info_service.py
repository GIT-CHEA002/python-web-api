from datetime import datetime
import json
import os


class InfoService:
    """
    Logs recognition events.
    - Prints to console in real time
    - Optionally saves to data/log.json
    """

    def __init__(self, log_path="data/log.json", save_to_file=True):
        self.log_path = log_path
        self.save_to_file = save_to_file
        self._session_log = []
        self._seen_today = set()   # avoid duplicate entries per session

        if save_to_file:
            os.makedirs(os.path.dirname(log_path), exist_ok=True)

    def record(self, results):
        """Record only known faces, skip Unknown."""
        ts = datetime.now().isoformat(timespec="seconds")
        new_entries = []

        for r in results:
            if r["name"] == "Unknown":
                continue
            # Deduplicate: same person within 10 seconds
            key = (r["name"], ts[:16])   # minute-level dedup
            if key in self._seen_today:
                continue
            self._seen_today.add(key)

            entry = {
                "timestamp": ts,
                "name": r["name"],
                "confidence": r["confidence"],
                "distance": r.get("distance", None)
            }
            self._session_log.append(entry)
            new_entries.append(entry)
            print(f"[InfoService] ✓ {ts} | {r['name']} "
                  f"(conf={r['confidence']:.1%}, dist={r.get('distance', '?'):.4f})")

        if new_entries and self.save_to_file:
            self._write_log()

    def summary(self):
        return self._session_log.copy()

    def _write_log(self):
        existing = []
        if os.path.exists(self.log_path):
            try:
                with open(self.log_path, "r") as f:
                    existing = json.load(f)
            except Exception:
                pass
        with open(self.log_path, "w") as f:
            json.dump(existing + self._session_log, f, indent=2)