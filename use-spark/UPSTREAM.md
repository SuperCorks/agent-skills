# Refreshing the Spark skill

Readdle ships the upstream instructions with Spark Desktop. The catalog
version is recorded in `metadata.version` in [SKILL.md](SKILL.md). Install
the entire `use-spark/` folder, including its references.

## Update the catalog

Use a clean `use-spark/` directory on a branch in the full
[catalog checkout](https://github.com/SuperCorks/agent-skills). With the
Spark CLI available and the catalog dependencies installed, run:

```sh
npm run refresh:spark
git diff -- use-spark/
npm run validate -- use-spark
```

The command reads `spark skill` and `spark skill --version`. It generates
the command references, stages a temporary bundle for validation and
replaces changed files only. It preserves the Spark-link description suffix,
the marked `Opening Spark links` section and the catalog's workflow index
and update instructions. Other command documentation comes from Spark.

Review version changes, new commands, access requirements and examples
before merging. If Spark moves or renames a section, review the export and
adjust the section boundaries in `tools/refresh-spark.mjs`. Rerunning the
command with the same export should produce no changes.

## Update an installed copy

After the catalog change lands, update the profile with the skills installer.
Spark's own installer can replace the entry file with a single-file export,
leaving the old references disconnected. If that happens, compare the
installed copy with the catalog and save any local edits before restoring
the complete bundle. A profile checkout with local changes needs review.
