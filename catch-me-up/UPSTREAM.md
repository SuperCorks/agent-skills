# Upstream source

This skill is adapted, not vendored. Edit it freely; there is nothing to refresh from upstream. Upstream calls it `catch-up`.

It was written from `skills/catch-up/` in [t3dotgg/tstack](https://github.com/t3dotgg/tstack) at commit
`b4260d887cf22bd26617cdf86847138577d46414` (2026-12-18):
<https://github.com/t3dotgg/tstack/tree/b4260d887cf22bd26617cdf86847138577d46414/skills/catch-up>

Kept: checking whether the work is still needed before anything else, the rule that a close call continues, looking for conceptual conflicts and not only textual ones, cleanup by recorded handle, and a summary the user can read in 15 seconds that ends on one next step.

Local changes:

| tstack | Here |
| --- | --- |
| Starts from the PR and the default branch, with a path for work that has no PR yet | Starts from the Kernel task or Track, then Slack, email, and Asana, then code. Most of these threads involve Kernel, and many have no PR |
| Closes our obsolete PRs and issues, and comments on a teammate's open PR that replaces ours | Read-only until the user answers. Comments stay drafts |
| Rebases and pushes with `--force-with-lease`, unless the implementation no longer fits | Reports drift and conflicts. `full-send` and `full-stop` update the branch when the work resumes |
| Cleans up and settles on DROP | Offers it, listing what it covers, and only when no review or scheduled check is still to come |
| DROP or CONTINUE | Finished, no longer needed, waiting on someone, or yours to move |

Local additions: answers picked in T3 question cards, review packs, handoff outcomes, report feedback, scheduled checks, Tracks and threads that cover several tasks, and next steps worded for the user's usual replies ("Ok proceed", "Cleanup", "Settle this thread").

## License

`tstack` is MIT licensed:

```text
MIT License

Copyright (c) 2026 Theo Browne

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
