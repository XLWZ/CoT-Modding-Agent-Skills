# CoT Content Schemas & GlobalWidgets Reference

All schemas verified directly from `CourseOfTemptation-ModLoader-v0.8.5e-2.101.1.html`.

---

## 1. Misc Items (`setup.miscitems`, `database_miscitems.js`)

```js
setup.miscitems['my custom condom'] = {
  description: 'English item description.',
  cn_name: '我的自定义避孕套',          // ModI18N convention (used across i18n.json)
  cn_description: '中文描述。',          // Optional custom-mod bilingual field (not read by ModI18N itself)
  price: 28,
  'purchase quantity': 10,              // Units received per purchase
  // Condom-specific fields (NOTE: key MUST match /condom/ for vanilla detection!):
  breakRate: 0.02,                      // 0.0..1.0
  fertilityMultiplier: 0.05,            // Multiplier when intact
  pleasureMultiplier: 0.95,
};
```

> **Condom gotcha**: Vanilla CoT discovers condoms via `Object.keys(setup.miscitems).filter(k => k.match('condom'))`. Any custom condom key MUST contain `"condom"`.

---

## 2. Shops (`setup.Shops.db`, `database_shop.js` & `shop.js`)

Supported `type` keys in `setup.Shops.databases`:
`"food"`, `"clothes"`, `"alcohol"`, `"dormstuff"`, `"sextoys"`, `"makeup"`, `"piercings"`, `"outfit"`, `"books"`, `"misc"`.

```js
// Shop entry structure inside setup.Shops.db[shopName]:
{
  description: 'Shop description text.',
  emoji: '🍆',
  detailed: true,        // Optional: show detailed item cards
  'eat immediately': false, // Optional (vending machines)
  items: [
    { label: 'Condoms' }, // Section header (no `type` or `item`)
    { label: 'My Custom Condoms', type: 'misc', item: 'my custom condom' },
  ],
}
```

Example adult store key: `"Steve's Movie Center and Romantic Supermart"` (Sticky Steve's).
When injecting into an existing shop, locate the category header (match both English and Chinese `ModI18N` labels if translated) and splice idempotently (check that no entry with `entry.item === myKey` already exists).

---

## 3. Clothing (`setup.clothes`, `database_clothes.js`)

Valid `category` values (`setup.clothes_categories`):
`"outerwear"`, `"dresses"`, `"bodysuits"`, `"tops"`, `"bottoms"`, `"footwear"`, `"underwear"`, `"swimwear"`, `"accessories"`, `"hats"`, `"masks"`, `"bags"`.

```js
setup.clothes['My Custom Top'] = {
  name: '%style %color custom top',
  shortname: 'custom top',
  'description shop': 'Shop blurb.',
  'description wardrobe': 'Wardrobe blurb for %color custom top.',
  'sub style': ['fitted', 'casual', 'loose'],
  'sub color': setup.clothes_advanced_cloth_colors,
  covers: ['chest', 'stomach', 'back', 'shoulder', 'breasts', 'nipples'],
  category: 'tops',
  layer: 20,
  flags: ['casual', 'cool'],
  // Check database_clothes.js for full optional fields: price, warmth, styles, openings, etc.
};
```

---

## 4. Random Events (`setup.Events.db`, `database_events.js` & `events.js`)

`setup.Events.db` is an **Array** of event definitions:

```js
setup.Events.db.push({
  passage: 'MyModCustomEvent',          // Must exist as :: MyModCustomEvent [event nobr]
  tags: ['campus', 'walk'],             // All searched tags must be present on the event
  frequency: 20,                        // Relative weight
  prereq: 'SomeEarlierPassage',         // Optional: passage must have happened
  checkvar: '$pcskills.Charisma gte 200', // Optional: TwineScript/JS condition
  kink: 'pregnancy',                    // Optional: required kink in $kinkcontent
  chance: 0.5,                          // Optional: 0.0..1.0 gate
  genders: ['female'],                  // Optional: filter by gender
});
```

---

## 5. Needs, Skills, Relationships, Time & Pregnancy

- **Needs (`setup.Needs`)**: `Rest`, `Relaxation`, `Attention`, `Food`, `Bladder`, `Hygiene`, `Composure`, `Release`, `Arousal`, `Satisfaction`, `Pain`, `Humiliation`, `Drunkenness` (0–1000 scale).
  - Read: `setup.Needs.get_need('Rest')` (case-insensitive in helpers, TitleCase in `$pcneeds`).
  - Modify in Twee: `<<alterneed Rest 100>>` or `setup.Needs.magic_restore()`.
- **Skills (`setup.Skills`)**: Stored in `$pcskills` (24 skills total; core examples include `Charisma`, `Willpower`, `Physical`, `Intellectual`, `Artistic`, `Exhibitionism`, `Voyeurism`, `Sexual Knowledge`, `Disinhibition`, `Dominance`, `Submission`, `Hand`, `Oral`, `Vaginal`, `Anal`, `Penetrative` — inspect `database_skill.js` for the full list).
- **Relationships (`setup.Relationships.db`)**: Keys describe NPC's relation to PC (`"friend"`, etc.), with `label`, `type`, `emoji`, `tooltip`.
- **Time (`setup.Time`)**: 8 months × 28 days (`Meltember`, `Springril`, `Solune`, `Jaugust`, `Autumber`, `Gourdtober`, `Festember`, `Frostuary`), 4 seasons (2 months each), `day_of_week` (`Sunday`..`Saturday`). Advance time in Twee with `<<advtime minutes>>`.
- **Pregnancy (`setup.Pregnancy`, `pregnancy.js`)**:
  - `baseDuration = 168` days; `mpreg = false` (explicitly marked modder-friendly!).
  - Key functions: `can_get_pregnant(npc)`, `can_get_someone_pregnant(npc)`, `is_pregnant(npc)`, `get_pregnancy_info(npc)`, `days_pregnant(npc)`, `trimester(npc)`, `duration()`, `will_become_pregnant(...)`.
  - Respects `setup.kinkcontent_has('pregnancy')`.

---

## 6. Key `GlobalWidgets` Reference (240 Widgets Total)

Use `cot_extract.py passage GlobalWidgets` to inspect exact implementations. Most-used widgets when authoring CoT `.twee` passages:

- **Navigation**: `<<continuelink>>`, `<<continuegoto>>`, `<<exits>>`, `<<map>>`, `<<closedialog>>`, `<<midencounterabortlink>>`, `<<abortencounter>>`
- **Time & Money**: `<<advtime mins>>`, `<<waittillnexthour>>`, `<<clock>>`, `<<dtime>>`, `<<money amt>>`, `<<spend amt>>`, `<<displaymoney amt>>`
- **Needs & Stats**: `<<alterneed Need delta>>`, `<<dalterneed>>`, `<<inclination "Name">>`, `<<gainexperience>>`, `<<orgasm>>`, `<<madecum>>`, `<<ruinedorgasm>>`
- **Relationships & Reputation**: `<<friendship npc amt>>`, `<<lust npc amt>>`, `<<romance npc amt>>`, `<<control npc amt>>`, `<<favor npc amt>>`, `<<anger npc amt>>`, `<<suspicion npc amt>>`, `<<trust npc amt>>`, `<<rpromiscuity>>`, `<<rexhibitionism>>`, `<<rkindness>>`, `<<rmeanness>>`
- **NPC Names & Pronouns**: `<<anonorfullname npc>>`, `<<anonorfirstname npc>>`, `<<fullname npc>>`, `<<firstname npc>>`, `<<lastname npc>>`, `<<nickname npc>>`, `<<anonname npc>>`, `<<ps npc>>` (he/she/they), `<<po npc>>` (him/her/them), `<<pp npc>>` (his/her/their), `<<pr npc>>` (himself/herself/themselves), `<<psc npc>>` (capitalized), `<<conj npc "verb">>`, `<<conjpc "verb">>`, `<<manwoman npc>>`, `<<boygirl npc>>`, `<<guygirl npc>>`, `<<becomeknown npc>>`, `<<introduction npc>>`, `<<getnumber npc>>`
- **Clothing & Text Utilities**: `<<shirt>>`, `<<pants>>`, `<<skirt>>`, `<<underwear>>`, `<<bra>>`, `<<shoes>>`, `<<clothingname>>`, `<<cap>>`, `<<aoran>>`, `<<and>>`, `<<or>>`, `<<isare>>`, `<<pluralize>>`, `<<ordinal>>`, `<<hovertip>>`, `<<emoji>>`
