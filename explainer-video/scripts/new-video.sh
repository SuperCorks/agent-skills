#!/usr/bin/env bash
# Scaffold an explainer-video project:  new-video.sh <dir>
# Creates <dir>/script.md (from the template) and <dir>/video/ (the Remotion project), installs dependencies,
# installs Remotion's headless Chrome and writes an estimated manifest so the draft renders immediately.
set -euo pipefail
dest=${1:?usage: new-video.sh <dir>}
here=$(cd "$(dirname "$0")/.." && pwd)
if [ -e "$dest/video" ]; then echo "refusing: $dest/video already exists" >&2; exit 1; fi
mkdir -p "$dest/video"
cp -R "$here/template/." "$dest/video/"
[ -e "$dest/script.md" ] || mv "$dest/video/script.md" "$dest/script.md"
rm -f "$dest/video/script.md"
cd "$dest/video"
npm install --no-audit --no-fund >/dev/null
npx remotion browser ensure >/dev/null
node scripts/build-audio.mjs --estimate
echo "ready: edit $dest/script.md, then see the explainer-video skill for the workflow"
