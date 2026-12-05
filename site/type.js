// betlab Sans specimen: type a text and see it at a weight (S, wght = 10 S), corner rounding (CRNR), e bar (EBAR)
// and font size. The page renders with CSS (kerning and calt on, opsz following the font size), so what it shows is
// what a browser does with the font. HarfBuzz (from the TTF) only tells which characters the font has.
import * as hb from "./vendor/harfbuzzjs/index.mjs";
import "./vendor/shoelace/components/radio-group/radio-group.js";
import "./vendor/shoelace/components/radio-button/radio-button.js";
import "./vendor/shoelace/components/button/button.js";
import "./vendor/shoelace/components/alert/alert.js";

const FONT_TTF = "font/betlabSans-VF.ttf";
const RANGES = { S: [32, 80], cr: [0, 100], eb: [-10, 16], px: [12, 240] };
const DEFAULTS = { S: 54, cr: 100, eb: 4, px: 64 };
const TEXT_MAX = 500;
const SMALL_FS = 24 / 0.73; // font-size at wordmark height 24 px: the largest small cut
const NORMAL_FS = 56; // from here the normal cut
const WATERFALL = [12, 16, 24, 36, 64, 120];
// Sample texts, shown when every letter in them is in the font; the first such one is the default text.
const SAMPLES = [
  "building energy technology lab",
  "heat pumps and ventilation",
  "thermal comfort in a sunlit atrium",
  "daylight glare and solar gains",
  "betlab table label",
  "ballet abate beetle",
  "battle bleat latte tablet",
];

const $ = (id) => document.getElementById(id);
const el = {
  text: $("text"), specimen: $("specimen"), meta: $("meta"), waterfall: $("waterfall"), set: $("set"), words: $("words"),
  preset: $("weight-preset"), weight: $("weight"), weightNum: $("weight-num"), cr: $("cr"), crNum: $("cr-num"),
  eb: $("eb"), ebNum: $("eb-num"), px: $("px"), pxNum: $("px-num"),
};

let covered = new Set();
let defaultText = SAMPLES[SAMPLES.length - 3];
const state = { ...DEFAULTS, text: "" };

function clampInt(value, [lo, hi], fallback) {
  if (value === null || value === undefined || String(value).trim() === "") return fallback;
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  return Math.min(hi, Math.max(lo, Math.round(n)));
}

function readQuery() {
  const q = new URLSearchParams(location.search);
  state.S = clampInt(q.get("w"), RANGES.S, DEFAULTS.S);
  state.cr = clampInt(q.get("cr"), RANGES.cr, DEFAULTS.cr);
  state.eb = clampInt(q.get("eb"), RANGES.eb, DEFAULTS.eb);
  state.px = clampInt(q.get("px"), RANGES.px, DEFAULTS.px);
  const t = q.get("t");
  state.text = t === null ? defaultText : t.slice(0, TEXT_MAX);
}

const cutName = (px) => (px <= SMALL_FS ? "작은 판" : px >= NORMAL_FS ? "보통 판" : "전환 구간");
const signed = (v) => (v > 0 ? `+${v}` : `${v}`);

function render() {
  const root = document.documentElement.style;
  root.setProperty("--wght", 10 * state.S);
  root.setProperty("--crnr", state.cr);
  root.setProperty("--ebar", state.eb);
  if (el.text.value !== state.text) el.text.value = state.text;
  el.specimen.textContent = state.text;
  el.specimen.style.fontSize = `${state.px}px`;
  for (const [range, num, key] of [[el.weight, el.weightNum, "S"], [el.cr, el.crNum, "cr"], [el.eb, el.ebNum, "eb"],
    [el.px, el.pxNum, "px"]]) {
    range.value = state[key];
    if (document.activeElement !== num) num.value = state[key];
  }
  el.preset.value = ["44", "54", "64"].includes(String(state.S)) ? String(state.S) : "";
  el.meta.textContent = `굵기 S ${state.S} · 모서리 ${state.cr} · e 가로줄 ${signed(state.eb)} · ${state.px} px · ${cutName(state.px)}`;
  for (const line of el.waterfall.querySelectorAll(".line")) line.textContent = state.text;
  scheduleURL();
}

function buildStatic() {
  el.waterfall.replaceChildren(...WATERFALL.map((px) => {
    const li = document.createElement("li");
    li.innerHTML = `<span class="px">${px} px</span><span class="line" style="font-size:${px}px"></span>`;
    return li;
  }));
  const chars = [...covered].sort((a, b) => a.codePointAt(0) - b.codePointAt(0));
  el.set.textContent = chars.join(" ");
  const shown = SAMPLES.filter((s) => [...s].every((c) => c === " " || covered.has(c)));
  el.words.replaceChildren(...shown.map((s) => Object.assign(document.createElement("p"), { textContent: s })));
}

// WebKit throws SecurityError past ~100 history.replaceState calls in 10 s: write the URL only when the query
// changed, URL_DELAY ms after the last change.
const URL_DELAY = 250;
let urlTimer = null;

function urlQuery() {
  const params = new URLSearchParams();
  if (state.text !== defaultText) params.set("t", state.text);
  params.set("w", state.S);
  params.set("cr", state.cr);
  params.set("eb", state.eb);
  params.set("px", state.px);
  return `?${params}`;
}

function writeURL() {
  clearTimeout(urlTimer);
  urlTimer = null;
  const q = urlQuery();
  if (q === location.search) return;
  try {
    history.replaceState(null, "", q);
  } catch (err) {
    scheduleURL();
  }
}

function scheduleURL() {
  clearTimeout(urlTimer);
  urlTimer = setTimeout(writeURL, URL_DELAY);
}

function notify(message, variant = "neutral") {
  const alert = Object.assign(document.createElement("sl-alert"), { variant, duration: 2600 });
  alert.textContent = message;
  document.body.append(alert);
  return alert.toast();
}

function bind() {
  el.text.maxLength = TEXT_MAX;
  el.text.addEventListener("input", () => { state.text = el.text.value; render(); });
  for (const [range, num, key] of [[el.weight, el.weightNum, "S"], [el.cr, el.crNum, "cr"], [el.eb, el.ebNum, "eb"],
    [el.px, el.pxNum, "px"]]) {
    range.addEventListener("input", () => { state[key] = clampInt(range.value, RANGES[key], state[key]); render(); });
    num.addEventListener("change", () => {
      state[key] = clampInt(num.value, RANGES[key], state[key]);
      num.value = state[key];
      render();
    });
  }
  el.preset.addEventListener("sl-change", () => {
    if (!el.preset.value) return;
    state.S = Number(el.preset.value);
    render();
  });
  $("copy-link").addEventListener("click", async () => {
    writeURL();
    try {
      await navigator.clipboard.writeText(location.href);
      notify("링크를 복사했습니다.");
    } catch (err) {
      notify("링크를 복사하지 못했습니다. 주소 표시줄의 주소를 쓰세요.", "warning");
    }
  });
  $("reset").addEventListener("click", () => {
    Object.assign(state, DEFAULTS, { text: defaultText });
    render();
    writeURL();
    notify("처음 값으로 돌렸습니다.");
  });
}

async function start() {
  const res = await fetch(FONT_TTF);
  if (!res.ok) throw new Error(`${FONT_TTF}: ${res.status}`);
  const font = new hb.Font(new hb.Face(new hb.Blob(await res.arrayBuffer())));
  covered = new Set();
  for (let cp = 0x21; cp <= 0x7e; cp++) if (font.glyph(cp)) covered.add(String.fromCodePoint(cp));
  defaultText = SAMPLES.find((s) => [...s].every((c) => c === " " || covered.has(c))) ?? defaultText;
  readQuery();
  await Promise.all([
    document.fonts.load(`16px "betlab Sans"`),
    ...["sl-radio-group", "sl-radio-button", "sl-button", "sl-alert"].map((t) => customElements.whenDefined(t)),
  ]);
  buildStatic();
  bind();
  render();
  return true;
}

const getState = () => ({ ...state, covered: [...covered].join("") });

window.betlabType = { getState, ready: start() };
