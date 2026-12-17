#!/usr/bin/env node
// review-pack: submit a Kernel task's review pack with its captures in one step. Wherever a
// capture goes, the pack may name a local file. Every file is checked before any network call;
// each new one is uploaded to the task once, or an attachment whose current version has the same
// SHA-256 is reused, and the pack is sent with the exact attachment versions Kernel expects and
// the pack's current version. See ../references/review-packs.md and the Agent API guide's
// "Task review packs".
import { createHash, randomUUID } from "node:crypto";
import { execFile } from "node:child_process";
import {
  accessSync,
  closeSync,
  constants,
  mkdtempSync,
  openSync,
  readFileSync,
  readSync,
  realpathSync,
  rmSync,
  statSync,
} from "node:fs";
import { createRequire } from "node:module";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { promisify } from "node:util";

const execFileP = promisify(execFile);

const USAGE = `Usage:
  review-pack.mjs submit <TASK-KEY|task-uuid> <pack.json|pack.yaml> [--dry-run]

The pack file is the review-pack PUT body without "version": {revision?, reviewPack, decisions?,
risks?, followUps?, pullRequests?, commits?, tags?, checks?, deployment?}, or the reviewPack alone
when "summary" is at its top level. Wherever a capture goes (an item's file, files and views, the
walkthrough, the explainer, a diagram side's file), give a path relative to the pack file or
{path, kind?, caption?, revision?, milliseconds?}. Attachment refs {id, version, kind} are kept.
YAML needs the "yaml" package where Node can find it; JSON always works.

--dry-run checks every file and prints the body with placeholder refs, with no network call.
Submitting needs KERNEL_AGENT_API_KEY; run through zsh -lic when the process lacks it.`;

const DEFAULT_API = "https://app.krnl.work/api/v1";
const LOCAL_HOSTS = new Set(["localhost", "127.0.0.1", "[::1]"]);
const MAX_BYTES = 50 * 1024 * 1024;
const TRANSCODE_ABOVE = 25 * 1024 * 1024;
const MEDIA_LIMIT = 40;
// Kernel's own check and message (packages/domain/src/sprint-proof.ts), applied before uploading.
const GITHUB_IMAGE_LINK =
  /https?:\/\/(?:github\.com\/user-attachments\/|private-user-images\.githubusercontent\.com\/)/i;
const GITHUB_IMAGE_LINK_MESSAGE =
  "Upload this image to the task and reference it in a view. GitHub’s image links need a GitHub sign-in.";

const TYPES = {
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".gif": "image/gif",
  ".avif": "image/avif",
  ".svg": "image/svg+xml",
  ".mp4": "video/mp4",
  ".m4v": "video/mp4",
  ".webm": "video/webm",
  ".html": "text/html",
  ".htm": "text/html",
  ".pdf": "application/pdf",
  ".md": "text/markdown",
  ".markdown": "text/markdown",
};
const LABELS = {
  "image/png": "a PNG",
  "image/jpeg": "a JPEG",
  "image/webp": "a WebP image",
  "image/gif": "a GIF",
  "image/avif": "an AVIF image",
  "image/svg+xml": "an SVG",
  "video/mp4": "an MP4 video",
  "video/webm": "a WebM video",
  "text/html": "an HTML file",
  "application/pdf": "a PDF",
  "text/markdown": "a UTF-8 Markdown file",
};
const RASTER = new Set(["image/png", "image/jpeg", "image/webp", "image/gif", "image/avif"]);
const KINDS = ["screenshot", "video", "diagram", "document"];
// Which kinds each place in a pack takes, as Kernel's schema allows them.
const SLOTS = {
  item: { kinds: KINDS, name: "an item's file" },
  view: { kinds: ["screenshot", "video", "diagram"], name: "a view" },
  video: { kinds: ["video"], name: "a walkthrough or explainer" },
  diagram: { kinds: ["diagram", "screenshot"], name: "a diagram side" },
};
const LOCAL_KEYS = new Set(["path", "kind", "caption", "revision", "milliseconds"]);
const PASS_THROUGH = ["milliseconds", "revision", "caption"];

class Refusal extends Error {}
class KernelError extends Error {
  constructor(what, status, payload, text) {
    const error = payload?.error ?? {};
    const message = error.message ?? (text.trim().slice(0, 300) || "no message");
    super(
      `Kernel refused ${what} (HTTP ${status}${error.code ? " " + error.code : ""}): ${message}` +
        (error.field ? ` [${error.field}]` : "") +
        (error.details ? ` ${JSON.stringify(error.details).slice(0, 300)}` : "") +
        (error.requestId ? ` (request ${error.requestId})` : ""),
    );
    this.status = status;
    this.code = error.code;
  }
}

const isObject = (value) => typeof value === "object" && value !== null && !Array.isArray(value);
const mib = (bytes) =>
  bytes < 1024
    ? `${bytes} B`
    : bytes < 1024 * 1024
      ? `${(bytes / 1024).toFixed(1)} KiB`
      : `${(bytes / 1048576).toFixed(1)} MiB`;
const sha256 = (bytes) => createHash("sha256").update(bytes).digest("hex");
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export function isEntrypoint(moduleUrl) {
  if (!process.argv[1]) return false;
  try {
    return fileURLToPath(moduleUrl) === realpathSync(process.argv[1]);
  } catch {
    return false;
  }
}

/** The executable on PATH, or null. */
export function findTool(name, env = process.env) {
  for (const dir of (env.PATH ?? "").split(path.delimiter)) {
    if (!dir) continue;
    const file = path.join(dir, name);
    try {
      accessSync(file, constants.X_OK);
      if (statSync(file).isFile()) return file;
    } catch {
      // not here
    }
  }
  return null;
}

/** Whether an attachment of this type can be shown as this kind, as Kernel checks it. */
export function fitsKind(kind, mediaType, fileName = "") {
  const type = String(mediaType).split(";")[0].trim().toLowerCase();
  switch (kind) {
    case "video":
      return (
        ["video/mp4", "video/webm", "video/ogg"].includes(type) ||
        (["", "application/octet-stream", "binary/octet-stream"].includes(type) &&
          /\.(mp4|m4v|webm)$/i.test(fileName))
      );
    case "screenshot":
      return RASTER.has(type);
    case "diagram":
      return RASTER.has(type) || type === "image/svg+xml";
    case "document":
      return ["text/html", "application/pdf", "text/markdown"].includes(type);
    default:
      return false;
  }
}

/** The kind a file shows as when the pack doesn't say: a raster is a screenshot, or a diagram in `diagrams`. */
export function inferKind(mediaType, slot) {
  if (mediaType.startsWith("video/")) return "video";
  if (mediaType === "image/svg+xml") return "diagram";
  if (RASTER.has(mediaType)) return slot === "diagram" ? "diagram" : "screenshot";
  return "document";
}

function readHead(file, length) {
  const fd = openSync(file, "r");
  try {
    const buffer = Buffer.alloc(length);
    return buffer.subarray(0, readSync(fd, buffer, 0, length, 0));
  } finally {
    closeSync(fd);
  }
}

/** The ISO base media brands an `ftyp` box declares (major and compatible). */
function isoBrands(head) {
  if (head.length < 16 || head.toString("latin1", 4, 8) !== "ftyp") return null;
  const size = Math.min(head.readUInt32BE(0), head.length);
  const brands = [head.toString("latin1", 8, 12)];
  for (let at = 16; at + 4 <= size; at += 4) brands.push(head.toString("latin1", at, at + 4));
  return brands;
}

function isUtf8Text(bytes) {
  if (bytes.includes(0)) return false;
  try {
    new TextDecoder("utf-8", { fatal: true }).decode(bytes);
    return true;
  } catch {
    return false;
  }
}

/** Whether a file's bytes match its type. `whole` is the full file for text types. */
export function signatureMatches(mediaType, head, whole = head) {
  const ascii = (from, to) => head.toString("latin1", from, to);
  switch (mediaType) {
    case "image/png":
      return head.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]));
    case "image/jpeg":
      return head[0] === 0xff && head[1] === 0xd8 && head[2] === 0xff;
    case "image/gif":
      return /^GIF8[79]a$/.test(ascii(0, 6));
    case "image/webp":
      return ascii(0, 4) === "RIFF" && ascii(8, 12) === "WEBP";
    case "image/avif":
      return Boolean(isoBrands(head)?.some((brand) => brand === "avif" || brand === "avis"));
    case "video/mp4": {
      const brands = isoBrands(head);
      return Boolean(brands) && !["avif", "avis", "heic", "heix", "mif1", "msf1"].includes(brands[0]);
    }
    case "video/webm":
      return head.subarray(0, 4).equals(Buffer.from([0x1a, 0x45, 0xdf, 0xa3]));
    case "application/pdf":
      return ascii(0, 5) === "%PDF-";
    case "image/svg+xml": {
      const text = head.toString("utf8").replace(/^\uFEFF/, "").trimStart();
      return /^(<\?xml|<svg[\s>]|<!--|<!doctype svg)/i.test(text) && /<svg[\s>]/i.test(text);
    }
    case "text/html":
      return isUtf8Text(whole) && /^\uFEFF?\s*</.test(whole.toString("utf8", 0, 4096));
    case "text/markdown":
      return isUtf8Text(whole);
    default:
      return false;
  }
}

async function probeVideo(file, mediaType, display, ffprobe) {
  let info;
  try {
    const args = ["-v", "error", "-show_entries", "format=format_name:stream=codec_type", "-of", "json", file];
    info = JSON.parse((await execFileP(ffprobe, args, { maxBuffer: 1 << 20 })).stdout);
  } catch (error) {
    const reason = String(error.stderr ?? error.message).trim().split("\n")[0];
    throw new Refusal(`${display}: ffprobe can't read it as a video (${reason}).`);
  }
  const format = info.format?.format_name ?? "unknown";
  const container = mediaType === "video/webm" ? /webm|matroska/ : /mp4|mov/;
  if (!container.test(format) || !info.streams?.some((stream) => stream.codec_type === "video"))
    throw new Refusal(`${display}: ffprobe reads it as "${format}" without ${LABELS[mediaType]}'s video stream; check the file or its extension.`);
}

async function checkContent(file, mediaType, display, tools) {
  if (mediaType.startsWith("video/") && tools.ffprobe)
    return probeVideo(file, mediaType, display, tools.ffprobe);
  const head = readHead(file, 64 * 1024);
  const whole = mediaType.startsWith("text/") ? readFileSync(file) : head;
  if (!signatureMatches(mediaType, head, whole))
    throw new Refusal(`${display}: the contents aren't ${LABELS[mediaType]}; check the file or its extension.`);
}

/** Re-encode a large video as H.264 at most 1280 px wide, so it uploads and plays quickly. */
async function transcode(file, display, ffmpeg, temp) {
  const dir = mkdtempSync(path.join(os.tmpdir(), "review-pack-"));
  temp.push(dir);
  const out = path.join(dir, path.basename(file, path.extname(file)) + ".mp4");
  // Same input, same bytes: no metadata or timestamps, so a rerun reuses the earlier upload.
  const args = [
    "-nostdin", "-v", "error", "-y", "-i", file,
    "-map", "0:v:0", "-map", "0:a:0?",
    "-vf", "scale=w='min(1280,trunc(iw/2)*2)':h=-2",
    "-c:v", "libx264", "-preset", "medium", "-crf", "26", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "128k",
    "-movflags", "+faststart", "-map_metadata", "-1", "-fflags", "+bitexact",
    out,
  ];
  try {
    await execFileP(ffmpeg, args, { maxBuffer: 16 << 20 });
  } catch (error) {
    const reason = String(error.stderr ?? error.message).trim().split("\n").at(-1);
    throw new Refusal(`${display}: ffmpeg couldn't re-encode it (${reason}).`);
  }
  return out;
}

/**
 * Check one local file and get it ready to upload: it exists, isn't empty, matches its type and
 * fits Kernel's 50 MiB limit. A video over 25 MiB is re-encoded first when ffmpeg is available.
 */
export async function prepareFile(file, options = {}) {
  const { tools = {}, dryRun = false, temp = [], display = file, name } = options;
  const transcodeAbove = options.transcodeAbove ?? TRANSCODE_ABOVE;
  let stat;
  try {
    stat = statSync(file);
  } catch {
    throw new Refusal(`${display}: no such file.`);
  }
  if (!stat.isFile()) throw new Refusal(`${display}: not a file.`);
  const mediaType = TYPES[path.extname(file).toLowerCase()];
  if (!mediaType)
    throw new Refusal(`${display}: unsupported type; use ${Object.keys(TYPES).join(", ")}.`);
  if (stat.size === 0) throw new Refusal(`${display}: the file is empty.`);
  const video = mediaType.startsWith("video/");
  const reencode = video && stat.size > transcodeAbove && Boolean(tools.ffmpeg);
  const tooLarge = (size, hint) => {
    if (size > MAX_BYTES)
      throw new Refusal(`${display}: ${mib(size)} is over Kernel's 50 MiB limit; ${hint}.`);
  };
  if (!reencode)
    tooLarge(stat.size, video ? "install ffmpeg so it can be re-encoded, or trim it" : "compress or trim it");
  await checkContent(file, mediaType, display, tools);
  const upload = { display, name: name ?? path.basename(file) };
  if (reencode && dryRun)
    return { ...upload, path: file, mediaType: "video/mp4", size: stat.size, sha256: null, plan: `re-encoded from ${mib(stat.size)} to H.264 at most 1280 px wide at submit` };
  let source = file;
  let type = mediaType;
  if (reencode) {
    source = await transcode(file, display, tools.ffmpeg, temp);
    type = "video/mp4";
    upload.name = upload.name.replace(/\.[^.]+$/, "") + ".mp4";
    upload.plan = `re-encoded from ${mib(stat.size)}`;
    await checkContent(source, type, `${display} (re-encoded)`, tools);
  }
  const bytes = readFileSync(source);
  tooLarge(bytes.length, "trim it");
  return { ...upload, path: source, mediaType: type, size: bytes.length, bytes, sha256: sha256(bytes) };
}

/** Every string in the pack that is a GitHub image link, as its place in the pack. */
function githubImageLinks(value, where = "") {
  if (typeof value === "string") return GITHUB_IMAGE_LINK.test(value) ? [where] : [];
  if (Array.isArray(value)) return value.flatMap((v, i) => githubImageLinks(v, `${where}[${i}]`));
  if (isObject(value))
    return Object.entries(value).flatMap(([k, v]) => githubImageLinks(v, where ? `${where}.${k}` : k));
  return [];
}

/** Every place a capture goes, in Kernel's reading order, so each can be replaced in place. */
function mediaRefs(pack) {
  const refs = [];
  const list = (value) => (Array.isArray(value) ? value : []);
  const add = (holder, key, slot, where) => {
    const value = isObject(holder) || Array.isArray(holder) ? holder[key] : undefined;
    if (value !== undefined && value !== null) refs.push({ holder, key, slot, where, value });
  };
  add(pack.walkthrough, "before", "video", "reviewPack.walkthrough.before");
  add(pack.walkthrough, "after", "video", "reviewPack.walkthrough.after");
  add(pack, "explainer", "video", "reviewPack.explainer");
  list(pack.items).forEach((item, i) => {
    const at = `reviewPack.items[${i}]`;
    add(item, "file", "item", `${at}.file`);
    list(item?.views).forEach((view, j) => {
      add(view, "before", "view", `${at}.views[${j}].before`);
      add(view, "after", "view", `${at}.views[${j}].after`);
    });
    list(item?.files).forEach((_, j) => add(item.files, j, "item", `${at}.files[${j}]`));
  });
  list(pack.diagrams).forEach((diagram, i) => {
    for (const side of ["before", "after"])
      add(diagram?.[side], "file", "diagram", `reviewPack.diagrams[${i}].${side}.file`);
  });
  for (const ref of refs) {
    const { value, where } = ref;
    if (typeof value === "string") ref.local = { path: value };
    else if (isObject(value) && "path" in value) {
      const extra = Object.keys(value).filter((key) => !LOCAL_KEYS.has(key));
      if (extra.length)
        throw new Refusal(`${where}: ${extra.join(", ")} can't go beside path; use kind, caption, revision or milliseconds.`);
      ref.local = value;
    } else if (!isObject(value) || !("id" in value))
      throw new Refusal(`${where}: give a file path, {path, …} or an attachment's {id, version, kind}.`);
    if (ref.local && (typeof ref.local.path !== "string" || !ref.local.path.trim()))
      throw new Refusal(`${where}: path must be a file path.`);
    if (ref.local && /^[a-z][a-z0-9+.-]*:\/\//i.test(ref.local.path))
      throw new Refusal(`${where}: ${ref.local.path} is a web address. A capture is a file on the task: give a local path, or put a page in the item's link.`);
  }
  return refs;
}

function resolvePath(file, baseDir) {
  const expanded = file.startsWith("~/") ? path.join(os.homedir(), file.slice(2)) : file;
  return path.resolve(baseDir, expanded);
}

/** The name a file is uploaded under: its path inside the pack's folder, so before/a.png and after/a.png stay apart. */
function uploadName(abs, baseDir) {
  const relative = path.relative(baseDir, abs);
  if (!relative || relative.startsWith("..") || path.isAbsolute(relative)) return path.basename(abs);
  return relative.split(path.sep).join("-");
}

/** Check every local file and kind; returns the distinct files to upload, one per content. */
async function prepareAll(refs, baseDir, options) {
  const byPath = new Map();
  for (const ref of refs) {
    if (!ref.local) {
      const kind = ref.value.kind;
      if (typeof kind === "string" && !SLOTS[ref.slot].kinds.includes(kind))
        throw new Refusal(`${ref.where}: ${SLOTS[ref.slot].name} takes ${SLOTS[ref.slot].kinds.join(" or ")}, not ${kind}.`);
      ref.kind = kind;
      continue;
    }
    const abs = resolvePath(ref.local.path, baseDir);
    if (!byPath.has(abs))
      byPath.set(abs, await prepareFile(abs, { ...options, display: ref.local.path, name: uploadName(abs, baseDir) }));
    ref.file = byPath.get(abs);
    const kind = ref.local.kind ?? inferKind(ref.file.mediaType, ref.slot);
    if (!KINDS.includes(kind))
      throw new Refusal(`${ref.where}: kind must be ${KINDS.join(", ")}.`);
    if (!fitsKind(kind, ref.file.mediaType, ref.file.name))
      throw new Refusal(`${ref.where}: ${ref.local.path} is ${LABELS[ref.file.mediaType]}, which can't show as a ${kind}.`);
    if (!SLOTS[ref.slot].kinds.includes(kind))
      throw new Refusal(`${ref.where}: ${SLOTS[ref.slot].name} takes ${SLOTS[ref.slot].kinds.join(" or ")}, not ${LABELS[ref.file.mediaType]} (${kind}).`);
    ref.kind = kind;
  }
  // A view compares like with like: both sides share a kind.
  const views = new Map();
  for (const ref of refs.filter((r) => r.slot === "view")) {
    const other = views.get(ref.holder);
    if (other?.kind && ref.kind && other.kind !== ref.kind)
      throw new Refusal(`${ref.where.replace(/\.(before|after)$/, "")}: give both sides the same kind (${other.kind} and ${ref.kind}).`);
    views.set(ref.holder, ref);
  }
  // Two paths with the same bytes upload once.
  const distinct = new Map();
  for (const file of byPath.values()) {
    const key = file.sha256 ? `${file.sha256} ${file.mediaType}` : file.path;
    if (!distinct.has(key)) distinct.set(key, file);
  }
  for (const ref of refs.filter((r) => r.file)) {
    const key = ref.file.sha256 ? `${ref.file.sha256} ${ref.file.mediaType}` : ref.file.path;
    ref.file = distinct.get(key);
  }
  return [...distinct.values()];
}

/** Put each capture's attachment version (or a placeholder) where the pack named its file. */
function replaceRefs(refs, refOf) {
  for (const ref of refs.filter((r) => r.local)) {
    const extras = Object.fromEntries(PASS_THROUGH.filter((k) => ref.local[k] !== undefined).map((k) => [k, ref.local[k]]));
    ref.holder[ref.key] = { ...refOf(ref.file), kind: ref.kind, ...extras };
  }
}

async function loadYaml() {
  const attempts = [
    () => import("yaml"),
    () => import(pathToFileURL(createRequire(path.join(process.cwd(), "package.json")).resolve("yaml")).href),
  ];
  for (const attempt of attempts) {
    try {
      const module = await attempt();
      const parse = module.parse ?? module.default?.parse;
      if (parse) return parse;
    } catch {
      // try the next place
    }
  }
  throw new Refusal(
    "Reading YAML needs the yaml package, which Node can't find from this skill or the current directory. Write the pack as JSON with the same fields instead.",
  );
}

async function readPack(file) {
  let text;
  try {
    text = readFileSync(file, "utf8");
  } catch {
    throw new Refusal(`${file}: no such pack file.`);
  }
  let body;
  try {
    body = /\.ya?ml$/i.test(file) ? (await loadYaml())(text) : JSON.parse(text);
  } catch (error) {
    if (error instanceof Refusal) throw error;
    throw new Refusal(`${file} isn't valid ${/\.ya?ml$/i.test(file) ? "YAML" : "JSON"}: ${error.message}`);
  }
  if (!isObject(body)) throw new Refusal(`${file}: the pack must be an object.`);
  if ("summary" in body) body = { reviewPack: body };
  if (!isObject(body.reviewPack))
    throw new Refusal(`${file}: the pack needs reviewPack, or summary and items at its top level.`);
  if ("version" in body) {
    console.error("Ignoring version in the pack file: the current one is read at submit.");
    delete body.version;
  }
  return body;
}

function apiBase(env) {
  const raw = env.KERNEL_API_URL || DEFAULT_API;
  let url;
  try {
    url = new URL(raw);
  } catch {
    throw new Refusal("KERNEL_API_URL isn't a URL.");
  }
  if (url.protocol !== "https:" && !(url.protocol === "http:" && LOCAL_HOSTS.has(url.hostname)))
    throw new Refusal("KERNEL_API_URL must use HTTPS (plain HTTP only on localhost).");
  return raw.replace(/\/+$/, "");
}

function retryDelay(response, attempt) {
  const seconds = Number(response?.headers.get("retry-after"));
  if (Number.isFinite(seconds) && seconds >= 0) return Math.min(seconds, 30) * 1000;
  return 500 * 2 ** attempt + Math.random() * 250;
}

/** Agent API calls with the bearer key; mutations carry one Idempotency-Key across retries. */
function kernelClient(base, key) {
  async function call(method, route, body, what) {
    const headers = { authorization: `Bearer ${key}`, accept: "application/json" };
    if (method !== "GET") headers["idempotency-key"] = randomUUID();
    if (body !== undefined) headers["content-type"] = "application/json";
    for (let attempt = 0; ; attempt++) {
      let response;
      try {
        response = await fetch(base + route, {
          method,
          headers,
          body: body === undefined ? undefined : JSON.stringify(body),
        });
      } catch (error) {
        if (attempt < 3) {
          await sleep(retryDelay(null, attempt));
          continue;
        }
        throw new Refusal(`Couldn't reach Kernel for ${what}: ${error.cause?.code ?? error.message}.`);
      }
      if ((response.status === 429 || response.status >= 500) && attempt < 3) {
        await sleep(retryDelay(response, attempt));
        continue;
      }
      const text = await response.text();
      let payload = null;
      try {
        payload = text ? JSON.parse(text) : null;
      } catch {
        // not JSON
      }
      if (!response.ok) throw new KernelError(what, response.status, payload, text);
      return payload;
    }
  }
  return {
    get: (route, what) => call("GET", route, undefined, what),
    post: (route, body, what) => call("POST", route, body, what),
    put: (route, body, what) => call("PUT", route, body, what),
  };
}

function checkUploadUrl(value) {
  let url;
  try {
    url = new URL(value);
  } catch {
    throw new Refusal("Kernel's upload intent has no valid uploadUrl.");
  }
  if (url.protocol !== "https:" && !(url.protocol === "http:" && LOCAL_HOSTS.has(url.hostname)))
    throw new Refusal("Kernel's uploadUrl isn't HTTPS; not sending the file.");
}

/** The three-step direct upload: intent, the bytes to storage, then completion. */
async function upload(api, taskId, file) {
  const route = `/tasks/${taskId}/attachments/uploads`;
  const intent = (await api.post(route, { fileName: file.name, mediaType: file.mediaType, sizeBytes: file.size }, `the upload of ${file.display}`)).data;
  checkUploadUrl(intent.uploadUrl);
  // Storage gets only the headers Kernel signed, never the API key.
  let response;
  try {
    response = await fetch(intent.uploadUrl, { method: intent.method ?? "PUT", headers: intent.headers ?? {}, body: file.bytes });
  } catch (error) {
    throw new Refusal(`Uploading ${file.display} failed: ${error.cause?.code ?? error.message}. Run the command again.`);
  }
  if (!response.ok) {
    const detail = (await response.text()).trim().slice(0, 200);
    throw new Refusal(`Storage refused ${file.display} (HTTP ${response.status})${detail ? `: ${detail}` : ""}. Run the command again.`);
  }
  const done = (await api.post(`${route}/${intent.uploadId}/complete`, undefined, `completing the upload of ${file.display}`)).data;
  if (done.sha256 && done.sha256 !== file.sha256)
    throw new Refusal(`Kernel stored ${file.display} with a different SHA-256; run the command again.`);
  // A new attachment starts at version 1.
  return { id: done.id, version: done.versionNumber ?? 1 };
}

/** Submit with the current version; after a version conflict, reread it once and retry with a new key. */
async function submitPack(api, taskId, body) {
  for (let attempt = 0; ; attempt++) {
    const state = (await api.get(`/tasks/${taskId}/review-pack`, "reading the review pack")).data;
    try {
      return (await api.put(`/tasks/${taskId}/review-pack`, { version: state.version, ...body }, "the review pack")).data;
    } catch (error) {
      if (attempt === 0 && error instanceof KernelError && error.code === "version_conflict") {
        console.error("The review pack changed since it was read; rereading its version and retrying once.");
        continue;
      }
      throw error;
    }
  }
}

function printDryRun(target, files, refs, body) {
  const placeholders = refs.filter((r) => r.local).length;
  console.log(`Dry run for ${target}: checked ${files.length} file${files.length === 1 ? "" : "s"} for ${placeholders} capture${placeholders === 1 ? "" : "s"}; nothing was uploaded or submitted.`);
  for (const file of files) {
    const kinds = [...new Set(refs.filter((r) => r.file === file).map((r) => r.kind))].join(", ");
    const facts = [kinds.padEnd(10), file.display, file.mediaType, mib(file.size), file.sha256 ? `sha256 ${file.sha256.slice(0, 12)}` : file.plan];
    console.log("  " + facts.join("  "));
  }
  console.log("Body, with each capture as a placeholder:");
  console.log(JSON.stringify({ version: "<read at submit>", ...body }, null, 2));
}

async function submit(target, packFile, { dryRun, env }) {
  const key = env.KERNEL_AGENT_API_KEY;
  if (!dryRun && !key)
    throw new Refusal(
      "KERNEL_AGENT_API_KEY isn't set in this process. Run the command through a login shell, for example: zsh -lic 'node <kernel skill>/scripts/review-pack.mjs submit KEY pack.json'",
    );
  const packPath = path.resolve(packFile);
  const body = await readPack(packPath);
  const links = githubImageLinks(body);
  if (links.length)
    throw new Refusal(`Refused before uploading anything: ${links.join(", ")} ${links.length === 1 ? "is a GitHub image link" : "are GitHub image links"}.\n${GITHUB_IMAGE_LINK_MESSAGE}`);
  const refs = mediaRefs(body.reviewPack);
  if (refs.length > MEDIA_LIMIT)
    throw new Refusal(`The pack names ${refs.length} captures; Kernel takes at most ${MEDIA_LIMIT}.`);
  const tools = { ffprobe: findTool("ffprobe", env), ffmpeg: findTool("ffmpeg", env) };
  const temp = [];
  try {
    const baseDir = path.dirname(packPath);
    const files = await prepareAll(refs, baseDir, { tools, dryRun, temp });
    if (dryRun) {
      replaceRefs(refs, (file) => ({ id: `<${file.display}>`, version: "<current>" }));
      printDryRun(target, files, refs, body);
      return;
    }
    const api = kernelClient(apiBase(env), key);
    const read = (await api.get(`/tasks/${encodeURIComponent(target)}`, `reading task ${target}`)).data;
    const task = read.task ?? read;
    const refsByFile = new Map();
    let uploaded = 0;
    let reused = 0;
    if (files.length) {
      const existing = (await api.get(`/tasks/${task.id}/attachments`, "listing the task's attachments")).data ?? [];
      for (const file of files) {
        // The list carries each attachment's current-version SHA-256 and number. Matching bytes are
        // reused only when the stored type also fits every kind the pack asks of them. Changed
        // content becomes a new attachment rather than a new version of a same-named one, since
        // a pack's other captures must stay their attachments' current versions.
        const kinds = refs.filter((r) => r.file === file).map((r) => r.kind);
        const match = existing.find(
          (a) => a.sha256 === file.sha256 && Number.isInteger(a.versionNumber) && kinds.every((k) => fitsKind(k, a.mediaType, a.fileName)),
        );
        if (match) {
          refsByFile.set(file, { id: match.id, version: match.versionNumber });
          reused++;
        } else {
          refsByFile.set(file, await upload(api, task.id, file));
          uploaded++;
        }
      }
    }
    replaceRefs(refs, (file) => refsByFile.get(file));
    const result = await submitPack(api, task.id, body);
    const name = task.key ?? target;
    const plans = files.filter((f) => f.plan).map((f) => `${f.display} ${f.plan}`);
    console.log(`${name}: uploaded ${uploaded} file${uploaded === 1 ? "" : "s"}, reused ${reused} already on the task.${plans.length ? ` ${plans.join("; ")}.` : ""}`);
    console.log(`Review pack version ${result.version} submitted (${result.state}): ${result.url}`);
  } finally {
    for (const dir of temp) rmSync(dir, { recursive: true, force: true });
  }
}

export async function main(argv = process.argv.slice(2), env = process.env) {
  if (argv.includes("--help") || argv.includes("-h")) {
    console.log(USAGE);
    return 0;
  }
  const flags = argv.filter((arg) => arg.startsWith("--"));
  const args = argv.filter((arg) => !arg.startsWith("--"));
  if (args[0] !== "submit" || args.length !== 3 || flags.some((flag) => flag !== "--dry-run")) {
    console.error(USAGE);
    return 2;
  }
  try {
    await submit(args[1], args[2], { dryRun: flags.includes("--dry-run"), env });
    return 0;
  } catch (error) {
    console.error(error instanceof Refusal || error instanceof KernelError ? error.message : `review-pack failed: ${error.message}`);
    return 1;
  }
}

if (isEntrypoint(import.meta.url)) main().then((code) => { process.exitCode = code; });
