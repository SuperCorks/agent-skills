# Color and composition

Use this reference when choosing a palette or an accent color, and when composing a hero, campaign page, landing section, poster, cover, or social graphic where an image and a headline carry the design. It also covers reviewing a design that reads flat, forgettable, or unclear about where to look.

In inherit mode, only [accent placement](#3-put-the-accent-on-the-smallest-most-important-area) applies, using the product's existing accent. Do not replace an established palette or brand color to satisfy this reference.

## Color: a quiet base pair and one accent

### 1. Let two colors set the mood

Build the base from two colors that sit close in hue or contrast mildly with each other: navy and powder blue, sand and mocha, plum and warm ivory, forest green and old cream. They cover backgrounds, surfaces, and large areas. Text neutrals belong to the base.

The base alone usually looks finished but forgettable: clean, calm, easy to scroll past.

### 2. Add one accent chosen for contrast

Pick a third color that clearly separates from the base: across the color wheel, or much more saturated or lighter than both base colors. Test it by squinting at the whole page. If the accent does not pull the eye first, it is not doing the job.

- A soft accent can work against a loud base, as lilac balances cherry red and plum. Contrast is relative to the base, not a requirement to be neon.
- Ground the accent in the subject and brand. Do not reach for acid lime, hot pink, or electric violet by default; that is the black-and-acid default flagged in [designing.md](designing.md#catch-model-defaults).
- Keep the accent distinct from status colors, so a primary button never reads as an error or a success message.

### 3. Put the accent on the smallest, most important area

The accent takes the least space and makes the biggest impression. Use it only on what people should see first: the primary action, the logo or wordmark, the product, or the one figure that matters.

- If the accent is on most elements, it has become a third base color and directs nothing.
- If the accent sits mainly on decoration while the primary action is in a base color, attention goes to the wrong place.
- Do not fix a flat design by adding colors. Increase the contrast of the one accent, or move it onto the thing that matters.

### 4. Choose the background for the mood

The background sets the mood before anyone reads a word. Choose it on purpose:

- light, glossy gradients read modern and technical;
- a deep dark field with one glowing hue reads cinematic;
- a saturated full-bleed color reads as a statement;
- a moving or textured field adds energy to a static page;
- a soft pastel reads gentle without going blank.

Check text and control contrast across every region of a gradient or image, not only where it is easiest.

### Record the palette

In the [direction](designing.md#form-a-direction-before-coding), record the base pair, the accent, the elements that carry the accent, and where it never appears. Verify that the accent on the primary action meets 3:1 non-text contrast against its surface and that its label meets the project's text contrast target. Color must not be the only carrier of meaning.

## Composition moves

Use these on persuade and experience surfaces (see [designing.md](designing.md#read-the-brief)). Operate and read surfaces need clarity, not these moves.

Name the problem, then apply the matching move:

| The composition... | Move |
| --- | --- |
| does not pop | Raise contrast between subject and ground, or bring in the accent. |
| has no clear entry point | Add one focal point and quiet everything else. |
| has a subject that feels boxed in | Let it break the frame: overflow its container, crop off an edge, or overlap the next section. |
| has a headline that floats or feels pasted on | Layer it with the subject: tuck it behind the subject, overlap them, split it across the photo, or wrap it around the subject. |
| has a title that barely registers, or too much empty space | Scale the title until it fills the width, stack it, or let it run off the edge. |
| has an empty background | Repeat the headline or a key word behind the subject as texture. |
| feels static | Add direction: a tilt, a diagonal, an off-balance stack, or a shape that runs through the type. |
| has flat type | Give it one material treatment that fits the subject, such as glass, chrome, or a blur on a few words. |
| buries a key fact | Move it up the hierarchy, such as a date above the slogan. |

- Use one or two moves per composition. They compete when stacked. This is where the [one memorable idea](../SKILL.md#core-standard) is spent; keep the rest disciplined.
- Moves set a static composition. Animating them follows [motion-and-feedback.md](motion-and-feedback.md).

### Build them on the web

- Keep headlines as real text, not baked into images, so they stay accessible, selectable, translatable, and responsive.
- A subject in front of type needs a cut-out image (transparent WebP or PNG, or a mask) and explicit stacking order. Image inside letters uses `background-clip: text` with a solid fallback color that meets contrast.
- Size oversized and edge-running type with `clamp()` and check narrow widths: no word that matters may clip, and the primary action stays in the first viewport.
- Mark repeated background text and decorative shapes `aria-hidden="true"`.

## Review checks

- Can you name the accent and the elements that carry it? Is the primary action among them?
- Does a second accent, or accent-colored decoration, compete with the primary action?
- On persuade and experience surfaces in open-direction work: is there one focal point, and does the headline relate to the image instead of floating apart from it?

Report these as defects only when they affect the primary task, an acceptance criterion, or contrast. Otherwise they are suggestions.
