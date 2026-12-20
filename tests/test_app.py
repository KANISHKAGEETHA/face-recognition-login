import tempfile
import unittest
from pathlib import Path
from app import create_app
from recognition import FaceError, compare, decode_image

def test_encoder(image):
    if image == "none":
        raise FaceError("Show exactly one face in good lighting.")
    result = [0.0] * 128
    result[0] = {"same": 0, "close": 0.5, "different": 0.8}[image]
    return result

class AppTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-only",
            "DATABASE": str(Path(self.directory.name) / "test.sqlite3"),
            "RATE_LIMIT": 20}, encoder=test_encoder)
        self.client = self.app.test_client()

    def tearDown(self):
        self.directory.cleanup()

    def post(self, path, **body):
        return self.client.post(path, json=body)

    def register(self):
        return self.post("/api/register", username="demo", consent=True, image="same")

    def test_page(self):
        self.assertIn(b"TensorFlow.js", self.client.get("/").data)

    def test_registration_requires_consent_and_no_overwrite(self):
        self.assertEqual(self.post("/api/register", username="demo", image="same").status_code, 400)
        self.assertEqual(self.register().status_code, 200)
        self.assertEqual(self.register().status_code, 409)
        self.assertEqual(self.post("/api/register", username="no/valid", consent=True, image="same").status_code, 400)

    def test_authenticated_session_and_logout(self):
        self.register()
        response = self.post("/api/login", username="demo", image="close")
        self.assertTrue(response.json["matched"])
        self.assertEqual(response.json["confidence"], "Medium")
        self.assertEqual(self.client.get("/api/session").json["username"], "demo")
        self.post("/api/logout")
        self.assertIsNone(self.client.get("/api/session").json["username"])

    def test_wrong_face_and_invalid_capture(self):
        self.register()
        self.post("/api/login", username="demo", image="same")
        response = self.post("/api/login", username="demo", image="different")
        self.assertEqual(response.status_code, 401)
        self.assertFalse(response.json["matched"])
        self.assertIsNone(self.client.get("/api/session").json["username"])
        self.assertEqual(self.post("/api/login", username="demo", image="none").status_code, 400)

    def test_delete_requires_matching_face(self):
        self.register()
        self.assertEqual(self.post("/api/delete").status_code, 401)
        self.post("/api/login", username="demo", image="same")
        self.assertEqual(self.post("/api/delete").status_code, 200)
        self.assertEqual(self.post("/api/login", username="demo", image="same").status_code, 401)

    def test_cross_origin_and_rate_limit(self):
        self.assertEqual(self.client.post("/register", json={"username":"demo"}, headers={"Origin":"https://other.example"}).status_code, 403)
        self.app.config["RATE_LIMIT"] = 1
        self.register()
        self.assertEqual(self.register().status_code, 429)

    def test_match_boundary_and_malformed_image(self):
        stored = [0.0]*128
        live = stored.copy()
        live[0] = 0.6
        self.assertTrue(compare(stored, live)["matched"])
        live[0] = 0.601
        self.assertFalse(compare(stored, live)["matched"])
        with self.assertRaises(FaceError):
            decode_image("data:image/jpeg;base64,INVALID!")

if __name__ == "__main__":
    unittest.main()
