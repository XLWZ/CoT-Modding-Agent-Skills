---
name: cot-game-systems
description: >-
  Course of Temptation (CoT) internal game architecture, 75 JS source modules,
  setup.* databases and APIs, core classes (Person/Encounter/ClothingItem),
  content schemas (items, shops, clothes, events, pregnancy, needs, skills,
  relationships, time), GlobalWidgets, UI DOM extension points, and ModI18N
  bilingual integration. Use when reading, hooking, or extending any CoT
  gameplay system or UI panel.
---

# Course of Temptation (CoT) Game Systems & Extension Points

Reference for integrating mods cleanly with **Course of Temptation** (`v0.8.5e` / SugarCube 2.36.1).

> Deep references (load on demand):
> - [JS/CSS File Map, `setup.*` Modules, Classes & Story Variables](./references/cot-modules-and-files.md)
> - [Content Schemas (Items, Shops, Clothes, Events, Needs, Skills, Pregnancy) & GlobalWidgets](./references/cot-content-schemas.md)
> - [UI DOM Selectors, Theme Variables, Dialogs & ModI18N Bilingual Patterns](./references/cot-ui-and-i18n.md)

---

## 1. Architectural Map at a Glance

- **Compiled Size**: 5,562 passages (5,549 tagged `[nobr]`), 75 JS modules (`twine-user-script #1..#75`), 11 CSS modules (`twine-user-stylesheet #1..#11`).
- **Core Runtime Entry Points**:
  - `V` / `State.variables` — persistent player/world state (`$pc`, `$people`, `$location`, `$gameday`, `$hour`, `$minute`, `$pcmoney`, `$pcneeds`, `$pcskills`, `$cheatsenabled`, `$opt*`, `$encounter`, `$hangout`, `$peopleatlocation`).
  - `setup.*` — 38 PascalCase system modules (`setup.Shops`, `setup.Events`, `setup.Needs`, `setup.Skills`, `setup.Pregnancy`, `setup.Relationships`, `setup.Time`, `setup.Weather`, `setup.School`, `setup.Housing`, `setup.Maps`, `setup.NPCSimulation`, etc.) + 66 snake_case databases/utilities (`setup.people`, `setup.miscitems`, `setup.clothes`, `setup.food`, `setup.alcohol`, `setup.sextoys`, `setup.inclinations`, `setup.kink_content`, `setup.sexacts`, `setup.pc()`, `setup.people_db()`, etc.).
  - `window.*` classes — `Person`, `Encounter`, `ClothingItem`, `ClothingGroup`, `ClothingWearMgr`, `BulletinBoard`, `RNG`.
- **Special Story Passages**:
  - `StoryInit` — initializes PRNG, date/time, default PC stats/skills/needs/flags.
  - `PassageReady` — runs before every passage: calls `setup.update_vars(V)`, registers events, performs clothing cleanup, clears `setup.expandedNPCCache`.
  - `PassageHeader` / `PassageFooter` — renders status/streaming/header/footer widgets around passage body.
  - `PassageDone` — toggles `#passages` helper classes (`hasmap`, `streamingpassage`), cleans transient state.
  - `StoryCaption` — left sidebar UI (stats, clock, location, `.storymenu-button-container` with Character/People/Options/Help/Save).
  - `OptionsTabgroup` — renders `Content`, `Difficulty`, `Storyline`, `Color`, `Accessibility`, `Save`, and conditional `Cheat` (`$cheatsenabled`) tabs.

---

## 2. Quick Recipes for Common CoT Mod Tasks

### A. Add a New Misc Item & Put It in a Shop (Zero Addon Dependencies)
1. Register in `setup.miscitems[key]` on script load / `:storyready` (idempotently — check if key exists).
   - Provide `description`, `price`, `"purchase quantity"`, plus item-specific fields (e.g., for condoms, key **must contain `"condom"`** so `condom_types()` / `has_condom()` / `total_condoms()` detect it, plus `breakRate`, `fertilityMultiplier`, `pleasureMultiplier`).
   - Add `cn_name` / `cn_description` (or check `hasModI18N()`) for Chinese `ModI18N` support.
2. Insert into `setup.Shops.db[shopName].items` right after the desired category heading (`{"label": "Condoms"}` or localized heading).
   - `setup.Shops.databases` maps `"type"` values: `"food"`, `"clothes"`, `"alcohol"`, `"dormstuff"`, `"sextoys"`, `"makeup"`, `"piercings"`, `"outfit"`, `"books"`, `"misc"`.
3. Inspect exact shop names & item formats first:
   `python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py js database_shop.js --head 80`

### B. Add a New Random Event
1. Create a new `[event nobr]` passage in `tweeFileList` (e.g., `:: MyModEventExample [event nobr]`). End with `<<continuelink>>` so the player returns to `$attemptednavigation` or `$lastlocpassage`.
2. Push an event descriptor into `setup.Events.db` (an **Array**) from `scriptFileList`:
   ```js
   setup.Events.db.push({
     passage: 'MyModEventExample',
     tags: ['campus', 'walk'],
     frequency: 20,
     checkvar: '$cheatsenabled', // optional TwineScript expression
   });
   ```

### C. Safely Wrap a `setup.*` Game Function
1. Always store the original reference and guard against double-wrapping (`fn.__myModWrapped`).
2. If you inspect or reproduce RNG-consuming functions (e.g., `setup.Pregnancy.will_become_pregnant`), detect whether another mod already replaced the function; if modified, degrade to transparent delegation instead of clobbering the other mod!
3. Never alter `State.random()` call count unless changing RNG is the mod's explicit purpose.

### D. Inject UI into Sidebar, Options, Character, or View Person Dialogs
1. **Sidebar**: Mount inside `#story-caption .storymenu-button-container` (fallback `#ui-bar-body .storymenu-button-container`). Never use `position: fixed`.
2. **Options → Cheat**: Locate `.options-table` row containing `Cheat Toggles` (EN) or `作弊开关` (ZH), insert sibling row idempotently, and persist toggle via `State.setVar('$optmymod', checked)`.
3. **Character / View Person dialogs**: Observe `#ui-dialog` via `MutationObserver` + `:dialogopened` and append into `#character-dialog` / `#ui-dialog-body` idempotently.
4. **Live reaction to Enable Cheats**: Delegate `input` & `change` on `document` for `#checkbox-cheatsenabled`.

### E. Verify Exact CoT Source Before Writing Any Hook
Never guess function names, passage text, or DOM classes. Always extract directly from the game HTML:
```bash
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py search "<symbol>" --scope both
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py js "<filename.js>" --start 1 --end 120
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py passage "<PassageName>"
```
