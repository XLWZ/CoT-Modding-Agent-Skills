# CoT UI DOM Structure, Theme Tokens & ModI18N Patterns

Verified against `CourseOfTemptation-ModLoader-v0.8.5e-2.101.1.html` and `ModI18N-0.8.5e-chs-1.0.0.mod.zip`.

---

## 1. Stable DOM Anchors & Extension Points

| Region | Selector / Anchor | Notes & Re-render Behavior |
|---|---|---|
| **Left Sidebar** | `#ui-bar`, `#ui-bar-body`, `#story-caption` | Re-rendered on passage transitions via `StoryCaption`. |
| **Sidebar Menu Container** | `#story-caption .storymenu-button-container` (fallback: `#ui-bar-body .storymenu-button-container`) | Ideal place to append a sidebar mod block right below native `Help` / `Save` buttons; hides cleanly when sidebar collapses. |
| **Passage Content** | `#passages`, `#passages .passage` | Main story column. Append post-action feedback boxes inside `:passagerender` (`ev.content`) or `:passagedisplay`. |
| **Native Modal Dialog** | `#ui-dialog`, `#ui-dialog-title`, `#ui-dialog-body`, `#ui-dialog-close` | Shared by Character, View Person, People, Options, Help, Save dialogs. |
| **Character Panel** | `#character-dialog` (inside `#ui-dialog-body`) | Essentials tab of Character dialog. |
| **View Person (NPC) Panel** | `#ui-dialog-body` with `#view-people-backward` or NPC display markup | Opened by clicking `<<viewperson>>` links or selecting an NPC from People / Phone. |
| **Options Dialog Tabs** | `#ui-dialog-body .tabgroup-button` | Tabs: `Content`, `Difficulty`, `Storyline`, `Color`, `Accessibility`, `Save`, and conditional `Cheat` (when `$cheatsenabled === true`). |
| **Enable Cheats Checkbox** | `#checkbox-cheatsenabled` (in Options → Difficulty) | Delegate `input` & `change` on `document` to react instantly when the player toggles cheats on/off. |
| **Options → Cheat Table** | `.options-table` row containing `Cheat Toggles` (EN) or `作弊开关` (ZH) | Insert a sibling `.options-row` / `tr` matching the anchor's parent element structure for native styling. |

---

## 2. Re-render Survival Pattern (`MutationObserver` + Debounce)

SugarCube re-renders `#story-caption` and `#ui-dialog-body` dynamically (e.g., switching tabs inside Options or advancing passages). Use a debounced `MutationObserver` + idempotent marker attribute/class so your UI never duplicates and never triggers infinite mutation loops:

```js
let scanTimer = 0;
function scheduleScan() {
  if (scanTimer) return;
  scanTimer = window.setTimeout(() => {
    scanTimer = 0;
    syncModUi(); // MUST be idempotent and skip DOM writes when unchanged!
  }, 30);
}

function observeTarget(selector) {
  const target = document.querySelector(selector);
  if (!target) return null;
  const obs = new MutationObserver(() => scheduleScan());
  obs.observe(target, { childList: true, subtree: true });
  return obs;
}
```

**Important**:
- Inside `syncModUi()`, compare existing `textContent` / `hidden` / `classList` before mutating so you don't re-trigger `MutationObserver` on every scan.
- Listen to `:passagedisplay`, `:passageend`, `:historyupdate`, `:dialogopened`, `:dialogclosed` in addition to `MutationObserver`.
- Insert dynamic text with `textContent` (or `esc()` when building HTML strings) to prevent XSS.

---

## 3. CoT CSS Custom Properties & Styling Rules

Available CoT CSS variables (`twine-user-stylesheet`):
- Typography & borders: `--font-family`, `--font-size`, `--rounded-border-color`, `--rounded-border-radius`, `--rounded-border-style`, `--storymenu-button-border-style`, `--brick-border`, `--brick-border-color`, `--brick-border-width`.
- Index card & phone tokens: `--index-card-background-color`, `--index-card-line-color`, `--phone-background-color`, `--phone-background-color-emphasis`, `--phone-text-color`, `--phone-content-border`, `--phone-content-border-color`, `--phone-content-border-radius`.

**CSS Best Practices for CoT Mods**:
1. Prefix **all** selectors, IDs, CSS variables, and `@keyframes` (e.g., `.cot-mymod-*`, `--cot-mymod-*`).
2. Never use `position: fixed` overlays (they collide with the bottom-left ModLoaderGui button and mobile screens).
3. Respect `@media (prefers-reduced-motion: reduce)` for any flash/transition animations.
4. Keep controls responsive down to mobile widths (CoT has `mobile-exceptions.css` and an Android APK build!).

---

## 4. `ModI18N` Bilingual Pattern (English + Chinese)

```js
function hasModI18N() {
  try { if (window.modI18N) return true; } catch (_) {}
  try {
    const loader = window.modSC2DataManager?.getModLoader?.();
    if (loader?.getModByNameOne?.('ModI18N') || loader?.getModZip?.('ModI18N')) return true;
  } catch (_) {}
  return false;
}

const isChinese = () => hasModI18N();
const L = (zh, en) => (isChinese() ? zh : en);
```

- Always support both English and Chinese text when matching native UI labels (e.g., `Cheat Toggles` / `作弊开关`, `Condoms` / `避孕套`).
- For custom items, set `cn_name` (standard `ModI18N` field used across `i18n.json`) alongside `name`/`description`; if your mod renders its own localized descriptions, handle `isChinese()` in your own mod logic (since `ModI18N` itself does not read a `cn_description` field).
- Avoid `TweeReplacer` matches on long English prose sentences that `ModI18N` translates; match TwineScript code tokens instead, or patch `Story.get(name).element.textContent` at runtime.
