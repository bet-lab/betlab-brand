// betlab wordmark editor: weight and colours in the URL, previews at three heights, SVG/PNG export.
// Heights are wordmark heights h in px: font-size = h / 0.73 (ascender 730, descender 0, UPM 1000),
// "opsz" = clamp(font-size, 16, 33), "wght" = 10 S, "CRNR" = corners (100 rounded, 0 sharp). The export
// shapes the word with harfbuzzjs from
// the TTF (harfbuzz does not read WOFF2) and follows betlab_font.export.wordmark_svg.
import * as hb from "./vendor/harfbuzzjs/index.mjs";

const UPM = 1000;
const BOX = 730; // wordmark box height in font units
const S_RANGE = [32, 70]; // the editor stops at S 70; the font axis itself goes to 80
const LS_RANGE = [-40, 120]; // letter-spacing in font units, added to every gap between letters
const CR_RANGE = [0, 100]; // CRNR axis: 100 = the rounded corners (default), 0 = sharp corners
const CR_DEFAULT = 100;
const S_DEFAULT = 54; // default weight chosen by the owner (2026-12-04)
const FG_DEFAULT = "17181b";
const OPSZ_RANGE = [16, 33];
const LOGO_OPSZ = 33; // the normal cut, master of the logo files
const SIZE_RANGE = [8, 240];
const FIT_MAX = 200; // largest automatic preview height
const PNG_HEIGHT = 512;
const SAMPLE_HEIGHTS = [24, 14];
const FONT_TTF = "font/betlabWordmarkDraft-VF.ttf";
const TEXT = "betlab";

const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi);
const fmt = (v) => String(Math.round(v * 100) / 100);
const fontSize = (h) => (h * UPM) / BOX;
const opszFor = (h) => clamp(fontSize(h), ...OPSZ_RANGE);
const variations = (S, h, cr) => `"wght" ${10 * S}, "opsz" ${fmt(opszFor(h))}, "CRNR" ${cr}`;

function parseNumber(raw, [lo, hi], fallback) {
  const str = String(raw ?? "").trim();
  const n = /^-?\d+(\.\d+)?$/.test(str) ? Number.parseFloat(str) : NaN;
  return Number.isFinite(n) ? clamp(Math.round(n), lo, hi) : fallback;
}

function parseHex(raw, fallback) {
  return /^[0-9a-f]{6}$/i.test(raw ?? "") ? raw.toLowerCase() : fallback;
}

const query = new URLSearchParams(location.search);
const state = {
  S: parseNumber(query.get("w"), S_RANGE, S_DEFAULT),
  fg: parseHex(query.get("fg"), FG_DEFAULT),
  bg: parseHex(query.get("bg"), "none"),
  size: parseNumber(query.get("size"), SIZE_RANGE, null), // null: fit the stage width
  ls: parseNumber(query.get("ls"), LS_RANGE, 0),
  cr: parseNumber(query.get("cr"), CR_RANGE, CR_DEFAULT),
};

const $ = (id) => document.getElementById(id);
const el = {
  stage: $("stage"), preview: $("preview"), meta: $("meta"),
  weight: $("weight"), weightNum: $("weight-num"), ls: $("ls"), lsNum: $("ls-num"), cr: $("cr"), crNum: $("cr-num"),
  size: $("size"), sizeNum: $("size-num"),
  fg: $("fg"), fgHex: $("fg-hex"), bg: $("bg"), bgNone: $("bg-none"), sizeFit: $("size-fit"),
  samples: [...document.querySelectorAll(".sample")],
};

let font = null;
const draw = new hb.DrawFuncs();
draw.setMoveToFunc((x, y, d) => d.out.push(`M${fmt(x + d.dx)} ${fmt(BOX - y)}`));
draw.setLineToFunc((x, y, d) => d.out.push(`L${fmt(x + d.dx)} ${fmt(BOX - y)}`));
draw.setQuadraticToFunc((cx, cy, x, y, d) =>
  d.out.push(`Q${fmt(cx + d.dx)} ${fmt(BOX - cy)} ${fmt(x + d.dx)} ${fmt(BOX - y)}`));
draw.setCubicToFunc((ax, ay, bx, by, x, y, d) =>
  d.out.push(`C${fmt(ax + d.dx)} ${fmt(BOX - ay)} ${fmt(bx + d.dx)} ${fmt(BOX - by)} ${fmt(x + d.dx)} ${fmt(BOX - y)}`));
draw.setClosePathFunc((d) => d.out.push("Z"));

/** Glyph ids and pen positions of the word at weight S, the given opsz and corners cr, in font units. */
function layout(S, opsz, ls = 0, cr = CR_DEFAULT) {
  font.setVariations([new hb.Variation("wght", 10 * S), new hb.Variation("opsz", opsz), new hb.Variation("CRNR", cr)]);
  const buf = new hb.Buffer();
  buf.addText(TEXT);
  buf.guessSegmentProperties();
  hb.shape(font, buf);
  let x = 0;
  const glyphs = buf.getGlyphInfos().map((info, i) => {
    const g = { gid: info.codepoint, x };
    x += buf.getGlyphPositions()[i].xAdvance + ls; // ls after every letter, trimmed below
    return g;
  });
  return { glyphs, advance: x - ls }; // no space after the last letter
}

function exportSVG(s = { ...state }) {
  const { glyphs, advance } = layout(s.S, LOGO_OPSZ, s.ls, s.cr);
  const w = fmt(advance);
  const rect = s.bg === "none" ? "" : `<rect width="${w}" height="${BOX}" fill="#${s.bg}"/>`;
  const paths = glyphs.map(({ gid, x }) => {
    const d = { out: [], dx: x };
    font.drawGlyph(gid, draw, d);
    return `<path fill="#${s.fg}" d="${d.out.join("")}"/>`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${BOX}">${rect}${paths.join("")}</svg>\n`;
}

async function exportPNG(height = PNG_HEIGHT, s = { ...state }) {
  const svg = exportSVG(s);
  const w = Number(svg.match(/viewBox="0 0 ([\d.]+) /)[1]);
  const width = Math.max(1, Math.ceil((height * w) / BOX));
  const img = new Image();
  img.src = "data:image/svg+xml;charset=utf-8," +
    encodeURIComponent(svg.replace("<svg ", `<svg width="${width}" height="${height}" `));
  await img.decode();
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  canvas.getContext("2d").drawImage(img, 0, 0, width, height);
  return new Promise((resolve, reject) =>
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("PNG encoding failed"))), "image/png"));
}

function fitHeight() {
  const cs = getComputedStyle(el.stage);
  const avail = el.stage.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  const fit = (opsz) =>
    clamp(Math.floor((avail * BOX) / layout(state.S, opsz, state.ls, state.cr).advance), SIZE_RANGE[0], FIT_MAX);
  let h = fit(LOGO_OPSZ);
  for (let i = 0; i < 3; i++) { // the preview uses opsz for h, so measure with that
    const next = fit(opszFor(h));
    if (next === h) break;
    h = next;
  }
  return h;
}

const currentHeight = () => state.size ?? fitHeight();

function getState() {
  return { S: state.S, ls: state.ls, cr: state.cr, fg: state.fg, bg: state.bg, size: currentHeight(), fit: state.size === null };
}

function paintGround(node) {
  node.classList.toggle("transparent", state.bg === "none");
  node.style.backgroundColor = state.bg === "none" ? "" : `#${state.bg}`;
}

function setWord(node, h) {
  node.style.fontSize = `${fmt(fontSize(h))}px`;
  node.style.fontVariationSettings = variations(state.S, h, state.cr);
  node.style.color = `#${state.fg}`;
  // Same gap as the export: ls/1000 em after each letter, the one after the last cancelled.
  node.style.letterSpacing = `${state.ls / 1000}em`;
  node.style.marginRight = `${-state.ls / 1000}em`;
}

// A stage that scrolls sideways must be reachable from the keyboard; one that fits is not a tab stop.
function syncStageFocus() {
  const scrolls = el.stage.scrollWidth > el.stage.clientWidth;
  el.stage.toggleAttribute("tabindex", scrolls);
  if (scrolls) {
    el.stage.tabIndex = 0;
    el.stage.setAttribute("role", "region");
    el.stage.setAttribute("aria-label", "워드마크 미리보기");
  } else {
    el.stage.removeAttribute("role");
    el.stage.removeAttribute("aria-label");
  }
}

function render() {
  const h = currentHeight();
  setWord(el.preview, h);
  paintGround(el.stage);
  syncStageFocus();
  el.meta.textContent = `S ${state.S} · 모서리 ${state.cr} · 높이 ${h} px · opsz ${fmt(opszFor(h))}`;
  el.samples.forEach((sample, i) => {
    const sh = SAMPLE_HEIGHTS[i];
    setWord(sample.querySelector(".sample-word"), sh);
    paintGround(sample);
    sample.querySelector(".meta").textContent = `높이 ${sh} px · opsz ${fmt(opszFor(sh))}`;
    sample.querySelector(".meta").style.color = state.bg === "none" ? "" : `#${state.fg}`;
  });
  el.weight.value = el.weightNum.value = state.S;
  el.ls.value = el.lsNum.value = state.ls;
  el.cr.value = el.crNum.value = state.cr;
  el.size.value = el.sizeNum.value = h;
  el.sizeFit.checked = state.size === null;
  el.fg.value = `#${state.fg}`;
  el.fgHex.textContent = `#${state.fg}`;
  el.bgNone.checked = state.bg === "none";
  if (state.bg !== "none") el.bg.value = `#${state.bg}`;

  scheduleURL();
}

// WebKit throws SecurityError past ~100 history.replaceState calls in 10 s, so the shareable URL is
// written only when the query changed, URL_DELAY ms after the last change (at once on "change").
const URL_DELAY = 250;
let urlTimer = null;

function urlQuery() {
  const params = new URLSearchParams({ w: state.S, fg: state.fg, bg: state.bg });
  params.set("ls", state.ls);
  params.set("cr", state.cr);
  if (state.size !== null) params.set("size", state.size);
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
    scheduleURL(); // rate-limited: try again after the next pause
  }
}

function scheduleURL() {
  clearTimeout(urlTimer);
  urlTimer = setTimeout(writeURL, URL_DELAY);
}

const fileStem = (s) => `betlab-wordmark-S${s.S}${s.cr === CR_DEFAULT ? "" : `-cr${s.cr}`}`;

function download(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function bind() {
  const onWeight = (e) => { state.S = parseNumber(e.target.value, S_RANGE, state.S); render(); };
  const onLs = (e) => { state.ls = parseNumber(e.target.value, LS_RANGE, state.ls); render(); };
  const onCr = (e) => { state.cr = parseNumber(e.target.value, CR_RANGE, state.cr); render(); };
  const onSize = (e) => { state.size = parseNumber(e.target.value, SIZE_RANGE, state.size); render(); };
  el.weight.addEventListener("input", onWeight);
  el.weightNum.addEventListener("change", onWeight);
  el.ls.addEventListener("input", onLs);
  el.lsNum.addEventListener("change", onLs);
  el.cr.addEventListener("input", onCr);
  el.crNum.addEventListener("change", onCr);
  el.sizeFit.addEventListener("change", () => {
    state.size = el.sizeFit.checked ? null : fitHeight(); // unchecking keeps the fitted height
    render();
  });
  el.size.addEventListener("input", onSize);
  el.sizeNum.addEventListener("change", onSize);
  el.fg.addEventListener("input", () => { state.fg = el.fg.value.slice(1); render(); });
  el.bg.addEventListener("input", () => { state.bg = el.bg.value.slice(1); render(); });
  el.bgNone.addEventListener("change", () => {
    state.bg = el.bgNone.checked ? "none" : el.bg.value.slice(1);
    render();
  });
  for (const node of [el.weight, el.weightNum, el.ls, el.lsNum, el.cr, el.crNum, el.size, el.sizeNum, el.sizeFit, el.fg, el.bg, el.bgNone])
    node.addEventListener("change", writeURL); // after the handlers above, so state is current
  $("dl-svg").addEventListener("click", () => {
    const s = { ...state }; // one snapshot for the file and its name
    download(new Blob([exportSVG(s)], { type: "image/svg+xml" }), `${fileStem(s)}.svg`);
  });
  $("dl-png").addEventListener("click", async () => {
    const s = { ...state };
    download(await exportPNG(PNG_HEIGHT, s), `${fileStem(s)}.png`);
  });
  window.addEventListener("resize", () => { if (state.size === null) render(); else syncStageFocus(); });
}

async function start() {
  const res = await fetch(FONT_TTF);
  if (!res.ok) throw new Error(`${FONT_TTF}: ${res.status}`);
  font = new hb.Font(new hb.Face(new hb.Blob(await res.arrayBuffer())));
  el.bg.value = "#ffffff";
  await document.fonts.load(`16px "betlab Wordmark"`);
  bind();
  render();
  return true;
}

window.betlab = { getState, exportSVG, exportPNG, ready: start() };
