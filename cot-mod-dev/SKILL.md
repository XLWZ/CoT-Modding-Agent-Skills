---
name: cot-mod-dev
description: >-
  Core workflow, ModLoader architecture, boot.json specification, patching addons,
  and CLI tooling for developing Course of Temptation (CoT) mods on sugarcube-2-ModLoader.
  Use whenever starting, scaffolding, configuring, patching, packaging, or debugging
  a CoT Mod, choosing between runtime JS hooks and load-time TweeReplacer/ReplacePatcher,
  or extracting vanilla CoT passages/JS/CSS from the compiled ModLoader HTML.
---

# Course of Temptation (CoT) Mod Development

Guide for designing, implementing, patching, and packaging mods for **Course of Temptation** (`SugarCube 2.36.1` + `sugarcube-2-ModLoader`).

> Related skills in this workspace:
> - `cot-sugarcube2-reference` — SugarCube 2.36.1 markup, TwineScript, macros, JS APIs, events, and CoT's 20 custom macros.
> - `cot-game-systems` — CoT's 75 JS files, `setup.*` modules, content schemas (items/shops/clothes/events/NPCs), 240 `GlobalWidgets`, UI DOM selectors, and `ModI18N` bilingual conventions.
> - `cot-mod-testing` — `jsdom` unit tests, ASI concatenation checks, headless Chromium CDP real-game verification, and CI/CD.

---

## 1. Choose the Right Modification Strategy

Pick the least-invasive mechanism that achieves the goal:

| Need | Recommended Approach | Why |
|---|---|---|
| Wrap `setup.*` / `window.*` logic, add items/shops/clothes/events to `setup.*`, inject DOM UI | **`scriptFileList`** + **`styleFileList`** (pure JS + CSS) | Zero addon dependencies; survives game updates & `ModI18N` translations; easiest to unit-test. |
| Small targeted edits inside a vanilla `.twee` passage (e.g. adding a link in `PassageFooter`) | **`TweeReplacer`** addon (or runtime `Story.get(name).element.textContent` patch) | Avoids overwriting the entire passage; composes cleanly with other mods. |
| Small targeted edits inside a vanilla JS/CSS module when runtime wrapping cannot reach local closures | **`ReplacePatcher`** addon (`js` / `css` / `twee`) | Patches by exact `fileName` (e.g., `pregnancy.js`) before SC2 boots. |
| Add brand-new passages, scenes, locations, or `[widget]` helpers | **`tweeFileList`** (`.twee` files with unique passage names) | Standard Tweego syntax (`:: PassageName [nobr]`). Never collide with vanilla names unless replacing intentionally. |
| Replace or add images (`img` / `svg` / `res/img/*`) | **`imgFileList`** + **`ImageLoaderHook`** addon | ModLoader serves images from memory via `HtmlTagSrcHook` without needing a web server. |
| Dynamically inspect/edit passages, register an Addon, or perform async pre-boot work | **`scriptFileList_inject_early`** / **`scriptFileList_earlyload`** / **`scriptFileList_preload`** | Runs before SC2 starts; see [ModLoader Lifecycle](./references/modloader-lifecycle.md). |

**Rule of thumb (adapted from DoL Mod Helper best practices):**
1. **Base all patches on the English vanilla CoT HTML**, never on `ModI18N`-translated text. ModI18N patches passages/strings dynamically; anchoring on English source (or matching both EN/ZH for DOM anchors) preserves compatibility with both English and Chinese setups.
2. **Never copy unmodified passages** into `tweeFileList`, and avoid overwriting entire vanilla passages when `TweeReplacer` or a runtime hook suffices.
3. **Prefer new JS/CSS files** with unique names over overwriting vanilla filenames. ModLoader concatenates `scriptFileList` and `styleFileList` across mods rather than replacing them unless a filename matches a vanilla module.

---

## 2. CoT vs DoL ModLoader Differences (Do Not Copy DoL Assumptions!)

CoT shares `sugarcube-2-ModLoader` with Degrees of Lewdity (DoL), but ships a **different set of built-in addons** (verified in `CourseOfTemptation-ModLoader-v0.8.5e-2.101.1.html`):

- **CoT HAS**: `ModLoaderGui`, `ConflictChecker`, `ModLoader ImageLoaderHookCore` (aliases: `ImageLoaderHook`, `ModLoader DoL ImageLoaderHook`), `ModSubUiAngularJs`, `BeautySelectorAddon`, **`CheckGameVersionCot`** (alias: `CheckGameVersion`), `ImageLoaderHook2BeautySelectorAddon`, `TweeReplacerLinker`, `TweeReplacer`, `I18nTweeReplacer`, `I18nTweeList`, `I18nScriptList`, `ReplacePatcher`, `ModuleCssReplacer` (deprecated), `TweePrefixPostfixAddon`, `SweetAlert2Mod`.
- **CoT DOES NOT HAVE**: `CheckDoLCompressorDictionaries`, `DoLHookWidget`, `DoLLinkButtonFilter`, `DoLTimeWrapperAddon`, `ModdedClothesAddon`, `ModdedFeatsAddon`, `ModdedHairAddon`. Never declare these in CoT `boot.json`!
- **GameVersion format in CoT**: `CheckGameVersionCot` reads `Config.saves.version` from passage `Version` (e.g., `"v0.8.5e"`) and normalizes trailing letters to a prerelease tag (`0.8.5-e`). Declare strict version locks as `{"modName": "GameVersion", "version": "=0.8.5-e"}` only when truly version-locked.

---

## 3. Standard Mod Project Layout & `boot.json`

Recommended repository structure (keeps dev/test files outside the packaged zip):

```text
MyCoTMod/
├── boot.json              # Required at zip root
├── src/
│   └── my-mod.js          # Main script (MUST start with leading `;`)
├── style/
│   └── my-mod.css         # Scoped CSS (prefix all classes/IDs/vars)
├── twee/                  # Optional new .twee passages
├── res/                   # Optional images
├── scripts/               # Local packaging script (or use cot_pack.py)
├── test/                  # jsdom unit tests + optional CDP smoke check
├── dist/                  # Built MyCoTMod-v<version>.zip (gitignored)
├── README.md              # Included in additionFile (shown in ModLoaderGui)
└── LICENSE
```

Minimal `boot.json`:

```json
{
  "name": "MyCoTMod",
  "nickName": {
    "cn": "我的 CoT 模组",
    "en": "My CoT Mod"
  },
  "version": "1.0.0",
  "styleFileList": [
    "style/my-mod.css"
  ],
  "scriptFileList": [
    "src/my-mod.js"
  ],
  "tweeFileList": [],
  "imgFileList": [],
  "additionFile": [
    "README.md",
    "LICENSE"
  ]
}
```

Key `boot.json` rules:
- All paths are relative to the **zip root** using forward slashes (`/`). `boot.json` MUST sit at the zip root (no extra top-level wrapper folder!).
- Required keys: `name`, `version`, `styleFileList`, `scriptFileList`, `tweeFileList`, `imgFileList` (engine-enforced); `additionFile` is recommended by spec so ModLoaderGui can display `README.md` (allowed to be omitted at runtime).
- Optional keys: `nickName` (string or `{cn, en}`), `alias`, `scriptFileList_inject_early`, `scriptFileList_earlyload`, `scriptFileList_preload`, `additionBinaryFile`, `additionDir`, `addonPlugin`, `dependenceInfo`.
- First file in `additionFile` whose name starts with `readme` (case-insensitive) is rendered in ModLoaderGui as the mod description.
- Zip compression MUST be **Deflate** or **Store** with **no password**.

---

## 4. Mandatory CoT Modding Guardrails

1. **Defensive Leading Semicolon (`;`) in Every `scriptFileList` File**:
   ModLoader concatenates all mods' `scriptFileList` scripts into a single `<script>` tag. Third-party mods (notably `WhoIsHere` v1.0.0 `wihscript.js`) omit trailing semicolons after function expressions. If your file starts with `(function () { ... })()`, JS parses it as calling the previous mod's return value and throws `(intermediate value)(...) is not a function`, aborting the entire story script!
   Always start every `scriptFileList` file with:
   ```js
   ;(function () {
     'use strict';
     if (window.__myCoTModLoaded) return;
     window.__myCoTModLoaded = true;
     // ...
   })();
   ```
2. **Exact Wrapper Format for `earlyload` / `preload` Scripts**:
   ModLoader executes `scriptFileList_earlyload` and `scriptFileList_preload` via `(async () => { return ${jsCode}\n })()`. The file MUST start on line 1 column 1 with `(() => {` or `(async () => {` (NO leading comments or `;` before it!) and end with `})();`.
3. **Never Assign to `Passage.text` at Runtime**:
   In SugarCube 2, `Story.get("Name").text` is a **read-only getter** backed by `passage.element.textContent`. To patch a passage dynamically after boot (e.g., to stay compatible with `ModI18N`), read and write `Story.get("Name").element.textContent` idempotently.
4. **CSS Isolation & No Overlapping Fixed Overlays**:
   Prefix every custom class, ID, CSS variable, and `@keyframes` name (e.g. `cot-mymod-*`). Avoid `position: fixed` overlays that collide with the bottom-left ModLoaderGui button or mobile viewport; embed controls inside native containers (`#story-caption .storymenu-button-container`, `#ui-dialog-body`, `#passages`).
5. **Bilingual Compatibility with `ModI18N`**:
   Detect `ModI18N` via `window.modI18N || window.modSC2DataManager?.getModLoader?.()?.getModByNameOne?.('ModI18N')` and support both English and Chinese DOM anchors when injecting into UI tables.
6. **Save Safety & Graceful Degradation**:
   Never mutate save structure destructively; give new `$opt*` story variables sensible defaults when `undefined`; wrap all hooks/callbacks in `try/catch`; preserve `State.random()` consumption order when wrapping game functions so RNG determinism isn't broken unintentionally.

---

## 5. Helper Scripts & Workflow

Because CoT is distributed as a compiled single-file HTML (`CourseOfTemptation-ModLoader-*.html`) rather than an open source repo, use the bundled CLI tools instead of manually parsing the 30 MB HTML:

### Step 1 — Inspect Vanilla CoT Internals
Use [cot_extract.py](./scripts/cot_extract.py):

```bash
# Auto-discovers CourseOfTemptation-ModLoader-*.html in cwd or parent dirs (or pass --html)
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py info
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py list-addons
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py list-js
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py passage "PassageFooter"
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py js "pregnancy.js" --head 120
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py search "will_become_pregnant" --scope both
```

### Step 2 — Implement the Mod
- Consult [ModLoader Lifecycle](./references/modloader-lifecycle.md) for `boot.json`, hooks, `earlyload`/`preload`, `SC2DataInfo`, and `HtmlTagSrcHook`.
- Consult [Mod Patching Addons](./references/mod-patching-addons.md) for `TweeReplacer`, `ReplacePatcher`, `ConflictChecker`, `ImageLoaderHook`, and `ModI18N`.
- Consult `cot-sugarcube2-reference` and `cot-game-systems` for exact macros, `setup.*` APIs, and DOM selectors.

### Step 3 — Validate & Package the `.zip`
Use [cot_pack.py](./scripts/cot_pack.py) to validate `boot.json`, check ASI semicolons / wrapper syntax / addon dependencies, and build a deterministic Deflate zip:

```bash
python3 .agents/skills/cot-mod-dev/scripts/cot_pack.py /path/to/MyCoTMod
# Optional: check version tag and custom output path
python3 .agents/skills/cot-mod-dev/scripts/cot_pack.py /path/to/MyCoTMod --expect-version v1.0.0 -o dist/MyCoTMod-v1.0.0.zip
# Lint/validate only (no zip written):
python3 .agents/skills/cot-mod-dev/scripts/cot_pack.py /path/to/MyCoTMod --check-only
```

### Step 4 — Test & Verify
Follow `cot-mod-testing` to run `jsdom` unit tests and headless Chromium CDP real-game smoke checks against the actual CoT ModLoader HTML.

### Troubleshooting: ModLoader SafeMode
If a faulty mod prevents the game from booting, reloading/triggering the boot failure **3 consecutive times** enters ModLoader **SafeMode**, disabling all mods so you can open ModLoaderGui (bottom-left button, or `Alt+M` / `Cmd+M`) and remove the offending mod.
