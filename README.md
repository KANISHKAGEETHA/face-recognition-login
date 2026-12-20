# Face Recognition Login System

A dual-implementation research prototype based on the conference paper **Login System Using AI-Driven Face Recognition** by Manavalasundaram V K, Deepak B, Hariprasanth S, Kanishka P G and Kaviyavikashini M.

This version replaces the earlier LBPH-only prototype with two independent face-verification pipelines described in the paper. A shared web interface supports registration, identity verification, match distance, confidence, sign-out and profile deletion.

## Architecture

| Module | Python / Flask | Browser / TensorFlow.js |
|---|---|---|
| Image acquisition | Webcam JPEG or direct OpenCV capture | getUserMedia |
| Preprocessing | OpenCV BGR → RGB, size limiting | face-api.js model preprocessing |
| Face detection | dlib HOG | BlazeFace, with TinyFaceDetector fallback |
| Feature extraction | dlib ResNet-based 128-dimensional encodings | face-api.js landmarks and 128-dimensional descriptors |
| Comparison | Euclidean distance | Euclidean distance |
| Storage | Local SQLite | Browser localStorage |
| Authentication | Flask session | Local demonstration state |

An encoding is compared to the descriptor registered under the supplied username. Distance at or below 0.60 is accepted; lower distance indicates closer similarity. High, Medium and Low are heuristic labels, not calibrated probabilities. Python and browser enrollments are independent; register separately for each mode.

## Quick start (Windows 11 / VS Code)

Install Python 3.10 or 3.11, Git, and (if dlib needs to be compiled) CMake and Microsoft Visual C++ Build Tools with the Desktop development with C++ workload. Use the VS Code terminal or PowerShell:

```powershell
git clone https://github.com/KANISHKAGEETHA/face-recognition-login.git
cd face-recognition-login
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip wheel
python -m pip install -r requirements.txt
python scripts/download_browser_assets.py
python app.py
```

If PowerShell blocks activation, use the virtual environment's executable directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/download_browser_assets.py
.\.venv\Scripts\python.exe app.py
```

On Linux/macOS, use `python3 -m venv .venv` and `source .venv/bin/activate` before the pip commands. dlib may require a C++ compiler and CMake.

Open **http://127.0.0.1:5000** in Chrome or Edge. The app uses localhost; granting camera permission is necessary for live recognition. Do not expose the Flask development server to the public Internet.

### Browser model setup

The asset download script fetches face-api.js and its neural-network weights plus the TensorFlow.js and BlazeFace libraries. Downloaded assets are excluded from Git. The script attempts to download the BlazeFace model locally; if unavailable, the browser falls back to local TinyFaceDetector. Once the assets have been downloaded, the browser pipeline runs without a network connection; localhost serves the assets. All browser-mode recognition runs locally; the video frame and face descriptor are never sent to the Flask server in that mode.

### Demonstration

1. Select **Python / Flask** or **TensorFlow.js**.
2. Start the webcam, enter a username, and consent to enrollment.
3. Look at the camera and click **Register face**.
4. Click **Verify face** with the same username. A match shows distance and confidence; a different face should be rejected.
5. Test different lighting and angles. Select the other implementation and enroll separately.
6. Sign out or, after verification, delete the associated profile.

### Direct Python webcam workflow

The paper also describes direct OpenCV `VideoCapture(0)`. The optional CLI uses the same server-side recognition and SQLite store:

```bash
python webcam.py register demo_user
python webcam.py login demo_user
```

Press Space to capture, or Esc to cancel. Close the browser webcam before running the CLI so the camera is free.

## API

| Method | Route | Body / response |
|---|---|---|
| GET | / | Shared web interface |
| POST | /api/register (alias /register) | username, image (JPEG data URI), consent |
| POST | /api/login (alias /login) | username, image; returns matched, distance, confidence |
| GET | /api/session | Current verified server username |
| POST | /api/logout | Empty JSON object |
| POST | /api/delete | Empty JSON object; requires verified server session |

No API request is needed for browser-side enrollment or verification. Browser mode stores its own descriptor; it does not create an authenticated server session.

## Evaluation

The source paper reports Python recognition accuracy of **96.8%**, browser recognition accuracy of **94.3%**, and model validation accuracy of **95.1%**. Those are historical results reported in the paper, **not measured results for this replacement code**. The paper's confusion matrices and some stated aggregate scores are not fully consistent. This implementation does not reproduce a training experiment; it uses pretrained encoders and requires a new, documented labeled evaluation before any accuracy claim is attributed to this repository.

Run the automated logic tests:

```bash
python -m unittest discover -s tests -v
npm test
```

Node.js is needed only for the JavaScript tests. The Python tests use synthetic descriptors, not real faces. See [docs/EVALUATION.md](docs/EVALUATION.md) for how to measure a new evaluation with consented data.

## Limitations and privacy

- Local academic demonstration, not a production identity or access-control system. No liveness or anti-spoofing detection; photographs or recordings may be accepted.
- No identity proofing; enrollment demonstrates matching only the face presented at registration.
- Descriptors are sensitive biometric data, not passwords or anonymous data. SQLite and localStorage are not encrypted by this application. Use consenting demonstration subjects only. Delete profiles when finished; keep private data off GitHub.
- A browser's local state can be manipulated by the device owner and is not proof of server-side authorization.
- Confidence thresholds are starting points; real performance varies with camera, lighting, pose and subject.
- The paper discusses future liveness detection, cloud identity management and further multi-user capabilities. These are not implemented.
- The original paper's training data, epoch experiments and survey responses are not provided or reconstructed.

## Source layout

```
app.py                        Flask endpoints and SQLite
recognition.py                OpenCV/dlib encoding and distance matching
webcam.py                     Direct webcam enrollment and verification
templates/index.html          Shared web interface
static/app.js                 Webcam, registration and login controls
static/browser-recognition.js TensorFlow.js, BlazeFace and face-api.js pipeline
static/matching.js            Browser distance matching
scripts/download_browser_assets.py
evaluate.py                   New evaluation on documented image pairs
tests/                        Python API and JavaScript unit tests
docs/EVALUATION.md            Evaluation and caveats
```
