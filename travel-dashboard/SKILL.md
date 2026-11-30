---
name: travel-dashboard
description: Plan a trip, build a phone-ready travel dashboard, or refresh an existing trip dashboard after a booking change. Use when the user wants a trip control center with the next departure, connection instructions, an itinerary, travel documents, offline access, and a companion copy.
---

# Travel Dashboard

Plan, build, and maintain a trip dashboard with two local outputs by default. The private app brings together the next departure, connection instructions, selected offline documents, the full itinerary, and open actions. The companion app shows the trip details intended for companions.

## Gather and reconcile

- Use the user's notes and supplied files. By default, also look for relevant booking emails, calendar events, and trip chats through the available connectors or local trip history. Start with the trip's dates, destinations, and known providers so searches stay scoped. Use the agent-thread-reader skill for local Codex history. Record gaps if a source is unavailable.
- Treat a provider's booking, cancellation, or schedule-change notice as evidence for that booking. Use the calendar and chats to find context and decisions. Check which notice is current when times disagree. Keep the source link and review time for material facts and call out conflicts that affect what the traveler should do.
- For a trip in planning, show tentative options and unresolved decisions as such. Research any current entry, baggage, transfer, or check-in rules needed for the plan using the relevant official sources. Keep an estimated transfer or proposed reservation distinct from a confirmed booking.

## Build both apps

Use [the trip data format and build commands](references/trip-data.md). Keep the structured trip source and any document files in the private workspace. Build a fresh output folder with `private/` and `companion/` app roots.

- Put the next confirmed departure first, including its local date, time, and time zone. Show the related connection instructions and links to essential documents beside it. If the next departure is tentative or disrupted, label it and make the open action visible. Leave the slot empty when there is no upcoming departure.
- Select the essential documents and the offline documents deliberately. Use provider-issued copies for anything the traveler will present. A cached document stays on the device. Confirm support on the traveler's phone when that device is available.
- Include shared legs, stays, meeting places, and arrival instructions in the companion projection. Keep traveler names, booking references, direct booking links, personal contacts, and the document inventory in the private source by default. Review the rendered companion bundle for sensitive text before handing it over.
- Open the local HTML for a quick review. For installation or offline verification, use HTTPS or localhost, wait for the app to report that the offline copy is ready, and verify the dashboard and at least one selected document with the network off.

## Refresh on request

Check the latest evidence relevant to the change. Update the trip source once, reconcile affected connections or overnight stays, replace superseded documents or instructions, and rebuild both copies. Summarize the old and new details, their sources, and any remaining action. The reviewed timestamp reflects the research behind the update. Refreshes happen on request.

Keep both outputs local unless the user explicitly asks to deploy or share. For an authorized deployment, use [the hosting and refresh checklist](references/trip-data.md#hosting-and-refresh). The private app and all of its files require access-controlled HTTPS.
