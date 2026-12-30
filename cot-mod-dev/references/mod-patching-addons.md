# ModLoader Patching Addons & ModI18N Coexistence

Exact `boot.json` configurations for the built-in addons bundled with Course of Temptation's ModLoader.

---

## 1. `TweeReplacer` (Targeted `.twee` Passage Patching)

Use when you need a small, composable edit inside a vanilla CoT passage (e.g., `PassageFooter`, `EncounterActs`, `StoryCaption`).

```json
{
  "addonPlugin": [
    {
      "modName": "TweeReplacer",
      "addonName": "TweeReplacerAddon",
      "modVersion": "^1.6.0",
      "params": [
        {
          "passage": "PassageFooter",
          "findString": "<<if tags().includes(\"streaming\")>><<streamchat>><</if>>",
          "replace": "<br><<= window.myModFooter()>><br><<if tags().includes(\"streaming\")>><<streamchat>><</if>>"
        }
      ]
    }
  ],
  "dependenceInfo": [
    { "modName": "TweeReplacer", "version": "^1.6.0" },
    { "modName": "ModLoader", "version": "^2.16.3" }
  ]
}
```

Supported parameter keys per entry:
- `passage`: Exact passage name (without `::` or `[tags]`).
- `findString` **or** `findRegex`: Match anchor in the passage body (pick one).
- `replace` **or** `replaceFile`: Replacement text inline, or path to a file inside the mod zip (also list that file in `additionFile`!).
- `debug`: Optional boolean to log match details.

**Best practice**: Keep `findString` minimal and unique to the target passage, and always inspect the exact vanilla text with `cot_extract.py passage "<Name>"` first.

---

## 2. `ReplacePatcher` (JS / CSS / Twee String Patching)

Use when patching a vanilla JS module (e.g., `pregnancy.js`, `shop.js`) or CSS file (`style.css`) whose internal closure cannot be wrapped at runtime.

```json
{
  "addonPlugin": [
    {
      "modName": "ReplacePatcher",
      "addonName": "ReplacePatcherAddon",
      "modVersion": "^1.0.0",
      "params": {
        "js": [
          {
            "fileName": "pregnancy.js",
            "from": "setup.Pregnancy.baseDuration = 168;",
            "to": "setup.Pregnancy.baseDuration = 84;"
          }
        ],
        "css": [
          {
            "fileName": "style.css",
            "from": "--rounded-border-radius: 5px;",
            "to": "--rounded-border-radius: 8px;"
          }
        ],
        "twee": [
          {
            "passageName": "Start",
            "from": "old snippet",
            "to": "new snippet"
          }
        ]
      }
    }
  ],
  "dependenceInfo": [
    { "modName": "ReplacePatcher", "version": "^1.0.0" }
  ]
}
```

Use `cot_extract.py list-js` and `cot_extract.py list-css` to get exact CoT `fileName` values (e.g., `pregnancy.js`, `entity.js`, `database_shop.js`, `style.css`).

**`ReplacePatcher` v1.3.0 constraints**:
- `"to"` MUST be a **non-empty string** (`t.to && typeof t.to === 'string'`). Passing `"to": ""` to delete a snippet fails `checkParams()` with `invalid params` — use `" "` or a comment placeholder like `/* removed */` instead.
- Each replacement object also supports optional `"all": true` to replace all occurrences instead of only the first match.

> **Note on `TweePrefixPostfixAddon` (v1.0.1)**: its `registerMod()` is an unimplemented stub (`// TODO`), so it cannot be configured via `boot.json` `addonPlugin`. For pre/post passage hooks, register a `WikifyTracer` callback (see [ModLoader Lifecycle](./modloader-lifecycle.md)) or use SugarCube navigation events.

---

## 3. `ImageLoaderHook` (Adding or Replacing Images)

Required whenever `imgFileList` is non-empty:

```json
{
  "imgFileList": [
    "res/img/my_mod_banner.png"
  ],
  "addonPlugin": [
    {
      "modName": "ModLoader DoL ImageLoaderHook",
      "addonName": "ImageLoaderAddon",
      "modVersion": "^2.3.0",
      "params": []
    }
  ],
  "dependenceInfo": [
    { "modName": "ModLoader DoL ImageLoaderHook", "version": "^2.3.0" }
  ]
}
```

> Note: CoT bundles `ModLoader ImageLoaderHookCore` v2.101.0 with aliases `["ImageLoaderHook", "ImageLoaderHookCore", "ModLoader DoL ImageLoaderHook"]`, so either `ModLoader DoL ImageLoaderHook` or `ImageLoaderHook` resolves cleanly.
> Avoid generic filenames that could accidentally collide with vanilla paths (`res/img/...`) unless intentionally replacing a vanilla image.

---

## 4. `ConflictChecker` (Ordering & Incompatibility Constraints)

`ConflictChecker` v1.3.0 recognizes exactly 6 constraint keys: `mustBefore`, `mustAfter`, `optionalBefore`, `optionalAfter`, `blackBefore`, `blackAfter`.

```json
{
  "addonPlugin": [
    {
      "modName": "ConflictChecker",
      "addonName": "ConflictCheckerAddon",
      "modVersion": "^1.0.0",
      "params": {
        "mustBefore": [],
        "mustAfter": [
          { "modName": "SomeBaseMod", "version": "^1.0.0" }
        ],
        "optionalBefore": [],
        "optionalAfter": [
          { "modName": "ModI18N", "version": "*" }
        ],
        "blackBefore": [
          { "modName": "IncompatibleMod", "version": "*" }
        ],
        "blackAfter": [
          { "modName": "IncompatibleMod", "version": "*" }
        ]
      }
    }
  ],
  "dependenceInfo": [
    { "modName": "ConflictChecker", "version": "^1.0.0" }
  ]
}
```

---

## 5. `CheckGameVersionCot` (Locking to a CoT Version)

CoT's `Version` passage contains `<<set Config.saves.version to "v0.8.5e">>`.
`CheckGameVersionCot` strips the leading `v` and inserts `-` before trailing letters, yielding `0.8.5-e`.

Only lock `GameVersion` if your mod breaks on minor updates (e.g., an i18n pack or deep passage patch):

```json
{
  "dependenceInfo": [
    { "modName": "GameVersion", "version": "=0.8.5-e" }
  ]
}
```

For resilient runtime-hook mods, **omit** `GameVersion` and feature-detect `setup.*` / DOM structures instead.

---

## 6. Coexistence with `ModI18N` (Chinese Localization Pack)

`ModI18N` (e.g., `ModI18N-0.8.5e-chs-1.0.0.mod.zip`) translates CoT via:
- `scriptFileList_inject_early`: `patch-formatList.js` + `dist/i18nLoad.js` (exposes `window.modI18N`),
- `scriptFileList_earlyload`: loads `i18n.json` (typeB JS/passage replacements),
- `scriptFileList_preload`: `dist/preload/preload.js` (patches version string on `:passageinit`),
- `styleFileList`: `css-base-i18n-fix.css`,
- `imgFileList`: localized maps (`res/img/map_univ_big.png`, `res/img/map_town_big.png`),
- Item/shop localization: uses `cn_name` across `i18n.json` (note: `ModI18N` itself does not read a `cn_description` field; handle bilingual descriptions in your own mod logic).

**CoT Mod Compatibility Rules with `ModI18N`:**
1. **Detect `ModI18N` reliably**:
   ```js
   function hasModI18N() {
     try { if (window.modI18N) return true; } catch (_) {}
     try {
       var loader = window.modSC2DataManager && window.modSC2DataManager.getModLoader && window.modSC2DataManager.getModLoader();
       if (loader && ((loader.getModByNameOne && loader.getModByNameOne('ModI18N')) || (loader.getModZip && loader.getModZip('ModI18N')))) {
         return true;
       }
     } catch (_) {}
     return false;
   }
   ```
2. **Runtime passage patching beats fragile `TweeReplacer` on translated prose**:
   If `ModI18N` replaces text in a passage (like `EncounterActs`), a load-time `TweeReplacer` rule targeting prose may miss or break translation. Instead, match **code tokens** (`<<if ...>>`, variable names, macro calls — which `ModI18N` preserves) or patch `Story.get(name).element.textContent` idempotently on `:storyready` / `:passageinit` / `:passagestart`.
3. **Match both EN and ZH UI text anchors**:
   For example, Options → Cheat has row label `Cheat Toggles` in English and `作弊开关` under `ModI18N`. Always check both (or prefer stable element IDs like `#checkbox-cheatsenabled`, `#story-caption`, `#character-dialog`).
4. **Provide `cn_name` on custom items** when appropriate, and select display text dynamically (`isChinese() ? item.cn_name || item.name : item.name`).
