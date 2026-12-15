## Shell commands

Kernel's merge gate reads every shell command before it runs. It refuses a command when it can't
read a script inside it and can't tell which folder it runs in, even when the command only reads
Kernel. Write commands the gate can read:

- Pass the script to `zsh -lic` (the Kernel skill's way to reach `KERNEL_AGENT_API_KEY`) in
  single quotes. A double-quoted script gets its text at run time (`$1`, `$ORG`, `$(…)`), so the
  gate can't read it. Variables inside the single-quoted script are fine. Pass outside values in
  as `ORG=<uuid> zsh -lic '…"$ORG"…'` or write them in literally.
- Don't `cd` into a path built at run time (`cd $RUN`, `cd "$(…)"`). Use the run directory's
  literal absolute path, or a fixed folder outside any repository, such as the scratchpad.
- Keep the run-directory setup and the first Kernel reads in separate commands.

For example, read the organization's page and LLM.txt into the run directory with:

```sh
cd /Users/<user>/.agents/state/kernel-catchup/<org-slug>/<YYYY-MM-DD>-<HHMM> &&
  ORG=<organization-uuid> zsh -lic '
    api() { curl --fail-with-body -sS -H "Authorization: Bearer $KERNEL_AGENT_API_KEY" \
      "https://app.krnl.work/api/v1$1"; }
    api "/organizations/$ORG" > org.json
    api "/organizations/$ORG/llm-txt" > llm.json
    api "/organizations/$ORG/documents" > docs.json'
```

If the gate still refuses a read, follow the Kernel skill: stop and ask the user. Don't rewrite
the command to get past the refusal.
