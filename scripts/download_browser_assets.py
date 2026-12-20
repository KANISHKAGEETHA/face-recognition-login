"""Download public JS dependencies and recognition model weights for localhost.
No user/camera information is sent. Run once with an Internet connection.
"""
import json
import math
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urljoin

TARGET = Path(__file__).resolve().parents[1] / "static" / "vendor"
CDN = "https://cdn.jsdelivr.net/npm/"
WEIGHTS = "https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/"
# TensorFlow Hub graph model endpoint advertised by @tensorflow-models/blazeface.
BLAZE = "https://tfhub.dev/tensorflow/tfjs-model/blazeface/1/default/1"
def download(url, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    print("Downloading", path.relative_to(TARGET))
    with urlopen(Request(url, headers={"User-Agent":"FaceKey academic prototype"}), timeout=60) as response:
        data = response.read()
    if not data:
        raise RuntimeError("Empty download: " + url)
    path.write_bytes(data)
    return data

def graph_manifest(manifest_url, dest, shard_base=None, shard_suffix=''):
    data = json.loads(download(manifest_url, dest))
    groups = data if isinstance(data, list) else data["weightsManifest"]
    for group in groups:
        actual = 0
        for shard in group["paths"]:
            if Path(shard).name != shard:
                raise RuntimeError("Unexpected shard path in model manifest.")
            actual += len(download(urljoin(shard_base or manifest_url, shard) + shard_suffix, dest.parent / shard))
        sizes = {"float32": 4, "int32": 4, "uint8": 1, "uint16": 2, "bool": 1, "float16": 2}
        expected = sum(math.prod(w["shape"]) * sizes[w.get("quantization", {}).get("dtype", w["dtype"])]
                       for w in group["weights"])
        if actual != expected:
            raise RuntimeError(f"Invalid model weights: expected {expected} bytes, received {actual}.")

def main():
    for package, filename in [
        ("face-api.js@0.22.2/dist/face-api.min.js", "face-api.min.js"),
        ("@tensorflow/tfjs@4.22.0/dist/tf.min.js", "tf.min.js"),
        ("@tensorflow-models/blazeface@0.1.0/dist/blazeface.min.umd.js", "blazeface.min.js"),
    ]:
        download(CDN + package, TARGET / filename)
    for name in ["tiny_face_detector_model", "face_landmark_68_model", "face_recognition_model"]:
        filename = name + "-weights_manifest.json"
        graph_manifest(WEIGHTS + filename, TARGET / "weights" / filename)
    # BlazeFace is optional if the model host is unavailable. TinyFaceDetector
    # still provides a local TensorFlow.js-based single-face detection fallback.
    try:
        import shutil
        graph_manifest(BLAZE + "/model.json?tfjs-format=file",
                       TARGET / "blazeface" / "model.json", BLAZE + "/", "?tfjs-format=file")
        print("BlazeFace model saved.")
    except Exception as error:
        shutil.rmtree(TARGET / "blazeface", ignore_errors=True)
        print("BlazeFace offline download unavailable:", error)
        print("Browser will use local TinyFaceDetector instead.")
    print("Browser assets ready.")

if __name__ == "__main__":
    main()
