"""Optional direct OpenCV webcam capture, as described in the conference PDF.
Enroll a local profile or verify it using the shared Python recognition pipeline.
The Flask app's separate browser capture works on the same database.
"""
import argparse
import json
import sqlite3

from app import create_app, USERNAME
from recognition import FaceError, encode_bgr, compare

def capture():
    import cv2
    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        camera.release()
        raise FaceError("Could not open webcam.")
    try:
        print("Space: capture | Esc: cancel")
        while True:
            ok, frame = camera.read()
            if not ok:
                raise FaceError("Could not read webcam.")
            cv2.imshow("Face recognition - capture with Space", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                raise FaceError("Capture cancelled.")
            if key == 32:
                return encode_bgr(frame)
    finally:
        camera.release()
        cv2.destroyAllWindows()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["register", "login"])
    parser.add_argument("username")
    args = parser.parse_args()
    username = args.username.lower()
    if not USERNAME.fullmatch(username):
        parser.error("Invalid username (3–32 letters, numbers, dots, underscores or hyphens).")
    if args.action == "register" and input("Store my face encoding on this computer? Type YES: ") != "YES":
        return
    db_path = create_app().config["DATABASE"]
    try:
        with sqlite3.connect(db_path) as db:
            row = db.execute("SELECT encoding FROM profiles WHERE username=?", (username,)).fetchone()
            if args.action == "register":
                if row:
                    raise FaceError("Username already registered.")
                db.execute("INSERT INTO profiles(username, encoding) VALUES (?,?)",
                           (username, json.dumps(capture())))
                print("Registered.")
            else:
                if not row:
                    raise FaceError("No profile registered.")
                result = compare(json.loads(row[0]), capture())
                print(("Verified" if result["matched"] else "Not verified"), result)
    except (FaceError, sqlite3.IntegrityError) as exc:
        parser.exit(1, f"{exc}\n")

if __name__ == "__main__":
    main()
