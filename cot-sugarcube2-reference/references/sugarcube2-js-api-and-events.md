# SugarCube 2.36.1 JS APIs, Events, Serialization & CoT Custom Macros

---

## 1. Core SugarCube JavaScript APIs

All APIs are exposed in story script scope and on `window.SugarCube` (e.g. `SugarCube.State`, `SugarCube.Engine`, `SugarCube.Story`, `SugarCube.Dialog`).

### `State`
- `State.variables` (alias `V`) — current moment's story variables (`$var`).
- `State.temporary` (alias `T`) — current passage's temporary variables (`_var`).
- `State.getVar('$foo')` / `State.setVar('$foo', value)` — safe getter/setter supporting `$` and `_` paths.
- `State.passage` — current passage name.
- `State.turns` — total passage transitions.
- `State.history` / `State.active` / `State.activeIndex` / `State.length` / `State.expired`.
- `State.random()` — returns `[0, 1)` from the active PRNG (or `Math.random()` if PRNG disabled).
- `State.prng`:
  - `State.prng.isEnabled()` — `true` in CoT (`StoryInit` calls `State.prng.init()`).
  - `State.prng.seed` — string seed.
  - `State.prng.pull` — integer count of draws consumed so far.
  - `State.prng.peek(depth = 1)` — **CoT custom extension**: always returns an `Array` of the next `depth` numbers (even when omitted or `1`, e.g. `[val]`; capped at `depth <= 9000`) **without** advancing `pull`. Always check `typeof State.prng.peek === 'function'` for standard SC2 compatibility!

### `Story` & `Passage`
- `Story.has(name)` — boolean.
- `Story.get(name)` — returns `Passage` instance (`p.title`, `p.tags`, `p.text`, `p.element`, `p.processText()`). Note: the title property is `p.title`, NOT `p.name`!
- `Story.lookup('tags', 'location')` — array of matching `Passage` objects.
- **Runtime passage patching**: `p.text` is a **read-only getter**! To patch a passage after boot:
  ```js
  const p = Story.get('EncounterActs');
  if (p && p.element && typeof p.element.textContent === 'string') {
    const src = p.element.textContent;
    if (!src.includes('/* mymod */')) {
      p.element.textContent = src.replace(anchor, patched);
    }
  }
  ```

### `Engine`
- `Engine.play(passageName [, noHistory])` — navigate to a passage.
- `Engine.show()` — re-render current passage without pushing history.
- `Engine.backward()` / `Engine.forward()` / `Engine.go(offset)` / `Engine.goTo(index)`.
- `Engine.restart()` — restart story.
- `Engine.isIdle()` / `Engine.isPlaying()` / `Engine.isRendering()`.

### `Dialog`
- `Dialog.setup(title [, classNames])` — prepare modal dialog (in SugarCube 2.36.1, `Dialog.setup` is the standard API; `Dialog.create` was added in 2.37!).
- `Dialog.wiki(markup)` / `Dialog.append(content)` / `Dialog.body()` — populate `#ui-dialog-body`.
- `Dialog.open([options [, closeFn]])` — open modal.
- `Dialog.close()` / `Dialog.isOpen([classNames])`.

### `Save`
- `Save.onSave.add((save, details) => { ... })` — hook before saving (`details.type`: `'autosave'`, `'slot'`, `'disk'`, `'serialize'`).
- `Save.onLoad.add((save) => { ... })` — hook before loading a save (`save.state.history[i].variables`).
- `Save.slots`, `Save.autosave`, `Save.serialize()`, `Save.deserialize()`.
- Note: CoT uses IndexedDB saves (`idb.active`) and `Config.history.maxStates = idb.active ? 40 : 5` with delta compression (`idb.updateSettings("useDelta", true)`).

### `Macro` & `MacroContext`
```js
Macro.add('mymod_hello', {
  tags: ['mymod_else'], // omit `tags` (undefined) for self-closing; `null` or `[]` for container macro without sub-tags; `['else']` for sub-tags
  skipArgs: false,
  handler() {
    const arg0 = this.args[0];
    // For container macros, this.payload[0].contents has inner TwineScript
    $(this.output).wiki(`<span>Hello ${arg0}</span>`);
  }
});
```
- `Macro.has(name)` / `Macro.get(name)` / `Macro.delete(name)`.
- Inside `handler()`: `this.args`, `this.args.raw`, `this.args.full`, `this.output`, `this.payload`, `this.error(msg)`, `this.createShadowWrapper(fn)` (2.36.1; renamed `shadowHandler` in 2.37).

### `Config`
- `Config.navigation.override` — CoT owns this in `nav_override.js`. If you ever wrap it, chain to the existing function!
- `Config.passages.onProcess` — optional hook transforming passage text right before wikification (per-render).
- `Config.saves.version` — set to `"v0.8.5e"` in CoT's `Version` passage.

---

## 2. SugarCube Event Lifecycle

Listen via jQuery on `document`: `$(document).on(':passagerender', (ev) => { ... })` or `$(document).one(':storyready', ...)`.

| Event | When Fired | Useful Event Properties / Typical Use |
|---|---|---|
| `:storyready` | Once after SC2 boots and renders initial UI | One-time hook registration, runtime passage checks, initial UI scan |
| `:passageinit` | Before `PassageReady` runs for next passage | `ev.passage`; pre-passage variable maintenance |
| `:passagestart` | Just before passage text is wikified | `ev.passage`, `ev.content`; last chance to patch `passage.element.textContent` |
| `:passagerender` | Right after passage is wikified into detached fragment | `ev.passage`, `ev.content` (DOM element); append mod boxes (e.g. pregnancy check box) cleanly before paint |
| `:passagedisplay` | Right after passage is attached to `#passages` | DOM measurements, scrolling, sidebar sync |
| `:passageend` | Transition complete | Reset per-passage counters, refresh sidebar widgets |
| `:historyupdate` | History navigated (Back/Undo/Forward/Load) | Reset per-passage state on SL/Undo, resync PRNG/UI |
| `:dialogopening` / `:dialogopened` | Dialog opening / opened | Inject sections into `#character-dialog`, `View Person`, or `Options` dialogs |
| `:dialogclosing` / `:dialogclosed` | Dialog closing / closed | Cleanup or resync sidebar after Options changes |

---

## 3. Custom Class Serialization (Save & Undo Safety)

SugarCube clones `$` variables on every passage turn (for Undo) and serializes them via `JSON.stringify` on Save. Plain objects/arrays work automatically. Any custom class stored in `$` MUST implement `clone()` and `toJSON()`:

```js
class MyModTracker {
  constructor(data) {
    Object.assign(this, { count: 0, log: [] }, data);
  }
  clone() {
    return new this.constructor(clone(this));
  }
  toJSON() {
    const ownData = {};
    Object.keys(this).forEach((k) => { ownData[k] = clone(this[k]); });
    // SugarCube 2.36.1 uses JSON.reviveWrapper (Serial.createReviver is 2.37+!)
    return JSON.reviveWrapper('new setup.MyModTracker($ReviveData$)', ownData);
  }
}
setup.MyModTracker = MyModTracker;
```

CoT's own classes (`Person`, `Encounter`, `ClothingItem`, `ClothingGroup`, `ClothingWearMgr`, `BulletinBoard`, `RNG`) use `JSON.reviveWrapper` and `setup.revive_class(this, config)` (`revive_class.js`).

> **Prefer plain objects/primitives** in `$` story variables whenever possible — zero serialization risk, faster delta saves, and safe mod uninstallation! If you store a custom class instance in `$` and the player saves, **uninstalling the mod will break save loading** because `setup.<Class>` no longer exists during JSON revival.

---

## 4. CoT's 20 Custom Macros (`macros.js`)

Verified from `twine-user-script #49: "macros.js"`:

| Macro | Closing / Sub-tags | Purpose |
|---|---|---|
| `<<likes npc>>` | `<<dislikes>>` ... `<</likes>>` | Branch on `setup.people.likes_pc(person)` (accepts NPC name, object, or niche) |
| `<<attracted npc>>` | `<<unattracted>>` ... `<</attracted>>` | Branch on NPC attraction to PC |
| `<<trueattracted npc>>` | `<<trueunattracted>>` ... `<</trueattracted>>` | Strict attraction check |
| `<<hasinclination "Name">>` | `<<noinclination>>` ... `<</hasinclination>>` | Branch on whether PC has inclination |
| `<<known npc>>` | `<<unknown>>` ... `<</known>>` | Branch on `setup.people.is_known(person)` |
| `<<viewperson npc>>` | `<</viewperson>>` | Container macro rendering clickable NPC link (body = display text) opening View Person dialog |
| `<<highlight [class]>>` | `<</highlight>>` | Wrap span with highlight class (default `"notice"`, also `"version"`, `"bad"`, `"good"`, etc.) |
| `<<crossout>>` | `<</crossout>>` | Strikethrough text |
| `<<go "Passage">>` / `<<egoto>>` / `<<enginegoto>>` | self-closing | Wrapper around `Engine.play()` |
| `<<link>>` / `<<button>>` | `<</link>>` / `<</button>>` | CoT override supporting object arg `{text, link, noemoji, emoji, ...}` |
| `<<tabgroup id>>` | `<<tab "Label" [cls] [icon] [cond]>>` ... `<</tabgroup>>` | Tabbed panel UI (used by `OptionsTabgroup`, Character dialog); remembers active tab in `setup.savedTabs` |
| `<<accordion "Header">>` | `<</accordion>>` | Collapsible accordion section |
| `<<tttext>>` | `<</tttext>>` | Tabletop RPG styled text |
| `<<phonelinks [class]>>` / `<<phonelink ...>>` | `<</phonelinks>>` / `<</phonelink>>` | Phone UI container macros for link list & button |
| `<<streamscreen>>` | `<</streamscreen>>` | Streaming UI wrapper (`<main class="streamscreen">`) |
| `<<fadein>>` / `<<fadeout>>` | `<</fadein>>` / `<</fadeout>>` | Fade transition span wrappers |
| `<<debug>>` / `<<debug-inline>>` | `<</debug>>` / `<</debug-inline>>` | Debug-only hidden block/inline output |
