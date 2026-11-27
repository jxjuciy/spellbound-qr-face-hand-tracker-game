"""Optional webcam integration for hand gestures, face geometry, and QR cards.

The game remains playable with keyboard and mouse if OpenCV or MediaPipe is
unavailable. Camera frames are processed locally and never saved.
"""

from dataclasses import dataclass
import time

try:
    import cv2
except Exception:
    cv2 = None

try:
    import mediapipe as mp
except Exception:
    mp = None


@dataclass
class TrackingState:
    camera_ok: bool = False
    hand_x: float | None = None
    hand_y: float | None = None
    gesture: str = "NONE"
    expression: str = "NEUTRAL"
    expression_confidence: float = 0.0
    qr_code: str | None = None
    preview_frame: object | None = None


class CameraTracker:
    """Provides normalized camera coordinates and simple gesture labels."""

    def __init__(self, camera_index=0):
        self.state = TrackingState()
        self.capture = None
        self.hands = None
        self.face_mesh = None
        self.qr_detector = None
        self.last_qr_scan = 0.0
        self.last_qr_value = None
        if cv2 is None:
            return

        self.capture = cv2.VideoCapture(camera_index)
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.qr_detector = cv2.QRCodeDetector()

        if mp is not None:
            try:
                self.hands = mp.solutions.hands.Hands(
                    static_image_mode=False,
                    max_num_hands=1,
                    model_complexity=0,
                    min_detection_confidence=0.58,
                    min_tracking_confidence=0.58,
                )
                self.face_mesh = mp.solutions.face_mesh.FaceMesh(
                    static_image_mode=False,
                    max_num_faces=1,
                    refine_landmarks=False,
                    min_detection_confidence=0.55,
                    min_tracking_confidence=0.55,
                )
            except Exception as error:
                print(f"[Camera] MediaPipe initialization failed: {error}")

    def update(self, qr_scan_enabled=False):
        """Read a camera frame and update the tracking state."""
        if self.capture is None or not self.capture.isOpened():
            self.state.camera_ok = False
            self.state.preview_frame = None
            self.state.hand_x = None
            self.state.hand_y = None
            self.state.gesture = "NONE"
            self.state.expression = "NEUTRAL"
            return self.state

        success, frame = self.capture.read()
        if not success:
            self.state.camera_ok = False
            self.state.preview_frame = None
            self.state.hand_x = None
            self.state.hand_y = None
            self.state.gesture = "NONE"
            self.state.expression = "NEUTRAL"
            return self.state

        qr_frame = frame.copy()
        frame = cv2.flip(frame, 1)
        self.state.camera_ok = True
        self.state.preview_frame = frame
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        self.state.hand_x = None
        self.state.hand_y = None
        self.state.gesture = "NONE"
        self.state.expression = "NEUTRAL"
        self.state.expression_confidence = 0.0
        self.state.qr_code = None

        if self.hands is not None:
            result = self.hands.process(rgb)
            if result.multi_hand_landmarks:
                points = result.multi_hand_landmarks[0].landmark
                self.state.hand_x = float(points[0].x)
                self.state.hand_y = float(points[0].y)
                self.state.gesture = self._classify_hand(points)

        if self.face_mesh is not None:
            result = self.face_mesh.process(rgb)
            if result.multi_face_landmarks:
                expression, confidence = self._estimate_expression(
                    result.multi_face_landmarks[0].landmark
                )
                self.state.expression = expression
                self.state.expression_confidence = confidence

        if qr_scan_enabled and self.qr_detector is not None:
            now = time.monotonic()
            if now - self.last_qr_scan >= 0.35:
                self.last_qr_scan = now
                # QR decoding uses the unmirrored frame; mirroring can invalidate a code.
                value, _, _ = self.qr_detector.detectAndDecode(qr_frame)
                normalized_value = value.strip().upper() if value else None
                if normalized_value and normalized_value != self.last_qr_value:
                    self.state.qr_code = normalized_value
                self.last_qr_value = normalized_value
        else:
            self.last_qr_value = None

        return self.state

    @staticmethod
    def _classify_hand(points):
        """Classify open palm, fist, and pinch using fingertip landmarks."""
        thumb_tip = points[4]
        index_tip = points[8]
        pinch_distance = ((thumb_tip.x - index_tip.x) ** 2 + (thumb_tip.y - index_tip.y) ** 2) ** 0.5
        if pinch_distance < 0.055:
            return "PINCH"

        # For a mirrored webcam, extended fingers generally have smaller y values
        # than their middle joints when the palm faces the camera.
        finger_pairs = ((8, 6), (12, 10), (16, 14), (20, 18))
        extended = sum(1 for tip, joint in finger_pairs if points[tip].y < points[joint].y - 0.025)

        if extended >= 3:
            return "OPEN"
        if extended <= 1:
            return "FIST"
        return "OTHER"

    @staticmethod
    def _estimate_expression(points):
        """A playful geometry heuristic; it is not validated emotion recognition."""
        mouth_left = points[61]
        mouth_right = points[291]
        upper_lip = points[13]
        lower_lip = points[14]
        left_eye_top = points[159]
        left_eye_bottom = points[145]
        right_eye_top = points[386]
        right_eye_bottom = points[374]

        mouth_width = abs(mouth_right.x - mouth_left.x)
        mouth_open = abs(lower_lip.y - upper_lip.y)
        eye_open = (
            abs(left_eye_bottom.y - left_eye_top.y)
            + abs(right_eye_bottom.y - right_eye_top.y)
        ) / 2

        if mouth_width > 0 and mouth_open / mouth_width > 0.23 and eye_open > 0.018:
            return "SURPRISED", 0.66

        corners = (mouth_left.y + mouth_right.y) / 2
        center = (upper_lip.y + lower_lip.y) / 2
        if mouth_width > 0.19 and corners < center + 0.005:
            return "HAPPY", 0.56

        return "NEUTRAL", 0.82

    def preview_rgb(self):
        """Return the current live preview as an RGB array for the Pygame UI."""
        if cv2 is None or self.state.preview_frame is None:
            return None
        return cv2.cvtColor(self.state.preview_frame, cv2.COLOR_BGR2RGB)

    def close(self):
        if self.capture is not None:
            self.capture.release()
        if self.hands is not None:
            self.hands.close()
        if self.face_mesh is not None:
            self.face_mesh.close()
