# SugarCube 2.36.1 Syntax, TwineScript & Built-in Macros

Concise reference based on the official SugarCube v2 documentation (`motoslave.net/sugarcube/2/docs/`) for version **2.36.1** (used by CoT).

---

## 1. Twee Passage Syntax

```twee
:: PassageName [nobr noevents]
<p>Passage content here.</p>

:: MyModWidgets [widget nobr noevents]
<<widget "mymod_badge">>
  <span class="cot-mymod-badge"><<= _args[0]>></span>
<</widget>>
```

- Passage header: `:: ExactName [tag1 tag2]` (no spaces around `::` issues; tags are space-separated inside `[...]`).
- Common SugarCube special tags: `nobr` (collapse line breaks), `widget` (register `<<widget>>` macros), `init` (legacy init), `script`, `stylesheet`.
- Special passage names executed by SugarCube: `StoryInit`, `PassageReady`, `PassageHeader`, `PassageFooter`, `PassageDone`, `StoryCaption`, `StoryBanner`, `StoryDisplayTitle`, `StoryMenu`, `Start`.
- Comments: `/* block comment */`, `/% twee comment %/`, `<!-- HTML comment -->` (HTML comments remain in DOM; `/* */` and `/% %/` are stripped by Wikifier).

---

## 2. Markup & Attributes

- **Naked variable**: `$pcname`, `_temp` (prints escaped text). Prefer `<<= expr>>` for clarity.
- **Links**: `[[Link Text|TargetPassage]]`, `[[TargetPassage]]`, `[[Link Text|TargetPassage][$flag to true]]`.
- **Dynamic HTML/SVG attributes**: prefix attribute with `@` to evaluate TwineScript expression:
  ```twee
  <div @id="_id" @class="'box ' + (_active ? 'on' : 'off')" @data-val="_n">...</div>
  ```
- **Line continuation**: trailing `\` joins lines without whitespace (useful outside `[nobr]`).
- **Verbatim**: `"""no wiki parsing"""` or `{{{code}}}`.

---

## 3. TwineScript Variables & Operators

| TwineScript Keyword | JS Equivalent | Notes |
|---|---|---|
| `to` | `=` | `<<set $x to 1>>` |
| `is` / `eq` | `===` / `==` | `<<if $x is "a">>` |
| `isnot` / `neq` | `!==` / `!=` | `<<if _doer.condom isnot "zero-feel™ condom">>` |
| `gt` / `gte` / `lt` / `lte` | `>` / `>=` / `<` / `<=` | Avoid raw `<` / `>` inside macro tags! |
| `and` / `or` / `not` | `&&` / `\|\|` / `!` | Safe inside `<<if ...>>` |
| `def` / `ndef` | `!== undefined` / `=== undefined` | `<<if ndef $myflag>><<set $myflag to true>><</if>>` |

**Important**: Inside `<<...>>` macro arguments, avoid raw `>` (it can prematurely close the macro tag!). Always use `gt`, `gte`, `lt`, `lte`, or backtick expressions `` `a > b` ``.

---

## 4. Essential Built-in Macros

### Variables & Scripting
- `<<set $a to 1, _b to $a + 2>>` — assign variables.
- `<<unset $a, _b>>` — delete variables from `State.variables` / `State.temporary`.
- `<<run expr>>` — evaluate expression silently (side effects only, no output).
- `<<script>> ... <</script>>` — run a block of JavaScript (has `State`, `V`, `T`, `setup`, `$`).
- `<<capture $var _var>> ... <</capture>>` — snapshot variable values for deferred callbacks (`<<link>>`, `<<button>>`, `<<timed>>`, `<<repeat>>`).

### Display & Output
- `<<= expr>>` / `<<print expr>>` — evaluate and wikify result (parses markup/HTML).
- `<<- expr>>` — evaluate and print **HTML-encoded** text (XSS-safe for untrusted strings).
- `<<include "PassageName" ["element"]>>` — render another passage inline.
- `<<silently>> ... <</silently>>` — execute code and discard all rendered output.
- `<<nobr>> ... <</nobr>>` — suppress automatic `<br>` from newlines inside block.

### Control Flow
- `<<if cond>> ... <<elseif cond2>> ... <<else>> ... <</if>>`
- `<<switch expr>><<case v1 v2>>...<<default>>...<</switch>>`
- `<<for _i to 0; _i lt _arr.length; _i++>> ... <<break>> <<continue>> <</for>>`
- `<<for _key, _val range _objOrArr>> ... <</for>>` (works on Arrays, Objects, Maps, Sets, Strings).

### Interactive Controls
- `<<link "Text" ["Target"]>> ... <</link>>` (in CoT, also accepts `{text, link, noemoji, ...}`).
- `<<button "Text" ["Target"]>> ... <</button>>`
- `<<linkreplace "Text" [t8n]>> ... <</linkreplace>>` / `<<linkappend>>` / `<<linkprepend>>`
- `<<checkbox "$var" uncheckedVal checkedVal [autocheck]>>`
- `<<radiobutton "$var" checkedVal [autocheck]>>`
- `<<textbox "$var" "default" ["Target"]>>` / `<<numberbox "$var" default>>` / `<<textarea "$var" "default">>`
- `<<listbox "$var" [autoselect]>><<option "Label" value>><</listbox>>`
- `<<cycle "$var" [autoselect]>><<option "A">><<option "B">><</cycle>>`

### DOM Manipulation Macros
- `<<replace "#selector" [t8n]>> ... <</replace>>`
- `<<append "#selector" [t8n]>> ... <</append>>` / `<<prepend "#selector">>`
- `<<remove "#selector">>` / `<<copy "#selector">>`
- `<<addclass "#selector" "cls">>` / `<<removeclass>>` / `<<toggleclass>>`

### Timing, Navigation & Widgets
- `<<goto "PassageName">>` — navigate immediately (note: CoT often uses `<<egoto>>` / `<<go>>` or `<<continuegoto>>`).
- `<<back ["Text"]>>` / `<<return ["Text"]>>`
- `<<done>> ... <</done>>` — run after current passage finishes rendering into DOM.
- `<<timed 200ms [t8n]>> ... <<next 500ms>> ... <</timed>>`
- `<<repeat 1s>> ... <<stop>> <</repeat>>`
- `<<widget "name" [container]>> ... <</widget>>` — MUST be inside a `[widget]`-tagged passage. Arguments in `_args` (or legacy `$args` — note CoT still uses `$args` in some older widgets, prefer `_args` in new mods!). For container widgets, `_contents` holds inner text.

---

## 5. SugarCube 2.36.1 Functions & Prototype Extensions

### Built-in Functions
- `clone(obj)` — deep clone (respects `.clone()` methods on custom classes).
- `either(a, b, ...)` — random pick using `State.random()`.
- `random([min,] max)` / `randomFloat([min,] max)` — inclusive integer / float using `State.random()`.
- `passage()` — current passage title; `previous()` — previous passage title.
- `tags([passageName])` — array of tags on current (or given) passage.
- `visited([name...])` / `hasVisited(name...)` / `lastVisited(name)` / `turns()` / `time()`.
- `variables()` (`State.variables`) / `temporary()` (`State.temporary`).
- `memorize(key, val)` / `recall(key, defaultVal)` / `forget(key)` — persistent cross-save storage.
- `triggerEvent(name [, targets])` — dispatch a jQuery event.

### Useful Prototype Extensions (Always Available in CoT)
- **Array**: `.includesAny(...)`, `.includesAll(...)`, `.pushUnique(...)`, `.unshiftUnique(...)`, `.concatUnique(...)`, `.delete(...)`, `.deleteAll(...)`, `.deleteAt(...)`, `.deleteWith(pred)`, `.count(val)`, `.countWith(pred)`, `.first()`, `.last()`, `.random()`, `.randomMany(n)`, `.pluck()`, `.pluckMany(n)`, `.shuffle()`.
- **String**: `.toUpperFirst()`, `.toLocaleUpperFirst()`, `.first()`, `.last()`, `.count(sub)`, `String.format(fmt, ...args)`.
- **Math**: `Math.clamp(val, min, max)`.
- **jQuery**: `$(el).wiki(markup)`, `$(el).ariaClick(fn)`, `jQuery.wiki(markup)`.
