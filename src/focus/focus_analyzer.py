import time


class FocusAnalyzer:
    """Tracks coarse screen-facing estimates; it does not measure concentration."""

    def __init__(self, away_threshold_seconds=5):
        self.away_threshold = away_threshold_seconds
        self.session_started = None
        self.last_seen_on_screen = None
        self.attention_seconds = 0.0
        self.away_seconds = 0.0
        self._last_update = None
        self._away_streak = 0.0
        self.is_running = False

    def start(self):
        now = time.monotonic()
        self.session_started = now
        self.last_seen_on_screen = now
        self._last_update = now
        self.attention_seconds = 0.0
        self.away_seconds = 0.0
        self._away_streak = 0.0
        self.is_running = True

    def stop(self):
        self.is_running = False

    def update(self, direction):
        now = time.monotonic()
        if not self.is_running:
            return {"status": "Session stopped", "attention": self.attention_seconds,
                    "away": self.away_seconds, "elapsed": 0.0}

        dt = min(now - self._last_update, 1.0) if self._last_update else 0.0
        self._last_update = now
        looking_center = direction == "Center"

        if looking_center:
            self.attention_seconds += dt
            self.last_seen_on_screen = now
            self._away_streak = 0.0
            status = "Screen-facing estimate"
        elif direction in ("Left", "Right"):
            self.away_seconds += dt
            self._away_streak += dt
            status = "Looking away (estimate)" if self._away_streak >= self.away_threshold else "Checking gaze"
        else:
            status = "Tracking unavailable"

        elapsed = now - self.session_started
        return {
            "status": status,
            "attention": self.attention_seconds,
            "away": self.away_seconds,
            "elapsed": elapsed,
        }
