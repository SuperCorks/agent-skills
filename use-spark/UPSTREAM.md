# Upstream source

This skill is vendored from the Spark CLI for Spark Desktop by Readdle, version 1.4.4.
The local Spark-link guidance appears in the front-matter description and the
`Opening Spark links` section between the local-addition markers.

To refresh the skill:

1. Compare `spark skill --version` with `metadata.version` in `SKILL.md`.
2. Export the new version to a scratch directory with `spark skill --install /tmp/spark-skill`.
3. Copy the exported `use-spark/SKILL.md` into this directory and restore the local
   link description, marked section, and refresh instructions from the previous file.
4. Update the version in this note.

Spark can also rewrite its own installed copy in place (seen on 2026-11-27 in
`~/.claude/skills`, 1.4.3 -> 1.4.4), which drops the local additions and this file. That shows up
as a local change in the checkout: refresh this folder from it with the steps above, then reset
the checkout's copy.
