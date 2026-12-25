# DAPP design

![DAPP Face](../assets/dapp-face.svg)

**DAPP** is the private brain for any AI. Open source. Runs on your machine. **DAPP (Data App)** is the product name. The mascot is **DAPP Face**. **DAPP Face** is also the human window over the same authenticated API. Face v0 Knowledge Explorer is live at `/face`.

Derp Face is the branding idea because DAPP sounds like that. The drawings in this repo are original DAPP Face marks.

This document records the brand system from the files that exist now. The public docs copy is [`website/docs/design.md`](../website/docs/design.md). Expression variants live in [`assets/dapp-face/`](../assets/dapp-face/). Those drawings may still be updated; keep the rules here, and treat the SVGs as the current source.

## Originality

DAPP Face is inspired by meme energy. Draw original faces only.

- Keep the original DAPP Face drawings in [`assets/`](../assets/).
- Redraw from scratch when a new expression is needed.
- Do not copy, trace, or remix classic Derp Face, Trollface, LOL faces, rage comics, or watermarked meme generators.
- A variant named `troll` or `lol` is still an original DAPP Face. It is an expression name, not a license to reproduce those memes.

## Visual style

The marks are black and white. Heads are round or lumpy-round. Lines look like an Excalidraw / hand-drawn marker sketch: thick, slightly uneven strokes with extra retrace passes. Expressions are dramatic.

Observed construction on the current primary mark [`assets/dapp-face.svg`](../assets/dapp-face.svg):

- Square canvas, black field (`#000000`)
- Off-white or white head fill (`#f2f2f2` on the primary mark, `#ffffff` on several variants)
- Black ink outlines with round caps and joins
- Uneven eyes and an off-center smile
- No color fills, no drop-shadow illustration, no photographic texture

Keep that handmade look on landing chrome, cards, and the mascot. Keep body copy and tables readable.

## Primary mark vs variant gallery

The **primary mark** is the default DAPP Face: uneven eyes and a quiet off-center smile. Use it for the README, favicon, navbar logo, social preview, and any place that needs one stable identity.

Expression variants are a **gallery**. Use them for mood, empty states, landing accents, and playful asides. They are not replacement logos.

| Mark | Files | Use when |
|------|--------|----------|
| **primary** | [`assets/dapp-face.svg`](../assets/dapp-face.svg), [`assets/dapp-face.png`](../assets/dapp-face.png) | Default identity: README, favicon, navbar, hero, share image |
| **happy** | [`assets/dapp-face/happy.svg`](../assets/dapp-face/happy.svg), [`assets/dapp-face/happy.png`](../assets/dapp-face/happy.png) | Delight, success, welcome. Squeezed eyes, huge grin, tongue |
| **lol** | [`assets/dapp-face/lol.svg`](../assets/dapp-face/lol.svg), [`assets/dapp-face/lol.png`](../assets/dapp-face/lol.png) | Big laugh, joke, “that worked.” Eyes slammed shut, laugh tears, wide mouth |
| **sleepy** | [`assets/dapp-face/sleepy.svg`](../assets/dapp-face/sleepy.svg), [`assets/dapp-face/sleepy.png`](../assets/dapp-face/sleepy.png) | Idle, waiting, overnight jobs. Heavy lids, slack mouth, small drool drip |
| **smug** | [`assets/dapp-face/smug.svg`](../assets/dapp-face/smug.svg), [`assets/dapp-face/smug.png`](../assets/dapp-face/smug.png) | Quiet confidence, a shipped win. Side-eye, raised brow, sideways grin |
| **troll** | [`assets/dapp-face/troll.svg`](../assets/dapp-face/troll.svg), [`assets/dapp-face/troll.png`](../assets/dapp-face/troll.png) | Mischief, a playful jab. Squint, huge jagged grin. Original DAPP Face only |
| **unimpressed** | [`assets/dapp-face/unimpressed.svg`](../assets/dapp-face/unimpressed.svg), [`assets/dapp-face/unimpressed.png`](../assets/dapp-face/unimpressed.png) | Dry “nope,” validation failure, empty result. Low lids, flat mouth |
| **yell** | [`assets/dapp-face/yell.svg`](../assets/dapp-face/yell.svg), [`assets/dapp-face/yell.png`](../assets/dapp-face/yell.png) | Alert, shout, operator warning. Wide eyes, huge shouting mouth |

On API pages and getting-started notes, prefer the primary mark or no mascot at all. Save yell, troll, and lol for moments that need a reaction.

## File locations

Repo and README art lives under [`assets/`](../assets/):

```text
assets/dapp-face.svg
assets/dapp-face.png
assets/dapp-face/happy.svg
assets/dapp-face/happy.png
assets/dapp-face/lol.svg
assets/dapp-face/lol.png
assets/dapp-face/sleepy.svg
assets/dapp-face/sleepy.png
assets/dapp-face/smug.svg
assets/dapp-face/smug.png
assets/dapp-face/troll.svg
assets/dapp-face/troll.png
assets/dapp-face/unimpressed.svg
assets/dapp-face/unimpressed.png
assets/dapp-face/yell.svg
assets/dapp-face/yell.png
```

The public docs site reads copies from [`website/static/img/`](../website/static/img/):

```text
website/static/img/dapp-face.svg
website/static/img/dapp-face.png
website/static/img/dapp-face-hero.svg
website/static/img/dapp-face-hero.png
website/static/img/favicon.svg
website/static/img/favicon.png
website/static/img/favicon.ico
website/static/img/dapp-face/{happy,lol,sleepy,smug,troll,unimpressed,yell}.{svg,png}
```

Keep the docs copies in sync with [`assets/`](../assets/). The hero crop is a docs-site export of the primary mark. README uses [`assets/dapp-face.svg`](../assets/dapp-face.svg), with [`assets/dapp-face.png`](../assets/dapp-face.png) kept as the raster export.

## Source of truth

**SVG is the source of truth.** Edit the SVG. Export PNG and favicon from that SVG.

PNG files are for GitHub README rendering, favicons, and any surface that cannot use SVG. [`website/static/img/favicon.ico`](../website/static/img/favicon.ico) and [`website/static/img/favicon.png`](../website/static/img/favicon.png) are exports of the primary mark. After an SVG change, re-export the matching PNG (and favicon, if the primary mark changed).

## Palette and UI

The Docusaurus theme in [`website/src/css/custom.css`](../website/src/css/custom.css) is the current UI contract. It is black, white, thick borders, and high-contrast cards. There are no generic SaaS gradients.

Light tokens:

| Token | Value | Role |
|-------|--------|------|
| `--dapp-ink` | `#111111` | Ink, borders, primary buttons |
| `--dapp-paper` | `#ffffff` | Page and card fill |
| `--ifm-color-primary` | `#111111` | Primary UI color |
| `--dapp-shipped` | `#0b6b2f` | Shipped status chip |
| `--dapp-planned` | `#8a4b00` | Planned status chip |
| `--dapp-border` | `3px solid #111111` | Thick chrome border |
| `--ifm-global-radius` | `0` | Square default chrome |
| `--dapp-sketch` | uneven blob radius | Hand-drawn card and mascot corners |

Dark tokens invert ink and paper (`#f5f5f5` on `#111111`) and lighten the shipped/planned chips (`#7dffa3`, `#ffd27a`).

UI notes from that stylesheet:

- Navbar and footer use a thick border and no drop-shadow chrome.
- Buttons use the thick border, bold type, and a hard offset ink shadow (`4px 4px 0`). Hover nudges the shadow in.
- Cards and the hero mascot use the sketch radius and a hard offset shadow.
- The navbar logo is circular, with a 2px ink ring on white.
- Status chips stay outlined and uppercase. Shipped is green; planned is amber.
- Heading rules and tables use the same thick ink borders.
- Keep body copy readable. Reserve the hand-drawn feel for chrome, cards, and the mascot.

## Do and don't

**Do**

- Make the landing page playful: mascot, thick borders, sketch cards, one-liner copy.
- Lead the landing with a primary row of private brain, private lake, and private analytics, then the 60-second loop. Put DAPP Face and MotherDuck in a smaller secondary row. Keep the Face gallery below those cards.
- Keep feature route tables, getting-started, and production notes readable. Procedures, tables, and env names come first.
- Keep [`.agents/skills/`](../.agents/skills/) as runbooks. Skills document how to operate DAPP; they are not a brand gallery.
- Use the primary mark wherever one face must stand for the product.
- Use variants from [`assets/dapp-face/`](../assets/dapp-face/) when the page needs a mood.
- Link files with relative paths in project markdown, for example [`DESIGN.md`](DESIGN.md) and [`assets/dapp-face.svg`](../assets/dapp-face.svg).

**Don't**

- Copy or trace classic Derp Face, Trollface, LOL faces, rage comics, or watermarked meme generators.
- Recolor the mascot, add gradients, or restyle the marks as generic SaaS illustration.
- Swap the navbar, favicon, or README face for a variant.
- Put dramatic mascot art in the middle of operator steps or API tables.
- Document remaining Face screens as live. Knowledge Explorer is shipped; ingest, skills, lake, and the other Face pages are NOW and are not live.
- Use absolute filesystem URIs in project markdown.

## Related

- Product intro and branding: [`README.md`](../README.md)
- Docs site styles: [`website/src/css/custom.css`](../website/src/css/custom.css)
- Public docs copy of this guide: [`website/docs/design.md`](../website/docs/design.md)
- Docs site overview: [`website/README.md`](../website/README.md)
