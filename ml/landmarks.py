"""Hand landmark detection and normalisation shared by training and inference."""
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LANDMARKER_PATH = os.path.join(HERE, "models", "hand_landmarker.task")
NUM_LANDMARKS = 21
NUM_FEATURES = NUM_LANDMARKS * 3


def normalise(points, handedness="Right"):
    """Turn 21 (x, y, z) landmarks into a 63-value feature vector.

    - translate so the wrist (landmark 0) is the origin
    - mirror left hands so both hands look like a right hand
    - scale so the farthest landmark from the wrist is at distance 1
    The result doesn't depend on where the hand is in the frame or how big it is.
    """
    pts = np.asarray(points, dtype=np.float32).reshape(NUM_LANDMARKS, 3).copy()
    pts -= pts[0]
    if handedness == "Left":
        pts[:, 0] = -pts[:, 0]
    scale = np.linalg.norm(pts[:, :2], axis=1).max()
    if scale > 0:
        pts /= scale
    return pts.reshape(-1)


class HandDetector:
    """MediaPipe Hand Landmarker (image mode), one hand."""

    def __init__(self, model_path=LANDMARKER_PATH, min_confidence=0.3):
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision

        self._mp = mp
        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=model_path),
            num_hands=1,
            min_hand_detection_confidence=min_confidence,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)

    def features(self, rgb):
        """Return the 63-value feature vector for an RGB uint8 image, or None if no hand."""
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        result = self._landmarker.detect(image)
        if not result.hand_landmarks:
            return None
        pts = [(p.x, p.y, p.z) for p in result.hand_landmarks[0]]
        side = result.handedness[0][0].category_name if result.handedness else "Right"
        return normalise(pts, side)

    def close(self):
        self._landmarker.close()
