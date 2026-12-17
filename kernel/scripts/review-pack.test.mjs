// Runs review-pack.mjs against a fake Kernel on node:http: node --test kernel/scripts/
import test from "node:test";
import assert from "node:assert/strict";
import { execFile, execFileSync } from "node:child_process";
import { createHash, randomUUID } from "node:crypto";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { findTool, prepareFile, signatureMatches } from "./review-pack.mjs";

const SCRIPT = fileURLToPath(new URL("./review-pack.mjs", import.meta.url));
const KEY = "kernel-test-key-that-must-never-print";
const TASK = { id: "7d6f0c1e-1111-4111-8111-111111111111", key: "KRN-163" };
const SHA = "0123456789abcdef0123456789abcdef01234567";
const PNG = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const GITHUB_MESSAGE =
  "Upload this image to the task and reference it in a view. GitHub’s image links need a GitHub sign-in.";
const FFMPEG = findTool("ffmpeg");
const FFPROBE = findTool("ffprobe");

/** Kernel's kind check (packages/database/src/sprint-proof.ts). */
function fitsKind(kind, type) {
  if (kind === "video") return ["video/mp4", "video/webm"].includes(type);
  if (kind === "screenshot") return /^image\/(png|jpeg|webp|gif|avif)$/.test(type);
  if (kind === "diagram") return /^image\/(png|jpeg|webp|gif|avif|svg\+xml)$/.test(type);
  return ["text/html", "application/pdf", "text/markdown"].includes(type);
}

/** Every capture a pack names, as Kernel's reviewPackMedia lists them. */
function packMedia(pack) {
  const found = [pack.walkthrough?.before, pack.walkthrough?.after, pack.explainer];
  for (const item of pack.items) {
    found.push(item.file, ...(item.files ?? []));
    for (const view of item.views ?? []) found.push(view.before, view.after);
  }
  for (const diagram of pack.diagrams ?? []) found.push(diagram.before?.file, diagram.after?.file);
  return found.filter(Boolean);
}

/** A fake Agent API with the direct upload flow, a storage host, and the task's review pack. */
async function fakeKernel(t) {
  const state = {
    requests: [],
    attachments: [],
    uploads: new Map(),
    blobs: new Map(),
    version: 0,
    packs: [],
    putKeys: [],
    bumpBeforePut: 0,
    refuse: null,
  };
  const server = createServer(async (req, res) => {
    const chunks = [];
    for await (const chunk of req) chunks.push(chunk);
    const raw = Buffer.concat(chunks);
    const url = new URL(req.url, "http://fake");
    state.requests.push({ method: req.method, path: url.pathname, headers: req.headers });
    const send = (status, body) => {
      res.writeHead(status, { "content-type": "application/json" });
      res.end(JSON.stringify(body));
    };
    const fail = (status, code, message) => send(status, { error: { code, message, requestId: "req_test" } });

    if (url.pathname.startsWith("/blob/")) {
      const upload = state.uploads.get(url.pathname.slice("/blob/".length));
      if (req.headers.authorization) return fail(400, "leak", "The API key reached storage");
      if (!upload || req.method !== "PUT" || req.headers["content-type"] !== upload.mediaType || req.headers["x-signed"] !== "yes")
        return fail(400, "bad_put", "Unsigned or mismatched upload");
      state.blobs.set(upload.uploadId, raw);
      res.writeHead(200);
      return res.end();
    }
    if (req.headers.authorization !== `Bearer ${KEY}`) return fail(401, "unauthorized", "Missing API key");
    if (req.method !== "GET" && !req.headers["idempotency-key"])
      return fail(400, "idempotency_key_required", "Send an Idempotency-Key");
    const route = url.pathname.replace(/^\/api\/v1/, "");
    const json = () => JSON.parse(raw.toString("utf8"));
    let match;

    if (req.method === "GET" && (match = route.match(/^\/tasks\/([^/]+)$/))) {
      const ref = decodeURIComponent(match[1]);
      if (ref.toLowerCase() !== TASK.key.toLowerCase() && ref !== TASK.id) return fail(404, "not_found", "Task not found");
      return send(200, { data: { task: { ...TASK, title: "Rich evidence" }, project: null, organization: null } });
    }
    if (!route.startsWith(`/tasks/${TASK.id}/`)) return fail(404, "not_found", "Not found");
    const rest = route.slice(`/tasks/${TASK.id}`.length);

    if (req.method === "GET" && rest === "/attachments") return send(200, { data: state.attachments });
    if (req.method === "POST" && rest === "/attachments/uploads") {
      const { fileName, mediaType, sizeBytes } = json();
      const uploadId = randomUUID();
      state.uploads.set(uploadId, { uploadId, fileName, mediaType, sizeBytes });
      return send(201, {
        data: {
          uploadId,
          uploadUrl: `http://127.0.0.1:${server.address().port}/blob/${uploadId}`,
          method: "PUT",
          headers: { "content-type": mediaType, "x-signed": "yes" },
          expiresAt: new Date(Date.now() + 900_000).toISOString(),
          maximumSizeBytes: sizeBytes,
        },
      });
    }
    if (req.method === "POST" && (match = rest.match(/^\/attachments\/uploads\/([^/]+)\/complete$/))) {
      const upload = state.uploads.get(match[1]);
      const bytes = state.blobs.get(match[1]);
      if (!upload || !bytes || bytes.length !== upload.sizeBytes) return fail(409, "upload_incomplete", "Upload the bytes first");
      const attachment = {
        id: randomUUID(),
        taskId: TASK.id,
        actorId: "agent",
        fileName: upload.fileName,
        mediaType: upload.mediaType,
        sizeBytes: bytes.length,
        sha256: createHash("sha256").update(bytes).digest("hex"),
        createdAt: new Date().toISOString(),
        versionNumber: 1,
      };
      state.attachments.push(attachment);
      return send(201, { data: attachment });
    }
    const packState = () => ({
      taskId: TASK.id,
      version: state.version,
      state: state.version ? "waiting" : "none",
      submittedAt: null,
      url: `https://app.krnl.work/t/${TASK.key}/review`,
    });
    if (req.method === "GET" && rest === "/review-pack") return send(200, { data: packState() });
    if (req.method === "PUT" && rest === "/review-pack") {
      state.putKeys.push(req.headers["idempotency-key"]);
      if (state.bumpBeforePut > 0) {
        state.bumpBeforePut--;
        state.version++;
      }
      const body = json();
      if (body.version !== state.version) return fail(409, "version_conflict", "This record changed since it was loaded");
      if (state.refuse) return fail(409, "proof_conflict", state.refuse);
      if (/https?:\/\/(?:github\.com\/user-attachments\/|private-user-images\.githubusercontent\.com\/)/i.test(JSON.stringify(body)))
        return fail(409, "proof_conflict", GITHUB_MESSAGE);
      const current = (ref) => state.attachments.find((a) => a.id === ref.id && a.versionNumber === ref.version && fitsKind(ref.kind, a.mediaType));
      if (!packMedia(body.reviewPack).every(current))
        return fail(409, "proof_conflict", "Use the current version of a file on this task, of a type its kind allows.");
      state.version++;
      state.packs.push(body);
      return send(200, { data: { ...packState(), state: "waiting" } });
    }
    return fail(404, "not_found", `No route for ${req.method} ${url.pathname}`);
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => new Promise((resolve) => server.close(resolve)));
  state.api = `http://127.0.0.1:${server.address().port}/api/v1`;
  state.count = (method, pattern) => state.requests.filter((r) => r.method === method && pattern.test(r.path)).length;
  return state;
}

function workdir(t) {
  const dir = mkdtempSync(path.join(os.tmpdir(), "review-pack-test-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  return dir;
}

/** A small real MP4 when ffmpeg exists; otherwise a container signature, checked without ffprobe. */
function writeVideo(file) {
  if (FFMPEG) {
    execFileSync(FFMPEG, ["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=5", "-t", "1", "-pix_fmt", "yuv420p", file]);
    return {};
  }
  writeFileSync(file, Buffer.concat([Buffer.from([0, 0, 0, 24]), Buffer.from("ftypisom\0\0\x02\0isomiso2"), Buffer.alloc(64)]));
  const dirs = (process.env.PATH ?? "").split(path.delimiter).filter((dir) => !FFPROBE || path.dirname(FFPROBE) !== dir);
  return { PATH: dirs.join(path.delimiter) };
}

/** A pack with every kind of capture, naming one screenshot twice. */
function writeFixtures(dir) {
  mkdirSync(path.join(dir, "shots"), { recursive: true });
  writeFileSync(path.join(dir, "shots", "desktop-before.png"), Buffer.concat([PNG, Buffer.from("desktop before")]));
  writeFileSync(path.join(dir, "shots", "desktop-after.png"), Buffer.concat([PNG, Buffer.from("desktop after")]));
  writeFileSync(path.join(dir, "flow.svg"), '<?xml version="1.0"?>\n<svg xmlns="http://www.w3.org/2000/svg"></svg>\n');
  writeFileSync(path.join(dir, "report.html"), "<!doctype html><title>Audit</title><p>Findings</p>\n");
  const env = writeVideo(path.join(dir, "walkthrough.mp4"));
  const pack = {
    revision: SHA,
    reviewPack: {
      summary: "Asked: show captures in the pack.\n\nDone: the pack shows them.",
      items: [
        {
          title: "Settings page",
          look: "The header keeps its height on a phone.",
          steps: { where: "Settings", actions: ["Open Settings", "Narrow the window"] },
          views: [
            {
              label: "Desktop · 1440",
              before: { path: "shots/desktop-before.png", revision: SHA, caption: "Base" },
              after: "shots/desktop-after.png",
            },
          ],
          files: ["shots/desktop-after.png", { path: "report.html" }],
          verification: { result: "passed", how: "Drove it in Chrome at 1440 px." },
        },
      ],
      questions: [],
      walkthrough: { after: "walkthrough.mp4", chapters: [{ milliseconds: 0, title: "Settings", item: 0 }] },
      diagrams: [{ title: "Flow", before: { mermaid: "flowchart LR\n  a:::retired --> b" }, after: { file: "flow.svg" } }],
    },
    pullRequests: ["https://github.com/SuperCorks/kernel/pull/1"],
  };
  const file = path.join(dir, "pack.json");
  writeFileSync(file, JSON.stringify(pack, null, 2));
  return { file, env };
}

function run(args, env = {}) {
  return new Promise((resolve) => {
    const base = { PATH: process.env.PATH, HOME: process.env.HOME };
    execFile(process.execPath, [SCRIPT, ...args], { env: { ...base, ...env } }, (error, stdout, stderr) =>
      resolve({ code: error ? error.code : 0, stdout, stderr }),
    );
  });
}

const submitEnv = (kernel, extra = {}) => ({ KERNEL_AGENT_API_KEY: KEY, KERNEL_API_URL: kernel.api, ...extra });
const assertNoKey = (result) => assert.ok(!(result.stdout + result.stderr).includes(KEY), "the API key was printed");

test("uploads each new file once and submits the pack with attachment versions", async (t) => {
  const kernel = await fakeKernel(t);
  const { file, env } = writeFixtures(workdir(t));
  const result = await run(["submit", "krn-163", file], submitEnv(kernel, env));
  assert.equal(result.code, 0, result.stderr);
  assertNoKey(result);
  assert.match(result.stdout, /KRN-163: uploaded 5 files, reused 0 already on the task\./);
  assert.match(result.stdout, /Review pack version 1 submitted \(waiting\): https:\/\/app\.krnl\.work\/t\/KRN-163\/review/);
  assert.equal(kernel.count("POST", /\/attachments\/uploads$/), 5);
  assert.equal(kernel.count("PUT", /^\/blob\//), 5);
  assert.equal(kernel.count("POST", /\/complete$/), 5);

  const [sent] = kernel.packs;
  assert.equal(sent.version, 0);
  assert.equal(sent.revision, SHA);
  const [item] = sent.reviewPack.items;
  const byName = Object.fromEntries(kernel.attachments.map((a) => [a.fileName, a]));
  assert.deepEqual(Object.keys(byName).sort(), ["flow.svg", "report.html", "shots-desktop-after.png", "shots-desktop-before.png", "walkthrough.mp4"]);
  assert.deepEqual(item.views[0].before, { id: byName["shots-desktop-before.png"].id, version: 1, kind: "screenshot", revision: SHA, caption: "Base" });
  assert.deepEqual(item.views[0].after, { id: byName["shots-desktop-after.png"].id, version: 1, kind: "screenshot" });
  assert.deepEqual(item.files[0], item.views[0].after);
  assert.deepEqual(item.files[1], { id: byName["report.html"].id, version: 1, kind: "document" });
  assert.deepEqual(sent.reviewPack.walkthrough.after, { id: byName["walkthrough.mp4"].id, version: 1, kind: "video" });
  assert.deepEqual(sent.reviewPack.diagrams[0].after, { file: { id: byName["flow.svg"].id, version: 1, kind: "diagram" } });
  assert.deepEqual(sent.reviewPack.diagrams[0].before, { mermaid: "flowchart LR\n  a:::retired --> b" });
  assert.equal(byName["report.html"].mediaType, "text/html");
});

test("a second run reuses every attachment with the same SHA-256 and uploads nothing", async (t) => {
  const kernel = await fakeKernel(t);
  const { file, env } = writeFixtures(workdir(t));
  assert.equal((await run(["submit", TASK.key, file], submitEnv(kernel, env))).code, 0);
  const second = await run(["submit", TASK.key, file], submitEnv(kernel, env));
  assert.equal(second.code, 0, second.stderr);
  assert.match(second.stdout, /uploaded 0 files, reused 5 already on the task/);
  assert.match(second.stdout, /Review pack version 2 submitted/);
  assert.equal(kernel.count("POST", /\/attachments\/uploads$/), 5);
  assert.equal(kernel.attachments.length, 5);
  assert.deepEqual(kernel.packs[1].reviewPack, kernel.packs[0].reviewPack);
  assert.equal(kernel.packs[1].version, 1);
});

test("rereads the version once after a version conflict and retries with a new key", async (t) => {
  const kernel = await fakeKernel(t);
  const { file, env } = writeFixtures(workdir(t));
  kernel.bumpBeforePut = 1;
  const result = await run(["submit", TASK.id, file], submitEnv(kernel, env));
  assert.equal(result.code, 0, result.stderr);
  assert.match(result.stderr, /rereading its version and retrying once/);
  assert.equal(kernel.putKeys.length, 2);
  assert.notEqual(kernel.putKeys[0], kernel.putKeys[1]);
  assert.equal(kernel.count("GET", /\/review-pack$/), 2);
  assert.equal(kernel.packs[0].version, 1);
  assert.match(result.stdout, /Review pack version 2 submitted/);
});

test("a second version conflict is reported, not retried again", async (t) => {
  const kernel = await fakeKernel(t);
  const { file, env } = writeFixtures(workdir(t));
  kernel.bumpBeforePut = 2;
  const result = await run(["submit", TASK.key, file], submitEnv(kernel, env));
  assert.equal(result.code, 1);
  assert.match(result.stderr, /Kernel refused the review pack \(HTTP 409 version_conflict\): This record changed since it was loaded/);
  assert.equal(kernel.putKeys.length, 2);
});

test("prints Kernel's refusal and exits non-zero", async (t) => {
  const kernel = await fakeKernel(t);
  const { file, env } = writeFixtures(workdir(t));
  kernel.refuse = "Redact sensitive values before submitting the review pack.";
  const result = await run(["submit", TASK.key, file], submitEnv(kernel, env));
  assert.equal(result.code, 1);
  assertNoKey(result);
  assert.match(result.stderr, /HTTP 409 proof_conflict\): Redact sensitive values before submitting the review pack\. \(request req_test\)/);
  assert.equal(kernel.putKeys.length, 1);
});

test("refuses GitHub image links anywhere in the pack before any request", async (t) => {
  const kernel = await fakeKernel(t);
  const dir = workdir(t);
  const file = path.join(dir, "pack.json");
  writeFileSync(file, JSON.stringify({
    summary: "Asked: a.\n\nDone: b.",
    items: [{ title: "Header", look: "![shot](https://github.com/user-attachments/assets/1234)" }],
    questions: [],
  }));
  const result = await run(["submit", TASK.key, file], submitEnv(kernel));
  assert.equal(result.code, 1);
  assert.match(result.stderr, /reviewPack\.items\[0\]\.look is a GitHub image link/);
  assert.ok(result.stderr.includes(GITHUB_MESSAGE));
  assert.equal(kernel.requests.length, 0);
});

test("a dry run checks every file and prints placeholders without a key or any request", async (t) => {
  const kernel = await fakeKernel(t);
  const { file, env } = writeFixtures(workdir(t));
  const result = await run(["submit", TASK.key, file, "--dry-run"], { KERNEL_API_URL: kernel.api, ...env });
  assert.equal(result.code, 0, result.stderr);
  assert.equal(kernel.requests.length, 0);
  assert.match(result.stdout, /checked 5 files for 6 captures; nothing was uploaded or submitted/);
  const body = JSON.parse(result.stdout.slice(result.stdout.indexOf("{")));
  assert.equal(body.version, "<read at submit>");
  assert.deepEqual(body.reviewPack.items[0].views[0].after, { id: "<shots/desktop-after.png>", version: "<current>", kind: "screenshot" });
  assert.deepEqual(body.reviewPack.diagrams[0].after.file, { id: "<flow.svg>", version: "<current>", kind: "diagram" });
});

test("refuses a file whose bytes don't match its type, a missing file and a mixed view, before any request", async (t) => {
  const kernel = await fakeKernel(t);
  const dir = workdir(t);
  writeFileSync(path.join(dir, "fake.png"), "not an image");
  writeFileSync(path.join(dir, "real.png"), Buffer.concat([PNG, Buffer.from("x")]));
  writeFileSync(path.join(dir, "flow.svg"), "<svg xmlns='http://www.w3.org/2000/svg'/>");
  const write = (items) => {
    const file = path.join(dir, `pack-${randomUUID()}.json`);
    writeFileSync(file, JSON.stringify({ summary: "Asked: a.\n\nDone: b.", items, questions: [] }));
    return file;
  };
  const cases = [
    [[{ title: "A", look: "B", file: "fake.png" }], /fake\.png: the contents aren't a PNG/],
    [[{ title: "A", look: "B", file: "gone.png" }], /gone\.png: no such file/],
    [[{ title: "A", look: "B", views: [{ label: "Phone · 390", before: "real.png", after: "flow.svg" }] }], /views\[0\]: give both sides the same kind \(screenshot and diagram\)/],
    [[{ title: "A", look: "B", views: [{ label: "Doc", after: { path: "real.png", kind: "document" } }] }], /a PNG, which can't show as a document/],
  ];
  for (const [items, message] of cases) {
    const result = await run(["submit", TASK.key, write(items)], submitEnv(kernel));
    assert.equal(result.code, 1);
    assert.match(result.stderr, message);
  }
  assert.equal(kernel.requests.length, 0);
});

test("asks for a login shell when the key is missing", async (t) => {
  const kernel = await fakeKernel(t);
  const { file } = writeFixtures(workdir(t));
  const result = await run(["submit", TASK.key, file], { KERNEL_API_URL: kernel.api });
  assert.equal(result.code, 1);
  assert.match(result.stderr, /KERNEL_AGENT_API_KEY isn't set.*zsh -lic/);
  assert.equal(kernel.requests.length, 0);
});

test("reads YAML when the yaml package resolves, and otherwise asks for JSON", async (t) => {
  const dir = workdir(t);
  writeFileSync(path.join(dir, "a.png"), Buffer.concat([PNG, Buffer.from("a")]));
  const file = path.join(dir, "pack.yaml");
  writeFileSync(file, 'summary: "Asked: a.\\n\\nDone: b."\nitems:\n  - title: A\n    look: B\n    file: a.png\nquestions: []\n');
  const result = await run(["submit", TASK.key, file, "--dry-run"]);
  let yaml = true;
  try {
    await import("yaml");
  } catch {
    yaml = false;
  }
  if (yaml) {
    assert.equal(result.code, 0, result.stderr);
    assert.match(result.stdout, /"id": "<a\.png>"/);
  } else {
    assert.equal(result.code, 1);
    assert.match(result.stderr, /Write the pack as JSON/);
  }
});

test("signatures match their types", () => {
  const text = (value) => Buffer.from(value);
  assert.ok(signatureMatches("image/png", Buffer.concat([PNG, text("x")])));
  assert.ok(signatureMatches("image/jpeg", Buffer.from([0xff, 0xd8, 0xff, 0xe0])));
  assert.ok(signatureMatches("image/gif", text("GIF89a....")));
  assert.ok(signatureMatches("image/webp", text("RIFF\0\0\0\0WEBPVP8 ")));
  const avif = Buffer.concat([Buffer.from([0, 0, 0, 28]), text("ftypavif\0\0\0\0avifmif1miaf")]);
  assert.ok(signatureMatches("image/avif", avif));
  assert.ok(!signatureMatches("video/mp4", avif));
  assert.ok(signatureMatches("video/webm", Buffer.from([0x1a, 0x45, 0xdf, 0xa3, 0x01])));
  assert.ok(signatureMatches("image/svg+xml", text("\uFEFF  <svg viewBox='0 0 1 1'></svg>")));
  assert.ok(!signatureMatches("image/svg+xml", text("<html><svg></svg></html>")));
  assert.ok(signatureMatches("application/pdf", text("%PDF-1.7")));
  assert.ok(signatureMatches("text/markdown", text("# Report\n")));
  assert.ok(!signatureMatches("text/markdown", Buffer.from([0x23, 0x00, 0xff])));
  assert.ok(signatureMatches("text/html", text("<!doctype html><p>x")));
  assert.ok(!signatureMatches("image/png", text("not a png")));
});

test("re-encodes a large video to H.264 at most 1280 px wide, the same bytes each time", { skip: !(FFMPEG && FFPROBE) && "needs ffmpeg and ffprobe" }, async (t) => {
  const dir = workdir(t);
  const source = path.join(dir, "screen.webm");
  execFileSync(FFMPEG, ["-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=1921x1081:rate=5", "-t", "1", "-c:v", "libvpx-vp9", source]);
  const temp = [];
  t.after(() => temp.forEach((tmp) => rmSync(tmp, { recursive: true, force: true })));
  const options = { tools: { ffmpeg: FFMPEG, ffprobe: FFPROBE }, temp, transcodeAbove: 1, display: "screen.webm" };
  const first = await prepareFile(source, options);
  const second = await prepareFile(source, options);
  assert.equal(first.mediaType, "video/mp4");
  assert.equal(first.name, "screen.mp4");
  assert.equal(first.sha256, second.sha256);
  const probe = execFileSync(FFPROBE, ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,width", "-of", "csv=p=0", first.path]);
  assert.equal(probe.toString().trim(), "h264,1280");
});
