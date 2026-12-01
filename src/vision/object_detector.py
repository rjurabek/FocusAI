class PhoneDetector:
    """Optional YOLO phone detector. Works without Ultralytics installed."""

    def __init__(self, enabled=True, confidence=0.45):
        self.enabled = enabled
        self.confidence = confidence
        self.model = None
        self.error = None

        if not enabled:
            self.error = "Phone detection disabled"
            return

        try:
            from ultralytics import YOLO
            # Ultralytics downloads this model on first use if not cached.
            self.model = YOLO("yolo11n.pt")
        except Exception as exc:
            self.error = str(exc)
            self.model = None

    @property
    def available(self):
        return self.model is not None

    def detect(self, frame):
        if self.model is None:
            return False, []

        try:
            results = self.model.predict(
                source=frame,
                classes=[67],  # COCO class 67 = cell phone
                conf=self.confidence,
                verbose=False,
            )
            detections = []
            for result in results:
                if result.boxes is None:
                    continue
                for box in result.boxes:
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    score = float(box.conf[0])
                    detections.append((int(x1), int(y1), int(x2), int(y2), score))
            return bool(detections), detections
        except Exception as exc:
            self.error = str(exc)
            return False, []

    def close(self):
        self.model = None
