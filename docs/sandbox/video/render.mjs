// scene.html を1コマずつ撮って mp4 にする（HyperFrames と同じ考え方: ブラウザで t を進めて撮影 → ffmpeg）。
// 使い方: node docs/sandbox/video/render.mjs <h|v> <data名> [並列数]
//   h = 横 1920x1080（YouTube）, v = 縦 1080x1920（Shorts）
//   例: node render.mjs h sample      → sample_16x9.mp4
//       node render.mjs h mid100 3    → mid100_16x9.mp4（3つに分けて同時に撮る）
import { createRequire } from "node:module";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";
import fs from "node:fs";
const { chromium } = createRequire(import.meta.url)("playwright");

const here = path.dirname(fileURLToPath(import.meta.url));
const mode = process.argv[2] || "h";
const name = process.argv[3] || "sample";
const arg4 = process.argv[4] || "1";
const fps = 30;
const [w, h] = mode === "v" ? [1080, 1920] : [1920, 1080];
const tag = mode === "v" ? "9x16" : "16x9";
const out = path.join(here, `${name}_${tag}.mp4`);
const audio = path.join(here, "build", `audio_${name}.wav`);
const X264 = ["-c:v", "libx264", "-preset", "medium", "-crf", process.env.CRF || "20", "-pix_fmt", "yuv420p", "-r", String(fps)];

function run(cmd, args) {
  return new Promise((ok, ng) => {
    const p = spawn(cmd, args, { stdio: ["ignore", "inherit", "inherit"] });
    p.on("close", (c) => (c ? ng(new Error(`${cmd} exit ${c}`)) : ok()));
  });
}

// 1つの区間 [a, b) のコマを撮って映像だけの mp4 にする
async function renderPart(a, b, dst, label) {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  await page.goto("file://" + path.join(here, process.env.SCENE || (/^L\d\d$/.test(name) ? "scene_letters.html" : fs.existsSync(path.join(here, "rank", `${name}.json`)) ? "scene_rank.html" : "scene.html")) + `?d=${name}` + (mode === "v" ? "&v=1" : ""));
  await page.evaluate(() => window.READY);
  // 文字が出るたびにフォントの分割ファイルが読まれるので、先に区間をなめて読み込ませる
  for (let t = a / fps; t < b / fps; t += 0.5) {
    await page.evaluate((t) => { window.seek(t); return document.fonts.ready; }, t);
  }
  await page.evaluate(() => document.fonts.ready);
  const ff = spawn("ffmpeg", ["-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", String(fps),
    "-c:v", "mjpeg", "-i", "-", ...X264, "-an", dst], { stdio: ["pipe", "inherit", "inherit"] });
  const t0 = Date.now();
  for (let i = a; i < b; i++) {
    await page.evaluate((t) => window.seek(t), i / fps);
    const buf = await page.screenshot({ type: "jpeg", quality: 95 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
    if ((i - a) % 900 === 0) console.log(`${label} ${i - a}/${b - a}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on("close", r));
  await browser.close();
}

if (arg4.startsWith("part:")) {
  // 子プロセス: part:a:b:dst
  const [, a, b, dst] = arg4.split(":");
  await renderPart(Number(a), Number(b), dst, path.basename(dst));
} else {
  const total = JSON.parse(fs.readFileSync(path.join(here, `data_${name}.js`), "utf8")
    .replace(/^window\.VIDEO = /, "").replace(/;\s*$/, "")).total;
  const n = Math.ceil(total * fps);
  const k = Math.max(1, Number(arg4));
  const t0 = Date.now();
  const parts = [];
  const jobs = [];
  for (let j = 0; j < k; j++) {
    const a = Math.floor((n * j) / k), b = Math.floor((n * (j + 1)) / k);
    const dst = path.join(here, "build", `${name}_${tag}_part${j}.mp4`);
    parts.push(dst);
    jobs.push(run("node", [fileURLToPath(import.meta.url), mode, name, `part:${a}:${b}:${dst}`]));
  }
  await Promise.all(jobs);
  const list = path.join(here, "build", `${name}_${tag}_list.txt`);
  fs.writeFileSync(list, parts.map((p) => `file '${p}'\n`).join(""));
  await run("ffmpeg", ["-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", list, "-i", audio,
    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]);
  parts.forEach((p) => fs.unlinkSync(p));
  console.log("done", out, (fs.statSync(out).size / 1e6).toFixed(1) + "MB", ((Date.now() - t0) / 1000).toFixed(0) + "s");
}
