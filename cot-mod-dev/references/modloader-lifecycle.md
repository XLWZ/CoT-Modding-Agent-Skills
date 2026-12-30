# sugarcube-2-ModLoader Lifecycle & API Reference (CoT)

Reference synthesized from `Lyoko-Jeremie/sugarcube-2-ModLoader` and verified against `CourseOfTemptation-ModLoader-v0.8.5e-2.101.1.html`.

---

## 1. Mod Sources & Priority Order

ModLoader loads mods from four sources in order; later sources override an earlier mod with the same `name`:

1. **Local (embedded in HTML)** — `modDataValueZipList` pre-packaged via `insert2html`.
2. **Remote (web server)** — fetched via `modList.json` next to the HTML when served over HTTP(S).
3. **LocalStorage** — legacy sideloading (unused due to size limits).
4. **IndexedDB** — user sideloaded mods added through ModLoaderGui (highest precedence).

Within the final ordered list:
- **Passages (`tweeFileList`)**: later mods overwrite earlier mods' passages of the same name, then overlay onto vanilla `<tw-passagedata>`.
- **Scripts (`scriptFileList`) & Styles (`styleFileList`)**: files with the same name across mods are **concatenated** in order (not overwritten), then merged onto vanilla `<script id="twine-user-script">` / `<style id="twine-user-stylesheet">`.

---

## 2. Complete Boot Pipeline

SugarCube 2 normally starts inside `jQuery(() => mainStart())`. The ModLoader-patched SC2 engine wraps startup in:
`window.modSC2DataManager.startInit().then(() => window.jsPreloader.startLoad()).then(() => mainStart())`.

Exact execution order before SugarCube 2 initializes:

1. Save unmodified `<tw-storydata>` snapshot (`SC2DataInfoCache`).
2. Read mod zips from Local → Remote → LocalStorage → IndexedDB; parse `boot.json`; run `DependenceChecker.checkFor()`.
3. **`scriptFileList_inject_early`**: inject each `<script>` synchronously into the DOM. Simultaneously invoke `canLoadThisMod` hooks (used by ModLoaderGui SafeMode / disable-mod) to filter remaining mods.
4. Trigger `AddonPluginHookPoint.afterInjectEarlyLoad`, `LifeTimeCircleHook.afterModLoad`, `AddonPluginHookPoint.afterModLoad` (awaited).
5. **`scriptFileList_earlyload`**: execute each script via `JsPreloader.JsRunner` (awaited). Lazy-loaded / decrypted mods injected here run their `inject_early` and `earlyload` immediately.
6. Trigger `AddonPluginHookPoint.afterEarlyLoad` (awaited).
7. **`registerMod2Addon`**: for every mod declaring `addonPlugin`, call the target addon's `registerMod(addonName, mod, modZip)` callback. (Addon providers MUST have called `registerAddonPlugin()` by the end of `earlyload`.)
8. Trigger `AddonPluginHookPoint.afterRegisterMod2Addon`.
9. Trigger `AddonPluginHookPoint.beforePatchModToGame`.
10. **Patch Mod to Game**: merge all mods' `styleFileList`, `scriptFileList`, `tweeFileList` into `<tw-storydata>`.
11. Trigger `AddonPluginHookPoint.afterPatchModToGame` — `TweeReplacer` and `ReplacePatcher` perform their replacements here!
12. `ModLoader.loadMod()` finishes; SC2 invokes `JsPreloader.startLoad()`.
13. **`scriptFileList_preload`**: execute each script via `JsPreloader.JsRunner` (awaited). Here `modUtils.getPassageData()` sees post-patch passages.
14. Trigger `AddonPluginHookPoint.afterPreload`.
15. Trigger `LifeTimeCircleHook.ModLoaderLoadEnd` — final pre-SC2 hook.
16. **SugarCube 2 boots**: parses `<tw-storydata>`, evaluates `<script id="twine-user-script">` (including all `scriptFileList` mods), runs `StoryInit` (new game) or restores save, and fires `:storyready` → `:passageinit` → `:passagestart` → `:passagerender` → `:passagedisplay` → `:passageend`.

---

## 3. Script Stage Formats & Rules

### `scriptFileList_inject_early`
- Executed as a normal `<script>` tag right after the mod is read.
- Synchronous code runs before `earlyload`. Promises launched here are NOT awaited.
- Best for: registering Addons (`registerAddonPlugin`), `LifeTimeCircleHook`s, `WikifyTracer` callbacks, or polyfills/libraries needed by `earlyload`.

### `scriptFileList_earlyload` & `scriptFileList_preload`
Executed internally as:
```js
(async () => {
  return ${jsCode}
})()
```
**CRITICAL**: Because `return ` is prepended directly to the start of the file:
- The file MUST start on **line 1, column 1** with `(() => {` or `(async () => {` (NO leading comments, NO leading semicolon, NO top-level `const` before it).
- Return a `Promise` (or use `async`) if ModLoader should await async work.

```js
(() => {
  const modUtils = window.modUtils;
  const p = modUtils.getPassageData('Start');
  // Dynamic passage add/update (ONLY effective before SC2 boots):
  modUtils.updatePassageData('MyMod_Dynamic', '<p>Hello</p>', ['nobr'], 0);
  return Promise.resolve('ok');
})();
```

### `scriptFileList` (Normal Story Scripts)
- Concatenated into `<script id="twine-user-script">` and evaluated by SugarCube 2 during engine startup.
- Has direct access to `setup`, `State`, `Story`, `Engine`, `Dialog`, `Save`, `Macro`, `Wikifier`, `V`, `T`, `$` (jQuery).
- **MUST begin with `;(function () { ... })();`** to prevent ASI crashes if an earlier mod's script omitted a trailing semicolon.

---

## 4. Complete `boot.json` Schema

```jsonc
{
  "name": "MyMod",                 // Required. Unique identifier used for deps & overrides.
  "nickName": {                    // Optional. Display name in ModLoaderGui (string or {cn, en}).
    "cn": "我的模组",
    "en": "My Mod"
  },
  "alias": ["LegacyModName"],      // Optional. Compatibility aliases for dependenceInfo resolution.
  "version": "1.0.0",              // Required. SemVer string.
  "scriptFileList_inject_early": [],
  "scriptFileList_earlyload": [],
  "scriptFileList_preload": [],
  "styleFileList": [],             // Required (may be empty []).
  "scriptFileList": [],            // Required (may be empty []).
  "tweeFileList": [],              // Required (may be empty []).
  "imgFileList": [],               // Required (may be empty []).
  "additionFile": ["README.md"],   // Recommended (optional at runtime; used by ModLoaderGui to show README). UTF-8 extra files (not loaded).
  "additionBinaryFile": [],        // Optional. Binary extra files.
  "additionDir": [],               // Optional. Extra directories stored as binary.
  "addonPlugin": [                 // Optional. Addon hooks to invoke for this mod.
    {
      "modName": "TweeReplacer",
      "addonName": "TweeReplacerAddon",
      "modVersion": "^1.6.0",
      "params": []
    }
  ],
  "dependenceInfo": [              // Optional. SemVer dependency checks (warnings in log if unmet).
    { "modName": "ModLoader", "version": "^2.31.2" },
    { "modName": "GameVersion", "version": "=0.8.5-e" }
  ]
}
```

---

## 5. Built-in Addons Bundled in CoT ModLoader (`v0.8.5e-2.101.1`)

| # | `name` | Version | Aliases | Purpose |
|---|---|---|---|---|
| 0 | `ModLoaderGui` | `1.9.1` | — | In-game Mod Manager UI (sort, enable/disable, sideload, logs, SafeMode) |
| 1 | `ConflictChecker` | `1.3.0` | — | Extra mod ordering / conflict constraints (`mustBefore`, `mustAfter`, `optionalBefore`, `optionalAfter`, `blackBefore`, `blackAfter`) |
| 2 | `ModLoader ImageLoaderHookCore` | `2.101.0` | `ImageLoaderHook`, `ImageLoaderHookCore`, `ModLoader DoL ImageLoaderHook` | Intercepts `<img>`/`<svg>` requests to serve images from mod zips |
| 3 | `ModSubUiAngularJs` | `1.2.0` | — | AngularJS sub-UI helper |
| 4 | `BeautySelectorAddon` | `2.9.0` | — | Switchable multi-skin image packs |
| 5 | `CheckGameVersionCot` | `2.2.3` | `CheckGameVersion` | Checks `GameVersion` dependency by parsing CoT's `Version` passage (`"v0.8.5e"` → `"0.8.5-e"`) |
| 6 | `ImageLoaderHook2BeautySelectorAddon` | `1.1.0` | — | Bridges ImageLoaderHook and BeautySelectorAddon |
| 7 | `TweeReplacerLinker` | `1.0.0` | — | Shares replacement ordering between `TweeReplacer` and `I18nTweeReplacer` |
| 8 | `TweeReplacer` | `1.7.0` | — | String / regex / file-backed replacement inside `.twee` passages |
| 9 | `I18nTweeReplacer` | `1.1.0` | — | I18n-aware TweeReplacer |
| 10 | `I18nTweeList` | `1.0.0` | — | I18n support for `tweeFileList` |
| 11 | `I18nScriptList` | `1.0.0` | — | I18n support for `scriptFileList` |
| 12 | `ReplacePatcher` | `1.3.0` | — | String replacement inside JS, CSS, and Twee files |
| 13 | `ModuleCssReplacer` | `1.0.1` | — | Deprecated CSS replacer (do not use) |
| 14 | `TweePrefixPostfixAddon` | `1.0.1` | — | Hook before/after passage or widget execution |
| 15 | `SweetAlert2Mod` | `1.1.0` | — | Exposes SweetAlert2 modal dialogs |

---

## 6. Key ModLoader Runtime APIs

### Mod Discovery & Interop (`window.modUtils`)
```js
window.modUtils.getModListName();        // string[] of loaded mod names
window.modUtils.getMod('ModName');       // ModInfo | undefined
window.modUtils.getModZip('ModName');    // ModZipReader | undefined
window.modUtils.getNowRunningModName();  // string | undefined (during mod script execution)

// Mod-to-mod API exposure (Mod A):
const selfInfo = window.modUtils.getMod(window.modUtils.getNowRunningModName());
if (selfInfo) selfInfo.modRef = { myFn() {} };

// Consuming Mod A from Mod B:
const modA = window.modUtils.getMod('ModA');
if (modA?.modRef) modA.modRef.myFn();
```

### Safe ModLoader Query APIs (v2.0.0+, never touch `modOrder` directly)
```js
const loader = window.modSC2DataManager.getModLoader();
loader.getModByNameOne('ModI18N');
loader.getModZip('ModI18N');
loader.getModEarlyLoadCache(); // safe during EarlyLoad
```

### Reading Files from a Mod Zip
```js
const zip = window.modUtils.getModZip('MyMod')?.zip;
// Works for both JSZip and ModPack (check zip.is_JeremieModLoader_ModPack if needed):
const text = await zip.file('data/config.json').async('string');
const b64  = await zip.file('res/icon.png').async('base64');
```

### Modifying `SC2DataInfo` Programmatically (in `afterPatchModToGame` / `preload`)
```js
const scOld = window.modSC2DataManager.getSC2DataInfoAfterPatch();
const sc = scOld.cloneSC2DataInfo();

// Edit an existing passage (content does NOT include the `:: Name` header):
const pp = sc.passageDataItems.map.get('PassageFooter');
if (pp) pp.content = pp.content.replace('old', 'new');

// Edit a vanilla JS file by basename:
const jsItem = sc.scriptFileItems.getByNameWithNoPath('pregnancy.js');
if (jsItem) jsItem.content = jsItem.content.replace('old', 'new');

// Add a new passage:
sc.passageDataItems.map.set('MyMod_Passage', {
  name: 'MyMod_Passage',
  id: 0,
  tags: ['nobr'],
  content: 'Hello from MyMod!',
});

sc.passageDataItems.back2Array(); // REQUIRED after map edits
window.modUtils.replaceFollowSC2DataInfo(sc, scOld);
sc.clean();
scOld.clean();
```

### Loading Mod Images Dynamically (`HtmlTagSrcHook`)
```js
// Option A: request base64 data URI directly
const dataUri = await window.modSC2DataManager.getHtmlTagSrcHook().requestImageBySrc('res/img/my_icon.png');
// Returns "data:image/png;base64,..." or undefined if not found in any mod.

// Option B: intercept a dynamically created <img> element
const img = document.createElement('img');
img.src = 'res/img/my_icon.png';
const hook = window.modSC2DataManager?.getHtmlTagSrcHook?.();
if (hook?.doHook && !img.hasAttribute('ML-src') && !img.getAttribute('src')?.startsWith('data:')) {
  img.setAttribute('ML-src', img.getAttribute('src'));
  img.removeAttribute('src');
  hook.doHook(img).catch(console.error);
}
```

### Registering Addon Hooks & Lifecycle Hooks (in `scriptFileList_inject_early`)
```js
window.modSC2DataManager.getAddonPluginManager().registerAddonPlugin(
  'MyMod',
  'MyModAddon',
  {
    registerMod: async (addonName, mod, modZip) => { /* REQUIRED even if empty */ },
    afterInjectEarlyLoad: async () => {},
    afterModLoad: async () => {},
    afterEarlyLoad: async () => {},
    afterRegisterMod2Addon: async () => {},
    beforePatchModToGame: async () => {},
    afterPatchModToGame: async () => {},
    afterPreload: async () => {},
  }
);

window.modSC2DataManager.getModLoadController().addLifeTimeCircleHook('MyMod', {
  canLoadThisMod: async (bootJson, zip) => true,
  PatchModToGame_start: async () => {},
  PatchModToGame_end: async () => {},
  ModLoaderLoadEnd: async () => {},
});
```

### `WikifyTracer` (Fast Post-Passage Fragment Hook)
```js
window.modSC2DataManager.getWikifyTracer().addCallback('MyModTracer', {
  afterPassage: (text, passageTitle, passageObj, node) => {
    // MUST filter fast — runs on every wikified passage!
    if (passageTitle !== 'TargetPassage') return;
    $(node).find('a');
  },
});
```
