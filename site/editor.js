// betlab wordmark editor: weight, spacing, corners, e bar, colours, size cut and preview height in the URL; previews at
// three heights; SVG/PNG/icon export, always on a transparent ground (the background colour is a preview setting).
// Heights are wordmark heights h in px: font-size = h / 0.73 (the box: ascender 730 down to the baseline, UPM 1000),
// "opsz" = clamp(font-size, 16, 56) unless the size cut is forced, "wght" = 10 S, "CRNR" = corners (100 rounded,
// 0 sharp), "EBAR" = the e bar, drawing units up from its original height (4 = the logo). The export shapes the word with harfbuzzjs from the TTF (harfbuzz does not read WOFF2) and follows
// betlab_font.export.wordmark_svg and favicon_svg.
import * as hb from "./vendor/harfbuzzjs/index.mjs";
import "./vendor/shoelace/components/radio-group/radio-group.js";
import "./vendor/shoelace/components/radio-button/radio-button.js";
import "./vendor/shoelace/components/button/button.js";
import "./vendor/shoelace/components/tooltip/tooltip.js";
import "./vendor/shoelace/components/alert/alert.js";
import { selectFocusedOnKey } from "./radio-keys.js";

const UPM = 1000;
const BOX = 730; // wordmark box height in font units: the b·l tops down to the baseline
const FRAME = BOX + 9; // exported frame: the box plus the round letters' undershoot (e, a 9 below the baseline;
// export.FRAME), so no curve is clipped
const S_RANGE = [44, 70]; // the editor's weights (owner decision 2026-12-05); the font axis itself is S 32..80
const LS_RANGE = [-40, 120]; // letter-spacing in font units, added to every gap between letters
const CR_RANGE = [0, 100]; // CRNR axis: 100 = the rounded corners (default), 0 = sharp corners
const CR_DEFAULT = 100;
const EB_RANGE = [-10, 16]; // EBAR axis: the e bar moved down (-) or up (+), drawing units
const EB_DEFAULT = 4; // the logo's e bar (export.LOGO_EBAR), the font default
const S_DEFAULT = 54; // default weight chosen by the owner (2026-12-04)
const FG_DEFAULT = "17181b";
const BG_DEFAULT = "ffffff"; // the preview ground; never part of a download
const OPSZ_RANGE = [16, 56]; // font-size 56 (wordmark height 40.88 px) and up: the normal cut
const CUT_OPSZ = { small: OPSZ_RANGE[0], normal: OPSZ_RANGE[1] }; // forced cuts; "auto" follows the height
const CUTS = ["auto", "small", "normal"];
const LOGO_OPSZ = 56; // the normal cut, master of the logo files and of exports in "auto"
const SIZE_RANGE = [8, 240];
const FIT_MAX = 200; // largest automatic preview height
const PNG_RANGE = [16, 4096];
const PNG_DEFAULT = 512;
const CANVAS_MAX_SIDE = 8192; // longest canvas side every engine accepts
const CANVAS_MAX_AREA = 4096 * 4096; // iOS Safari: 16,777,216 pixels per canvas
const ICON_SIZES = [16, 32, 180, 512];
const ICON_PAD = 0.08; // share of the icon canvas left empty on each side (export.FAVICON_PAD)
const ICON_GAP = 0.5; // b-to-dot gap, in dot diameters (export.FAVICON_GAP)
const SAMPLE_HEIGHTS = [24, 14];
const FONT_TTF = "font/betlabSans-VF.ttf";
const TEXT = "betlab";
const FG_PRESETS = [
  ["먹색", "17181b"], ["검정", "000000"], ["회색", "6b6d72"], ["흰색", "ffffff"], ["남색", "1f3d73"], ["청록", "0f6b66"],
];
const BG_PRESETS = [["흰색", "ffffff"], ["연회색", "f1f1ef"], ["짙은 남색", "141c2e"], ["검정", "000000"]];

const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi);
const fmt = (v) => String(Math.round(v * 100) / 100);
const fontSize = (h) => (h * UPM) / BOX;
const opszFor = (h) => clamp(fontSize(h), ...OPSZ_RANGE);

function parseNumber(raw, [lo, hi], fallback) {
  const str = String(raw ?? "").trim();
  const n = /^-?\d+(\.\d+)?$/.test(str) ? Number.parseFloat(str) : NaN;
  return Number.isFinite(n) ? clamp(Math.round(n), lo, hi) : fallback;
}

function parseHex(raw, fallback) {
  let str = String(raw ?? "").trim().replace(/^#/, "");
  if (/^[0-9a-f]{3}$/i.test(str)) str = [...str].map((c) => c + c).join("");
  return /^[0-9a-f]{6}$/i.test(str) ? str.toLowerCase() : fallback;
}

const defaults = () => ({
  S: S_DEFAULT, fg: FG_DEFAULT, bg: BG_DEFAULT, size: null, ls: 0, cr: CR_DEFAULT, eb: EB_DEFAULT, cut: "auto",
  png: PNG_DEFAULT,
});

const query = new URLSearchParams(location.search);
const state = {
  S: parseNumber(query.get("w"), S_RANGE, S_DEFAULT),
  fg: parseHex(query.get("fg"), FG_DEFAULT),
  bg: parseHex(query.get("bg"), BG_DEFAULT),
  size: parseNumber(query.get("size"), SIZE_RANGE, null), // null: fit the stage width
  ls: parseNumber(query.get("ls"), LS_RANGE, 0),
  cr: parseNumber(query.get("cr"), CR_RANGE, CR_DEFAULT),
  eb: parseNumber(query.get("eb"), EB_RANGE, EB_DEFAULT),
  cut: CUTS.includes(query.get("cut")) ? query.get("cut") : "auto",
  png: parseNumber(query.get("png"), PNG_RANGE, PNG_DEFAULT),
};

/** opsz of the preview at wordmark height h. */
const previewOpsz = (h, s = state) => CUT_OPSZ[s.cut] ?? opszFor(h);
/** opsz of the exported wordmark: the forced cut, or the normal cut in "auto" (exports are large). */
const exportOpsz = (s) => CUT_OPSZ[s.cut] ?? LOGO_OPSZ;
const variations = (h) =>
  `"wght" ${10 * state.S}, "opsz" ${fmt(previewOpsz(h))}, "CRNR" ${state.cr}, "EBAR" ${state.eb}`;
// Wordmark height ≤ 24 px uses the small cut (the smaller, the wider the letter gaps and, below 18.25 px, the e's
// gap), from 41 px (opsz 56) the normal cut; in between the text spacing's minimum distance narrows to the normal cut.
const SMALL_OPSZ = (24 * UPM) / BOX; // opsz at wordmark height 24 px, the largest small cut
const cutName = (opsz) => (opsz <= SMALL_OPSZ ? "작은 판" : opsz >= OPSZ_RANGE[1] ? "보통 판" : "전환 구간");

const $ = (id) => document.getElementById(id);
const el = {
  stage: $("stage"), preview: $("preview"), meta: $("meta"),
  weight: $("weight"), weightNum: $("weight-num"), ls: $("ls"), lsNum: $("ls-num"), cr: $("cr"), crNum: $("cr-num"),
  eb: $("eb"), ebNum: $("eb-num"),
  size: $("size"), sizeNum: $("size-num"), sizeFit: $("size-fit"),
  fg: $("fg"), fgHex: $("fg-hex"), bg: $("bg"), bgHex: $("bg-hex"),
  fgSwatches: $("fg-swatches"), bgSwatches: $("bg-swatches"), contrast: $("contrast"), contrastStatus: $("contrast-status"), contrastFix: $("contrast-fix"),
  weightPreset: $("weight-preset"), cut: $("cut"), cutNote: $("cut-note"), pngPreset: $("png-preset"), pngNum: $("png-num"), pngCap: $("png-cap"),
  fileName: $("file-name"),
  samples: [...document.querySelectorAll(".sample")],
};

let font = null;
const draw = new hb.DrawFuncs();
const X = (x, d) => fmt(x + d.dx);
const Y = (y, d) => fmt(BOX - y + d.dy);
draw.setMoveToFunc((x, y, d) => d.out.push(`M${X(x, d)} ${Y(y, d)}`));
draw.setLineToFunc((x, y, d) => d.out.push(`L${X(x, d)} ${Y(y, d)}`));
draw.setQuadraticToFunc((cx, cy, x, y, d) => d.out.push(`Q${X(cx, d)} ${Y(cy, d)} ${X(x, d)} ${Y(y, d)}`));
draw.setCubicToFunc((ax, ay, bx, by, x, y, d) =>
  d.out.push(`C${X(ax, d)} ${Y(ay, d)} ${X(bx, d)} ${Y(by, d)} ${X(x, d)} ${Y(y, d)}`));
draw.setClosePathFunc((d) => d.out.push("Z"));

function setInstance(S, opsz, cr, eb) {
  font.setVariations([new hb.Variation("wght", 10 * S), new hb.Variation("opsz", opsz), new hb.Variation("CRNR", cr),
    new hb.Variation("EBAR", eb)]);
}

function glyphPath(gid, dx, dy = 0) {
  const d = { out: [], dx, dy };
  font.drawGlyph(gid, draw, d);
  return d.out.join("");
}

/** Glyph ids and pen positions of the word at weight S, the given opsz, corners cr and e bar eb, in font units. */
function layout(S, opsz, ls = 0, cr = CR_DEFAULT, eb = EB_DEFAULT) {
  setInstance(S, opsz, cr, eb);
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

/** The wordmark as SVG: transparent, outlines only. The preview background is never written. */
function exportSVG(s = { ...state }) {
  const { glyphs, advance } = layout(s.S, exportOpsz(s), s.ls, s.cr, s.eb);
  const w = fmt(advance);
  const paths = glyphs.map(({ gid, x }) => `<path fill="#${s.fg}" d="${glyphPath(gid, x)}"/>`);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${FRAME}">${paths.join("")}</svg>\n`;
}

async function rasterize(svg, width, height) {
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

const pngWidth = (height, advance) => Math.max(1, Math.ceil((height * advance) / FRAME));

/** Tallest PNG the canvas limits allow for these settings: width (with tracking) × height ≤ CANVAS_MAX_AREA and
 *  each side ≤ CANVAS_MAX_SIDE. */
function pngMaxHeight(s = { ...state }) {
  const { advance } = layout(s.S, exportOpsz(s), s.ls, s.cr, s.eb);
  let h = Math.floor(Math.min(CANVAS_MAX_SIDE, (CANVAS_MAX_SIDE * FRAME) / advance, Math.sqrt((CANVAS_MAX_AREA * FRAME) / advance)));
  while (h > 1 && (pngWidth(h, advance) * h > CANVAS_MAX_AREA || pngWidth(h, advance) > CANVAS_MAX_SIDE)) h--;
  return h;
}

/** The PNG height actually exported: the requested one, or the cap when the request is too big. */
const pngHeight = (s = { ...state }) => Math.min(s.png, pngMaxHeight(s));

/** Transparent PNG of the wordmark, `height` px tall (capped to the canvas limits), width proportional. */
async function exportPNG(height = state.png, s = { ...state }) {
  const svg = exportSVG(s);
  const advance = Number(svg.match(/viewBox="0 0 ([\d.]+) /)[1]);
  const h = pngHeight({ ...s, png: height });
  return rasterize(svg, pngWidth(h, advance), h);
}

/** The square mark of betlab_font.export.favicon_svg (the b, then a round dot of stroke diameter on the
 *  baseline, centred), in the current weight, corners and colour. In "auto" the cut follows the b's height in
 *  px at `size`, like the logo favicons; a forced cut applies at every size. */
function iconSVG(size, s = { ...state }) {
  const dot = 2 * s.S; // stroke thickness in font units
  const gid = font.glyphFromName("b.logo") ?? font.glyph("b".codePointAt(0)); // the wordmark's b (logo alternate)
  const measure = (opsz) => {
    setInstance(s.S, opsz, s.cr, s.eb);
    const { xBearing, width } = font.glyphExtents(gid);
    const content = width + ICON_GAP * dot + dot;
    return { x0: xBearing, content, side: Math.max(content, BOX) / (1 - 2 * ICON_PAD) };
  };
  const opsz = CUT_OPSZ[s.cut] ?? clamp((size * BOX) / measure(OPSZ_RANGE[1]).side / (BOX / UPM), ...OPSZ_RANGE);
  const { x0, content, side } = measure(opsz); // leaves the font at this instance for the outline below
  const left = (side - content) / 2;
  const top = (side - BOX) / 2;
  const v = fmt(side);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${v} ${v}">` +
    `<path fill="#${s.fg}" d="${glyphPath(gid, left - x0, top)}"/>` +
    `<circle fill="#${s.fg}" cx="${fmt(left + content - dot / 2)}" cy="${fmt(top + BOX - dot / 2)}" r="${fmt(dot / 2)}"/></svg>\n`;
}

const iconPNG = (size, s = { ...state }) => rasterize(iconSVG(size, s), size, size);

// ZIP without compression (PNG is compressed already): local headers, central directory, end record.
const CRC_TABLE = Array.from({ length: 256 }, (_, n) => {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  return c >>> 0;
});

function crc32(bytes) {
  let c = 0xffffffff;
  for (const b of bytes) c = CRC_TABLE[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

function zip(files) {
  const enc = new TextEncoder();
  const now = new Date();
  const time = (now.getHours() << 11) | (now.getMinutes() << 5) | (now.getSeconds() >> 1);
  const date = ((now.getFullYear() - 1980) << 9) | ((now.getMonth() + 1) << 5) | now.getDate();
  const parts = [], central = [];
  let offset = 0;
  for (const { name, data } of files) {
    const n = enc.encode(name), crc = crc32(data);
    const head = (sig, extra) => {
      const v = new DataView(new ArrayBuffer(extra ? 46 : 30));
      let p = 0;
      const u32 = (x) => { v.setUint32(p, x, true); p += 4; };
      const u16 = (x) => { v.setUint16(p, x, true); p += 2; };
      u32(sig);
      if (extra) u16(20); // version made by
      u16(20); u16(0x0800); u16(0); u16(time); u16(date); // version, UTF-8 names, stored
      u32(crc); u32(data.length); u32(data.length); u16(n.length); u16(0);
      if (extra) { u16(0); u16(0); u16(0); u32(0); u32(offset); }
      return new Uint8Array(v.buffer);
    };
    const local = head(0x04034b50, false);
    parts.push(local, n, data);
    central.push(head(0x02014b50, true), n);
    offset += local.length + n.length + data.length;
  }
  const size = central.reduce((a, b) => a + b.length, 0);
  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true);
  end.setUint16(8, files.length, true);
  end.setUint16(10, files.length, true);
  end.setUint32(12, size, true);
  end.setUint32(16, offset, true);
  return new Blob([...parts, ...central, new Uint8Array(end.buffer)], { type: "application/zip" });
}

/** ZIP of the icon set: icon-16/32/512.png, apple-touch-icon.png (180 px) and icon.svg, all transparent. */
async function exportIcons(s = { ...state }) {
  const enc = new TextEncoder();
  const files = [];
  for (const size of ICON_SIZES) {
    const data = new Uint8Array(await (await iconPNG(size, s)).arrayBuffer());
    files.push({ name: size === 180 ? "apple-touch-icon.png" : `icon-${size}.png`, data });
  }
  files.push({ name: "icon.svg", data: enc.encode(iconSVG(512, s)) });
  return zip(files);
}

function fitHeight() {
  const cs = getComputedStyle(el.stage);
  const avail = el.stage.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  const fit = (opsz) =>
    clamp(Math.floor((avail * BOX) / layout(state.S, opsz, state.ls, state.cr, state.eb).advance), SIZE_RANGE[0], FIT_MAX);
  let h = fit(previewOpsz(FIT_MAX));
  for (let i = 0; i < 3; i++) { // the preview uses opsz for h, so measure with that
    const next = fit(previewOpsz(h));
    if (next === h) break;
    h = next;
  }
  return h;
}

const currentHeight = () => state.size ?? fitHeight();

function getState() {
  return {
    S: state.S, ls: state.ls, cr: state.cr, eb: state.eb, fg: state.fg, bg: state.bg, cut: state.cut, png: state.png,
    size: currentHeight(), fit: state.size === null,
  };
}

function luminance(hex) {
  const [r, g, b] = [0, 2, 4].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

const contrast = (a, b) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};
const LOW_CONTRAST = 1.6; // below this the word all but disappears into the ground
const readableInk = (bg) => (contrast(FG_DEFAULT, bg) >= contrast("ffffff", bg) ? FG_DEFAULT : "ffffff");

function setWord(node, h, low) {
  node.style.fontSize = `${fmt(fontSize(h))}px`;
  node.style.fontVariationSettings = variations(h);
  node.style.color = `#${state.fg}`;
  // Same gap as the export: ls/1000 em after each letter, the one after the last cancelled.
  node.style.letterSpacing = `${state.ls / 1000}em`;
  node.style.marginRight = `${-state.ls / 1000}em`;
  // Text in the ground's own colour: a hairline in the readable ink keeps the word visible on screen.
  node.style.webkitTextStroke = low ? `1px #${readableInk(state.bg)}80` : "";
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

function buildSwatches(box, presets, key) {
  for (const [name, hex] of presets) {
    const tip = document.createElement("sl-tooltip");
    tip.content = `#${hex}`;
    tip.hoist = true;
    const b = Object.assign(document.createElement("button"), { type: "button", className: "swatch" });
    b.dataset.hex = hex;
    b.setAttribute("role", "radio");
    b.innerHTML = `<span class="chip" style="background:#${hex}"></span><span class="name">${name}</span>`;
    b.addEventListener("click", () => { state[key] = hex; commit(); });
    tip.append(b);
    box.append(tip);
  }
  // Arrow keys move the choice, as in any radio group; one Tab stop for the group.
  box.addEventListener("keydown", (e) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!step) return;
    const all = [...box.querySelectorAll(".swatch")];
    const i = all.indexOf(document.activeElement);
    if (i < 0) return;
    e.preventDefault();
    const next = all[(i + step + all.length) % all.length];
    next.focus();
    next.click();
  });
}

function syncSwatches(box, value) {
  const all = [...box.querySelectorAll(".swatch")];
  const hit = all.find((b) => b.dataset.hex === value);
  for (const b of all) {
    b.setAttribute("aria-checked", String(b === hit));
    b.tabIndex = b === (hit ?? all[0]) ? 0 : -1;
  }
}

const fileStem = (s) =>
  `betlab-wordmark-S${s.S}${s.cr === CR_DEFAULT ? "" : `-cr${s.cr}`}${s.eb === EB_DEFAULT ? "" : `-eb${s.eb}`}` +
  `${s.cut === "auto" ? "" : `-${s.cut}`}`;

function render() {
  const h = currentHeight();
  const low = contrast(state.fg, state.bg) < LOW_CONTRAST;
  setWord(el.preview, h, low);
  for (const node of [el.stage, ...el.samples]) node.style.backgroundColor = `#${state.bg}`;
  el.stage.classList.toggle("on-dark", luminance(state.bg) < 0.4);
  syncStageFocus();
  el.meta.textContent =
    `S ${state.S} · 자간 ${state.ls} · 모서리 ${state.cr} · e 가로줄 ${state.eb} · 높이 ${h} px · opsz ${fmt(previewOpsz(h))} (${cutName(previewOpsz(h))})`;
  el.samples.forEach((sample, i) => {
    const sh = SAMPLE_HEIGHTS[i];
    setWord(sample.querySelector(".sample-word"), sh, low);
    const label = sample.querySelector(".meta");
    label.textContent = `높이 ${sh} px · ${cutName(previewOpsz(sh))}`;
    label.style.color = `#${low ? readableInk(state.bg) : state.fg}`;
  });
  el.weight.value = el.weightNum.value = state.S;
  el.ls.value = el.lsNum.value = state.ls;
  el.cr.value = el.crNum.value = state.cr;
  el.eb.value = el.ebNum.value = state.eb;
  el.size.value = el.sizeNum.value = h;
  el.sizeFit.checked = state.size === null;
  el.weightPreset.value = [44, 54, 64].includes(state.S) ? String(state.S) : "";
  el.cut.value = state.cut;
  el.cutNote.textContent = {
    auto: "미리보기 높이가 24 px 이하이면 작은 판, 41 px 이상이면 보통 판입니다. 작은 판은 18 px 아래에서 글자 사이를 넓힙니다. 내려받는 파일은 보통 판입니다.",
    small: "작은 판은 글자 사이가 넓어 작게 쓸 때 잘 읽힙니다. 미리보기와 내려받기 모두 작은 판입니다.",
    normal: "보통 판은 로고 파일의 기준 판입니다. 미리보기와 내려받기 모두 보통 판입니다.",
  }[state.cut];
  el.pngPreset.value = ["256", "512", "1024", "2048"].includes(String(state.png)) ? String(state.png) : "";
  el.pngNum.value = state.png;
  el.fg.value = `#${state.fg}`;
  el.bg.value = `#${state.bg}`;
  if (document.activeElement !== el.fgHex) el.fgHex.value = `#${state.fg}`;
  if (document.activeElement !== el.bgHex) el.bgHex.value = `#${state.bg}`;
  syncSwatches(el.fgSwatches, state.fg);
  syncSwatches(el.bgSwatches, state.bg);
  el.contrast.classList.toggle("warn", low);
  el.contrastFix.hidden = !low;
  const lowText = "글자색과 바탕색이 거의 같아 로고가 잘 보이지 않습니다.";
  if (el.contrastStatus.textContent !== (low ? lowText : "")) el.contrastStatus.textContent = low ? lowText : "";
  const cap = pngMaxHeight(state);
  el.pngCap.hidden = state.png <= cap;
  el.pngCap.textContent = state.png > cap ? `이 설정에서는 최대 ${cap} px까지 만들 수 있어, ${cap} px로 저장됩니다.` : "";
  el.fileName.textContent = `파일 이름: ${fileStem(state)}.svg · .png · -icons.zip`;
  scheduleURL();
}

// WebKit throws SecurityError past ~100 history.replaceState calls in 10 s, so the shareable URL is
// written only when the query changed, URL_DELAY ms after the last change (at once on "change").
const URL_DELAY = 250;
let urlTimer = null;

function urlQuery(s = state) {
  const params = new URLSearchParams({ w: s.S, fg: s.fg, bg: s.bg });
  params.set("ls", s.ls);
  params.set("cr", s.cr);
  params.set("eb", s.eb);
  if (s.cut !== "auto") params.set("cut", s.cut);
  if (s.png !== PNG_DEFAULT) params.set("png", s.png);
  if (s.size !== null) params.set("size", s.size);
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

/** A discrete change (a preset, a swatch, a cut): render and write the URL at once. */
function commit() {
  render();
  writeURL();
}

function download(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function notify(message, variant = "neutral") {
  const alert = Object.assign(document.createElement("sl-alert"), { variant, duration: 2600 });
  alert.textContent = message;
  document.body.append(alert);
  return alert.toast();
}

async function attempt(work, done, failed) {
  try {
    await work();
    notify(done);
  } catch (err) {
    notify(failed, "warning");
  }
}

function bind() {
  const number = (key, range) => (e) => { state[key] = parseNumber(e.target.value, range, state[key]); render(); };
  const onWeight = number("S", S_RANGE), onLs = number("ls", LS_RANGE), onCr = number("cr", CR_RANGE);
  const onEb = number("eb", EB_RANGE);
  const onSize = number("size", SIZE_RANGE);
  el.weight.addEventListener("input", onWeight);
  el.weightNum.addEventListener("change", onWeight);
  el.ls.addEventListener("input", onLs);
  el.lsNum.addEventListener("change", onLs);
  el.cr.addEventListener("input", onCr);
  el.crNum.addEventListener("change", onCr);
  el.eb.addEventListener("input", onEb);
  el.ebNum.addEventListener("change", onEb);
  el.sizeFit.addEventListener("change", () => {
    state.size = el.sizeFit.checked ? null : fitHeight(); // unchecking keeps the fitted height
    render();
  });
  el.size.addEventListener("input", onSize);
  el.sizeNum.addEventListener("change", onSize);
  el.fg.addEventListener("input", () => { state.fg = el.fg.value.slice(1); render(); });
  el.bg.addEventListener("input", () => { state.bg = el.bg.value.slice(1); render(); });
  const onHex = (key, input) => () => { state[key] = parseHex(input.value, state[key]); input.value = `#${state[key]}`; commit(); };
  el.fgHex.addEventListener("change", onHex("fg", el.fgHex));
  el.bgHex.addEventListener("change", onHex("bg", el.bgHex));
  for (const input of [el.fgHex, el.bgHex])
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") input.dispatchEvent(new Event("change")); });
  for (const node of [el.weight, el.weightNum, el.ls, el.lsNum, el.cr, el.crNum, el.eb, el.ebNum, el.size, el.sizeNum, el.sizeFit, el.fg, el.bg])
    node.addEventListener("change", writeURL); // after the handlers above, so state is current
  buildSwatches(el.fgSwatches, FG_PRESETS, "fg");
  buildSwatches(el.bgSwatches, BG_PRESETS, "bg");
  el.contrastFix.addEventListener("click", () => {
    state.fg = readableInk(state.bg);
    commit();
    // The fix button hides itself, so keep focus on the control that now shows the new colour.
    (el.fgSwatches.querySelector('.swatch[aria-checked="true"]') ?? el.fgSwatches.querySelector(".swatch") ?? el.fgHex).focus();
  });
  for (const group of [el.weightPreset, el.cut, el.pngPreset]) selectFocusedOnKey(group);
  el.weightPreset.addEventListener("sl-change", () => { state.S = Number(el.weightPreset.value); commit(); });
  el.cut.addEventListener("sl-change", () => { state.cut = el.cut.value; commit(); });
  el.pngPreset.addEventListener("sl-change", () => { state.png = Number(el.pngPreset.value); commit(); });
  el.pngNum.addEventListener("change", () => { state.png = parseNumber(el.pngNum.value, PNG_RANGE, state.png); commit(); });

  $("dl-svg").addEventListener("click", () => {
    const s = { ...state }; // one snapshot for the file and its name
    download(new Blob([exportSVG(s)], { type: "image/svg+xml" }), `${fileStem(s)}.svg`);
  });
  $("dl-png").addEventListener("click", async () => {
    const s = { ...state };
    try {
      download(await exportPNG(s.png, s), `${fileStem(s)}.png`);
    } catch (err) {
      notify("PNG를 만들지 못했습니다. 높이를 줄여 다시 해 보세요.", "warning");
    }
  });
  $("dl-icons").addEventListener("click", async () => {
    const s = { ...state };
    try {
      download(await exportIcons(s), `${fileStem(s)}-icons.zip`);
    } catch (err) {
      notify("아이콘 묶음을 만들지 못했습니다. 다시 해 보세요.", "warning");
    }
  });
  $("copy-svg").addEventListener("click", () =>
    attempt(() => navigator.clipboard.writeText(exportSVG()), "SVG 코드를 복사했습니다.", "SVG 코드를 복사하지 못했습니다."));
  $("copy-png").addEventListener("click", () => {
    const s = { ...state };
    // The item is created inside the click (Safari's rule); the image fills in when it is ready.
    attempt(() => navigator.clipboard.write([new ClipboardItem({ "image/png": exportPNG(s.png, s) })]),
      `PNG(높이 ${pngHeight(s)} px)를 복사했습니다.`, "PNG를 복사하지 못했습니다. 높이를 줄이거나 PNG 내려받기를 써 주세요.");
  });
  $("copy-link").addEventListener("click", () => {
    writeURL();
    const link = `${location.origin}${location.pathname}${urlQuery()}`;
    attempt(() => navigator.clipboard.writeText(link), "지금 설정의 링크를 복사했습니다.", "링크를 복사하지 못했습니다. 주소창의 주소를 써 주세요.");
  });
  $("reset").addEventListener("click", () => {
    Object.assign(state, defaults());
    commit();
    notify("처음 값으로 돌렸습니다.");
  });
  window.addEventListener("resize", () => { if (state.size === null) render(); else syncStageFocus(); });
}

async function start() {
  const res = await fetch(FONT_TTF);
  if (!res.ok) throw new Error(`${FONT_TTF}: ${res.status}`);
  font = new hb.Font(new hb.Face(new hb.Blob(await res.arrayBuffer())));
  await Promise.all([
    document.fonts.load(`16px "betlab Sans"`),
    ...["sl-radio-group", "sl-radio-button", "sl-button", "sl-tooltip", "sl-alert"].map((t) => customElements.whenDefined(t)),
  ]);
  bind();
  render();
  return true;
}

window.betlab = { getState, exportSVG, exportPNG, pngMaxHeight, iconSVG, iconPNG, exportIcons, ready: start() };
