# Boulevard business rules for booking sites

Use this reference when a website or app sells, books, or displays Boulevard services, packages, memberships, or gift cards. These rules come from real rework on Boulevard-backed booking sites.

## Map items by ID, per environment

- Match site items (treatments, packages, add-ons) to Boulevard by ID, never by name. Clients rename services in the dashboard, and a name match breaks silently for every renamed item.
- Keep one ID map per environment (sandbox and production IDs differ), and add a check (a test or CI script) that every mapped ID exists in that environment and is still bookable.
- Before designing a mapping or booking flow, look at how sibling Boulevard projects for the same team already do it, when the project's notes name any, and reuse their approach.
- When a message to the client reports a missing or misconfigured item, first confirm the gap is in Boulevard, not in the site's own ID map, and say which it is.

## Read client-managed values from Boulevard

Values the client manages in the dashboard come from Boulevard at runtime or build time, not from hard-coded copies: gift card preset amounts and ranges, location addresses and hours, service prices and durations, and package contents. A hard-coded copy drifts the first time the client edits the dashboard.

## When things are charged

- By default, services are charged after the appointment, not when the booking is made. A location can require a full or partial deposit at booking (`FULL_DEPOSIT` and `PARTIAL_DEPOSIT` in the client schema); read the cart summary's `deposit` and `depositAmount` and base confirmation copy on what was actually charged: a deposit as a deposit, the rest as due at the appointment.
- Packages are charged at online checkout, when they are bought.
- When a flow depends on charge timing, cancellation fees, or deposits, read them from the cart and location data rather than assuming defaults.

## Check the dashboard before saying a setting does not exist

Some settings are visible only in the Boulevard dashboard, not through the public or admin APIs. Before telling anyone a setting or capability does not exist, check the dashboard (or ask someone with access) and say what you checked.

## Staff and cart context

Staff lists, availability, and bookable services can differ by location and by the cart's current contents. When diagnosing "missing" staff or services, record which location and cart the query used.
