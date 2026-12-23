// CDP do PREVIEW da view (janela Vivaldi, porta 9222) -- ver preview-web.ps1.
// Uso: node cdp.mjs eval "<js>"  |  node cdp.mjs shot <arquivo.png>  |  node cdp.mjs fit
import { createRequire } from "node:module";
import { writeFileSync } from "node:fs";
const require = createRequire(new URL("../../package.json", import.meta.url));
const WebSocket = require("ws");

const PORTA = process.env.CDP_PORT || 9222;
const alvos = await (await fetch(`http://127.0.0.1:${PORTA}/json`)).json();
const pagina = alvos.find((t) => t.type === "page" && t.url.includes("v3.html"));
if (!pagina) throw new Error("sem pagina v3: " + alvos.map((t) => t.url).join(" | "));
const ws = new WebSocket(pagina.webSocketDebuggerUrl, { perMessageDeflate: false });
await new Promise((r) => ws.once("open", r));
let id = 0;
const pend = new Map();
ws.on("message", (m) => {
  const d = JSON.parse(m);
  if (d.id && pend.has(d.id)) { pend.get(d.id)(d); pend.delete(d.id); }
});
const cmd = (method, params = {}) => new Promise((r) => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });

const [acao, arg] = process.argv.slice(2);
if (acao === "eval") {
  const r = await cmd("Runtime.evaluate", { expression: arg, awaitPromise: true, returnByValue: true });
  console.log(JSON.stringify(r.result?.result?.value ?? r.result, null, 1));
} else if (acao === "shot") {
  const r = await cmd("Page.captureScreenshot", { format: "png" });
  writeFileSync(arg, Buffer.from(r.result.data, "base64"));
  console.log("ok", arg);
} else if (acao === "fit") {
  const w = await cmd("Browser.getWindowForTarget", { targetId: pagina.id });
  const v = await cmd("Runtime.evaluate", { expression: "[innerWidth, innerHeight, outerWidth, outerHeight]", returnByValue: true });
  const [iw, ih, ow, oh] = v.result.result.value;
  await cmd("Browser.setWindowBounds", { windowId: w.result.windowId, bounds: { width: 1200 + (ow - iw), height: 800 + (oh - ih) } });
  console.log("ok", iw, ih, "->", 1200, 800);
}
ws.close();
