# Dual Face Recognition Login System

A biometric authentication application developed using Artificial Intelligence and Computer Vision for real-time facial recognition and identity verification.

The system supports two independent implementations: server-side facial recognition using Python, Flask and OpenCV, and client-side facial recognition using TensorFlow.js and face-api.js.

## Features

- Real-time webcam-based face detection
- Facial registration and authentication
- Dual face recognition implementations
- 128-dimensional facial feature extraction
- Euclidean distance-based face matching
- Match distance and confidence-level classification
- SQLite database integration
- Browser-based local storage
- Login, logout and profile deletion
- Server-side login attempt rate limiting
- Responsive user interface

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend development |
| Flask | Web framework and REST APIs |
| OpenCV | Image capture and processing |
| Dlib | Facial feature extraction |
| NumPy | Numerical operations |
| TensorFlow.js | Browser-based face recognition |
| face-api.js | Facial landmark and descriptor extraction |
| SQLite | Server-side database storage |
| HTML | Web page structure |
| CSS | User interface styling |
| JavaScript | Client-side functionality |

## System Architecture

### Python-Based Recognition

Webcam Capture → Image Preprocessing → Face Detection → Feature Extraction → SQLite Storage → Face Matching → Authentication

### TensorFlow.js-Based Recognition

Webcam Capture → Face Detection → Facial Landmark Extraction → Face Encoding → Local Storage → Face Matching → Authentication

## Application Screenshots

### Home Page

![Home Page](screenshots/Home_Page.png)

### Face Registration

![Face Registration](screenshots/Registration.png)

### Python-Based Authentication

![Python Authentication](screenshots/Python_login.png)

### TensorFlow.js-Based Authentication

![Browser Authentication](screenshots/Browser_login.png)

## Installation and Setup

### Clone the Repository

```bash
git clone https://github.com/KANISHKAGEETHA/face-recognition-login.git
cd face-recognition-login
```

### Create a Virtual Environment

```powershell
py -3.11 -m venv .venv
```

### Activate the Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Download Browser Recognition Models

```bash
python scripts/download_browser_assets.py
```

### Run the Application

```bash
python app.py
```

Open the application in your browser:

http://127.0.0.1:5000

## How It Works

1. Select Python-based or TensorFlow.js-based recognition.
2. Enable webcam access.
3. Enter a username and register your face.
4. Extract and store the facial encoding.
5. Capture the live face during verification.
6. Compare the stored and live facial encodings.
7. Display the authentication result, match distance and confidence level.

## Face Recognition Algorithm

The system uses Euclidean distance to compare registered and live facial encodings.

A lower Euclidean distance indicates a closer facial match. The matching threshold is set to 0.60.

## Project Structure

```text
face-recognition-login/
├── docs/
├── screenshots/
├── scripts/
├── static/
├── templates/
├── tests/
├── app.py
├── recognition.py
├── evaluate.py
├── webcam.py
├── package.json
├── requirements.txt
├── requirements-test.txt
├── .gitignore
└── README.md
```

## Performance Evaluation

The project includes an evaluation script to measure:

- Accuracy
- Precision
- Recall
- F1-score
- False Acceptance Rate
- False Rejection Rate

## Testing

### Python Tests

```bash
python -m unittest discover -s tests -v
```

### JavaScript Tests

```bash
npm test
```

## Limitations

This application is a local biometric authentication prototype. It does not include liveness detection or anti-spoofing protection and is not intended for production authentication.

## Developer

**Kanishka P G**

[GitHub Profile](https://github.com/KANISHKAGEETHA)