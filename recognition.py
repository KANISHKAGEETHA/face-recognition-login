"""Face encoding and Euclidean-distance matching (no LBPH model)."""
import base64
import binascii
import math

DIMENSIONS = 128
MATCH_THRESHOLD = 0.60
HIGH_CONFIDENCE_THRESHOLD = 0.45

class FaceError(ValueError):
    """A frame cannot be used for registration or verification."""

def validate_encoding(values):
    if len(values) != DIMENSIONS:
        raise FaceError("An encoding must contain 128 values.")
    result = [float(value) for value in values]
    if not all(math.isfinite(value) for value in result):
        raise FaceError("Invalid facial encoding.")
    return result

def compare(stored, live):
    """Distance is lower for a closer match; not a probability."""
    distance = math.dist(validate_encoding(stored), validate_encoding(live))
    confidence = ("High" if distance <= HIGH_CONFIDENCE_THRESHOLD
                  else "Medium" if distance <= MATCH_THRESHOLD else "Low")
    return {"distance": round(distance, 4), "confidence": confidence,
            "matched": distance <= MATCH_THRESHOLD}

def decode_image(data_url):
    if not isinstance(data_url, str) or not data_url.startswith("data:image/jpeg;base64,"):
        raise FaceError("Provide a JPEG webcam capture.")
    try:
        raw = base64.b64decode(data_url.split(",", 1)[1], validate=True)
    except (ValueError, binascii.Error) as exc:
        raise FaceError("Invalid image data.") from exc
    if not raw or len(raw) > 2_000_000:
        raise FaceError("Capture must be smaller than 2 MB.")
    return raw

def encode_bgr(frame):
    """OpenCV BGR -> RGB -> HOG face detection -> dlib 128-D descriptor."""
    import cv2
    import face_recognition

    if frame is None or len(frame.shape) != 3:
        raise FaceError("Unable to read camera image.")
    height, width = frame.shape[:2]
    if max(height, width) > 960:
        scale = 960 / max(height, width)
        frame = cv2.resize(frame, None, fx=scale, fy=scale,
                           interpolation=cv2.INTER_AREA)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    locations = face_recognition.face_locations(rgb, model="hog")
    if len(locations) != 1:
        raise FaceError("Show exactly one face in good lighting.")
    encodings = face_recognition.face_encodings(rgb, locations, num_jitters=1)
    if len(encodings) != 1:
        raise FaceError("Unable to extract facial features. Try again.")
    return validate_encoding(encodings[0])

def encode_capture(data_url):
    import cv2
    import numpy as np

    raw = decode_image(data_url)
    frame = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
    return encode_bgr(frame)
