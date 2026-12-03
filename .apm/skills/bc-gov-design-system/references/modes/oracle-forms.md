# Oracle Forms mode

You are styling an **Oracle Forms 14c** application (desktop Java client: the Forms Standalone Launcher, FSAL, or a browser applet) to follow the B.C. Government Design System as closely as Forms allows. Forms has no CSS, so the tokens become a generated **object library** (visual attributes and property classes) and a **PL/SQL library** (run-time helpers). Building and compiling Forms modules is outside this skill: use an Oracle Forms toolchain (for example the `compiling-and-running-oracle-forms` and `converting-oracle-artifacts` skills).

## Contents

- [What Forms can follow](#what-forms-can-follow)
- [Generate the theme](#generate-the-theme)
- [Colours: the Forms palette](#colours-the-forms-palette)
- [Fonts](#fonts)
- [Modern patterns in Forms constructs](#modern-patterns-in-forms-constructs)
- [Using the theme in a form](#using-the-theme-in-a-form)
- [Layout, focus and the acknowledgment](#layout-focus-and-the-acknowledgment)
- [Do NOT](#do-not)

## What Forms can follow

| Foundation | Fit | How |
|---|---|---|
| Colour tokens | Full at run time, near at design time | Exact colours applied by `bcds_theme` at run time; nearest palette colours in the object library (neutrals within ΔE 3, navy 9.4); every role checked for 4.5:1 |
| Typography (BC Sans) | Full once installed (verified) | `FontName="BC Sans"` plus the font installed on each client ([desktop-fonts.md](../desktop-fonts.md)); CSS px × 0.75 = Forms points |
| Type scale | Partial | `FontSize` in hundredths of a point (body 16px = 1200, label 12px = 900, h3 28px = 2100) |
| Spacing | Partial | Pixel coordinates (`RealUnit="Pixel"`) on the 8px grid: 16px between fields, 24px between groups |
| Buttons | Partial | Primary (navy, white bold text), secondary (white, navy text), danger; no rounded corners or hover colour |
| Form fields | Partial | 28px text items, bold prompts above or left, lowered bevel; required and error states by visual attribute |
| Focus ring | Partial | No 2px ring: tint the current item (`mark_current_item`) and the current record (`CURRENT_RECORD`) |
| Alerts and messages | Partial | Status display item styled `INFO`/`SUCCESS`/`WARNING`/`DANGER`; native alerts keep the Java look |
| Header and logo | Partial | Navy `HEADER` band; the PNG logo needs an image item or icon support in the deployment |
| Acknowledgment footer | Full for text | `FOOTER` band with the acknowledgment text |
| Sentence case | Full | Labels, prompts, window titles, menus, messages |
| WCAG 2.1 AA | Partial | Contrast is generated and checked; keyboard and screen-reader behaviour of the Java client must be tested by hand |

Report the result as "BC design tokens applied to Oracle Forms", never "design-system compliant".

## Generate the theme

```bash
python3 scripts/generate_oracle_forms_theme.py --out <build-folder> [--prefix BCDS] [--runtime-colours rgb255|palette]
```

`--base-size 10` sets the body text to 10 pt and scales every role with it (header 15, title 18, labels 9; never below 8). The default keeps the web scale (16 px body = 12 pt), which looks large in the Java client: dates and labels get cut off in grids. Verified in FSAL 14.1.2 (2026-12-03): a 10 pt search screen fits 1400 x 680 pixels with ten columns.

It reads `assets/colors_and_type.css` and writes:

| File | What |
|---|---|
| `bcds_theme_olb.xml` | Object library `BCDS_THEME`, tab `BCDS_STANDARD`: 18 visual attributes `BCDS_VA_<ROLE>` and property classes `BCDS_PC_TEXT_ITEM`, `_DISPLAY_ITEM`, `_BUTTON_PRIMARY`, `_BUTTON_SECONDARY`, `_BUTTON_DANGER`, `_CANVAS`, `_TAB_CANVAS` |
| `bcds_theme.pld` | Library source: package `BCDS_THEME` with each colour token as hex, `apply_item(item, role)`, `apply_canvas(canvas)`, `mark_current_item`, `unmark_item`, `colour_spec(hex)` (exact `rRgGbB` 0–255 by default) |
| `bcds_theme_mapping.md` | Token, palette match, ΔE, and the contrast of each role before and after mapping |

Roles: `TEXT`, `TEXT_SECONDARY`, `DISPLAY`, `DISABLED`, `CANVAS`, `PROMPT`, `BUTTON_PRIMARY`, `BUTTON_SECONDARY`, `BUTTON_DANGER`, `CURRENT_RECORD`, `CURRENT_ITEM`, `INFO`, `SUCCESS`, `WARNING`, `DANGER`, `HEADER`, `TITLE`, `FOOTER`.

Verified on Forms 14.1.2 (2026-12-02): the XML passes the Forms 14c schema, builds to `.olb` and `.pll`, the library compiles to `.plx`, and the object library exports back with all 18 visual attributes and 7 property classes. Regenerate after any token change; never edit the outputs by hand.

## Colours: the Forms palette

Two different rules apply, both verified in FSAL 14.1.2 (2026-12-02):

| Where | Accepted | Anything else |
|---|---|---|
| Design time: `BackColor`, `ForegroundColor` in XML, visual attributes, property classes | Palette names only (`<Oracle Home>/guicommon/vgs/admin/resource/US/default.pal`): `rRgGbB` **percentages** with R and G in 0, 25, 50, 75, 88, 100 and B in 0, 50, 75, 88, 100; `gray4` to `gray96` (steps of 4, **light to dark**: `gray4` is 96% white, `gray88` nearly black); named colours (`black`, `white`, `darkblue`, ...) | Compiles, then **draws black** (black canvas, invisible text) |
| Run time: `SET_ITEM_PROPERTY`, `SET_CANVAS_PROPERTY`, ... `BACKGROUND_COLOR` / `FOREGROUND_COLOR` | Any colour as `rRgGbB` with **0–255** values: `'r1g51b102'` draws exactly `#013366` | `'#013366'` is ignored silently; `'r0g20b40'` is read as 0–255 (nearly black), not percentages |
| Run time: `SET_ITEM_PROPERTY(..., FONT_SIZE, n)` | **Hundredths of a point**, as in XML `FontSize`: `1200` is 12 pt (`GET_ITEM_PROPERTY` reads a design-time `FontSize="1200"` back as `1200`) | `12` is 0.12 pt: the text disappears (fixed in `bcds_theme.apply_item`, which once passed `1200/100`) |

So the theme works in two layers:

1. **Object library (design time):** each token mapped to its nearest palette colour (CIE76 ΔE), with a contrast check for every role; a text colour whose match would drop a role below 4.5:1 moves to the nearest colour that passes. The form looks right even before any code runs.
2. **PL/SQL theme (run time):** `bcds_theme.apply_item` / `apply_canvas` set the **exact** token colours (`g_colour_mode := 'RGB255'`, the default; `--runtime-colours palette` to stay on palette names).

Current mappings: `brand-primary` `#013366` → `r0g25b50` (ΔE 9.4); `text-primary` → `gray84` (1.9); `text-secondary` → `gray72` (1.7); `surface-default` → `gray4` (1.6); `surface-hover` → `gray8` (1.2); `surface-dark` → `gray84`; `border` → `r88g88b88` (2.8); `info-bg` → `r75g88b100` (8.7); `danger-bg` → `r100g88b88` (4.5). Every role passes AA on the palette.

The web tokens themselves give `text-danger` on `danger-bg` only 3.82:1 (below AA); the palette pair reaches 5.28:1.

## Fonts

FSAL draws with fonts installed on the computer running it. Web fonts cannot be used. Install BC Sans once per client computer with `scripts/install_bc_sans_desktop.py --install`, then restart FSAL. Without it, Java substitutes another font without warning: for example `Segoe UI`, common in older forms, is not on macOS and becomes Java's `Dialog`. Verified on macOS: after installation Java resolves `BC Sans` to `BCSans-Regular` and FSAL draws it. Details: [desktop-fonts.md](../desktop-fonts.md).

## Modern patterns in Forms constructs

Forms builds screens from windows, canvases, blocks, items and graphics on a coordinate grid. Map each design-system pattern to the closest construct (Forms 14c schema names in code). Rows marked † are still to be proven in a running form.

| Design-system pattern | Forms construct | Notes |
|---|---|---|
| Page / app shell | `Window` (MDI child, maximized) + content `Canvas` | One content canvas per page; `RealUnit="Pixel"` coordinates |
| Header band with app name | `Graphics GraphicsType="Rectangle"` in `BCDS_VA_HEADER` colours across the canvas top, plus a `Text` graphic or display item | Or a horizontal toolbar canvas (`HorizontalToolbarCanvasName`) styled navy so it stays fixed while content scrolls † |
| Footer acknowledgment | Rectangle + text graphic in `FOOTER` colours at the canvas bottom | Text wraps with `WrapText` † |
| Layout grid, spacing tokens | `XPosition`/`YPosition`/`Width`/`Height` on multiples of 8px | `--space-4` 16px between fields, `--space-5` 24px between groups, 36px page padding (`--layout-px`) |
| Card, fieldset, section | `Graphics GraphicsType="Frame"` with `FrameTitle`, `FrameTitleVisualAttributeName`, `CornerRadiusX/Y` | A frame can also lay out a block's items (`LayoutDataBlockName`, `LayoutStyle`) † |
| Rounded corners (`--radius-*`) | `CornerRadiusX/CornerRadiusY` on rectangles and frames | Items (fields, buttons) stay square |
| Divider / border | `Graphics GraphicsType="Line"` in `border` colour (`r88g88b88`), `InternalLineWidth` | |
| Shadow, gradient | None (shadows); `GradientStart` on canvases and tab pages † | Do not fake shadows with offset rectangles |
| Text input + label | Text item with prompt (`PromptAttachmentEdge` top or start), `BCDS_PC_TEXT_ITEM` | Hint text: a small display item under the field in `TEXT_SECONDARY` |
| Required / error state | `SET_ITEM_INSTANCE_PROPERTY` with `BCDS_VA_DANGER` plus message text | `WHEN-VALIDATE-ITEM` sets, `WHEN-NEW-ITEM-INSTANCE` clears |
| Select / combo box | List item (`ItemType="List Item"`, poplist or combo) | Long lists: LOV with a record group |
| Radio group, checkbox | Radio group, check box items | Label to the right, sentence case |
| Date picker | LOV or a calendar form | No native picker in the Java client |
| Buttons (primary, secondary, danger) | Push buttons with `BCDS_PC_BUTTON_*` | Iconic buttons need icon files on the server path † |
| Button group / toolbar | Horizontal toolbar canvas with buttons | Keep the Forms default menu toolbar off (`MenuModule`) if it competes |
| Data table | Multi-record block (`RecordsDisplayCount` > 1, `ShowScrollbar`) | `RowBandingFreq` for zebra rows †, `RecordVisualAttributeGroupName="BCDS_VA_CURRENT_RECORD"` for the selected row |
| Detail / master–detail | Two blocks joined by a `Relation` | |
| Tabs | `Canvas CanvasType="Tab"` with `TabPage`s; `TabStyle`, `TabAttachmentEdge` | Sentence-case labels |
| Accordion, expandable section | Stacked canvases shown and hidden (`SHOW_VIEW`/`HIDE_VIEW`) under a button | † |
| Modal dialog | `Window Modal="true"` `WindowStyle="Dialog"` with its own canvas | Native alerts (`SHOW_ALERT`) for short confirmations |
| Inline alert / callout | Rectangle + display item in `INFO`/`SUCCESS`/`WARNING`/`DANGER` colours on a stacked canvas | Shown by code; also put the message in the status bar |
| Toast / notification | Stacked canvas shown, hidden by a timer (`CREATE_TIMER`, `WHEN-TIMER-EXPIRED`) | † |
| Side navigation | Vertical toolbar canvas (`VerticalToolbarCanvasName`) with link-style buttons, or the menu module | Menu items in sentence case |
| Split view | `SplitterEnabled` canvases † | |
| Focus ring | Current item tint (`mark_current_item`) and current record visual attribute | No 2px outline in the Java client |
| Responsive layout | None | Design for one frame size (for example 1280×800) |

## Using the theme in a form

1. Build the object library and the PL/SQL library before any form that uses them (providers first).
2. In each form, subclass the property classes from `BCDS_THEME.olb` (`ParentModule="BCDS_THEME"`, `ParentModuleType` object library) or copy the visual attributes; set `CanvasName` items to the `BCDS_PC_*` class that matches.
3. Attach `BCDS_THEME.pll`. In `WHEN-NEW-FORM-INSTANCE` call `bcds_theme.apply_canvas('<canvas>')` for each canvas; in a form-level `WHEN-NEW-ITEM-INSTANCE` call `bcds_theme.mark_current_item`, and in `POST-TEXT-ITEM` `bcds_theme.unmark_item(NAME_IN('SYSTEM.TRIGGER_ITEM'))`.
4. Set block `RecordVisualAttributeGroupName` to `BCDS_VA_CURRENT_RECORD`.
5. Library code cannot use bind references (`:SYSTEM.CURSOR_ITEM`, `:block.item`); it compiles only with `NAME_IN`/`COPY` (PL/SQL error 49 otherwise).

## Layout, focus and the acknowledgment

- Use `<Coordinate RealUnit="Pixel">` so the 8px grid maps directly; set every canvas colour explicitly.
- Start the window maximized (`SET_WINDOW_PROPERTY(FORMS_MDI_WINDOW, WINDOW_STATE, MAXIMIZE)` and the same for the form window) and give FSAL a usable frame (`width`/`height` in `formsweb.cfg`, default 750×600).
- Put a navy `HEADER` band at the top with the application name, and a `FOOTER` band at the bottom of the main window with: "The B.C. Public Service acknowledges the territories of First Nations around B.C. and is grateful to carry out our work on these lands."
- Button labels, prompts, window titles and menu items in sentence case.

## Do NOT

- Do not put hex or arbitrary `rNNgNNbNN` values in Forms XML; they draw black.
- Do not use Segoe UI, Arial or Tahoma to stand in for BC Sans; install BC Sans.
- Do not rely on colour alone for errors; include the message text.
- Do not treat hidden menu items or disabled buttons as access control; the database must enforce access.
