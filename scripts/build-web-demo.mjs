// Deploy only public browser assets, never the Flask API, database or Python files.
import {mkdir, copyFile, writeFile, rm} from "node:fs/promises";
import {join, basename} from "node:path";
const dist = "dist";
const weights = join(dist,"static","vendor","weights");
const base = "https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/";
async function download(url) {
  const r = await fetch(url,{signal:AbortSignal.timeout(60000)});
  if (!r.ok) throw new Error("Download failed: "+url+" ("+r.status+")");
  const bytes = Buffer.from(await r.arrayBuffer());
  if (!bytes.length) throw new Error("Empty model asset");
  return bytes;
}
await rm(dist,{recursive:true,force:true});
await mkdir(weights,{recursive:true});
await copyFile("demo/index.html",join(dist,"index.html"));
await copyFile("static/style.css",join(dist,"static","style.css"));
await copyFile("static/matching.js",join(dist,"static","matching.js"));
await copyFile("demo/app.js",join(dist,"static","demo-app.js"));
await writeFile(join(dist,"static","vendor","face-api.min.js"),await download("https://cdn.jsdelivr.net/npm/face-api.js@0.22.2/dist/face-api.min.js"));
for (const model of ["tiny_face_detector_model","face_landmark_68_model","face_recognition_model"]) {
  const manifestName = model+"-weights_manifest.json";
  const bytes = await download(base+manifestName);
  const groups = JSON.parse(bytes.toString("utf8"));
  for (const group of groups) {
    let size=0;
    for (const shard of group.paths) {
      if (basename(shard)!==shard || shard.includes("..")) throw new Error("Invalid shard path");
      const data = await download(base+shard); size += data.length;
      await writeFile(join(weights,shard),data);
    }
    const sizes={float32:4,int32:4,uint8:1,uint16:2,bool:1,float16:2};
    const expected=group.weights.reduce((s,w)=>s+w.shape.reduce((a,b)=>a*b,1)*sizes[w.quantization?.dtype || w.dtype],0);
    if (size!==expected) throw new Error("Invalid weight file length: "+model);
  }
  await writeFile(join(weights,manifestName),bytes);
}
console.log("Static demo built in dist; all model files are served locally.");
