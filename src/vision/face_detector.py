from pathlib import Path
import sys
import mediapipe as mp


class FaceDetector:
    def __init__(self):
        # PyInstaller extracts bundled assets under sys._MEIPASS.
        # In normal Python runs, use the project root.
        bundle_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
        model_path = bundle_root / "assets" / "models" / "face_landmarker.task"
        if not model_path.exists():
            raise FileNotFoundError(
                f"Face Landmarker model not found at {model_path}. "
                "See README.md for the download command."
            )

        options = mp.tasks.vision.FaceLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_faces=1,
            output_face_blendshapes=False,
            output_facial_transformation_matrixes=True,
        )
        self._detector = mp.tasks.vision.FaceLandmarker.create_from_options(options)
        self._last_timestamp = -1

    def detect(self, rgb_frame, timestamp_ms: int):
        # MediaPipe VIDEO timestamps must increase monotonically.
        timestamp_ms = max(timestamp_ms, self._last_timestamp + 1)
        self._last_timestamp = timestamp_ms
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        return self._detector.detect_for_video(image, timestamp_ms)

    def close(self):
        self._detector.close()
