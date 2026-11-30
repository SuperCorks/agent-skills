#!/usr/bin/env python3
"""Build separate, installable private and companion travel dashboards."""

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlsplit


ASSETS = Path(__file__).resolve().parents[1] / "assets"
APP_ASSETS = ("dashboard.css", "dashboard.js", "icon-192.png", "icon-512.png")
STATUSES = {"confirmed", "tentative", "completed", "canceled"}
DOCUMENT_TYPES = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".txt"}
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
TIMED = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?:Z|[+-]\d{2}:[0-5]\d)")


def record(value, name):
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    return value


def field(obj, key, *, required=False):
    value = obj.get(key, "")
    if not isinstance(value, str) or (required and not value.strip()):
        raise ValueError(f"{key} must be {'nonempty ' if required else ''}text")
    return value.strip()


def rows(obj, key):
    value = obj.get(key, [])
    if not isinstance(value, list):
        raise ValueError(f"{key} must be an array")
    return value


def text_rows(obj, key):
    value = rows(obj, key)
    if any(not isinstance(item, str) or not item.strip() for item in value):
        raise ValueError(f"{key} must contain nonempty text")
    return value


def flag(obj, key):
    value = obj.get(key, False)
    if not isinstance(value, bool):
        raise ValueError(f"{key} must be true or false")
    return value


def moment(value):
    if not value:
        return None
    if DAY.fullmatch(value):
        return date.fromisoformat(value)
    if TIMED.fullmatch(value):
        if value.endswith("-00:00"):
            raise ValueError("Use a known UTC offset for timed itinerary entries")
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    raise ValueError("Use a local date or an ISO date and time with UTC offset")


def link_url(value, *, contact=False):
    if any(character.isspace() or ord(character) < 32 for character in value):
        raise ValueError("Links must not contain spaces or control characters")
    url = urlsplit(value)
    if url.scheme == "https" and url.hostname and url.username is None:
        return value
    if contact and url.scheme in {"tel", "mailto"} and url.path and not url.netloc:
        return value
    raise ValueError("Use HTTPS links, or tel: and mailto: for contacts")


@dataclass(frozen=True)
class Document:
    title: str
    source: Path
    url: str
    essential: bool
    offline: bool


def load_documents(trip, source_dir):
    documents = []
    for number, item in enumerate(rows(trip, "documents"), 1):
        item = record(item, "document")
        relative = Path(field(item, "path", required=True))
        source = (source_dir / relative).resolve()
        if relative.is_absolute() or not source.is_relative_to(source_dir):
            raise ValueError("Document paths must stay inside the trip source directory")
        suffix = source.suffix.lower()
        if suffix not in DOCUMENT_TYPES or not source.is_file():
            raise ValueError(f"Document {number} must be an existing PDF, image, or text file")
        documents.append(Document(
            field(item, "title", required=True), source, f"documents/{number:02}{suffix}",
            flag(item, "essential"), flag(item, "offline"),
        ))
    return documents


@dataclass(frozen=True)
class Entry:
    id: str
    title: str
    place: str
    status: str
    start: date | None
    end: date | None
    notes: str
    source_url: str
    companion: dict | None

    @classmethod
    def from_record(cls, item):
        status = field(item, "status", required=True)
        if status not in STATUSES:
            raise ValueError(f"Invalid itinerary status: {status}")
        start, end = moment(field(item, "start")), moment(field(item, "end"))
        if isinstance(start, datetime) and isinstance(end, datetime) and end < start:
            raise ValueError("An itinerary end time precedes its start in UTC")
        source_url = field(item, "source_url")
        companion = record(item["companion"], "companion") if "companion" in item else None
        if companion is not None:
            field(companion, "title", required=True)
            field(companion, "place")
            field(companion, "notes")
        return cls(
            field(item, "id", required=True), field(item, "title", required=True),
            field(item, "place"), status, start, end, field(item, "notes"),
            link_url(source_url) if source_url else "", companion,
        )


def time_html(value):
    display = value.strftime("%a, %d %b %Y")
    if isinstance(value, datetime):
        offset = value.strftime("%z")
        display += f' · <span class="clock">{value:%H:%M} UTC{offset[:3]}:{offset[3:]}</span>'
    return f'<time datetime="{value.isoformat()}">{display}</time>'


def schedule_html(entry):
    details = []
    if entry.start:
        details.append(("Start", time_html(entry.start)))
    if entry.end:
        details.append(("End", time_html(entry.end)))
    if isinstance(entry.start, datetime) and isinstance(entry.end, datetime):
        elapsed = entry.end.astimezone(timezone.utc) - entry.start.astimezone(timezone.utc)
        hours, minutes = divmod(int(elapsed.total_seconds()) // 60, 60)
        details.append(("Duration", f"{hours}h {minutes:02}m" if hours else f"{minutes}m"))
    if not details:
        return ""
    return '<dl class="schedule">' + "".join(
        f"<div><dt>{label}</dt><dd>{value}</dd></div>" for label, value in details
    ) + "</dl>"


def paragraph(value, class_name=""):
    return f'<p class="{class_name}">{escape(value)}</p>' if value else ""


def entry_heading(entry, display):
    return (
        f'<p class="status" data-status="{entry.status}">{entry.status.capitalize()}</p>'
        f'<h3>{escape(display["title"])}</h3>'
        f'{paragraph(display.get("place"), "place")}'
    )


def entry_html(entry, *, shared=False):
    display = entry.companion if shared else vars(entry)
    source = (
        f'<a class="source" href="{escape(entry.source_url)}">Booking source</a>'
        if not shared and entry.source_url else ""
    )
    return (
        f'{entry_heading(entry, display)}{schedule_html(entry)}'
        f'{paragraph(display.get("notes"), "notes")}{source}'
    )


def list_html(values, element="ul"):
    return f"<{element}>" + "".join(f"<li>{escape(value)}</li>" for value in values) + f"</{element}>"


def section(section_id, title, body):
    return (section_id, title, f'<section id="{section_id}"><h2>{title}</h2>{body}</section>')


def document_list(documents):
    return '<ul class="links">' + "".join(
        f'<li><a href="{document.url}">{escape(document.title)}'
        f'{"<small>Offline copy</small>" if document.offline else ""}</a></li>'
        for document in documents
    ) + "</ul>"


def next_panel(entry, connection, documents):
    essential = [document for document in documents if document.essential]
    if not (entry or essential):
        return ""
    departure = entry_heading(entry, vars(entry)) if entry else "<p>No next departure selected.</p>"
    if entry and entry.start:
        departure += f'<p class="departure-time">{time_html(entry.start)}</p>'
    instructions = f"<h3>Connection</h3>{list_html(connection, 'ol')}" if connection else ""
    document_links = f"<h3>Essential documents</h3>{document_list(essential)}" if essential else ""
    actions = f"<div>{instructions}{document_links}</div>" if instructions or document_links else ""
    return (
        '<section class="next" aria-labelledby="next-heading"><h2 id="next-heading">'
        'Next departure</h2><div class="next-grid"><div>'
        f"{departure}</div>{actions}</div></section>"
    )


def itinerary_section(entries, *, shared=False):
    if not entries:
        body = "<p>No itinerary details have been added.</p>"
    else:
        body = '<ol class="itinerary">' + "".join(
            f"<li><article>{entry_html(entry, shared=shared)}</article></li>" for entry in entries
        ) + "</ol>"
    return section("itinerary", "Itinerary", body)


def private_view(trip, entries, documents, reviewed_at):
    next_id = field(trip, "next_id")
    next_entry = next((entry for entry in entries if entry.id == next_id), None)
    if next_id and (not next_entry or next_entry.status in {"canceled", "completed"}):
        raise ValueError("next_id must identify a confirmed or tentative itinerary entry")
    connection = text_rows(trip, "connection")
    if connection and not next_entry:
        raise ValueError("Connection instructions require a next_id")
    sections = [itinerary_section(entries)]
    if documents:
        sections.append(section("documents", "Travel documents", document_list(documents)))
    tasks = text_rows(trip, "tasks")
    if tasks:
        sections.append(section("tasks", "Open actions", list_html(tasks)))
    contacts = []
    for item in rows(trip, "contacts"):
        contact = record(item, "contact")
        label = escape(field(contact, "label", required=True))
        url = escape(link_url(field(contact, "url", required=True), contact=True))
        contacts.append(f'<li><a href="{url}">{label}</a></li>')
    if contacts:
        sections.append(section("contacts", "Contacts", '<ul class="links">' + "".join(contacts) + "</ul>"))
    return (
        field(trip, "title", required=True), "Private travel dashboard",
        f'<p class="review">Reviewed {time_html(reviewed_at)}</p>' if reviewed_at else "",
        next_panel(next_entry, connection, documents), sections,
    )


def companion_view(trip, entries):
    shared = [entry for entry in entries if entry.companion is not None]
    return (
        field(trip, "companion_title") or "Travel itinerary", "Companion itinerary", "",
        paragraph(field(trip, "companion_note"), "shared-note"),
        [itinerary_section(shared, shared=True)],
    )


def document_html(title, label, reviewed, lead, sections):
    nav = "".join(f'<a href="#{section_id}">{name}</a>' for section_id, name, _ in sections)
    content = "".join(body for _, _, body in sections)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#102b3a">
  <meta name="referrer" content="no-referrer">
  <title>{escape(title)}</title>
  <link rel="stylesheet" href="dashboard.css">
  <link rel="manifest" href="manifest.webmanifest" crossorigin="use-credentials">
  <link rel="apple-touch-icon" href="icon-192.png">
  <script src="dashboard.js" defer></script>
</head>
<body data-revision="__TRIP_REVISION__">
  <a class="skip" href="#main">Skip to trip details</a>
  <header class="hero"><div class="wrap">
    <p class="edition">{label}</p>
    <h1>{escape(title)}</h1>
    {reviewed}
  </div></header>
  <main id="main" class="wrap">
    {lead}
    <nav aria-label="Trip sections">{nav}</nav>
    {content}
    <footer>
      <p id="offline-status" role="status" hidden></p>
      <button id="install-app" type="button" hidden>Install dashboard</button>
      <p id="install-status" role="status"></p>
    </footer>
  </main>
</body>
</html>
"""


def write_app(root, view, documents=()):
    root.mkdir()
    for name in APP_ASSETS:
        shutil.copyfile(ASSETS / name, root / name)
    for document in documents:
        target = root / document.url
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(document.source, target)

    title = view[0]
    manifest = {
        "id": "./", "name": title, "short_name": "Trip",
        "start_url": "./index.html", "scope": "./", "display": "standalone",
        "background_color": "#f3f6f4", "theme_color": "#102b3a",
        "icons": [
            {"src": f"icon-{size}.png", "sizes": f"{size}x{size}", "type": "image/png"}
            for size in (192, 512)
        ],
    }
    (root / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False) + "\n", encoding="utf-8")
    html = document_html(*view)
    worker = (ASSETS / "sw.js").read_text(encoding="utf-8")
    offline_files = [*APP_ASSETS, "manifest.webmanifest", *(doc.url for doc in documents if doc.offline)]
    digest = hashlib.sha256()
    digest.update(html.encode())
    digest.update(worker.encode())
    for name in offline_files:
        digest.update(name.encode())
        with (root / name).open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)
    revision = digest.hexdigest()[:20]
    html = html.replace('data-revision="__TRIP_REVISION__"', f'data-revision="{revision}"', 1)
    (root / "index.html").write_text(html, encoding="utf-8")
    config = f"const REVISION = {json.dumps(revision)};\nconst FILES = {json.dumps(offline_files)};\n"
    (root / "sw.js").write_text(config + worker, encoding="utf-8")


def build(source, output):
    source = source.resolve(strict=True)
    output = output.parent.resolve() / output.name
    if output.exists() or output.is_symlink():
        raise ValueError("Output already exists. Choose a new build directory.")
    trip = record(json.loads(source.read_text(encoding="utf-8")), "trip")
    entries = [Entry.from_record(record(item, "itinerary entry")) for item in rows(trip, "itinerary")]
    if len({entry.id for entry in entries}) != len(entries):
        raise ValueError("Itinerary IDs must be unique")
    reviewed_at = moment(field(trip, "reviewed_at"))
    if reviewed_at and not isinstance(reviewed_at, datetime):
        raise ValueError("reviewed_at requires a date and time with UTC offset")
    documents = load_documents(trip, source.parent)
    private = private_view(trip, entries, documents, reviewed_at)
    companion = companion_view(trip, entries)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".travel-dashboard-", dir=output.parent) as directory:
        staged = Path(directory) / "bundle"
        staged.mkdir(mode=0o700)
        write_app(staged / "private", private, documents)
        write_app(staged / "companion", companion)
        staged.rename(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trip", required=True, type=Path, help="Path to the private trip JSON")
    parser.add_argument("--output", required=True, type=Path, help="New directory for the two apps")
    args = parser.parse_args()
    try:
        output = build(args.trip, args.output)
    except (ValueError, OSError) as error:
        print(f"Dashboard build failed: {error}", file=sys.stderr)
        return 1
    print(f"Private:   {output / 'private' / 'index.html'}")
    print(f"Companion: {output / 'companion' / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
