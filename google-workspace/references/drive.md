## Drive recipes

### List shared drives

```bash
gws drive drives list | jq '.drives[] | {id, name}'
```

### Search across all drives (incl. shared drives)

```bash
gws drive files list --params '{
  "q": "name contains '"'"'WEAR-HF'"'"' and mimeType='"'"'application/vnd.google-apps.folder'"'"'",
  "corpora": "allDrives",
  "includeItemsFromAllDrives": true,
  "supportsAllDrives": true,
  "fields": "files(id,name,mimeType,parents,driveId)",
  "pageSize": 100
}'
```

Key points:

- The `q` parameter goes inside `--params` JSON, **not** as a `--q` flag.
- For shared drives you must set `corpora=allDrives`, `includeItemsFromAllDrives=true`, `supportsAllDrives=true`.
- Use `mimeType='application/vnd.google-apps.folder'` to filter folders.

### Walk a folder

```bash
gws drive files list --params '{
  "q": "'"'"'<FOLDER_ID>'"'"' in parents",
  "corpora": "drive",
  "driveId": "<DRIVE_ID>",
  "includeItemsFromAllDrives": true,
  "supportsAllDrives": true,
  "fields": "files(id,name,mimeType)",
  "pageSize": 200
}'
```

### Upload a file to a shared-drive folder

```bash
# gws sandboxes uploads to cwd — cd to the file's directory first
cd /Users/me/Downloads
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  drive files create \
  --params '{"supportsAllDrives":true,"fields":"id,name,parents,driveId,webViewLink,size"}' \
  --json '{"name":"poster.pdf","parents":["<FOLDER_ID>"],"mimeType":"application/pdf"}' \
  --upload "poster.pdf" \
  --upload-content-type application/pdf
```

Returns `{id, name, parents, driveId, webViewLink, size}`.

### Download a file

```bash
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  drive files get --params '{"fileId":"<FILE_ID>","alt":"media","supportsAllDrives":true}' \
  --output ./out.pdf
```

### Move / rename a file

```bash
# Rename
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  drive files update --params '{"fileId":"<ID>","supportsAllDrives":true}' --json '{"name":"new-name.pdf"}'
# Move (replace parent)
node /Users/simon/.agents/skills/google-workspace/scripts/gws-account.mjs run --account sim -- \
  drive files update --params '{"fileId":"<ID>","addParents":"<NEW_PARENT>","removeParents":"<OLD_PARENT>","supportsAllDrives":true}' --json '{}'
```
