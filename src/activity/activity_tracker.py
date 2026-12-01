import time
from collections import defaultdict


class ActivityTracker:
    """Accumulates observable cues, not judgments about productivity."""

    def __init__(self, away_grace_seconds=3.0):
        self.away_grace_seconds = away_grace_seconds
        self.running = False
        self.last_tick = None
        self.no_face_since = None
        self.current = "Unknown"
        self.totals = defaultdict(float)

    def start(self):
        self.running = True
        self.last_tick = time.monotonic()
        self.no_face_since = None
        self.current = "Unknown"
        self.totals.clear()

    def stop(self):
        self.running = False

    def update(self, face_present, gaze_direction, phone_detected=False):
        now = time.monotonic()
        dt = 0.0 if self.last_tick is None else min(now - self.last_tick, 1.0)
        self.last_tick = now

        if not self.running:
            return self.snapshot()

        if not face_present:
            if self.no_face_since is None:
                self.no_face_since = now
            if now - self.no_face_since >= self.away_grace_seconds:
                activity = "Away from desk"
            else:
                activity = "Unknown"
        else:
            self.no_face_since = None
            if phone_detected:
                activity = "Phone visible"
            elif gaze_direction == "Center":
                activity = "Screen-facing estimate"
            elif gaze_direction in ("Left", "Right"):
                activity = "Looking away estimate"
            else:
                activity = "Unknown"

        self.current = activity
        self.totals[activity] += dt
        return self.snapshot()

    def snapshot(self):
        return {
            "current": self.current,
            "totals": dict(self.totals),
            "total_seconds": sum(self.totals.values()),
        }
