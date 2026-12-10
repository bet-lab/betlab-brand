// betlab Sans specimen: type a text and see it at a weight (S, wght = 10 S), corner rounding (CRNR), e bar (EBAR)
// and font size. The page renders with CSS (kerning and calt on, opsz following the font size), so what it shows is
// what a browser does with the font. HarfBuzz (from the TTF, loaded after the controls work) only tells which
// characters the font has.
import "./vendor/shoelace/components/radio-group/radio-group.js";
import "./vendor/shoelace/components/radio-button/radio-button.js";
import "./vendor/shoelace/components/button/button.js";
import "./vendor/shoelace/components/alert/alert.js";
import { selectFocusedOnKey } from "./radio-keys.js";

const FONT_TTF = "font/betlabSans-VF.ttf";
const RANGES = { S: [32, 80], cr: [0, 100], eb: [-10, 16], px: [12, 240] };
const DEFAULTS = { S: 54, cr: 100, eb: 4, px: 64 };
const TEXT_MAX = 500; // UTF-16 code units, newlines as one: the text field's maxlength counts the same way
const OPSZ_RANGE = [16, 56]; // the font's opsz axis = CSS font-size px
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
  "betlab 2026, room 204 at 12:30",
  "3.14 + 2.72 = 5.86; 50% of 1,987",
  "e-mail@betlab \"quoted\" & 'single'",
  "(a) [b] {c} <d> #14 $250 a*b ~10 c^2",
  "path/to\\file | a_b `x` why? yes!",
  "it’s “warm” at 21–24 °c — 3 × 4 m · ‘sunlit’…",
];

const $ = (id) => document.getElementById(id);
const el = {
  text: $("text"), specimen: $("specimen"), meta: $("meta"), waterfall: $("waterfall"), set: $("set"), words: $("words"),
  preset: $("weight-preset"), weight: $("weight"), weightNum: $("weight-num"), cr: $("cr"), crNum: $("cr-num"),
  eb: $("eb"), ebNum: $("eb-num"), px: $("px"), pxNum: $("px-num"),
};

let covered = new Set();
let coverageReady = false; // the default text depends on the font's letters
let defaultText = SAMPLES[4]; // "betlab table label": the five logo letters only, until the font's letters are known
const state = { ...DEFAULTS, text: "" };

function clampInt(value, [lo, hi], fallback) {
  if (value === null || value === undefined || String(value).trim() === "") return fallback;
  const n = Number(value);
  if (Number.isNaN(n)) return fallback; // a number past the range (1e309 is Infinity) still clamps
  return Math.min(hi, Math.max(lo, Math.round(n)));
}

/** The text as the page keeps it: newlines as "\n" (what a textarea gives back), at most TEXT_MAX code units like the
 *  field's maxlength, never cut inside a surrogate pair. */
function capText(t) {
  let out = "";
  for (const ch of t.replace(/\r\n?/g, "\n")) {
    if (out.length + ch.length > TEXT_MAX) break;
    out += ch;
  }
  return out;
}

const opszFor = (px) => Math.min(OPSZ_RANGE[1], Math.max(OPSZ_RANGE[0], px));

function readQuery() {
  const q = new URLSearchParams(location.search);
  state.S = clampInt(q.get("w"), RANGES.S, DEFAULTS.S);
  state.cr = clampInt(q.get("cr"), RANGES.cr, DEFAULTS.cr);
  state.eb = clampInt(q.get("eb"), RANGES.eb, DEFAULTS.eb);
  state.px = clampInt(q.get("px"), RANGES.px, DEFAULTS.px);
  const t = q.get("t");
  state.text = t === null ? null : capText(t); // null: the default text, known once the font's letters are
}

const cutName = (px) => (px <= SMALL_FS ? "작은 판" : px >= NORMAL_FS ? "보통 판" : "전환 구간");
const signed = (v) => (v > 0 ? `+${v}` : `${v}`);

function render() {
  const root = document.documentElement.style;
  root.setProperty("--wght", 10 * state.S);
  root.setProperty("--crnr", state.cr);
  root.setProperty("--ebar", state.eb);
  const text = state.text ?? ""; // null until the default text is known
  if (el.text.value !== text) el.text.value = text;
  el.specimen.textContent = text;
  el.specimen.style.fontSize = `${state.px}px`;
  el.specimen.style.setProperty("--opsz", opszFor(state.px));
  for (const [range, num, key] of [[el.weight, el.weightNum, "S"], [el.cr, el.crNum, "cr"], [el.eb, el.ebNum, "eb"],
    [el.px, el.pxNum, "px"]]) {
    range.value = state[key];
    if (document.activeElement !== num) num.value = state[key];
  }
  el.preset.value = ["44", "54", "64"].includes(String(state.S)) ? String(state.S) : "";
  el.meta.textContent = `굵기 S ${state.S} · 모서리 ${state.cr} · e 가로줄 ${signed(state.eb)} · ${state.px} px · ${cutName(state.px)}`;
  for (const line of el.waterfall.querySelectorAll(".line")) line.textContent = text;
  scheduleURL();
}

function buildWaterfall() {
  el.waterfall.replaceChildren(...WATERFALL.map((px) => {
    const li = document.createElement("li");
    li.innerHTML = `<span class="px">${px} px</span>` +
      `<span class="line" tabindex="0" style="font-size:${px}px;--opsz:${opszFor(px)}"></span>`;
    return li;
  }));
}

function buildCoverage() {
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
  if (state.text !== null && state.text !== defaultText) params.set("t", state.text);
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
  el.text.addEventListener("input", () => {
    const capped = capText(el.text.value); // maxlength stops typing at the limit; this only trims a pasted value set
    // by script, which maxlength does not check
    if (capped !== el.text.value) el.text.value = capped;
    state.text = capped;
    render();
  });
  for (const [range, num, key] of [[el.weight, el.weightNum, "S"], [el.cr, el.crNum, "cr"], [el.eb, el.ebNum, "eb"],
    [el.px, el.pxNum, "px"]]) {
    range.addEventListener("input", () => { state[key] = clampInt(range.value, RANGES[key], state[key]); render(); });
    num.addEventListener("change", () => {
      state[key] = clampInt(num.value, RANGES[key], state[key]);
      num.value = state[key];
      render();
    });
  }
  selectFocusedOnKey(el.preset);
  el.preset.addEventListener("sl-change", () => {
    if (!el.preset.value) return;
    state.S = Number(el.preset.value);
    render();
  });
  $("copy-link").addEventListener("click", async () => {
    writeURL(); // the address bar may lag (WebKit limits history updates); the copied link is built from the state
    try {
      await navigator.clipboard.writeText(new URL(urlQuery(), location.href).href);
      notify("링크를 복사했습니다.");
    } catch (err) {
      notify("링크를 복사하지 못했습니다. 주소 표시줄의 주소를 쓰세요.", "warning");
    }
  });
  $("reset").addEventListener("click", () => {
    Object.assign(state, DEFAULTS, { text: coverageReady ? defaultText : null });
    render();
    writeURL();
    notify("처음 값으로 돌렸습니다.");
  });
}

/** The characters the font maps (the space aside), read from the TTF with HarfBuzz in code point order; empty if it
 * cannot be read. */
async function readCoverage() {
  try {
    const hb = await import("./vendor/harfbuzzjs/index.mjs");
    const res = await fetch(FONT_TTF);
    if (!res.ok) throw new Error(`${FONT_TTF}: ${res.status}`);
    const face = new hb.Face(new hb.Blob(await res.arrayBuffer()));
    return new Set([...face.collectUnicodes()].filter((cp) => cp > 0x20).map((cp) => String.fromCodePoint(cp)));
  } catch (err) {
    console.warn(err);
    return new Set();
  }
}

async function start() {
  // The controls work as soon as this module runs. The text field is read-only from the HTML on, until the default
  // text (which depends on the font's letters) is known, so nothing typed meanwhile is lost.
  readQuery();
  buildWaterfall();
  bind();
  render();
  covered = await readCoverage();
  defaultText = SAMPLES.find((s) => [...s].every((c) => c === " " || covered.has(c))) ?? defaultText;
  coverageReady = true;
  if (state.text === null) state.text = defaultText;
  buildCoverage();
  render();
  el.text.readOnly = false;
  await Promise.all(["sl-radio-group", "sl-radio-button", "sl-button", "sl-alert"].map((t) => customElements.whenDefined(t)));
  await document.fonts.load(`16px "betlab Sans"`).catch(() => {}); // a missing font falls back; the page still works
  return true;
}

const getState = () => ({ ...state, covered: [...covered].join("") });

window.betlabType = { getState, ready: start() };
