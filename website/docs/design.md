---
title: Design
---

# DAPP design

![DAPP Face](/img/dapp-face.svg)

**DAPP (Data App)** is the product name. The mascot is **DAPP Face**. **DAPP Face** is also the human window over the same authenticated API. The mascot is shipped. Face v0 Knowledge Explorer is live at `/face`.

Derp Face is the branding idea because DAPP sounds like that. The drawings here are original DAPP Face marks.

This page is the public copy of the repo brand guide. The source of truth is `docs/DESIGN.md`. Expression variants live in the repo at `assets/dapp-face/` and on this site under `/img/dapp-face/`. Those drawings may still be updated; keep the rules here, and treat the SVGs as the current source.

## Originality

DAPP Face is inspired by meme energy. Draw original faces only.

- Keep the original DAPP Face drawings.
- Redraw from scratch when a new expression is needed.
- Do not copy, trace, or remix classic Derp Face, Trollface, LOL faces, rage comics, or watermarked meme generators.
- A variant named `troll` or `lol` is still an original DAPP Face. It is an expression name, not a license to reproduce those memes.

## Visual style

The marks are black and white. Heads are round or lumpy-round. Lines look like an Excalidraw / hand-drawn marker sketch: thick, slightly uneven strokes with extra retrace passes. Expressions are dramatic.

Current construction:

- Square canvas, black field
- Off-white or white head fill
- Black ink outlines with round caps and joins
- Uneven eyes and an off-center smile on the primary mark
- No color fills, no drop-shadow illustration, no photographic texture

Keep that handmade look on landing chrome, cards, and the mascot. Keep body copy and tables readable.

## Face gallery

Primary mark, then the expression set. These are brand drawings, not product UI.

| Primary | Happy | Unimpressed | Yell |
|---------|-------|-------------|------|
| ![Primary DAPP Face](/img/dapp-face.svg) | ![Happy DAPP Face](/img/dapp-face/happy.svg) | ![Unimpressed DAPP Face](/img/dapp-face/unimpressed.svg) | ![Yell DAPP Face](/img/dapp-face/yell.svg) |

| Sleepy | Smug | Troll | Lol |
|--------|------|-------|-----|
| ![Sleepy DAPP Face](/img/dapp-face/sleepy.svg) | ![Smug DAPP Face](/img/dapp-face/smug.svg) | ![Troll DAPP Face](/img/dapp-face/troll.svg) | ![Lol DAPP Face](/img/dapp-face/lol.svg) |

PNG copies sit next to each SVG for clients that cannot render SVG.

## Primary mark vs variant gallery

The **primary mark** is the default DAPP Face: uneven eyes and a quiet off-center smile. Use it for the favicon, navbar logo, social preview, and any place that needs one stable identity.

Expression variants are a **gallery**. Use them for mood, empty states, landing accents, and playful asides. They are not replacement logos.

| Mark | Site files | Use when |
|------|------------|----------|
| **primary** | `/img/dapp-face.svg`, `/img/dapp-face.png` | Default identity: favicon, navbar, hero, share image |
| **happy** | `/img/dapp-face/happy.svg`, `/img/dapp-face/happy.png` | Delight, success, welcome |
| **lol** | `/img/dapp-face/lol.svg`, `/img/dapp-face/lol.png` | Big laugh, joke, “that worked” |
| **sleepy** | `/img/dapp-face/sleepy.svg`, `/img/dapp-face/sleepy.png` | Idle, waiting, overnight jobs |
| **smug** | `/img/dapp-face/smug.svg`, `/img/dapp-face/smug.png` | Quiet confidence, a shipped win |
| **troll** | `/img/dapp-face/troll.svg`, `/img/dapp-face/troll.png` | Mischief, a playful jab. Original DAPP Face only |
| **unimpressed** | `/img/dapp-face/unimpressed.svg`, `/img/dapp-face/unimpressed.png` | Dry “nope,” validation failure, empty result |
| **yell** | `/img/dapp-face/yell.svg`, `/img/dapp-face/yell.png` | Alert, shout, operator warning |

On API pages and getting-started notes, prefer the primary mark or no mascot at all. Save yell, troll, and lol for moments that need a reaction.

## File locations

Repo and README art lives in `assets/`:

- `assets/dapp-face.svg` and `assets/dapp-face.png` — primary mark
- `assets/dapp-face/` — happy, lol, sleepy, smug, troll, unimpressed, yell

This docs site reads copies from `website/static/img/`:

- `website/static/img/dapp-face.svg`, `dapp-face.png`, `dapp-face-hero.svg`, `dapp-face-hero.png`
- `website/static/img/favicon.svg`, `favicon.png`, `favicon.ico`
- `website/static/img/dapp-face/` — the same variant gallery

Keep those copies in sync with the repo `assets/` tree. The hero crop is a docs-site export of the primary mark.

## Source of truth

**SVG is the source of truth.** Edit the SVG. Export PNG and favicon from that SVG.

PNG files are for README rendering, favicons, and any surface that cannot use SVG. After an SVG change, re-export the matching PNG (and favicon, if the primary mark changed).

## Palette and UI

The docs theme is black, white, thick borders, and high-contrast cards. There are no generic SaaS gradients.

| Token | Light | Role |
|-------|--------|------|
| Ink | `#111111` | Borders, primary buttons, body text |
| Paper | `#ffffff` | Page and card fill |
| Shipped | `#0b6b2f` | Shipped status chip |
| Planned | `#8a4b00` | Planned status chip |
| Border | `3px solid` ink | Navbar, cards, tables, buttons |

Dark mode inverts ink and paper and lightens the shipped and planned chips.

UI notes:

- Navbar and footer use a thick border and no drop-shadow chrome.
- Buttons use the thick border, bold type, and a hard offset ink shadow.
- Cards and the hero mascot use an uneven sketch radius and a hard offset shadow.
- The navbar logo is circular, with a 2px ink ring on white.
- Status chips stay outlined and uppercase.
- Keep body copy readable. Reserve the hand-drawn feel for chrome, cards, and the mascot.

## Do and don't

**Do**

- Make the landing page playful: mascot, thick borders, sketch cards, one-liner copy.
- Lead the landing with a primary row of private brain, private lake, and private analytics, then the 60-second loop. Put DAPP Face and MotherDuck in a smaller secondary row. Keep the Face gallery below those cards.
- Product pages lead with the outcome. Keep feature route tables, getting-started, and production notes readable; procedures, tables, and env names belong there.
- Keep getting started a short path: pull and deploy, then point any AI agent at OpenAPI with `DAPP_API_KEY` from the environment or a local uncommitted file.
- Keep agent skills as runbooks. Skills document how to operate DAPP.
- Use the primary mark wherever one face must stand for the product.
- Use gallery variants when the page needs a mood.

**Don't**

- Copy or trace classic Derp Face, Trollface, LOL faces, rage comics, or watermarked meme generators.
- Recolor the mascot, add gradients, or restyle the marks as generic SaaS illustration.
- Swap the navbar, favicon, or default face for a variant.
- Put dramatic mascot art in the middle of operator steps or API tables.
- Document remaining Face screens as live. Knowledge Explorer is shipped; ingest, skills, lake, and the other Face pages are NOW and are not live.

## Next

- [DAPP Face](./features/dapp-face.md) — human window and shipped Knowledge Explorer
- [Who DAPP is for](./icp.md) — the story, the people it helps, and why DAPP
- [Roadmap](./roadmap.md) — NOW is DAPP Face
- [Getting started](./getting-started.md) — local stack and production pins
