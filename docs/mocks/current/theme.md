# Current theme (light only)

Sources: `web/src/index.css` (tokens and component classes) and `docs/DESIGN.md` sections 1 and 2. The dark theme is parked.
Usage counts are rough greps over `web/src` (Tailwind utilities, `var(--x)` in TSX, `var(--x)` in `index.css`).

## 1. Colour tokens (`:root` in `index.css`)

### Base and neutrals

| Token | Value | Used for |
|---|---|---|
| `--ground` | `#f2f4f7` | Page background (`html`, `body`) |
| `--ink` | `#0a0a0a` | Text, primary button fill (`.btn-p`), selected nav tab, `--foreground`, `--primary`, bars (`bg-foreground`), hotspot shade |
| `--muted-ink` | `#5b6068` | Secondary text, table headers, labels (`.lbl`, `.hint`), `text-muted-foreground` (about 86 uses), select chevron |
| `--line` | `#868c96` | Control borders (`.btn`, `.field`, `.chip`, `.core`), `.empty` dashed border, tracks and donut outlines. 3.3:1 on white |
| `--rule` | `#eceef2` | Table row dividers, card-internal rules (`divide-rule`, `border-rule`) |
| `--raised` | `#eceef2` | Button hover, `--muted`, `.later` background |
| `--subtle` | `#f7f8fa` | Group-heading rows in the Cores table, quiet fills |
| `--nav-ink` | `#3d4046` | Header tab text |
| `--map-bg` | `#eef1f5` | Map fallback background (no basemap) |
| `--border` | `#e2e5ea` | Card and table-box borders, `.card-h` rule, `* { border-color }` default |
| `--background`, `--card`, `--popover` | `#fff` | Cards, dialogs, popovers |
| `--secondary` | `#e4e7ec` | shadcn secondary surfaces |

### Meaning colours

| Token | Value | Used for |
|---|---|---|
| `--blue` / `--blue-bg` / `--blue-bd` | `#1d5fbf` / `#eff5fd` / `#bcd2f2` | Primary action link, selection (selected segment, option rows), focus ring (`--ring`), `.h-blue`, `.link` |
| `--green` / `-bg` / `-bd` | `#1a7f4b` / `#ecfdf3` / `#b7e4c7` | Measured-loss deviation within limit, "x of N" complete, `.h-green` |
| `--amber` / `-bg` / `-bd` | `#b45309` / `#fff7ed` / `#eec9a0` | Requested status (`.core-requested`), stale, warnings (`.note`), `.h-amber`, utilisation bar at 90% or more |
| `--red` / `-bg` / `-bd` | `#b42318` / `#fef3f2` / `#f1b4ad` | Cut, "Full", errors, `.badge`, `.btn-danger`, `--destructive`, `.h-red` |

### Core status colours

| Token | Value | Status |
|---|---|---|
| (white, `--line` border, outlined-circle icon) | `#fff` | Available (`.core`, `.core-available`) |
| `--amber` on `--amber-bg` | striped, dashed border | Requested (`.core-requested`) |
| `--res` | `#272a30` | Reserved (`.core-reserved`, diagonal stripes `#3f444c`) |
| `--use` | `#50555d` | In service, data value `In use` (`.core-inuse`) |
| `--ns` | `#6b7079` | Not verified (dashed `.h-ns`) |

### Map line colours (route type)

| Token | Value | Route type |
|---|---|---|
| `--line-trunk` | `#3b3f46` | Trunk (solid) |
| `--line-metro` | `#7a3fd1` | Metro (long dash and dot) |
| `--line-dcdc` | `#0f8a80` | DC-DC (double line) |
| `--line-dctoc` | `#c7307a` | DC-TOC (dashed) |
| `--blue` | `#1d5fbf` | Selected segment or route |

### shadcn aliases

`--foreground` = `--ink`; `--primary` = `--ink`; `--primary-foreground` = `#fff`; `--secondary-foreground` = `--ink`;
`--muted` = `--raised`; `--muted-foreground` = `--muted-ink`; `--accent` = `--blue-bg`; `--accent-foreground` = `--ink`;
`--destructive` = `--red`; `--input` = `--line`; `--ring` = `--blue`; `--card-foreground`, `--popover-foreground` = `--ink`.
Tailwind names (`bg-card`, `text-foreground`, `border-line`, `bg-ground`, and so on) are mapped in the `@theme` block (`--color-*`).

## 2. Fonts and sizes

- **Fonts:** Geist Variable (UI, `--font-sans`), Geist Mono Variable (port labels and codes, `--font-mono`). Self-hosted. IBM Plex is not used.
- **Numbers:** `font-variant-numeric: tabular-nums` on `body`, so every number is tabular.
- **Body:** 14px/1.45. `--text-body`: 13px (Tailwind `text-body`).
- **Segment title:** 32px/700. **Metric numbers:** 40px/700 (region percentage on the Dashboard). **Section title:** 16px/24px/600 (`.card-h h2`).
- **Labels:** 12px/500, line height 20px (`.lbl`, table headers `.tbl thead th`, `.colhead`). **Hints:** 13px.
- **Table cells:** 14px, 40px row height, 4px by 16px padding (`.tbl`). **Pills and chips:** 12px/600 (`.pill`), map chips 12px/700, badges 11px/700, `.later` 11px/600.
- **Minimum text size:** 11px (map attribution).

## 3. Radius, borders, shadows

- **Radius:** card 8px (`--radius-xl`); buttons, fields, chips, `.empty`, `.tbox`, `.core` 6px (`--radius`, `-md`, `-lg`); small tags 4px (`--radius-sm`, `.later`, `.sw`); pills, badges and map chips 999px.
- **Borders:** 1px everywhere. Card and table box `#e2e5ea` (`--border`); controls `#868c96` (`--line`); dividers `#eceef2` (`--rule`); dashed `--line` for empty states and Not verified.
- **Shadows:** none. DESIGN says no shadows. The one exception is `shadow-sm` on a floating map element (`NetworkMap.tsx`).
- **Focus:** `3px solid --blue`, 2px offset (`:focus-visible`).

## 4. Spacing

- Page padding 24px sides (`px-6`), 24px top. Grid `grid-cols-12`, gutter 16px (`gap-4`).
- Card padding 20px. Card header: 12px bottom padding, 16px bottom margin, 1px rule.
- Header 60px high, sticky. Buttons 36px (small 32px). Fields 36px. Chips 32px.
- Map card height: 100vh minus 100px, clamped 600 to 1000px. Dashboard cards `h-[33rem]` (Utilisation and Customer hotspots).
- Minimum page width 1200px (`body`).

## 5. DESIGN.md summary

### Section 1: fixed constraints
- Desktop only. Minimum width 1200px. Check at 1280, 1440 and 1920; main check 1440x900.
- WCAG 2.1 AA: text at least 11px, text contrast 4.5:1, non-text contrast 3:1. Light theme only.
- Status and warning levels are never shown by colour alone: use a symbol, pattern or word.
- Everything works without the map: search and lists reach every segment and route.
- The selection lives in the URL hash (`#segment=...`, `#route=...`).

### Section 2: style tokens
- Fonts: Geist and Geist Mono, self-hosted, tabular numerals for every number.
- Ground `#f2f4f7`. White cards, 1px border `#e2e5ea`, radius 8px, no shadows, 16px gutters, 20px card padding.
- Type: segment title 32/700, metric numbers 40/700, section titles 16/600, labels 12/500.
- Colour only where it carries meaning: blue primary, green for measured-loss deviation and "x of N" complete, amber on `#fff7ed` for Requested, stale and warnings, red on `#fef3f2` for cut, zero free ("Full"), short route leg and errors, slate for In service, dark ink for Reserved.
- Map shapes: data centre a square, TOC a triangle, trunk site a diamond; line colours and patterns per route type, with a free-core number chip on each segment.

## 6. UI rules worth remembering (CLAUDE.md)
No eyebrow labels, no subtext under titles or numbers, no check-mark "healthy" chips. Core status words are Available, Requested, Reserved, In service. Map chips show only the free-core number.
