# Trip data

## Build

Run the bundled generator with Python 3.10 or later. It uses the standard library. Resolve the script from the directory containing this skill's `SKILL.md`, and use a new destination for each build.

```sh
python3 /path/to/travel-dashboard/scripts/build_dashboard.py \
  --trip /absolute/path/to/trip.json \
  --output /absolute/path/to/dashboard-build
```

Open `dashboard-build/private/index.html` and `dashboard-build/companion/index.html` for local review. Keep each app directory intact so its links, manifest, and icons work. Run the same command with a new output directory after updating the source.

## Source format

The example uses fictional details. Omit unused optional fields. Write plain text in all display fields. Keep the itinerary in travel order, including across the date line.

```json
{
  "title": "Coastal trip",
  "companion_title": "Coastal trip",
  "reviewed_at": "2027-06-09T16:20-04:00",
  "next_id": "outbound",
  "connection": ["Collect the oversized bag at baggage claim", "Meet the shuttle at Door 4"],
  "companion_note": "Meet at Door 4 after baggage claim.",
  "itinerary": [
    {
      "id": "outbound",
      "title": "Flight to Example Bay",
      "place": "Example Airlines 208 · Terminal 2",
      "status": "confirmed",
      "start": "2027-06-10T21:35-04:00",
      "end": "2027-06-11T09:15+01:00",
      "notes": "Reservation EXAMPLE only. Check in at the oversized baggage counter.",
      "source_url": "https://example.com/private-booking",
      "companion": {
        "title": "Flight to Example Bay",
        "place": "Terminal 2",
        "notes": "Meet at Door 4 after arrival."
      }
    },
    {
      "id": "stay",
      "title": "Harbour hotel",
      "status": "tentative",
      "start": "2027-06-11",
      "companion": {"title": "Overnight in Example Bay"}
    }
  ],
  "documents": [
    {"title": "Airline itinerary", "path": "documents/itinerary.pdf", "essential": true, "offline": true},
    {"title": "Hotel confirmation", "path": "documents/hotel.pdf"}
  ],
  "tasks": ["Confirm shuttle space for oversized baggage."],
  "contacts": [{"label": "Airline support", "url": "https://example.com/support"}]
}
```

| Field | Meaning |
| --- | --- |
| `title`, `companion_title` | Required private title and optional shared title. The shared default is “Travel itinerary”. |
| `reviewed_at` | Optional time the booking evidence was checked, with explicit UTC offset. It is shown on the private copy. |
| `itinerary` | Array of legs, stays, or plans. Each needs a unique `id`, a `title`, and a `status` of `confirmed`, `tentative`, `completed`, or `canceled`. `place`, `start`, `end`, `notes`, and an HTTPS `source_url` are optional. |
| `start`, `end` | Use `YYYY-MM-DD` when only the local day is known, or `YYYY-MM-DDTHH:MM±HH:MM` when the time and location's offset are known. `Z` is accepted for UTC. Omit a date that is unknown. Timed pairs display elapsed duration across midnight and offset changes. |
| `next_id`, `connection` | Optional itinerary ID for the current next departure and list of private instructions for that leg. Select or remove these on refresh. The app is a reviewed snapshot and the selection does not advance by the clock. |
| `companion`, `companion_note` | Shared details are opt-in per itinerary entry. An entry with a `companion` object shares its status, dates, times, and duration plus the supplied shared title and optional place and notes. Review those details for the intended audience. The shared note is optional. |
| `documents` | Explicit private document inventory. Each needs a title and a path relative to the trip source directory. PDF, PNG, JPEG, WebP, and TXT files are supported. Set `essential` to surface a document in the top panel and `offline` to cache it. Each flag defaults to false. |
| `tasks`, `contacts` | Optional private open actions and contact links. Support URLs use HTTPS, `tel:`, or `mailto:`. |

## Hosting and refresh

1. Use a dedicated app path per trip and separate origins for private and companion deployments. Browser storage is origin-wide. Require HTTPS authentication on every private path, including documents, the manifest, and the service worker. Serve private responses with `Cache-Control: private, no-store` so HTTP caches do not retain them. The app explicitly saves the selected offline files in Cache Storage on the user's device. Test signed-out access. The public artifact bucket is suitable only for a reviewed companion copy.
2. Ship only `companion/` for an authorized companion deployment. Review the HTML, manifest, and output tree before upload. The source JSON stays in the private workspace. Creating either bundle does not send it to anyone.
3. Keep the manifest URL and app path stable across deployments so the phone recognizes the same app. Serve `manifest.webmanifest` as `application/manifest+json` and keep `index.html` and `sw.js` revalidatable. Deploy the complete directory together so the worker does not precache a mix of releases.
4. Open each deployed copy online from the scope being updated. Wait for the current offline-ready status, then test a reload and selected documents in airplane mode. Check that the companion copy does not address files outside its own app. The installed copy refreshes when it reconnects and loads the updated app.

For browser requirements and service worker behavior, see [Installability and manifests](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable) and [Service workers](https://web.dev/learn/pwa/service-workers).
