import {compare, usernameKey} from "/static/matching.js";

const $ = id => document.getElementById(id);
const video = $("video");
let stream = null, busy = false, loading = null, verified = null;
// Ephemeral demo data only. No storage APIs, uploads, or backend calls.
const profiles = new Map();
const controls = ["camera", "register", "login", "delete", "logout"];
function status(message, kind = "") {
  $("status").className = "status " + kind;
  $("status").textContent = message;
}
function metrics(result) {
  $("metrics").hidden = !result;
  if (result) {
    $("distance").textContent = result.distance.toFixed(4);
    $("confidence").textContent = result.confidence;
  }
}
function authenticate(name) {
  verified = name;
  $("logout").hidden = !name;
}
function setBusy(on) {
  busy = on;
  controls.forEach(id => { $(id).disabled = on; });
}
async function models() {
  if (!loading) loading = (async () => {
    if (!window.faceapi) {
      await new Promise((resolve, reject) => {
        const tag = document.createElement("script");
        tag.src = "/static/vendor/face-api.min.js";
        tag.onload = resolve;
        tag.onerror = () => { tag.remove(); reject(new Error("Recognition library failed to load.")); };
        document.head.append(tag);
      });
    }
    const api = window.faceapi;
    const uri = "/static/vendor/weights";
    await Promise.all([
      api.nets.tinyFaceDetector.loadFromUri(uri),
      api.nets.faceLandmark68Net.loadFromUri(uri),
      api.nets.faceRecognitionNet.loadFromUri(uri)
    ]);
    return api;
  })().catch(error => {loading = null; throw error;});
  return loading;
}
function stopCamera() {
  if (stream) stream.getTracks().forEach(track => track.stop());
  stream = null;
  video.srcObject = null;
  $("placeholder").hidden = false;
  document.querySelector(".viewfinder").classList.remove("live");
  $("camera").textContent = "Start camera";
  $("camera-state").textContent = "Camera off";
}
async function camera() {
  if (busy) return;
  if (stream) {stopCamera(); status("Camera stopped."); return;}
  if (!navigator.mediaDevices?.getUserMedia) {
    status("Camera access requires HTTPS or localhost.", "error");
    return;
  }
  setBusy(true);
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video:{width:{ideal:640},height:{ideal:480},facingMode:"user"}, audio:false
    });
    video.srcObject = stream;
    await video.play();
    $("placeholder").hidden = true;
    document.querySelector(".viewfinder").classList.add("live");
    $("camera").textContent = "Stop camera";
    $("camera-state").textContent = "Camera live";
    stream.getVideoTracks().forEach(track => track.addEventListener("ended",stopCamera,{once:true}));
    status("Camera ready. Enter a username and register a temporary face profile.");
  } catch {
    stopCamera();
    status("Camera unavailable. Check webcam permission and close other camera applications.", "error");
  } finally {setBusy(false);}
}
async function perform(action) {
  if (busy) return;
  setBusy(true);
  metrics(null);
  try {
    const name = $("username").value.trim().toLowerCase();
    const key = usernameKey(name);
    if (!stream || video.readyState < 2 || !video.videoWidth) throw new Error("Start the camera first.");
    if (action === "register" && !$("consent").checked) throw new Error("Consent is required to register.");
    const previous = profiles.get(key);
    if (action === "register" && previous) throw new Error("A profile already exists. Delete it before registering again.");
    if (action === "login") {
      authenticate(null);
      if (!previous) throw new Error("No temporary profile found. Register first.");
    }
    status("Loading models and analysing your face on this device…");
    const api = await models();
    const faces = await api.detectAllFaces(video, new api.TinyFaceDetectorOptions({inputSize:320,scoreThreshold:0.5}))
      .withFaceLandmarks().withFaceDescriptors();
    if (faces.length !== 1) throw new Error("Show exactly one face in good lighting.");
    const descriptor = Array.from(faces[0].descriptor);
    if (action === "register") {
      profiles.set(key, descriptor);
      status("Face registered in this page only. You can now verify.", "success");
    } else {
      const result = compare(previous, descriptor);
      metrics(result);
      if (result.matched) authenticate(name);
      status(result.matched ? "Face matched in this demonstration." : "Face does not match.",result.matched ? "success":"error");
    }
  } catch (error) {status(error.message || "Recognition failed. Try again.", "error");}
  finally {setBusy(false);}
}
$("camera").addEventListener("click",camera);
$("register").addEventListener("click",()=>perform("register"));
$("login").addEventListener("click",()=>perform("login"));
$("logout").addEventListener("click",()=>{authenticate(null);metrics(null);status("Signed out.");});
$("delete").addEventListener("click",()=>{
  profiles.clear(); authenticate(null);metrics(null);$("consent").checked=false;
  status("All temporary face profiles erased.", "success");
});
window.addEventListener("pagehide",()=>{profiles.clear();stopCamera();});
