## Reviewable PR

A reviewer should be able to judge the change from the PR alone, without running it.

- Keep the diff to this request. Leave unrelated cleanup out, and list it as a follow-up.
- For visible changes, show before and after screenshots of the same screen, viewport, and data, side by side in the Verification section. Capture the "before" from the base before you edit. If you missed it, run the base in a second worktree.
- For flows, animation, or timing that stills cannot show, add a short video recording of the path that changed. Use the recorder of your browser or device method, such as `bsk video` or `agent-device`.
- For changes with nothing to see, show similar proof: a reproduction's failing and passing output, before and after numbers, or a short CLI or API transcript. Trim it to the lines that matter.
- Upload images and videos to the PR directly. `gh` cannot upload them, so this goes through the browser. You can also host them with `publish-artifacts` and embed the links, but GitHub plays only videos uploaded directly, and a hosted video appears as a link.
- Evidence must not expose real customer data, credentials, or private client content, wherever it goes: uploaded to the PR or hosted. `publish-artifacts` URLs are public. Use test data, or redact or crop the capture.
- Retake evidence when a later commit changes what it shows. Skip evidence that tells the reviewer nothing.

When the work belongs to a Kernel task, the same captures go into its review pack through the `kernel` skill's `scripts/review-pack.mjs`, which uploads them to the task: per-layout before and after `views`, the video as its `walkthrough`, each with the `revision` it was taken on. The PR keeps its own uploads, and the pack never links to them, since GitHub's image links need a GitHub sign-in.
