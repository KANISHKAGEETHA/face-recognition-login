/* Independent browser pipeline: BlazeFace gate + face-api.js descriptor.
 * Model weights and scripts are downloaded once; no face data is uploaded.
 * A local TinyFaceDetector fallback is available if BlazeFace cannot load.
 */
let loading;
let blaze = null;
let warning = "";
const VENDOR = "/static/vendor";
const MODELS = VENDOR + "/weights";

async function script(local, globalName) {
  if (window[globalName]) return;
  const load = src => new Promise((resolve, reject) => {
    const tag = document.createElement("script");
    tag.src = src;
    tag.onload = resolve;
    tag.onerror = () => { tag.remove(); reject(new Error("Unable to load " + globalName)); };
    document.head.append(tag);
  });
  await load(local);
  if (!window[globalName]) throw new Error(globalName + " did not initialize.");
}
async function loadAll() {
  await script(VENDOR + "/face-api.min.js", "faceapi");
  const api = window.faceapi;
  // Use local weights by default; the setup script downloads the exact files.
  await Promise.all([
    api.nets.tinyFaceDetector.loadFromUri(MODELS),
    api.nets.faceLandmark68Net.loadFromUri(MODELS),
    api.nets.faceRecognitionNet.loadFromUri(MODELS),
  ]);
  try {
    await script(VENDOR + "/tf.min.js", "tf");
    await script(VENDOR + "/blazeface.min.js", "blazeface");
    await window.tf.ready();
    const response = await fetch(VENDOR + "/blazeface/model.json", {method:"HEAD"});
    if (!response.ok) throw new Error("Local BlazeFace model is unavailable.");
    blaze = await window.blazeface.load({modelUrl: VENDOR + "/blazeface/model.json"});
  } catch {
    warning = "BlazeFace unavailable; using the TensorFlow.js TinyFaceDetector fallback.";
  }
  if (api.tf?.ready) await api.tf.ready();
  return warning;
}
export async function initializeBrowser() {
  if (!loading) loading = loadAll().catch(error => {
    loading = null;
    throw new Error("Browser models could not load. Run python scripts/download_browser_assets.py. " + error.message);
  });
  return loading;
}
export async function browserDescriptor(video) {
  await initializeBrowser();
  if (blaze) {
    const faces = await blaze.estimateFaces(video, false);
    if (faces.length !== 1) throw new Error("Show exactly one face in good lighting.");
  }
  const api = window.faceapi;
  const faces = await api.detectAllFaces(video, new api.TinyFaceDetectorOptions({inputSize: 320, scoreThreshold: 0.5}))
    .withFaceLandmarks().withFaceDescriptors();
  if (faces.length !== 1) throw new Error("Show exactly one face in good lighting.");
  return Array.from(faces[0].descriptor);
}
