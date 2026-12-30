# CoT Mod Testing Patterns & CI/CD Templates

---

## 1. Reusable `jsdom` SugarCube + CoT Test Harness

```js
import { readFileSync } from 'node:fs';
import { JSDOM } from 'jsdom';
import jqueryFactory from 'jquery';

export function createCoTEnv({ chinese = false, cheats = true, prependNoSemi = false } = {}) {
  const dom = new JSDOM(`<!doctype html><html><body>
    <div id="ui-bar"><div id="ui-bar-body">
      <div id="story-caption"><div class="storymenu-button-container">
        <button>Options</button><button>Save</button>
      </div></div>
    </div></div>
    <div id="passages"><div class="passage"></div></div>
    <div id="ui-dialog"><div id="ui-dialog-title"></div><div id="ui-dialog-body"></div></div>
  </body></html>`, { runScripts: 'outside-only', url: 'http://localhost/' });

  const { window } = dom;
  const $ = jqueryFactory(window);
  window.$ = window.jQuery = $;

  const variables = { cheatsenabled: cheats, gameday: 1 };
  const temporary = {};
  window.V = variables;
  window.T = temporary;
  window.State = {
    variables,
    temporary,
    passage: 'Start',
    getVar: (k) => variables[k.replace(/^\$/, '')],
    setVar: (k, v) => { variables[k.replace(/^\$/, '')] = v; },
    random: () => 0.42,
    prng: { isEnabled: () => true, pull: 0, seed: 'test-seed', peek: (n = 1) => Array(n).fill(0.42) },
  };
  window.SugarCube = { State: window.State };
  window.setup = { kinkcontent_has: () => true, miscitems: {}, Shops: { db: {} }, Events: { db: [] } };
  if (chinese) window.modI18N = {};

  const modSrc = readFileSync(new URL('../src/my-mod.js', import.meta.url), 'utf8');
  const prefix = prependNoSemi
    ? 'window.who_is_here = function() { return "" }\n'
    : '';
  window.eval(prefix + modSrc);
  $(window.document).trigger(':storyready');

  return { dom, window, $, variables };
}
```

### Mandatory Edge-Case Checklist
- [ ] **ASI concatenation**: `prependNoSemi: true` executes without throwing.
- [ ] **Double-eval idempotency**: evaluating `modSrc` a second time leaves single listeners/nodes.
- [ ] **Missing globals**: evaluating `modSrc` when `State` / `setup` / `V` are `undefined` does not throw.
- [ ] **Bilingual UI**: test both `chinese: false` (English) and `chinese: true` (`window.modI18N`, plus `modSC2DataManager.getModLoader().getModByNameOne('ModI18N')`).
- [ ] **Re-render survival**: replacing `#story-caption` or `#ui-dialog-body` HTML restores injected UI once (never twice).
- [ ] **XSS safety**: NPC/item names containing `<img src=x onerror=alert(1)>` never inject raw HTML elements.
- [ ] **CSS audit**: scan `style/*.css` for unprefixed selectors and forbid `position: fixed`.

---

## 2. CDP Real-Game Zip Injection Pattern

Used by `cot_smoke_check.mjs` (and custom mod E2E scripts like `test/real-game-check.mjs`) to inject one or more `.zip` archives into an unmodified `CourseOfTemptation-ModLoader-*.html`:

```js
// Inject before any page script executes (via CDP Page.addScriptToEvaluateOnNewDocument):
const inject = '(' + function (zipB64List) {
  var value = [];
  Object.defineProperty(window, 'modDataValueZipList', {
    configurable: true,
    get: function () { return value; },
    set: function (v) {
      value = Array.isArray(v) ? v.slice() : [];
      for (var i = 0; i < zipB64List.length; i++) value.push(zipB64List[i]);
    }
  });
}.toString() + ')(' + JSON.stringify(base64Zips) + ');';
```

Why this works:
- CoT's ModLoader HTML initializes `window.modDataValueZipList = [ ...16 built-in addons... ]`.
- Defining a setter on `window.modDataValueZipList` before navigation captures the built-in array and appends your test mod zip(s) in exact order — so you can test standalone loading OR multi-mod coexistence (`WhoIsHere` + `ModI18N` + your mod) cleanly in a fresh temporary Chromium profile!

---

## 3. GitHub Actions CI & Release Workflow Patterns

### `.github/workflows/ci.yml`
- Triggers on `push`, `pull_request`, `workflow_dispatch`.
- Matrix on Node `22` and `24` (required by `jsdom`).
- Steps: `actions/checkout` → `actions/setup-node` → `actions/setup-python` → `npm ci` → `npm test` → `python3 scripts/package.py` → `actions/upload-artifact` (`dist/*.zip`).

### `.github/workflows/release.yml`
- Triggers on tag push `v*` (or `workflow_dispatch` with `tag` input).
- Steps: `npm ci` → `npm test` → `python3 scripts/package.py --expect-version "${TAG}"` → create GitHub Release attaching `dist/<ModName>-v<version>.zip`.
- Always verify `boot.json`'s `version` matches the git tag before releasing!
