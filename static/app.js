import { browserDescriptor, initializeBrowser } from "./browser-recognition.js";
import { compare, usernameKey } from "./matching.js";
const $ = id => document.getElementById(id);
const video = $("video");
let stream = null;
let mode = "server";
let busy = false;
let verified = null;
const actions = ["register","login","camera","server-mode","browser-mode","logout","delete"];

function status(message, kind = "") {
  $("status").className = "status " + kind;
  $("status").textContent = message;
}
function metrics(result) {
  $("metrics").hidden = !result;
  if (result) {
    $("distance").textContent = Number(result.distance).toFixed(4);
    $("confidence").textContent = result.confidence;
  }
}
function authenticated(name) {
  verified = name;
  $("logout").hidden = !name;
  $("delete").hidden = !name;
}
function setBusy(value) {
  busy = value;
  actions.forEach(id => { $(id).disabled = value; });
}
async function requestJSON(path, body) {
  const response = await fetch(path, {
    method: "POST", headers: {"Content-Type":"application/json"},
    body: JSON.stringify(body), credentials: "same-origin",
  });
  return response.json();
}
async function changeMode(next) {
  if (busy || next === mode) return;
  setBusy(true);
  try {
    if (mode === "server") await requestJSON("/api/logout", {});
    authenticated(null);
    metrics(null);
    mode = next;
    ["server","browser"].forEach(value => {
      $(value+"-mode").classList.toggle("active", mode === value);
      $(value+"-mode").setAttribute("aria-pressed", String(mode === value));
    });
    $("mode-description").textContent = mode === "server"
      ? "Your image is processed by the local Flask server. Only the face encoding is saved in SQLite."
      : "TensorFlow.js recognizes your face on your device. Encodings stay in this browser.";
    $("privacy").textContent = mode === "server"
      ? "Camera images are not retained. Server-side descriptors stay on this computer when run locally."
      : "Browser mode never sends your images or descriptors to the server. Local browser data is sensitive.";
    if (mode === "browser") {
      status("Loading browser recognition models…");
      const warning = await initializeBrowser();
      status(warning || "Browser models ready. Register or verify your face.");
    } else status("Python mode ready. Register or verify your face.");
  } catch (error) { status(error.message, "error"); }
  finally { setBusy(false); }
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
async function toggleCamera() {
  if (stream) { stopCamera(); return; }
  if (!navigator.mediaDevices?.getUserMedia) {
    status("Camera access requires localhost or HTTPS and a supported browser.", "error");
    return;
  }
  setBusy(true);
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: {width: {ideal: 640}, height: {ideal: 480}, facingMode: "user"}, audio: false
    });
    video.srcObject = stream;
    await video.play();
    $("placeholder").hidden = true;
    document.querySelector(".viewfinder").classList.add("live");
    $("camera").textContent = "Stop camera";
    $("camera-state").textContent = "Camera live";
    status("Camera ready. Keep your face within the guide.");
    stream.getVideoTracks().forEach(track => track.addEventListener("ended", stopCamera, {once:true}));
  } catch (error) {
    stopCamera();
    status("Camera unavailable. Check webcam permissions and close other camera applications.", "error");
  } finally { setBusy(false); }
}
function capture() {
  const canvas = document.createElement("canvas");
  const scale = Math.min(1, 960 / Math.max(video.videoWidth, video.videoHeight));
  canvas.width = Math.round(video.videoWidth * scale);
  canvas.height = Math.round(video.videoHeight * scale);
  canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL("image/jpeg", 0.85);
}
async function perform(action) {
  if (busy) return;
  setBusy(true);
  metrics(null);
  try {
    const name = $("username").value.trim().toLowerCase();
    const key = usernameKey(name);
    if (!stream || video.readyState < 2 || !video.videoWidth) throw new Error("Start the camera first.");
    if (action === "register" && !$("consent").checked) throw new Error("Consent is required to register your face.");
    if (action === "login") authenticated(null);
    status(action === "register" ? "Extracting and saving your face encoding…" : "Comparing your face with the registered encoding…");
    if (mode === "server") {
      const result = await requestJSON("/api/" + action, {
        username: name, image: capture(), consent: $("consent").checked
      });
      if (typeof result.distance === "number") metrics(result);
      if (action === "login" && result.ok) authenticated(name);
      status(result.message, result.ok ? "success" : "error");
    } else {
      const existing = localStorage.getItem(key);
      if (action === "register" && existing) throw new Error("That username already exists in this browser.");
      if (action === "login" && !existing) throw new Error("No matching browser profile. Register first.");
      const descriptor = await browserDescriptor(video);
      if (action === "register") {
        localStorage.setItem(key, JSON.stringify(descriptor));
        status("Face registered locally. You can now verify your identity.", "success");
      } else {
        const result = compare(JSON.parse(existing), descriptor);
        metrics(result);
        if (result.matched) authenticated(name);
        status(result.matched ? "Identity verified." : "Face does not match.", result.matched ? "success" : "error");
      }
    }
  } catch (error) { status(error.message || "Recognition failed. Try again.", "error"); }
  finally { setBusy(false); }
}
async function logout() {
  if (mode === "server") await requestJSON("/api/logout", {});
  authenticated(null); metrics(null); status("Signed out.");
}
async function deleteProfile() {
  if (!verified || !window.confirm("Delete your registered face encoding? This cannot be undone.")) return;
  try {
    if (mode === "server") {
      const result = await requestJSON("/api/delete", {});
      if (!result.ok) throw new Error(result.message);
    } else localStorage.removeItem(usernameKey(verified));
    authenticated(null); metrics(null); status("Face profile deleted.", "success");
  } catch (error) { status(error.message, "error"); }
}
$("server-mode").addEventListener("click", () => changeMode("server"));
$("browser-mode").addEventListener("click", () => changeMode("browser"));
$("camera").addEventListener("click", toggleCamera);
$("register").addEventListener("click", () => perform("register"));
$("login").addEventListener("click", () => perform("login"));
$("logout").addEventListener("click", () => logout().catch(error => status(error.message,"error")));
$("delete").addEventListener("click", deleteProfile);
window.addEventListener("pagehide", stopCamera);
fetch("/api/session").then(response => response.json()).then(result => {
  if (result.username && mode === "server") {
    $("username").value = result.username;
    authenticated(result.username);
    status("Identity verified in this session.", "success");
  }
}).catch(() => {});
