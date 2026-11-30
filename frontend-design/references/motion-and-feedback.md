# Motion and feedback

Use this reference when a change adds or alters animation, transitions, gestures, success or failure feedback, or how fast an action appears to respond, and as the checklist for a motion or interaction audit. It applies to web and to native mobile apps (React Native, Expo).

The rules come in two groups. The four principles decide whether motion belongs at all and how big, close, or simple things should be. The six techniques describe how a thing should move once it does. An established product motion system outranks the numbers below; use them as defaults where the product has none.

Numbers marked *tested* shipped in a production app on iOS, Android, and web and held up in device recordings and review. The rest are starting points.

## Principles

### 1. Frequency of use

Match the amount of motion to how often people see it.

- Things seen once or rarely (onboarding, a reward, a milestone) may be rich and slow.
- Things done many times a day (opening a screen, saving an entry, switching tabs, opening a sheet) should be nearly instant. Repeated animation turns into waiting.
- Do not stack motion: a screen the native stack already slides in needs no extra fade or rise on its content. Keep a short entrance only where nothing else moves, such as a view swapped in place.
- *Tested:* in-place swap crossfade 150 ms with no rise; first mount of a tab 350 ms fade with a 10 px rise; frequent sheets at most 200 ms with no overshoot; web page entrance a single 150 ms fade instead of a staggered rise.

### 2. Doherty threshold (400 ms)

Respond within about 400 ms or people notice they are waiting and lose their flow.

- Show the result of a person's action at once and do slow work (network, sync, recompute) behind it: optimistic updates, close the form on save, refresh in the background.
- When a wait cannot be avoided, show progress immediately. Skeletons belong here: keep them close to the final layout so nothing jumps when data arrives.
- Never make an animation the thing people wait on. Input stays live during motion.
- Keep failure honest: if the background work fails, roll back visibly and say what happened, without pretending it worked.

### 3. Fitts's law

The time to hit a target depends on its size and its distance from the finger or pointer.

- Make frequent actions large and close: within thumb reach on phones (the lower part of the screen), next to the content they act on on desktop.
- Minimum touch target 44 × 44 pt (iOS) / 48 × 48 dp (Android material guidance); on web, 44 px for touch-heavy controls. A compact visual can sit inside a larger hit area.
- Give drag handles a generous grab zone, not just the visible pill. *Tested:* a 20 pt strip across the top of a sheet with no header.
- Keep destructive actions away from frequent ones, so a near miss does no harm.

### 4. Hick's law

The more choices shown at once, the longer the decision.

- Show the few common options up front; put rare ones behind "More", a disclosure, or a second step.
- Default to the most likely choice and remember the last one where that is safe.
- Do not hide choices people need often just to make a screen look simpler; that moves the cost to Fitts's law.
- In forms, ask only what this step needs. Collapse optional details, but open them when they hold an error.

## Techniques

### 5. Pulse to confirm success

After an action works, the thing it changed grows slightly and settles back, once.

- Play it only on the person's own action: never on a background refresh, sync, page load, or a value that arrived from another device. Gate it on a recent tap. *Tested:* a turn-on counts as the person's own only within 300 ms of their tap; an optimistic update lands within a frame or two, while a rollback that turns something back on arrives later and stays still.
- Never pulse when turning something off, undoing, or on failure. Stop a running pulse if the action is rolled back.
- Pulse the element that changed (the number, the icon), not the whole card or screen.
- *Tested:* scale to 1.06 over 90 ms, then a spring home (damping 14, stiffness 260, mass 1); web keyframe to 1.06 at 35% over 260 ms.
- For a value shown after navigating back (for example, a total updated by a saved form), pulse when the screen shows the new value, and only on the screens that display it. Retire the pending pulse after a few seconds so a later visit does not replay it.
- Pair it with text or an announcement for screen-reader and reduced-motion users; the pulse alone is not the confirmation.

### 6. Expand the same element

Grow the control or card that was tapped into its next state instead of swapping it for a different element or opening another screen.

- Examples: a Send button that becomes a "Sent" row with Undo; a card that expands into its details; a composer that becomes its confirmation.
- Animate the container's height or size smoothly while the old content fades out and the new content fades in. *Tested:* height glide 200 ms, old content out 90 ms, new in 140 ms.
- Keep the action itself instant; only the drawing moves.
- Measure the settled size once and reserve layout for it, so surrounding content moves once rather than on every frame.
- A countdown that belongs to the new state (for example, an Undo window) can be drawn inside the expanded element as a draining bar.

### 7. Crossfade icons with a blur

When an icon changes state (outline to filled, play to pause), fade, shrink, and slightly blur the outgoing icon while the incoming one grows into focus, both in the same slot.

- *Tested:* 150 ms; the hidden icon sits at scale 0.8; web blur 2 px on the hidden layer.
- Stack both icons in one grid cell so the control's size never changes.
- Animate only `opacity`, `transform`, and `filter` on web.
- React Native has no reliable cross-platform blur for small views; use scale and opacity only on native.

### 8. Rubber-band past the edge

When a drag goes past where something can go, keep following the finger with increasing resistance, then spring back on release.

- Formula, with the iOS scroll view's coefficient: `sign(x) * limit * (1 - 1 / (|x| * 0.55 / limit + 1))`. The element never travels past `limit`.
- Use it on sheets dragged above their resting place, carousels and paged views at their ends, and pull-to-refresh past its trigger. *Tested:* a 40 pt upward limit on bottom sheets.
- Settle back critically damped (no bounce) for frequent surfaces. *Tested:* damping 30, stiffness 340, mass 1, overshoot clamped.

### 9. Reveal with masks

Uncover content by animating a mask or clip shape over it, instead of fading or sliding the content itself.

- Forms: a wipe from one side, a circle growing from the tap point, text lines rising from behind an invisible baseline.
- The content stays still while its window moves, which reads as deliberate and revealed. Use it for rare, special moments (a reward, a result, a hero), never for routine lists or every screen.
- Web: animate `clip-path` or a `mask-image` gradient. Native: an `overflow: hidden` container with an animated size or translate, or a masked view.
- Not yet tested in a shipped product; choose timings that fit the moment, usually 300–600 ms because it is rare.

### 10. Stage the focus

When one thing needs attention, quiet everything else: dim, blur, or push back the background so the focused element stands out.

- Bottom sheets and dialogs get a backdrop that fades in with them and tracks a drag: full dim at rest, none once the sheet is fully down. *Tested:* one warm dim at 45% for every sheet, 160 ms fade, sheet rising over 200 ms; close past 30% of the sheet's height or on an 800 pt/s downward fling.
- Spotlight a single onboarding tip instead of overlaying several.
- After a blocked submit, move focus (and scroll) to the first field that needs fixing.
- Wait for an exit animation to finish before opening the next overlay or confirmation, so two layers never compete.

## Reduced motion

- Honour the setting everywhere: replace movement with an instant change or a short fade; keep confirmations as text or announcements.
- Read the setting live, not only at launch, and make every animated path consult the same source.
- Web: one global `prefers-reduced-motion` rule that shortens transitions and animations, plus a check in any JavaScript-driven motion.

## Platform traps

React Native with Reanimated 4:

- Springs default to `mass: 4`, which wobbles and settles slowly. Set `mass: 1` explicitly.
- `withTiming`, `withDelay`, `withSequence`, and layout animations follow the Reduce Motion setting read at launch. When the app already decides from a live setting, pass `ReduceMotion.Never` so a mid-session change does not silently skip an animation the code still waits on.
- A worklet does not capture identifiers that appear only in a default parameter. In a release build this crashes on the UI thread (`Property '…' doesn't exist`). Make such parameters required and pass the value from the caller.
- A JS-side `.get()` can lag a UI-thread write. Keep measured sizes that JavaScript needs in refs, not only in shared values.
- Android `elevation` reorders paint: an elevated sibling draws over later siblings, including labels stacked on it. Remove elevation from stacked layers or reorder them.
- React Compiler lint forbids reading refs during render, which includes gesture callbacks built inline. Route them through shared values, or through state plus an effect.
- On iOS a quick synthetic swipe may not drive a gesture-handler pan in automated tests; use a slower pan with explicit duration.

Web:

- Name transitioned properties; never `transition: all`.
- Animate `transform`, `opacity`, and `filter`; avoid animating layout properties on large or frequent elements.
- Keep hit areas stable while the visual animates, so a target does not move under the pointer.

## Audit questions

Use these for a motion or interaction audit, or as part of a review:

1. For each action people do daily: does it respond within 400 ms, and does any animation make them wait?
2. Does each successful action have a visible, single confirmation on the element that changed, and does it stay still on refresh, sync, undo, and failure?
3. Do state changes happen in place, or do elements swap and jump?
4. Do drags and scrolls resist at their limits instead of stopping dead?
5. Do overlays dim and quiet the background, and does focus land where the person needs to act?
6. Are frequent targets large and within reach, and are rare or destructive ones apart?
7. Does each step show only the choices it needs?
8. Does every animation honour live reduced motion and keep an equivalent non-motion signal?
9. Is any motion stacked on a platform transition that already moves the same content?

Report findings with the screen, the action, the observed behaviour, the rule, and a concrete fix. Prove motion changes with before/after recordings at named states on each supported platform.
