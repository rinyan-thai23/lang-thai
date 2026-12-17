// scene.html を1コマずつ撮って mp4 にする（HyperFrames と同じ考え方: ブラウザで t を進めて撮影 → ffmpeg）。
// 使い方: node docs/sandbox/video/render.mjs [h|v] [fps]
//   h = 横 1920x1080（YouTube）, v = 縦 1080x1920（Shorts）
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright");
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";
import fs from "node:fs";

const here = path.dirname(fileURLToPath(import.meta.url));
const mode = process.argv[2] || "h";
const fps = Number(process.argv[3] || 30);
const [w, h] = mode === "v" ? [1080, 1920] : [1920, 1080];
const out = path.join(here, `sample_${mode === "v" ? "9x16" : "16x9"}.mp4`);
const audio = path.join(here, "build", "audio.wav");

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
await page.goto("file://" + path.join(here, "scene.html") + (mode === "v" ? "?v=1" : ""));
await page.evaluate(() => window.READY);
const total = await page.evaluate(() => window.VIDEO.total);
// 文字が出るたびにフォントの分割ファイルが読まれるので、先に全体をなめて読み込ませる
for (let t = 0; t < total; t += 0.25) {
  await page.evaluate((t) => { window.seek(t); return document.fonts.ready; }, t);
}
const n = Math.ceil(total * fps);
const ff = spawn("ffmpeg", ["-loglevel", "error", "-y",
  "-f", "image2pipe", "-framerate", String(fps), "-c:v", "mjpeg", "-i", "-",
  "-i", audio,
  "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", String(fps),
  "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], { stdio: ["pipe", "inherit", "inherit"] });
const t0 = Date.now();
for (let i = 0; i < n; i++) {
  await page.evaluate((t) => window.seek(t), i / fps);
  const buf = await page.screenshot({ type: "jpeg", quality: 95 });
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
  if (i % 150 === 0) console.log(`${mode} frame ${i}/${n}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
}
ff.stdin.end();
await new Promise((r) => ff.on("close", r));
await browser.close();
console.log("done", out, (fs.statSync(out).size / 1e6).toFixed(1) + "MB", ((Date.now() - t0) / 1000).toFixed(0) + "s");
