---
name: cot-mod-testing
description: >-
  Three-tier testing, verification, debugging, and CI/CD workflow for Course of
  Temptation (CoT) mods: boot.json static linting, jsdom unit tests (ASI
  concatenation, idempotency, ModI18N bilingual, XSS safety), and headless
  Chromium CDP smoke tests against the real CourseOfTemptation-ModLoader HTML
  including multi-mod coexistence checks (WhoIsHere, ModI18N). Use when writing
  tests, verifying a CoT mod, debugging load failures, or configuring CI/Release.
---

# CoT Mod Testing, Real-Game Verification & CI/CD

Verify every Course of Temptation mod through three lightweight tiers before releasing.

> Deep reference (load on demand):
> - [Unit Test Harness, Coexistence Checks & GitHub Actions Templates](./references/testing-patterns.md)

---

## Tier 1 — Static Validation & Deterministic Packaging

Run `cot_pack.py` from `cot-mod-dev` to validate `boot.json`, verify all listed files exist, check for DoL-only addon mistakes, enforce leading `;` ASI protection on `scriptFileList`, validate `earlyload`/`preload` wrappers, and build the `.zip`:

```bash
python3 .agents/skills/cot-mod-dev/scripts/cot_pack.py /path/to/MyCoTMod --strict
```

---

## Tier 2 — Fast `jsdom` Unit Tests (`npm test`)

Keep unit tests fast, deterministic, and independent of the 30 MB game HTML (`test/run-tests.mjs` using `jsdom` + `jquery`). Every CoT mod test suite should cover:

1. **Core logic & edge cases**: boundary values, missing/disabled SugarCube globals (`State`, `V`, `setup.*`), safe degradation when another mod already wrapped a function.
2. **ASI Concatenation Safety (WhoIsHere Test)**: concatenate a trailing-semicolon-omitted stub (`window.who_is_here = function() { return "" }\n`) right before your `scriptFileList` source and evaluate them together in one `<script>` — must NOT throw `(intermediate value)(...) is not a function`!
3. **Double-Load Idempotency**: executing the script twice must not register duplicate hooks, duplicate DOM nodes, or double-wrap functions.
4. **UI Re-render & Event Lifecycle**: simulate `:passagerender`, `:passagedisplay`, `:passageend`, `:historyupdate`, `:dialogopened`, `#checkbox-cheatsenabled` `input`/`change`, and DOM replacement inside `#story-caption` / `#ui-dialog-body`.
5. **Bilingual (`ModI18N`) & XSS Safety**: test both English (no ModI18N) and Chinese (`window.modI18N = {}`, `作弊开关` anchor), and verify special characters (`<img onerror=...>`) render via `textContent` / escaping.
6. **CSS & Metadata Checks**: verify all custom classes/IDs carry your unique prefix, no `position: fixed`, and `boot.json` / `package.json` version consistency.

See [Testing Patterns](./references/testing-patterns.md) for reusable jsdom harness snippets.

---

## Tier 3 — Real-Game Headless Chromium CDP Smoke Check

Test the built `.zip` directly inside the **real** `CourseOfTemptation-ModLoader-*.html` without modifying the HTML file!
Use the bundled zero-dependency runner [cot_smoke_check.mjs](./scripts/cot_smoke_check.mjs) (requires Node 22+ and `chromium`):

```bash
# Single-mod real-game smoke test
node .agents/skills/cot-mod-testing/scripts/cot_smoke_check.mjs \
  --zip mods/MyCoTMod/dist/MyCoTMod-v1.0.0.zip \
  --expect-mod "MyCoTMod" \
  --assert "Boolean(window.MyCoTMod && window.MyCoTMod.version)"

# Multi-mod coexistence test (with WhoIsHere + ModI18N!)
node .agents/skills/cot-mod-testing/scripts/cot_smoke_check.mjs \
  --zip WhoIsHere-1.0.0.mod.zip \
  --zip ModI18N-0.8.5e-chs-1.0.0.mod.zip \
  --zip mods/MyCoTMod/dist/MyCoTMod-v1.0.0.zip \
  --expect-mod "WhoIsHere" \
  --expect-mod "ModI18N" \
  --expect-mod "MyCoTMod" \
  --screenshot /tmp/cot-smoke.png
```

How it works:
- Serves the real `CourseOfTemptation-ModLoader-*.html` on a local ephemeral HTTP port.
- Uses CDP `Page.addScriptToEvaluateOnNewDocument` to intercept `window.modDataValueZipList` and append base64-encoded mod zips before ModLoader starts.
- Waits until `#passages .passage` is rendered by SugarCube 2.
- Verifies zero uncaught `Runtime.exceptionThrown` errors, confirms every `--expect-mod` appears in `window.modUtils.getModListName()`, runs any `--assert` expressions, and exits non-zero on failure.

---

## Debugging Inside a Real Browser

- **Open ModLoaderGui**: click the bottom-left Mod Manager button (or press `Alt+M` / `Cmd+M`) to inspect mod load order, warnings, dependency mismatches, and logs.
- **SafeMode Recovery**: if a broken mod blocks boot, trigger the boot failure **3 times** — ModLoader automatically enters SafeMode with all mods disabled so you can uninstall it.
- **Console Inspection**:
  ```js
  window.modUtils.getModListName()              // Loaded mods in order
  SugarCube.State.variables                     // Live $ variables (V)
  SugarCube.State.prng                          // Live PRNG (seed, pull, peek)
  SugarCube.Story.get('PassageName').text       // Effective passage source
  ```
- **Local Rapid-Iteration Server** (adapted from `DOL-Mod-Created-Helper` `REMOTE_TEST`):
  Place a `modList.json` (`["dist/MyCoTMod-v1.0.0.zip"]`) alongside a symlink/copy of the CoT HTML and run `python3 -m http.server 52525` — ModLoader's `RemoteLoader` fetches your freshly packed zip on every browser refresh without re-uploading via IndexedDB!
