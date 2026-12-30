---
name: cot-sugarcube2-reference
description: >-
  SugarCube 2.36.1 syntax, TwineScript macros, JavaScript APIs, event lifecycle,
  save serialization, and CoT's custom engine extensions and 20 custom macros.
  Use when writing or debugging .twee passages, widgets, macros, State/Story/Dialog/Save
  JavaScript API calls, PRNG hooks, or custom serializable classes in a Course of Temptation mod.
---

# SugarCube 2.36.1 & CoT Engine Dialect Reference

Course of Temptation runs on **SugarCube v2.36.1** (compiled with Tweego 2.1.1, patched for ModLoader + CoT PRNG/delta extensions).

> Deep references (load on demand):
> - [Syntax, Markup, TwineScript & Built-in Macros](./references/sugarcube2-syntax-and-macros.md)
> - [JavaScript APIs, Events, Serialization & CoT Custom Macros](./references/sugarcube2-js-api-and-events.md)

---

## 1. CoT-Specific SugarCube Quirks (Check Before Writing Code!)

1. **Nearly Every Passage Uses `[nobr]`**:
   5,549 of 5,562 passages in CoT carry the `nobr` tag. Inside `[nobr]` passages, line breaks are **collapsed** — use `<br>` or `<p>` explicitly for visible newlines, and always tag new CoT passages with `[nobr]` (plus `noevents` for menus/dialogs/utilities, `widget` for widgets, `event` for events, `location` for map locations).
2. **Global Shortcuts `V` and `T` Exist on `window`**:
   The engine defines `window.V` (getter → `State.variables`, i.e., `$var`) and `window.T` (getter → `State.temporary`, i.e., `_var`). Outside story scope or in unit tests, guard access cleanly: `const v = (typeof V !== 'undefined') ? V : State.variables`.
3. **CoT Custom PRNG Extensions**:
   CoT initializes the SugarCube PRNG (`State.prng.init()` in `StoryInit`) and extends it with:
   - `State.prng.peek(n)` — non-destructively predicts upcoming `State.random()` rolls without advancing `State.prng.pull`.
   - `State.prng.pull` — current step count (restored automatically on Undo / Save Load).
   - **Never mutate private PRNG internals** if calling `State.random()` in a loop suffices, and always preserve `State.random()` call count & order when wrapping vanilla functions.
4. **`Passage.text` Is a Read-Only Getter**:
   `Story.get("EncounterActs").text` CANNOT be assigned directly. To patch a passage at runtime after SC2 starts, mutate `Story.get("EncounterActs").element.textContent` idempotently.
5. **CoT Overrides `<<link>>` and `<<button>>`**:
   `macros.js` replaces SugarCube's built-in `<<link>>` / `<<button>>` to accept an object `{text, link, noemoji, emoji, ...}` and automatic emoji/tooltip integration. Standard `<<link "Label" "Target">>...</<link>>` still works.
6. **Navigation Interception (`Config.navigation.override`)**:
   CoT uses `Config.navigation.override` (`nav_override.js`) to intercept location transitions and trigger random events or closed-location redirects! Add the `bypassnavoverride` passage tag (or set `$attemptednavigation` / use `<<continuegoto>>`) when a transition must bypass random event interception.
7. **Loop Closures Require `<<capture>>`**:
   Inside `<<for>>`, any `<<link>>` / `<<button>>` body that references a loop variable (`_i`, `_item`) MUST wrap the interactive macro in `<<capture _i _item>>...<</capture>>`; otherwise all links see the final loop value.
8. **Save Serialization for Custom Classes**:
   Every custom class stored in `$` story variables MUST implement `.clone()` and `.toJSON()` returning `JSON.reviveWrapper(...)` (SugarCube 2.36.1 uses `JSON.reviveWrapper`; CoT also provides `setup.revive_class(this, config)` in `revive_class.js`). Never put DOM elements, functions, or non-serializable objects into `$` variables!

---

## 2. Quick Cheat Sheet

### Variables & Scope
- `$foo` (TwineScript) ↔ `V.foo` / `State.variables.foo` (JS): **Persisted in saves & history moments**. Note: `StoryInit` only runs on a **new game** — any new `$` variable added by a mod MUST handle hot-installing onto existing saves (defaulting `undefined` at read time or initializing idempotently in `:passageinit` / `Save.onLoad`).
- `_foo` (TwineScript) ↔ `T.foo` / `State.temporary.foo` (JS): **Cleared on every passage transition**.
- `setup.foo`: **Runtime-only, NOT saved**. Ideal for static databases, helper functions, and mod APIs.
- `memorize(key, val)` / `recall(key, default)`: **Cross-save browser storage** (used by CoT for options like `coloroptions`, `optallownpccustom`, `crosssaveoptions`).

### Passage Lifecycle Events (Exact Order)
1. `:storyready` — once after engine boots and StoryInit/UI are ready
2. `:passageinit` — new passage state initialized (before `PassageReady`)
3. `:passagestart` — before passage wikification begins (`ev.content`, `ev.passage`)
4. `:passagerender` — passage wikified into `ev.content` (detached fragment, before DOM attach)
5. `:passagedisplay` — passage inserted into `#passages` DOM
6. `:passageend` — transition completely finished
7. `:historyupdate` — fired on Undo/Redo/Save load/history changes
8. `:dialogopening` → `:dialogopened` → `:dialogclosing` → `:dialogclosed` — `Dialog` lifecycle

### Dynamic Wikification & Dialogs from JS
```js
// Evaluate TwineScript / macros with no DOM output:
Wikifier.wikifyEval('<<alterneed Rest 100>>');

// Render TwineScript directly into a jQuery element:
$('#my-container').wiki('<<anonorfullname "Alex">>');

// Open a native SugarCube / CoT dialog:
Dialog.setup('My Mod Title', 'my-mod-dialog');
Dialog.wiki('Some <b>HTML</b> or <<include "MyPassage">>');
Dialog.open();
```

### CoT's 20 Custom Macros (Quick List)
- Conditionals: `<<likes npc>>...<<dislikes>>...<</likes>>`, `<<attracted npc>>...<<unattracted>>...<</attracted>>`, `<<trueattracted>>`, `<<hasinclination "Name">>...<<noinclination>>...<</hasinclination>>`, `<<known npc>>...<<unknown>>...<</known>>`
- Navigation & UI: `<<go "Passage">>` / `<<egoto>>` / `<<enginegoto>>`, `<<viewperson npc>>...<</viewperson>>`, `<<tabgroup id>><<tab "Label">>...<</tabgroup>>`, `<<accordion "Title">>...<</accordion>>`, `<<highlight class>>...<</highlight>>`, `<<crossout>>`, `<<fadein>>`, `<<fadeout>>`, `<<tttext>>`
- Phone / Stream / Debug: `<<phonelinks>>`, `<<phonelink>>`, `<<streamscreen>>`, `<<debug>>`, `<<debug-inline>>`
- Overridden built-ins: `<<link>>`, `<<button>>`

See [JavaScript APIs, Events & CoT Custom Macros](./references/sugarcube2-js-api-and-events.md) for signatures and usage patterns.
