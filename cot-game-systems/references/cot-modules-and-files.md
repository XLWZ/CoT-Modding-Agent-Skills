# CoT Source Modules, `setup.*` Namespaces, Classes & Story Variables

Verified against `CourseOfTemptation-ModLoader-v0.8.5e-2.101.1.html`.

---

## 1. Complete `twine-user-script` JS Module Map (75 Files)

Use exact filenames below with `cot_extract.py js <file>` or `ReplacePatcher` (`fileName`):

| Category | Modules |
|---|---|
| **Engine / Core / Init** | `init.js` (#46), `namespace.js` (#51), `macros.js` (#49), `nav_override.js` (#52), `revive_class.js` (#62), `saves.js` (#63), `update_vars.js` (#73), `cache.js` (#8), `genfunc.js` (#41), `storyfunc.js` (#68), `conjugate.js` (#10), `tests.js` (#70), `uibar-swipe.js` (#72) |
| **Characters & NPCs** | `entity.js` (#39), `people.js` (#56), `peopleatlocation.js` (#57), `database_people.js` (#28), `database_names.js` (#26), `database_archetypes.js` (#13), `database_stats.js` (#36), `database_inclinations.js` (#23), `npc_simulation.js` (#54), `npc_simulation_db.js` (#55), `worldgen.js` (#75) |
| **Relationships & Dialogue** | `relationships.js` (#61), `database_relationships.js` (#29), `database_dialogue.js` (#18), `phone.js` (#59), `gifts.js` (#42) |
| **Needs, Skills, Pregnancy, Encounters** | `needs.js` (#53), `database_needs.js` (#27), `database_skill.js` (#34), `pregnancy.js` (#60), `encounter.js` (#38), `database_sex.js` (#32) |
| **Clothes, Items & Shops** | `clothes.js` (#9), `database_clothes.js` (#16), `database_cosmetics.js` (#17), `database_miscitems.js` (#25), `database_food.js` (#21), `database_books.js` (#14), `database_dormstuff.js` (#19), `shop.js` (#65), `database_shop.js` (#33), `miscinventory.js` (#50), `locationinventory.js` (#48), `ThriftShop.js` (#6) |
| **Events, Time, Maps & World** | `events.js` (#40), `database_events.js` (#20), `time.js` (#71), `weather.js` (#74), `database_maps.js` (#24), `database_roomtypes.js` (#30), `database_storyhints.js` (#37) |
| **Campus, Housing, Jobs & Minigames** | `school.js` (#64), `database_school.js` (#31), `greekhouses.js` (#43), `housing.js` (#45), `database_housing.js` (#44), `sports.js` (#67), `riverrat_job.js` (#2), `database_business.js` (#15), `sponsors.js` (#66), `database_sponsors.js` (#35), `petitions.js` (#58), `bulletin_board.js` (#7), `creatingArt.js` (#11), `creatingBooks.js` (#12), `database_gardening.js` (#22), `streaming.js` (#47), `AmateurPornTown.js` (#3), `clickbaittv.js` (#4), `findr.js` (#5), `StripPoker.js` (#1), `tcg.js` (#69) |

## 2. Complete `twine-user-stylesheet` CSS Map (11 Files)

`bulletin.css` (#1), `computer.css` (#2), `elkbook.css` (#3), `encounter.css` (#4), `input_range.css` (#5), `map.css` (#6), `mobile-exceptions.css` (#7), `odometer.css` (#8), `phone.css` (#9), `streaming.css` (#10), `style.css` (#11).

---

## 3. Major `setup.*` Modules & Databases

### PascalCase System Modules (38)
`AddLinkEmojis`, `AmateurPornTown`, `Books`, `BulletinBoard`, `Business`, `ClickbaitTV`, `Cosmetics`, `Creating`, `Dialogue`, `Events`, `Findr`, `Gardening`, `Gifts`, `Houses`, `Housing`, `LocationInventory`, `Maps`, `NPCSimulation`, `Names`, `Needs`, `Pregnancy`, `RNG`, `Relationships`, `RiverRat`, `RoomTypes`, `School`, `Sexualities`, `Shops`, `Skills`, `Sponsors`, `Sports`, `StartingTraits`, `Streaming`, `StripPoker`, `Thrift`, `Time`, `Weather`, `Worldgen`.

### snake_case Databases & Core Utilities (selected)
- **Characters / Appearance**: `setup.people` (NPC helper API + `db`), `setup.species`, `setup.gender_db`, `setup.archetypes`, `setup.subarchetypes`, `setup.styles`, `setup.hairstyles`, `setup.hairlengths`, `setup.makeup_styles`, `setup.piercing_styles`, `setup.tattoo_styles`, `setup.eye_colors`, `setup.hair_colors`, `setup.skin_colors`, `setup.stats`, `setup.inclinations`, `setup.turnons`, `setup.kink_content`, `setup.kinkcontent_has(kink)`.
- **Items / Wardrobe**: `setup.clothes`, `setup.outfits`, `setup.miscitems`, `setup.food`, `setup.alcohol`, `setup.sextoys`, `setup.dormstuff`.
- **Sex / Encounters**: `setup.sexacts`, `setup.sexideas`, `setup.groupsexideas`, `setup.sexpositions`.
- **Helpers**: `setup.pc()`, `setup.people_db()`, `setup.people_niches()`, `setup.people_at_location()`, `setup.is_homebase()`, `setup.update_vars(V)`, `setup.revive_class(inst, cfg)`, `setup.and(arr)`, `setup.conjugate`, `setup.debug`, `setup.cache`.

---

## 4. Core Classes (`window.*`)

| Class | File | Role |
|---|---|---|
| `Person` | `entity.js` | Represents the PC (`$pc`) or an encounter/active NPC instance (clothes, body parts, arousal, pregnancy helpers, `in_encounter()`, `equals(other)`, `has_phone()`, etc.). **Non-PC `Person` objects are ephemeral during encounters** — persistent NPC state lives in `V.people[name]`. |
| `Encounter` | `encounter.js` | Active sexual/intimate encounter controller (`V.encounter.partners()`, `V.encounter.witnesses`, positions, acts, rounds). |
| `ClothingItem` | `clothes.js` | Single clothing item instance with substitutions (`color`, `style`), displacements, wetness, stains. |
| `ClothingGroup` / `ClothingWearMgr` | `clothes.js` | Wardrobe/storage containers (`carrying`, `dormcloset`, `laundryclothes`, `thriftshop`, `thriftlaundry`) and equipped-layer manager. |
| `BulletinBoard` | `bulletin_board.js` | Campus bulletin board posts manager. |
| `RNG` | `genfunc.js` | Seeded helper RNG class (distinct from `State.prng`). |

---

## 5. Key Story Variables (`V.*` / `$*`)

- **PC & Identity**: `$pc` (`Person` instance), `$pcname`, `$pcnickname`, `$pcgender`, `$pcage`, `$pcbirthday`, `$pcmajor`, `$pccourses`, `$pcsports`, `$jobs`, `$pcmoney`, `$pcskills`, `$pcstats`, `$pcneeds`, `$pcinclinations`, `$inclinationsunlocked`.
- **World & Time**: `$day` (1–28), `$month` (0–7 index into `setup.Time.months`), `$year` (starts 2019), `$hour` (0–23), `$minute` (0–59), `$gameday` (1-based total elapsed day), `$gameyear`.
- **Location & People**: `$location`, `$lastlocpassage`, `$attemptednavigation`, `$people` (NPC database keyed by full name), `$peopleatlocation` (array of NPC names), `$encounter`, `$hangout`, `$tablemates`, `$parkmates`, `$housing`.
- **Event & Passage Tracking**: `$eventmemory`, `$eventrepeat`, `$prevtags`, `$versions`, `$varsversion`.
- **Options & Cheats**: `$cheatsenabled` (boolean), `$kinkcontent` (use `setup.kinkcontent_has('pregnancy')`), `$opt*` (per-save option flags like `$opthistorylength`, `$opttooltips`, `$optfreezeaddrels`, `$optfreezeremrels`; mods conventionally add `$opt<modfeature>` with sensible defaults when `undefined`).
- **Cross-save Memorized Settings**: `recall("coloroptions")`, `recall("optallownpccustom")`, `recall("crosssaveoptions")`, `recall("debug_lock")`.
