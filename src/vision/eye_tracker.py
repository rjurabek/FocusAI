import cv2
import numpy as np


class EyeTracker:
    # MediaPipe Face Mesh / Face Landmarker landmark topology.
    # Iris centers are estimated from the five iris points.
    LEFT_IRIS = (468, 469, 470, 471, 472)
    RIGHT_IRIS = (473, 474, 475, 476, 477)

    # Approximate eye-corner landmarks for the standard 478-point topology.
    LEFT_EYE_CORNERS = (33, 133)
    RIGHT_EYE_CORNERS = (362, 263)

    @staticmethod
    def _xy(landmarks, index, width, height):
        p = landmarks[index]
        return np.array([p.x * width, p.y * height], dtype=np.float32)

    @classmethod
    def _iris_ratio(cls, landmarks, iris_indices, corners, width, height):
        iris_points = np.array(
            [cls._xy(landmarks, i, width, height) for i in iris_indices]
        )
        iris_center = iris_points.mean(axis=0)
        a = cls._xy(landmarks, corners[0], width, height)
        b = cls._xy(landmarks, corners[1], width, height)
        denom = float(np.linalg.norm(b - a))
        if denom < 1:
            return None, iris_center
        # Projection of iris center onto the eye-corner axis.
        ratio = float(np.dot(iris_center - a, b - a) / (denom * denom))
        return ratio, iris_center

    @classmethod
    def analyze_and_draw(cls, frame, results):
        height, width = frame.shape[:2]
        if not results.face_landmarks:
            cv2.putText(frame, "No face detected", (24, 42),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (40, 60, 240), 2)
            return frame, {"face": False, "direction": "Not tracked", "quality": "No face"}

        landmarks = results.face_landmarks[0]

        # Draw a sparse set of facial points for a readable preview.
        for idx in (10, 33, 133, 152, 263, 362, 1, 468, 473):
            if idx < len(landmarks):
                x = int(landmarks[idx].x * width)
                y = int(landmarks[idx].y * height)
                cv2.circle(frame, (x, y), 3, (70, 220, 120), -1)

        left_ratio, left_center = cls._iris_ratio(
            landmarks, cls.LEFT_IRIS, cls.LEFT_EYE_CORNERS, width, height
        )
        right_ratio, right_center = cls._iris_ratio(
            landmarks, cls.RIGHT_IRIS, cls.RIGHT_EYE_CORNERS, width, height
        )

        ratios = [r for r in (left_ratio, right_ratio) if r is not None]
        if not ratios:
            direction = "Uncertain"
            quality = "Low"
        else:
            gaze = float(np.mean(ratios))
            # Heuristic only; calibration will replace these generic thresholds.
            if gaze < 0.38:
                direction = "Left"
            elif gaze > 0.62:
                direction = "Right"
            else:
                direction = "Center"
            quality = "Estimated"

        for center in (left_center, right_center):
            cv2.circle(frame, tuple(center.astype(int)), 5, (30, 80, 255), 2)

        cv2.putText(frame, f"Gaze estimate: {direction}", (24, 42),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        return frame, {
            "face": True,
            "direction": direction,
            "quality": quality,
        }
