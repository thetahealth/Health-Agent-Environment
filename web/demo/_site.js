/* What the pages of the demo share: language and theme, remembered from page to page. A page brings its own `redraw()`. */
const SITE = {results: ["Results", "结果"], graph: ["Graph", "图谱"], patients: ["Patients", "病人"], light: ["Light", "浅色"], dark: ["Dark", "深色"],
  foot: ["Synthetic patients. For evaluation only, not medical advice.", "病人都是合成的。仅用于评测，不构成医疗建议。"],
  dataCard: ["Data card", "数据说明"], checkBoard: ["Check the board", "复核榜单"], contribute: ["Contribute", "参与贡献"]};
const byId = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
function remember(key, value) { try { localStorage.setItem("haenv-" + key, value); } catch { /* private mode */ } }
function recall(key) { try { return localStorage.getItem("haenv-" + key); } catch { return null; } }
let L = (recall("lang") || (navigator.language || "en").slice(0, 2)) === "zh" ? 1 : 0;          // language: 0 English, 1 Chinese
document.documentElement.dataset.theme = recall("theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
function dressSite() {
  document.documentElement.lang = L ? "zh-CN" : "en";
  document.querySelectorAll("header [data-t],footer.end [data-t]").forEach(n => { n.textContent = SITE[n.dataset.t][L]; });
  document.querySelectorAll("[data-lang]").forEach(b => b.setAttribute("aria-pressed", String((b.dataset.lang === "zh") === !!L)));
  byId("theme").textContent = SITE[document.documentElement.dataset.theme === "dark" ? "light" : "dark"][L];
}
document.addEventListener("click", e => {
  const l = e.target.closest("[data-lang]"); if (!l) return;
  L = l.dataset.lang === "zh" ? 1 : 0; remember("lang", l.dataset.lang); redraw();
});
byId("theme").addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next; remember("theme", next); dressSite();
});
