// Headless Windows Chrome smoke check for the generated review.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdtemp } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { pathToFileURL } from "node:url";

const [html, count, chromium = "C:/Program Files/Google/Chrome/Application/chrome.exe"] = process.argv.slice(2);
assert.ok(html && count, "Usage: node scripts/check_ue_view_review.mjs index.html expected-effect-count [chrome.exe]");
const url = pathToFileURL(resolve(html)).href;
const dir = await mkdtemp(join(tmpdir(), "vfx-review-"));
const chrome = spawn(chromium, [
  "--headless", "--disable-gpu", "--no-first-run", "--disable-extensions",
  "--remote-debugging-port=0", "--user-data-dir=" + dir, url,
], { windowsHide: true, stdio: ["ignore", "ignore", "pipe"] });
let ws;
try {
  const endpoint = await new Promise((done, fail) => {
    const timer = setTimeout(() => fail(new Error("Chrome startup timed out")), 12000);
    chrome.stderr.on("data", chunk => {
      const match = chunk.toString().match(/DevTools listening on ws:\/\/([^/]+)/);
      if (match) { clearTimeout(timer); done("http://" + match[1]); }
    });
    chrome.once("error", error => { clearTimeout(timer); fail(error); });
  });
  let page;
  for (let i = 0; i < 30; i++) {
    const pages = await (await fetch(endpoint + "/json/list")).json();
    page = pages.find(tab => tab.type === "page" && tab.url === url);
    if (page) break;
    await delay(100);
  }
  assert.ok(page, "Chrome did not navigate to the review");
  await delay(900); // Chrome publishes the target URL before committing the document.
  ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((done, fail) => {
    ws.addEventListener("open", done, { once: true });
    ws.addEventListener("error", fail, { once: true });
  });
  const result = await new Promise((done, fail) => {
    const timer = setTimeout(() => fail(new Error("Review check timed out")), 12000);
    ws.addEventListener("message", event => {
      const reply = JSON.parse(event.data);
      if (reply.id !== 1) return;
      clearTimeout(timer);
      if (reply.error || reply.result.exceptionDetails) fail(new Error(JSON.stringify(reply.error || reply.result.exceptionDetails)));
      else done(reply.result.result.value);
    });
    const expression = `(async () => {
      const q = selector => document.querySelector(selector);
      const filter = term => {
        q('#search').value = term;
        q('#search').dispatchEvent(new Event('input'));
      };
      for (let i = 0; i < 30 && !q('#views article'); i++) await new Promise(r => setTimeout(r, 80));
      const decode = () => Promise.all([...document.images].map(image => image.decode()));
      await decode();
      const count = q('#asset').options.length;
      const sizes = [...document.images].map(image => image.naturalWidth);
      q('#views button').click();
      const picked = q('#views button').getAttribute('aria-pressed') === 'true' && !q('#export').disabled;
      const before = q('img').src, time = q('#time');
      time.value = Number(time.value) === 0 ? 1 : 0;
      time.dispatchEvent(new Event('input'));
      await decode();
      const timeChanged = q('img').src !== before;
      filter('ns_activeatom');
      await decode();
      const filtered = q('#asset').options.length;
      let framing = null;
      if (q('#fit') && count === 209) {
        const choose = name => {
          filter(name);
          const select = q('#asset');
          const option = [...select.options].find(option => option.text.startsWith(name + ' ·'));
          select.value = option.value;
          select.dispatchEvent(new Event('change'));
        };
        const visible = () => [...document.querySelectorAll('#views article')].filter(tile => tile.getClientRects().length);
        const scale = () => new DOMMatrix(getComputedStyle(visible()[0].querySelector('img')).transform).a;
        choose('NS_Explosion');
        await decode();
        const focused = visible().length === 1;
        const tight = scale() > 3;
        q('#fit').click();
        const original = scale() === 1;
        q('#fit').click();
        q('#layout').click();
        const compared = visible().length === 8;
        q('#layout').click();
        choose('NS_EyeColor');
        q('#angle').value = 5;
        q('#angle').dispatchEvent(new Event('change'));
        const ringUncropped = scale() < 1.10;
        q('#zoom').value=2;
        q('#zoom').dispatchEvent(new Event('input'));
        const manual = scale() === 2;
        q('#fullscreen').click();
        for (let i = 0; i < 20 && !document.fullscreenElement; i++) await new Promise(r => setTimeout(r, 50));
        const fullscreen = document.fullscreenElement === q('main');
        if (fullscreen) await document.exitFullscreen();
        framing = { focused, tight, original, compared, ringUncropped, manual, fullscreen };
      }
      return {count, sizes, picked, timeChanged, filtered, framing};
    })()`;
    ws.send(JSON.stringify({ id: 1, method: "Runtime.evaluate", params: { expression, returnByValue: true, awaitPromise: true, userGesture: true } }));
  });
  const { framing, ...review } = result;
  assert.deepEqual(review, { count: Number(count), sizes: Array(8).fill(384), picked: true, timeChanged: true, filtered: 1 });
  if (framing) assert.ok(Object.values(framing).every(Boolean), JSON.stringify(framing));
  console.log(JSON.stringify(result));
} finally {
  ws?.close();
  chrome.kill();
}
