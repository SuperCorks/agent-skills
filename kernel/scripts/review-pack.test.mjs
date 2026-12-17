// Runs review-pack.mjs against a fake Kernel on node:http: node --test kernel/scripts/
import test from "node:test";
import assert from "node:assert/strict";
import { execFile, execFileSync } from "node:child_process";
import { createHash, randomUUID } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { attachmentName, distinctNames, findTool, fitsKind as scriptFitsKind, hasGithubImageLink, prepareFile, retryDelay, signatureMatches } from "./review-pack.mjs";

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
    afterList: null,
    bumpOnComplete: 0,
    organization: { id: "0b5c1d2e-2222-4222-8222-222222222222", name: "SuperCorks" },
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
      return send(200, { data: { task: { ...TASK, title: "Rich evidence" }, project: null, organization: state.organization } });
    }
    if (!route.startsWith(`/tasks/${TASK.id}/`)) return fail(404, "not_found", "Not found");
    const rest = route.slice(`/tasks/${TASK.id}`.length);

    if (req.method === "GET" && rest === "/attachments") {
      const data = structuredClone(state.attachments);
      state.afterList?.();
      return send(200, { data });
    }
    const version = rest.match(/^\/attachments\/([^/]+)\/versions\/uploads$/);
    if (req.method === "POST" && (rest === "/attachments/uploads" || version)) {
      const attachmentId = version?.[1];
      if (attachmentId && !state.attachments.some((a) => a.id === attachmentId)) return fail(404, "not_found", "Attachment not found");
      const { fileName, mediaType, sizeBytes } = json();
      const uploadId = randomUUID();
      state.uploads.set(uploadId, { uploadId, fileName, mediaType, sizeBytes, attachmentId });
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
      const digest = createHash("sha256").update(bytes).digest("hex");
      if (state.bumpOnComplete > 0) {
        state.bumpOnComplete--;
        state.version++;
      }
      if (upload.attachmentId) {
        const attachment = state.attachments.find((a) => a.id === upload.attachmentId);
        Object.assign(attachment, { fileName: upload.fileName, mediaType: upload.mediaType, sizeBytes: bytes.length, sha256: digest, versionNumber: attachment.versionNumber + 1 });
        return send(201, { data: attachment });
      }
      const attachment = {
        id: randomUUID(),
        taskId: TASK.id,
        actorId: "agent",
        fileName: upload.fileName,
        mediaType: upload.mediaType,
        sizeBytes: bytes.length,
        sha256: digest,
        createdAt: new Date().toISOString(),
        versionNumber: 1,
        activePublicLinkCount: 0,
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
  assert.match(result.stdout, /KRN-163: uploaded 5 new files, reused 0 already on the task\./);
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
  assert.match(second.stdout, /uploaded 0 new files, reused 5 already on the task/);
  assert.match(second.stdout, /Review pack version 2 submitted/);
  assert.equal(kernel.count("POST", /\/attachments\/uploads$/), 5);
  assert.equal(kernel.attachments.length, 5);
  assert.deepEqual(kernel.packs[1].reviewPack, kernel.packs[0].reviewPack);
  assert.equal(kernel.packs[1].version, 1);
});

test("changed content under an attachment's name becomes its new version", async (t) => {
  const kernel = await fakeKernel(t);
  const dir = workdir(t);
  const { file, env } = writeFixtures(dir);
  assert.equal((await run(["submit", TASK.key, file], submitEnv(kernel, env))).code, 0);
  writeFileSync(path.join(dir, "report.html"), "<!doctype html><title>Audit</title><p>Fixed findings</p>\n");
  const second = await run(["submit", TASK.key, file], submitEnv(kernel, env));
  assert.equal(second.code, 0, second.stderr);
  assert.match(second.stdout, /uploaded 0 new files, 1 new version \(report\.html is now version 2\), reused 4 already on the task/);
  assert.equal(kernel.attachments.length, 5);
  assert.equal(kernel.count("POST", /\/versions\/uploads$/), 1);
  const report = kernel.attachments.find((a) => a.fileName === "report.html");
  assert.deepEqual(kernel.packs[1].reviewPack.items[0].files[1], { id: report.id, version: 2, kind: "document" });
  const record = JSON.parse(readFileSync(path.join(dir, "pack.uploads.json"), "utf8"));
  assert.equal(record.task, TASK.id);
  assert.equal(record.attachments["report.html"], report.id);
});

test("never versions a same-named file this pack didn't upload", async (t) => {
  const kernel = await fakeKernel(t);
  const dir = workdir(t);
  const { file, env } = writeFixtures(dir);
  const theirs = { id: randomUUID(), taskId: TASK.id, fileName: "report.html", mediaType: "text/html", sha256: "f".repeat(64), versionNumber: 1, activePublicLinkCount: 0 };
  kernel.attachments.push(theirs);
  const first = await run(["submit", TASK.key, file], submitEnv(kernel, env));
  assert.equal(first.code, 0, first.stderr);
  assert.match(first.stdout, /uploaded 5 new files, reused 0/);
  writeFileSync(path.join(dir, "report.html"), "<!doctype html><title>Audit</title><p>Fixed</p>\n");
  const second = await run(["submit", TASK.key, file], submitEnv(kernel, env));
  assert.equal(second.code, 0, second.stderr);
  assert.match(second.stdout, /1 new version \(report\.html is now version 2\)/);
  assert.equal(theirs.versionNumber, 1);
  const ours = kernel.attachments.filter((a) => a.fileName === "report.html" && a.id !== theirs.id);
  assert.equal(ours.length, 1);
  assert.equal(ours[0].versionNumber, 2);
});

test("a file named like an attachment the pack still shows becomes a new attachment", async (t) => {
  const kernel = await fakeKernel(t);
  const dir = workdir(t);
  const { file, env } = writeFixtures(dir);
  assert.equal((await run(["submit", TASK.key, file], submitEnv(kernel, env))).code, 0);
  const old = kernel.attachments.find((a) => a.fileName === "report.html");
  const pack = JSON.parse(JSON.stringify(kernel.packs[0]));
  delete pack.version;
  writeFileSync(path.join(dir, "report.html"), "<!doctype html><title>Audit</title><p>Second report</p>\n");
  pack.reviewPack.items[0].files = [{ id: old.id, version: 1, kind: "document" }, "report.html"];
  writeFileSync(file, JSON.stringify(pack));
  const second = await run(["submit", TASK.key, file], submitEnv(kernel, env));
  assert.equal(second.code, 0, second.stderr);
  assert.match(second.stdout, /uploaded 1 new file, reused 0 already on the task/);
  assert.equal(kernel.count("POST", /\/versions\/uploads$/), 0);
  assert.equal(old.versionNumber, 1);
  assert.equal(kernel.attachments.length, 6);
});

test("stops on a version conflict instead of replacing the other change", async (t) => {
  const kernel = await fakeKernel(t);
  const { file, env } = writeFixtures(workdir(t));
  kernel.bumpBeforePut = 1;
  const result = await run(["submit", TASK.id, file], submitEnv(kernel, env));
  assert.equal(result.code, 1);
  assert.match(result.stderr, /The review pack changed while this ran.*run the command again; uploaded files are reused/);
  assert.equal(kernel.putKeys.length, 1);
  assert.equal(kernel.packs.length, 0);
});

test("stops when the pack changes while files upload", async (t) => {
  const kernel = await fakeKernel(t);
  const { file, env } = writeFixtures(workdir(t));
  kernel.bumpOnComplete = 1;
  const result = await run(["submit", TASK.key, file], submitEnv(kernel, env));
  assert.equal(result.code, 1);
  assert.match(result.stderr, /The review pack changed while this ran/);
  assert.equal(kernel.count("GET", /\/review-pack$/), 1);
  assert.equal(kernel.packs.length, 0);
});

test("keeps a publicly linked file as it is and uploads the change beside it", async (t) => {
  const kernel = await fakeKernel(t);
  const dir = workdir(t);
  const { file, env } = writeFixtures(dir);
  assert.equal((await run(["submit", TASK.key, file], submitEnv(kernel, env))).code, 0);
  const shared = kernel.attachments.find((a) => a.fileName === "report.html");
  shared.activePublicLinkCount = 1;
  writeFileSync(path.join(dir, "report.html"), "<!doctype html><title>Audit</title><p>Changed</p>\n");
  const second = await run(["submit", TASK.key, file], submitEnv(kernel, env));
  assert.equal(second.code, 0, second.stderr);
  assert.match(second.stdout, /uploaded 1 new file, reused 4 already on the task/);
  assert.equal(kernel.count("POST", /\/versions\/uploads$/), 0);
  assert.equal(shared.versionNumber, 1);
});

test("a capture reused by its bytes keeps its version when another file has its name", async (t) => {
  const kernel = await fakeKernel(t);
  const dir = workdir(t);
  const one = Buffer.concat([PNG, Buffer.from("one")]);
  writeFileSync(path.join(dir, "a.png"), one);
  const file = path.join(dir, "pack.json");
  const write = (files) => writeFileSync(file, JSON.stringify({ summary: "Asked: a.\n\nDone: b.", items: [{ title: "A", look: "B", files }], questions: [] }));
  write(["a.png"]);
  assert.equal((await run(["submit", TASK.key, file], submitEnv(kernel))).code, 0);
  const [first] = kernel.attachments;
  writeFileSync(path.join(dir, "b.png"), one);
  writeFileSync(path.join(dir, "a.png"), Buffer.concat([PNG, Buffer.from("two")]));
  write(["b.png", "a.png"]);
  const second = await run(["submit", TASK.key, file], submitEnv(kernel));
  assert.equal(second.code, 0, second.stderr);
  assert.match(second.stdout, /uploaded 1 new file, reused 1 already on the task/);
  assert.equal(first.versionNumber, 1);
  assert.deepEqual(kernel.packs[1].reviewPack.items[0].files[0], { id: first.id, version: 1, kind: "screenshot" });
});

test("refuses a file changed after it was checked", async (t) => {
  const kernel = await fakeKernel(t);
  const dir = workdir(t);
  const { file, env } = writeFixtures(dir);
  kernel.afterList = () => writeFileSync(path.join(dir, "flow.svg"), "<svg xmlns='http://www.w3.org/2000/svg'><g/></svg>");
  const result = await run(["submit", TASK.key, file], submitEnv(kernel, env));
  assert.equal(result.code, 1);
  assert.match(result.stderr, /flow\.svg changed since it was checked; run the command again/);
  assert.equal(kernel.packs.length, 0);
});

test("refuses an attachment the pack names at an old version or from elsewhere, before uploading", async (t) => {
  const kernel = await fakeKernel(t);
  const dir = workdir(t);
  writeFileSync(path.join(dir, "a.png"), Buffer.concat([PNG, Buffer.from("a")]));
  const id = randomUUID();
  kernel.attachments.push({ id, taskId: TASK.id, fileName: "old.png", mediaType: "image/png", sha256: "0".repeat(64), versionNumber: 2, activePublicLinkCount: 0 });
  const file = path.join(dir, "pack.json");
  const cases = [
    [{ id, version: 1, kind: "screenshot" }, /old\.png is at version 2 now, not 1; nothing was uploaded/],
    [{ id: randomUUID(), version: 1, kind: "screenshot" }, /isn't on KRN-163; nothing was uploaded/],
    [{ id, version: 2, kind: "video" }, /old\.png \(image\/png\) can't show as a video/],
  ];
  for (const [ref, message] of cases) {
    writeFileSync(file, JSON.stringify({ summary: "Asked: a.\n\nDone: b.", items: [{ title: "A", look: "B", files: ["a.png", ref] }], questions: [] }));
    const result = await run(["submit", TASK.key, file], submitEnv(kernel));
    assert.equal(result.code, 1);
    assert.match(result.stderr, message);
  }
  assert.equal(kernel.count("POST", /\/uploads$/), 0);
});

test("refuses a task outside an organization before uploading", async (t) => {
  const kernel = await fakeKernel(t);
  const { file, env } = writeFixtures(workdir(t));
  kernel.organization = null;
  const result = await run(["submit", TASK.key, file], submitEnv(kernel, env));
  assert.equal(result.code, 1);
  assert.match(result.stderr, /Add KRN-163 to an organization before submitting its review pack; nothing was uploaded/);
  assert.equal(kernel.count("POST", /\/uploads$/), 0);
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
  writeFileSync(path.join(dir, "report.html"), "<!doctype html><p>x</p>");
  symlinkSync(path.join(dir, "real.png"), path.join(dir, "link.png"));
  const cases = [
    [[{ title: "A", look: "B", file: "fake.png" }], /fake\.png: the contents aren't a PNG/],
    [[{ title: "A", look: "B", file: { path: "real.png", milliseconds: -1 } }], /items\[0\]\.file: milliseconds must be a whole number from 0/],
    [[{ title: "A", look: "B", files: [{ path: "real.png", revision: "abc1234" }] }], /revision must be a full 40-character commit hash/],
    [[{ title: "A", look: "B", files: [{ path: "real.png", caption: "   " }] }], /caption must be text of 1 to 300 characters/],
    [[{ title: "A", look: "B", file: { path: "real.png", caption: "Base" } }], /items\[0\]\.file: an item's file takes milliseconds at most, not caption; .*views or files/],
    [[{ title: "A", look: "B", file: "report.html" }], /items\[0\]\.file: an item's file takes screenshot or video, not an HTML file \(document\)/],
    [[{ title: "A", look: "B", files: [{ id: "4c1d", kind: "screenshot" }] }], /files\[0\]: an attachment ref needs its id, its version/],
    [[{ title: "A", look: "B", files: [{ path: "real.png", label: "x" }] }], /files\[0\]: label can't go here/],
    [[{ title: "A", look: "B", file: "link.png" }], /link\.png: is a symbolic link/],
    [[{ title: "A", look: "B", file: "gone.png" }], /gone\.png: no such file/],
    [[{ title: "A", look: "B", views: [{ label: "Phone · 390", before: "real.png", after: "flow.svg" }] }], /views\[0\]: give both sides the same kind \(screenshot and diagram\)/],
    [[{ title: "A", look: "B", views: [{ label: "Doc", after: { path: "real.png", kind: "document" } }] }], /a PNG, which can't show as a document/],
  ];
  for (const [items, message] of cases) {
    const result = await run(["submit", TASK.key, write(items)], submitEnv(kernel));
    assert.equal(result.code, 1, `expected a refusal matching ${message}`);
    assert.match(result.stderr, message);
  }
  const bare = path.join(dir, "bare.json");
  for (const side of ["flow.svg", { file: "flow.svg", mermaid: "flowchart LR\n a --> b" }, { mermaid: " " }]) {
    writeFileSync(bare, JSON.stringify({ summary: "Asked: a.\n\nDone: b.", items: [{ title: "A", look: "B" }], questions: [], diagrams: [{ title: "Flow", after: side }] }));
    const result = await run(["submit", TASK.key, bare], submitEnv(kernel));
    assert.equal(result.code, 1);
    assert.match(result.stderr, /diagrams\[0\]\.after(\.mermaid)?: give /);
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

test("asks for JSON when given a YAML pack", async (t) => {
  const dir = workdir(t);
  const file = path.join(dir, "pack.yaml");
  writeFileSync(file, "summary: x\n");
  const result = await run(["submit", TASK.key, file, "--dry-run"]);
  assert.equal(result.code, 1);
  assert.match(result.stderr, /the pack must be JSON\. Write it as JSON with the same fields instead/);
});

test("files that share a name take their folders until the names differ", async (t) => {
  const named = distinctNames([
    { name: "settings.png", origin: "/w/base/shots/settings.png" },
    { name: "settings.png", origin: "/w/feature/shots/settings.png" },
    { name: "other.png", origin: "/w/feature/shots/other.png" },
  ]);
  assert.deepEqual(named.map((f) => f.name), ["base-shots-settings.png", "feature-shots-settings.png", "other.png"]);
  const long = "d".repeat(300);
  const cut = distinctNames([
    { name: attachmentName(long + "1.png"), origin: `/w/x/${long}1.png` },
    { name: attachmentName(long + "2.png"), origin: `/w/x/${long}2.png` },
  ]);
  assert.ok(cut.every((f) => f.shared && f.name.length <= 255));

  const root = workdir(t);
  for (const tree of ["base", "feature"]) {
    mkdirSync(path.join(root, tree, "shots"), { recursive: true });
    writeFileSync(path.join(root, tree, "shots", "settings.png"), Buffer.concat([PNG, Buffer.from(tree)]));
  }
  mkdirSync(path.join(root, "pack"));
  const file = path.join(root, "pack", "pack.json");
  writeFileSync(file, JSON.stringify({ summary: "Asked: a.\n\nDone: b.", items: [{ title: "A", look: "B", views: [{ label: "Desktop", before: "../base/shots/settings.png", after: "../feature/shots/settings.png" }] }], questions: [] }));
  const kernel = await fakeKernel(t);
  const result = await run(["submit", TASK.key, file], submitEnv(kernel));
  assert.equal(result.code, 0, result.stderr);
  assert.deepEqual(kernel.attachments.map((a) => a.fileName).sort(), ["base-shots-settings.png", "feature-shots-settings.png"]);
  assert.ok(existsSync(path.join(root, "pack", "pack.uploads.json")));
});

test("names files the way Kernel stores them", () => {
  assert.equal(attachmentName("e\u0301t\u00e9.png"), "\u00e9t\u00e9.png");
  assert.equal(attachmentName("  a\u202eb\u0007.png "), "ab.png");
  assert.equal(attachmentName("dir\\shot.png"), "shot.png");
  assert.equal(attachmentName(".."), "attachment");
  const long = attachmentName("x".repeat(300) + ".png");
  assert.equal(long.length, 255);
  assert.ok(long.endsWith("x.png"));
});

test("finds GitHub image links the way Kernel does", () => {
  for (const link of [
    "https://github.com/user-attachments/assets/1234",
    "//github.com/user-attachments/x",
    "https://www.github.com/user-attachments/x",
    "https://github.com:443/./user-attachments/x",
    "https://github.com/%75ser-attachments/x",
    "HTTPS://GITHUB.COM/USER-ATTACHMENTS/X",
    "https://private-user-images.githubusercontent.com/1/2.png?jwt=x",
  ])
    assert.ok(hasGithubImageLink(`see ${link}`), link);
  for (const text of ["https://github.com/SuperCorks/kernel/pull/1", "https://example.com/user-attachments/x", "user-attachments"])
    assert.ok(!hasGithubImageLink(text), text);
});

test("kinds fit types as Kernel's reviewMediaFits decides", () => {
  const cases = [
    ["document", "text/plain", "notes.md", true],
    ["document", "text/plain", "notes.txt", false],
    ["document", "application/octet-stream", "report.html", true],
    ["document", "application/xhtml+xml", "page", true],
    ["diagram", "application/octet-stream", "flow.svg", true],
    ["diagram", "image/svg+xml", "flow", true],
    ["screenshot", "image/svg+xml", "flow.svg", false],
    ["screenshot", "image/png; x=y", "a.png", false],
    ["screenshot", "image/png", "a", true],
    ["video", "binary/octet-stream", "clip.m4v", true],
    ["video", "video/ogg", "clip", true],
    ["video", "application/octet-stream", "clip.mov", false],
  ];
  for (const [kind, type, name, fits] of cases) assert.equal(scriptFitsKind(kind, type, name), fits, `${kind} ${type} ${name}`);
});

test("waits as Retry-After says up to a minute, and otherwise backs off with jitter", () => {
  const response = (value) => ({ headers: new Headers(value === undefined ? {} : { "retry-after": value }) });
  assert.equal(retryDelay(response("2"), 0), 2000);
  assert.equal(retryDelay(response("60"), 0), 60000);
  assert.equal(retryDelay(response("61"), 0), null);
  for (const value of [undefined, "", "soon", "Wed, 21 Oct 2026 07:28:00 GMT", "-1"]) {
    assert.equal(retryDelay(response(value), 2, () => 0), 1000, String(value));
    assert.equal(retryDelay(response(value), 2, () => 1), 2000, String(value));
  }
  assert.equal(retryDelay(null, 10, () => 1), 8000);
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
