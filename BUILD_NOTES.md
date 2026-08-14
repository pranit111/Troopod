# Purelane — Build Notes

Turning the Purelane prototype homepage into production Shopify sections on a
clean stock Dawn theme. Store: `ezzzgv-sg.myshopify.com` (password-protected).

## What I would flag in the original prototype

These are the things I'd raise with the designer/author before shipping, and
what I did about each:

| Original | Problem | What I did |
|---|---|---|
| Malformed final `</div` in the scenes stage | Browsers tolerate it; Liquid's parser doesn't | Fixed the tag |
| Hardcoded product names, prices, review counts | Merchant can't change anything without a dev | Products, prices, compare-at, availability, titles come from the platform |
| Hardcoded reviews | Same | Reviews are a **metaobject type** (see below) with preset blocks as fallback |
| Product art as 14 SVG data-URIs in one CSS block | Bloats CSS, can't be managed per product | Extracted to `assets/purelane-art-*.svg`, rendered by a shared snippet |
| Hardcoded `#scenes`/`#water`/dot element IDs and a fixed page order | Breaks the moment a merchant reorders/adds sections | Scene zones are `data-scene` attributes on sections; JS re-queries the DOM every frame — sections can be reordered, removed, added |
| "Shop bundle" buttons are dead `#anchors` | They don't buy anything | Combos post all their products to the cart in one form |
| Images have no dimensions | CLS | `aspect-ratio` inline on every product image, `loading="lazy"` everywhere except the hero's first 3 |
| Fonts loaded without preconnect | Late text swap | Preconnects in `theme.liquid` |
| `.rv` blur/translate on large sections | Expensive paint on low-end devices | Kept (it's the design) but honours `prefers-reduced-motion` |
| No sold-out state | Card would show "Add to cart" on an unavailable product | Disabled "Sold out" button from `product.available` |
| No focus-visible styles on cards/buttons | Keyboard users lose position | Kept the prototype's focus ring on buttons; review pass pending |

## Architecture

- `sections/purelane-hero.liquid` — offer stage (3 slides, autoplay, parallax),
  badge rail + strip. Products come from `product_list` settings; the compare
  price is the sum of the products' compare-at prices.
- `sections/purelane-reviews.liquid` — marquee rail. Reads
  `shop.metaobjects.purelane_review.values`; renders preset blocks until the
  merchant creates reviews. Pauses on hover/focus.
- `sections/purelane-combos.liquid` — scroll-snap rail of combo blocks
  (product_list + per-item taglines). Compare = sum of product compare-at;
  "You save ₹X" computed from the diff, overridable per combo. Highlight
  checkbox drives the `.hero-combo` styling. Add-to-cart adds all products.
- `sections/purelane-bundles.liquid` — 3 tier cards. Illustrative product rows
  with art-asset fallback when no products are picked.
- `sections/purelane-shop.liquid` — product shelf from a merchant-chosen
  collection, shared card snippet.
- Shared: `snippets/purelane-heading.liquid`, `snippets/purelane-product-card.liquid`,
  `snippets/purelane-art.liquid` (product image / art asset / placeholder).
- `assets/purelane.css` — the full prototype stylesheet for pixel fidelity,
  plus the design tokens. **Not yet pruned** — see What's next.
- `assets/purelane.js` — one file for all behaviour. No registries: reveal
  observer, hero stage timer, parallax and scene crossfades re-query the DOM
  per frame, so the theme editor can't break them. Re-init on
  `shopify:section:load`/`select`; parallax cleared on `deselect`.
- The scenes/water/bubble stage lives in `layout/theme.liquid` (it's page
  furniture, not a section), and follows the sections' `data-scene` zones.

## Data model (definitions)

The seed script (`tools/seed_store.py`) creates these on the store:

- Product metafields (namespace `custom`):
  - `custom.badge` — `single_line_text_field` — the pill on shop cards
  - `custom.rating` — `number_decimal` — e.g. 4.8
  - `custom.reviews` — `number_integer` — review count
- Metaobject type `purelane_review`:
  - `rating` `number_integer`, `title`/`author` `single_line_text_field`,
    `body` `multi_line_text_field`, `product` `product_reference`
  - Storefront-visible, so the section reads real platform content.

Seeding also creates 14 products (prototype artworks rasterised to PNG —
Shopify product images can't be SVG), a "Bestsellers" collection, and 5 review
entries. Edge cases seeded on purpose: one sold-out product, one product with
no image (exercises the placeholder), one with a very long title.

## QA so far

- **Renders clean**: all five sections, zero Liquid errors, on the dev theme
  preview (dev server: `shopify theme dev --theme 154174095539
  --store-password … --reconciliation-strategy=keep-local --nodelete
  --theme-editor-sync`).
- **Editor survival (simulated)**: reordered sections (shop first) and
  removed the reviews section via template JSON — page still renders without
  errors; order restored. The real drag-and-drop test in the theme editor UI
  is a manual pass.
- **CSS coverage**: every class the page emits has a rule (the handful of
  "orphans" are JS hooks like `has-submenu`, Shopify scaffolding, or inline
  styles in Dawn's header.liquid). Pruned `purelane.css` 52 KB → 42 KB,
  dropping rules for prototype sections that aren't part of this theme
  (`tools/prune_css.py`).
- **A11y (static)**: single `h1` (header logo demoted to `div`), every image
  has alt + width/height, stage dots and buttons carry labels, sold-out
  renders as a disabled button. Contrast: surface 17.3:1, body copy 8.6:1,
  kickers 4.8:1, primary button text 4.9:1 — all AA/AAA.
- **Geometry 1:1 (automated)**: Playwright walks at 375/390/640/768/1024/
  1440/1920 px — every section's top and height measured on the prototype
  (`purelane-homepage.html`) vs the dev-theme preview with reveal animations
  forced visible. All widths: zero drift on all 15 sections and scrollHeight.
  No horizontal overflow at 375/390. Header scroll state, ticker animation
  and reduced-motion (ticker off, reveals visible, no transforms) verified
  live on the theme. Caveat: this is measurement-based QA (no screenshot
  harness in this environment) — it pins layout/spacing/type exactly, which
  is what a "1:1 build" turns on; colours come from the prototype CSS
  verbatim.
- **Still manual**: real drag-and-drop in the theme editor UI, keyboard
  walkthrough, Core Web Vitals on a public URL.

## What's next

1. **Set store currency to INR** (admin-only, Settings → General) — otherwise
   prices render in USD.
2. Run `tools/seed_store.py` with the Admin API token (custom app
   `seed-script`), then wire the returned product IDs into the combos and hero
   block settings in `templates/index.json`.
3. QA passes: width walks done (see QA above) — remaining manual: real
   add/remove/reorder/reconfigure in the editor UI (including while the hero
   stage is playing), keyboard walkthrough, Core Web Vitals (PageSpeed on the
   password-protected storefront needs the password share link).
4. `shopify theme push` + publish, then share store URL + password.

Honest gaps: geometry is verified at seven widths by measurement, not by
screenshot diff (no screenshot harness in this environment) — glyph rendering
and colour are assumed correct because the CSS is the prototype's verbatim.
The bundle-picker "add N products, choose which ones" flow is out of scope —
the prototype's "Build this box" links to the shop shelf, and combos add
their products directly to the cart.

## AI workflow notes

What I delegated to Claude (Claude Code CLI): prototype reverse-engineering
(base64 extraction, section/CSS deconstruction), the Liquid ports and schemas,
the JS re-architecture for editor survival, theme-check/CLI plumbing, the
seed script, and these notes.

Where it failed and what to systematise:

1. **Local validation ≠ platform validation.** theme-check passed a Liquid
   `else` statement that Shopify's upload rejected. The only real test is a
   push to the dev theme — that now happens continuously via `theme dev`.
2. **CLI flags guessed wrong twice** (`--password` vs `--store-password`),
   and a non-interactive `theme dev` retried a "reconciliation" prompt four
   times, creating stale dev themes each time. Fixed with
   `--reconciliation-strategy=keep-local --nodelete --theme-editor-sync`; the
   exact command is now the documented single entry point.
3. **Toolchain friction**: Shopify CLI 4.x needs Node 22 (user had 20) — a
   small wrapper at `~/.local/bin/shopify` pins Node 22 without touching the
   default.
4. **Output discipline**: a truncated theme ID in my message (line-wrap)
   cost the user a round-trip. Paste-ready single commands from now on.
5. **Screenshots**: headless browsers hang in this environment, so visual QA
   wasn't automatable. For a real workflow: a Playwright harness that logs
   into the storefront once and diffs the preview theme against the
   prototype at 375/768/1440.

What I'd systematise for repeat work: the section-port checklist (no element
IDs in JS-reachable markup, no filters inside `{% render %}` args, block
names ≤ 25 chars, dimensions on images), the seed script (idempotent, one
token → fully seeded store), and CI that runs `shopify theme check` **plus**
a push to a scratch dev theme on every commit.
