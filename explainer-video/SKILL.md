---
name: explainer-video
description: Make a narrated, animated explainer video (MP4) of a system, codebase, product or process, like a NotebookLM video overview but built from the real code, data and screens. Remotion scenes with diagrams, real screenshots and excerpts, voiced paragraph by paragraph with Speechify (or local Voxtral) and timed to the narration. Use when the user asks for an explainer video, a video walkthrough, an architecture video, or a narrated overview for a team, founder or investors. Not for audio-only recaps (use audio-summary) or screen recordings of a live demo.
---

# Explainer Video

Build a 4–10 minute narrated MP4 from a script, with animations synced to what the narrator says.
The pieces: a Markdown script → one voice clip per paragraph (cached by text) → a timing manifest →
Remotion scenes that cue animations on spoken keywords → contact sheets of stills to check layout →
a full render.

Start a project with `scripts/new-video.sh <dir>`. It creates `<dir>/script.md` and `<dir>/video/`
(the Remotion project), installs dependencies and Remotion's headless Chrome, and writes an estimated
manifest. Every scene without its own component renders as a captioned draft, so the whole video can
be timed and previewed before any real scene exists.

## 1. Agree the brief

Ask before writing anything. Six questions cover it:
- **Audience and depth:** engineer level with file and module names, systems level, or plain
  language for a non-engineer.
- **Length and format:** one video with chapters (default), a short overview, or a series of clips.
- **Narrative spine:** follow one real example end to end (most memorable), a layer-by-layer tour,
  or a one-minute map followed by the example.
- **Visuals:** diagrams plus real screens and excerpts (default), diagrams only, or diagrams plus code.
- **Scope:** what the system is today, a change history, what's next.
- **Voice:** a Speechify voice (paid; `wyatt_32` worked well) or local Voxtral (free, weaker, non-commercial licence).

For a second audience, make a second cut with its own script, rather than one compromise. Write
audience-neutral narration unless asked otherwise: don't open by naming one viewer.

## 2. Research, then write the script

- **Facts come from the code and data, not from old docs.** For a large system, run parallel researchers
  with narrow briefs (data in and storage; derived data; the engine or core logic; one real example
  traced through every step with verbatim excerpts and file paths; the UI tour and naming). Verify
  the claims you put on screen yourself.
- **Audit the script before voicing.** Check every narrated or on-screen fact against the code, data,
  or product, with `claim-audit` when it is installed. Wording the user corrected goes into
  `locked-wording.md` beside `script.md`, or in `~/.claim-audit/<project>/<video>/` when the video
  project lives in a client repository (never as `> ` lines, which get voiced); check every new
  script version against it, including versions written in another thread.
- **The script format** is the template's `script.md`:
  - `## N · Title (≈Ns)` starts a scene; `## N · Chapter K: Title` makes it a chapter.
  - `**On screen:**` describes the picture.
  - Lines starting with `> ` are narration, and a `>` line with nothing after it separates paragraphs.
  - Each paragraph is one clip. Aim for 2–4 paragraphs per scene, so visuals can change on paragraph boundaries.
- **Narrate the title scene.** A silent title reads as a broken video. The first line ("This is X as it
  works today. In about six minutes…") plays over the title card.
- **Write for speech:**
  - no symbols, slashes, digits with units, parentheses or code;
  - spell out times and numbers ("sixteen thirty-three", "five hundred and forty-four megabytes");
  - don't open a paragraph with a label and a colon;
  - say "Chapter one." aloud so chapters are audible.
- **Length:** Speechify at its default speed runs about 175 words a minute, plus pauses. 1,000 words is about 6½ minutes.
- **Voice edit pass (recommended):** have a second model rewrite only the narration lines for natural
  speech, with every fact, number and name frozen and concerns listed in an "## Editor's notes" section
  at the end of the file (the parser ignores it). On T3 Code, Gemini 4 Neon at xhigh did this well.
  Apply its flags yourself, and keep the pre-edit file as a backup.

## 3. Voice

```bash
cd <dir>/video
node scripts/build-audio.mjs --dry-run      # paragraphs and words still to voice
node scripts/build-audio.mjs                # Speechify, voice wyatt_32 by default (--voice, --provider voxtral)
```

- It uses the `generate-audio` skill (`~/.agents/skills/generate-audio`, or set `GENERATE_AUDIO_SCRIPT`).
- **Speechify spends paid credits.** Run the dry run first and follow the environment's confirmation
  policy before the first paid run; report the word count spent.
- **Only edited paragraphs are re-voiced.** Clips are named `<scene>-<paragraph>-<hash>.mp3`, so moving
  a paragraph to another scene or position also re-voices it.
- **More than one cut:** pass `--script ../other.md --manifest other.json --prefix k`.
- **Before the script is final,** use `node scripts/build-audio.mjs --estimate` (2.75 words a second) to lay out scenes.

## 4. Build the scenes

- **Registering scenes:** add a component per scene in `src/scenes/` and register it in `SCENES`
  (`src/scenes/index.tsx`) under its id (`s0`, `s1`, …). `src/ui.tsx` has the kit:
  - `Box`, `Arrow` (draws in, with optional flowing dots), `Code` (lines type in; a token with `hl`
    lights up at a frame);
  - `Browser` and `Phone` screenshot frames (pan and zoom);
  - `Fade`, `Pill`, `Label`, `Heading`, `Counter`.
- **Timing:** `const { cue } = useScene()`. `cue(i, 'keyword')` is the frame at which that keyword is
  spoken in paragraph `i`, estimated from its position in the text. Keep each paragraph's visuals
  between `cue(i)` and `cue(i + 1) - 8` using `out`.
- **Cue pitfalls:**
  - First match only, case-insensitive: "eighth" matches inside "twenty-eighth", so use "on the eighth".
  - A keyword the script no longer contains logs `[cue] not found` and falls back to the paragraph start.
  - After every script edit, re-check the keywords and paragraph indexes.
- **Layout:** 1920×1080, with content between y 180 and 1000. The top right shows the chapter tag and
  the bottom shows the progress bar. Use the empty half of a frame or the paragraph will look sparse.
- **Second cut:** copy `Video.tsx` usage with its own manifest and scene registry, and add another
  `<Composition>` in `Root.tsx`.

## 5. Capture real screens

`node scripts/capture.cjs shots.json [name…]` takes phone (400×860 at 3×) or desktop (1440×900 at 2×) shots.
- **Clear everything that would sit on top of the page first:** consent prompts, first-visit onboarding
  redirects and confirmation toasts. Use `prepare` steps and long waits; check the first batch of shots.
- **Phones:** use viewport shots, not full-page ones; a fixed tab bar otherwise lands mid-page.
  Downsize to about 700 px wide.
- **Long pages:** scroll to the moment with `focus`, or crop.
- **Signed-in pages:** use a local run with a development sign-in, and label those shots "local copy"
  on screen. Crop out anything that only looks wrong because it's local (a stale "engine not running"
  banner, every switch off) when it would mislead the audience.
- **Matching filenames:** macOS file matching is case-insensitive, so match screenshot names from code exactly.

## 6. Check, render, deliver

```bash
node scripts/stills.mjs [--comp Video] [s3 s4]   # stills near each paragraph's end + out/sheets/sheet-N.png
npx remotion render src/index.ts Video out/video.mp4 --crf=18 --concurrency=6
```

- **Read every contact sheet** before rendering. Look for overlaps with the chapter tag, text running
  out of its box, empty halves of the screen, and content that contradicts the narration (such as an
  empty local page for a feature the narration says has data).
- **Render with Remotion's own headless shell** (`npx remotion browser ensure`). Other Chrome builds
  fail with "Visited … but got no response" under concurrency.
- **Verify the file:** use `ffprobe` for the length, `volumedetect` for the audio level, and
  `silencedetect` on the first seconds to confirm the voice starts within a second. Then grab a few
  frames with `ffmpeg -ss`.
- **Scan the whole render for blank or frozen frames** before delivering or replacing a file behind a
  shared link: `ffmpeg -i out/video.mp4 -vf "blackdetect=d=0.5:pix_th=0.10,freezedetect=n=0.003:d=2" -an -f null -`
  reports black and frozen stretches. Held scenes also register as frozen, so treat a freeze as a defect
  only when it crosses a scene boundary or covers narration that describes motion. Check for white
  flashes by sampling frames at each scene boundary. The contact sheets show stills near paragraph
  ends, so they miss gaps between them.
- **Delivery:** keep the MP4 out of Git, and put it where the user's instructions say documents for
  others belong. Keep the script, the video project, the clips in use and the screenshots, so the
  video can be edited and re-rendered later.
- **Uploading to Kernel:** send a `title` and a `description` with the file, and a `posterMs` that
  shows the video at its clearest, such as a finished diagram rather than the title scene. The
  `kernel` skill's publishing reference says what to write.
- **Kernel review packs:** a video made for a Kernel task's change goes in its review pack as the
  `explainer`, submitted with the `kernel` skill's `scripts/review-pack.mjs`, which re-encodes an
  MP4 over 25 MiB to 1280 px H.264 before uploading.
