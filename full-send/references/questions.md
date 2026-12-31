## Asking the user

A question in a normal message goes unseen, and the thread looks done. To ask the user something, use the harness's question tool so the thread shows that it is waiting: `AskUserQuestion` in Claude Code and T3 Code, `request_user_input` in Codex. Put all the context in the question: the PR link, what blocks you, and the options with your recommendation first.

Ask right away, because you cannot continue alone:

- You cannot prove the change.
- The merge gate cannot pass, and you cannot fix that yourself.
- The next step is outside the grant, including a reply to a human reviewer. Include your draft and a link to the thread it belongs in.
- The goal is ambiguous in a way that changes the result.
- Another PR makes this one obsolete.
- The deploy after the merge failed.

Ask together, once, before the step that would ship the decision (merging; the push in a Lovable repo; the handoff under `full-stop`). Until then, build, prove, review, and file everything that does not depend on the answers, and leave each open choice as the user specified it, or unbuilt, with your recommendation in the question. Never run an unconfirmed destructive or live-data action while you wait. From the moment a choice is pending, turn off any auto-merge on the PR and keep it out of merge queues, check again before each push, and keep it that way until the answer is built in, so a green push cannot ship a partial answer.

- You would leave out part of what was asked (an ask in the ledger you will not build).
- You would accept a review finding that changes behavior the user specified, or a convention users can see. A finding you reject is dismissed with its reason as usual.
- The work hits a "confirm before building" case from the context sweep.
- An [untested part](../SKILL.md#untested-parts) touches money, sign-in, or data that could be lost, or is the main change on the user's device.
- A step outside the grant is a prerequisite for the change to work once shipped, such as a new production environment variable it reads at startup. Ask before the first action that would need it: merging, or pushing to a branch that deploys. When you will not take that action yourself (under `full-stop`, or a Lovable push that does not deploy), list it in the report as required instead of asking.

List in the final report, as proposals and not as a question: steps outside the grant that the shipped change does not need, such as creating an alert or publishing a tag container, saying which ones you have the access to do. List steps you cannot do yourself as remaining actions for the user. Never end a run with a question in plain text when a question tool exists.

Decide everything else yourself with sensible defaults, and list those decisions in the report.

A failure on the base that you cannot fix in this PR, and that does not block a required check, is not a reason to stop and not something to leave alone: list it in the report and propose a follow-up task for it. If it keeps a required check red, the merge gate cannot pass: ask right away.

If no question tool is available, or the tool returns no answer, take the safe path: leave the PR open and unmerged, and start your final message with the question.
