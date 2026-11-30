# The format

How the database's files are written: the world, its packs, the rows of each kind, their keys and
references, where each row came from, and what a row may and may not hold. `yalain world check`
holds a database to all of it.

## Files

```text
world.toml                         the world: key, game, era, packs in load order, overrides
world.lock                         ids given to authored symbols, kept across builds
<pack>/pack.toml                   name, version, game, authors, license, description
<pack>/server/landblocks/XXYY.toml [[object]], [[camp]] and [[clearing]] rows standing in landblock XXYY
<pack>/server/places.toml          [[place]]
<pack>/server/loot.toml            [[loot]]
<pack>/server/stores.toml          [[keeper]], [[sale]], [[consignments]]
<pack>/server/quests/QQQQQQQQ.toml [[quest]], [[step]] of one quest
<pack>/server/gives/TTTTTTTT.toml  [[give]] of one template given to
<pack>/server/talk/TTTTTTTT.toml   [[talk]] of one template
<pack>/server/crafting.toml        [[craft]], [[tool]], [[spellbinding]], [[refining]], [[recipe]],
                                   [[combination]]
<pack>/server/mines.toml           [[mine]]
<pack>/server/maps.toml            [[map_region]], [[map_recipes]]
<pack>/server/story.toml           [[scene]], [[shard]]
<pack>/server/butchery.toml        [[butchery]]
<pack>/server/weapons.toml         [[weapon]]
<pack>/server/death_spawns.toml    [[death_spawn]]
<pack>/server/death_treasures.toml [[death_treasure]]
<pack>/server/pets.toml            [[pet]], [[pet_limit]]
<pack>/server/plants.toml          [[plant]], [[plant_cross]]
<pack>/server/worn.toml            [[worn]]
<pack>/server/pools.toml           [[treasure_pool]]
<pack>/server/effects.toml         [[effect_name]], [[effect_rule]]
<pack>/server/events.toml          [[event]]
<pack>/server/values.toml          [[treasure_value]]
<pack>/server/finds.toml           [[corpse_find]]
<pack>/server/units.toml           [[treasure_unit]]
<pack>/server/routes.toml          [[route]]
<pack>/server/areas.toml           [[area]]
<pack>/server/allegiance.toml      [[allegiance_hall]]
<pack>/server/kingdoms.toml        [[points_bonus]], [[kingdom_join]]
<pack>/server/popups.toml          [[popup]]
<pack>/server/vitals.toml          [[away_regen]]
<pack>/server/treasure.toml        [[treasure_rules]], [[treasure_sort]]
<pack>/server/treasure_words.toml  [[treasure_word]]
<pack>/server/treasure_looks.toml  [[treasure_look]]
<pack>/server/treasure_potions.toml [[treasure_potion]]
<pack>/server/treasure_families.toml [[treasure_family]]
<pack>/server/items.toml           [[item_use]], [[book]], [[start_item]], [[interaction]]
<pack>/server/examinations.toml    [[examination]]
<pack>/server/puzzles.toml         [[object_states]], [[sequence]], [[lever]], [[offering]], [[guarded]], [[shifting]], [[wanting]]
<pack>/server/creatures.toml       [[concealing]], [[npc_table]], [[friend_table]], [[creature]], [[ai_class]], [[defense]], [[round]], [[special]]
```

Any file under `server/` may also hold `[[remove]]` rows. One file per landblock and per quest
keeps changes small: two people filling different towns never touch the same file.

```toml
# world.toml
format_version = 1
key = "yalain-world"
game = "ac2"
era = "eor"
packs = ["seed-2017", "fill-arwic"]   # load order

[[override]]                          # where two packs set one item, this pack wins
pack = "fill-arwic"
over = "seed-2017"
# items = ["camp c-4586@77B8"]        # only these items (all of them when left out)
```

```toml
# <pack>/pack.toml
format_version = 1
name = "fill-arwic"                   # lowercase letters, digits and hyphens
version = "0.1.0"
game = "ac2"
authors = ["you"]
license = "CC0-1.0"
description = "People of Arwic's market."
```

A released pack that changes raises its `version` before the next release: the minor number when
what it does grows, the patch number when it only changes rows. A release refuses one that didn't.
The world's own version is the release's, set by the rule in `README.md`, not by hand.

`world.lock` only grows: a symbol it holds keeps its id from one release to the next, and its id is
never given to another symbol of its kind. A release refuses a lock that dropped or renumbered one.

## Values

- **Data ids** are integers, written in hexadecimal: `template = 0x470031E6`. They name records of
  the install: templates `0x47...`, cells (`0xXXYYCCCC`, landblock and cell), saved states `0x6F...`,
  string tables `0x25...`, pictures `0x41...`.
- **Enum values** are integers whose enumeration is fixed by the field: `profile` is always a
  generator profile.
- **Identifiers** of the install may be written as text beside their number (`profile_name =
  "GP_AnExampleCamp"`, `id_name = "QuestAnExample"`, a place's `destination =
  "dng_btd_ironlinvak"`): letters, digits, `_`, `:`, `.`, `-`, at most 80. A compile checks that
  each is the install's own for its number.
- **String references** point at the install's text: `{ table = 0x25002AFC, string = 0x2824938C }`.
- **New prose** a pack writes goes in a field ending in `_text` (`name_text`, `greeting_text`,
  `tell_text`, `line_text`), at most 200 characters, beside the string reference it stands in for.
  A compile uses the reference when there is one; a line, a step's line or a greeting with only
  `_text` is said as that text, which the client shows as it is (the same in every language, with
  nothing filled in). Prefer new string-table entries in the world's own data overlay, referenced
  by id; `_text` is for when there is no overlay. The game's own text is never copied into a
  `_text` field.
- **Token names**: a line's `line_name` is the name of the string token its string id is (such as
  `ID_Begin2`); every token is computed from its name, so a check holds the name to the id, and a
  tool can show what a line is for without the install.
- **Places**: `cell` (the full cell id), `at = [x, y, z]` in meters within the cell's landblock
  (outdoors the landblock is 160 m on a side), and either `rotation = [w, x, y, z]` (scalar first)
  or `heading` (degrees). Outdoors `cell` may be left out: it follows from `at` (cells of 20 m,
  numbered from 1 along y within each x).

## Keys and references

Every row sets one **item**, named by its key:

| item | key |
|---|---|
| `object KEY@XXYY`, `camp KEY@XXYY`, `clearing KEY@XXYY` | the row's `key`, unique within its landblock in its pack |
| `place KEY` | the row's `key` |
| `loot 0xVALUE` | the profile's value |
| `keeper 0xTEMPLATE` | the storekeeper template |
| `sale 0xSTORE ORDINAL` | the store template and the listing's ordinal |
| `quest 0xID` | the quest's id |
| `step 0xQUEST KEY` | the quest and the step's `key` |
| `talk KEY` | the row's `key` |
| `craft 0xID` | the craft skill or recipe |
| `recipe 0xID` | the recipe's id |
| `combination KEY` | the row's `key` |
| `scene 0xID` | the scene's id |
| `shard 0xOBJECT` | the shard's world id |
| `butchery 0xPROFILE` | the butchery profile |
| `weapon NAME` | the weapon's name, as creatures' templates write it |
| `area XXYY` | the area's landblock |
| `death_treasure KEY` | the row's `key` |
| `object_states KEY`, `sequence KEY`, `lever KEY`, `offering KEY`, `guarded KEY`, `shifting KEY`, `wanting KEY` | the row's `key` |
| `treasure_pool NAME` | the pool's name |
| `pet 0xEFFECT` | the pet effect (or the contract's template) |
| `pet_limit 0xSKILL` | the summoning skill |
| `treasure_rules` | the world's one row |
| `consignments` | the world's one row |
| `treasure_sort SORT` | the sort: `weapon`, `armor`, `shield` or `jewelry` |
| `treasure_word SORT 0xWORD` | the sort and the word's string |
| `treasure_look 0xTEMPLATE` | the template |
| `treasure_potion KIND` | the kind's name |
| `treasure_family SORT ORDER` | the sort and the family's `order` |
| `treasure_value LEVEL` | the creatures' level |
| `corpse_find KEY` | the row's `key` |
| `treasure_unit LEAST` | the least level it applies from |
| `kingdom_join KINGDOM` | the kingdom's word |
| `away_regen VITAL` | the vital's word |
| `mine 0xSKILL` | the mining craft skill |
| `defense 0xTEMPLATE` | the device's template |
| `map_region REGION` | the region's key |
| `worn 0xTEMPLATE 0xRACES 0xSEXES` | the template and the races and sexes it fits |

Numbers in an item are hexadecimal after `0x`, else decimal; `keeper 0x470033D0` and
`keeper 0x470033d0` are one item. Keys are lowercase letters, digits and hyphens. The seed's keys are
made from numbers: `s-5c` (the static object whose id ends in `5C`), `n-31e6` (a person of template
`0x470031E6`), `c-12402` (camp 12402), `p-77b80003` (a place in cell `0x77B80003`), `s1` (a step),
`t-335b-1cf7eb76` (a line of template `0x4700335B`, string `0x1CF7EB76`); a second row that would
take a key already used gets `-2`, `-3`, ... The seed keeps each row's key from release to release,
and never gives a key that a row has had to another row. A row refers to another by key: an
object's `to` and a step's `to` name a place, a camp's `parent` a camp, a line's `object` a person;
`pack:key` reaches another pack's row, `key@XXYY` another landblock's.

Packs merge in load order. Two packs that set an item alike agree. A pack that sets an item an
earlier pack set differently wins only where an `[[override]]` says so (its `items` naming the
item, or `landblock XXYY` for everything in a landblock, or nothing for everything both set);
otherwise the build stops naming both rows. `[[remove]] items = ["camp c-4586@77B8"]` (or
`item = "camp c-4586@77B8"`) takes an item away.

## Provenance

Every row has `prov`; a field whose source differs from its row's says so in `prov.fields`.

| `from` | means | required | optional |
|---|---|---|---|
| `capture` | measured from recordings of the live servers | `evidence` (an `AC2-EVID-...` handle), `ref` (opaque), `confidence` (`high`, `medium`, `low`) | `sample`: `sessions`, `creatures`, `corpses`, `views`, `trips`, `lines`, `visits`, `turns` |
| `dat` | a record of the install | `record` | |
| `derived` | computed by a listed rule | `rule` | `record` |
| `authored` | written by a person | | `by`, `note` |

A capture's `sample` counts what was measured. Its `sessions` are recordings: a recording that logged
in again several times is one session, not one for each login. Its other counts are of distinct things
of their kind: creatures, corpses, views, trips, lines, visits and turns. Rows released before v0.41.0 may
count each login of a recording as a session.

```toml
[[camp]]
key = "c-4586"
cell = 0x77B80040
at = [144.8, 144.7, 133.0]
radius = 5.0
population = 2
regen = 192.0
spawns = [{ template = 0x47002224, weight = 2 }]
prov = { from = "capture", evidence = "AC2-EVID-WDB-CAMPS-2017", ref = "camp 4586", confidence = "low", sample = { creatures = 2, sessions = 1 }, fields = { regen = { from = "derived", rule = "camp-regen-median" }, radius = { from = "authored" } } }
```

### Rules

| rule | value |
|---|---|
| `camp-regen-generator` | a camp's regeneration is the regeneration period of the generator template whose profile matches the camp's species |
| `camp-regen-median` | an indoor camp with no matching generator regenerates 192 s after its dead body leaves, the median respawn measured |
| `camp-regen-outdoor` | an outdoor camp with no matching generator regenerates 180 s after its dead body leaves, the period 2017's outdoor camps showed |
| `camp-regen-hall` | the training hall's camps regenerate after the respawn measured at the spot |
| `camp-profile-species` | a camp's generator profile is the one camp profile whose name matches the species of the creatures it made |
| `camp-nearest-kin` | a camp on reachable land no recording reached (no camp, person or quest object in its block or the eight around it, no recording standing in or seeing it, no town's) copies a recorded outdoor camp of its chat zone within three blocks, picked with weight 1/(1 + its distance in blocks), else one within a block of the zone's nearest, else the nearest of any zone: its creatures and their weights, population, radius (at least 5 m), regeneration and generator profile; where a players' map of the time drew a creature over the block and the zone has a recorded camp of it, that creature, with the population, radius and regeneration of the zone's nearest camp of it |
| `camp-zone-list` | a camp on Knorr's reachable land no recording reached (as `camp-nearest-kin` says) holds a kind its zone's wiki list names or a kind recorded in the zone, each solo kind weighing 1 and group and rare ones nothing, then weighed or confined by where the zone's page puts it and three times as much where a camp of it stands within three blocks; it copies the nearest outdoor camp of its creature in Knorr, else holds one creature in 5 m |
| `camp-zone-list-group` | a camp on Knorr's reachable land no recording reached (as `camp-nearest-kin` says) holds a group kind its zone's wiki list names that no camp holds, two camps a kind in blocks drawn among the zone's such blocks, each weighing three times as much where a camp of a kind of the same family stands within three blocks, one such camp a block; it holds three of its creature in 5 m and regenerates as the outdoor rule says; a rare kind the zone's page says appears with a group kind of its family is a member of that kind's camps, weighing one against its nine |
| `keeper-store` | a storekeeper opens the store its template names |
| `store-sales` | a sale's product, price and currency are the store template's own listing at that ordinal; its name is the product's |
| `store-sales-unseen` | a sale no recording listed is the store template's own listing at that ordinal (as `store-sales`), its stack the most its product stacks to (1 when the product names none) and its icon the layers its product's look gives (none when the look gives none), as every recorded sale was |
| `quest-definition` | a quest's name, description, icon and journal entries are its definition's |
| `quest-setup-static` | a quest's duration, retry wait, experience, challenge and whether it is shown are the constant values its setup sets |
| `quest-death-effect` | a quest a creature's death effect moves on holds its definition's text alone, as no setup says more of it; the death effect itself is read from the creature's template when the creature dies |
| `quest-kill-fellows` | a kill's move on a quest with no setup and no recording to say otherwise stays the killer's: nothing says it reaches fellows, and the setup decides that quest by quest, so its row leaves `fellows` out; a row or a later study may opt one in |
| `talk-token-role` | a line's role is the one its token's name gives (`ID_Begin2` offers a quest, `ID_Underway1` reminds, `ID_TooLow` refuses), said at that role's moment the way recorded lines of the name or role were; a derived line's `confidence` is how often recorded lines of its role agreed |
| `talk-quest-number` | a person's quest line numbered k goes with the quest a recorded line of the same person numbered k went with |
| `hoard-key-table` | a hoard's key used on the stockpile its interaction table names gives its user and fellowship the quest the key's use needs able to be given, which the stockpile's use needs under way, as the recordings show for one hoard |
| `hoard-key-text` | a hoard's entry quest lasts the ten minutes, and its mine quest the five, that its key's own text gives, as the recordings measured for one hoard |
| `hoard-teleport-place` | a hoard's stockpile leads to the place its mine quest's teleport sends a player out from, where the recordings show players of one hoard arriving |
| `talk-quest-name` | a person's quest line numbered k goes with the quest named after the person's own table and k |
| `map-marked-place` | a surveyor's map leads where the recordings show maps marking the same area (the same search rectangle) leading, whatever their material |
| `treasure-pool-fit` | a pool's templates are those the corpses recorded in 2017 held, each drawn where the dropper's loot base lies in its window (the middle 90% of the bases it dropped at, from 8 drops; the bases seen widened by 3 below that); the kinds lowest in a pool reach down to level 0 and the highest, and those mostly dropped from 45 up, are open above; each weight is fit, from the drops inside their own windows and with one drop more for each template, so that the windows and weights give back each template's recorded count at the recorded bases to within about a drop |
| `refining-product-name` | a refining recipe's product is the template its script package's own product name names, as the one recorded refining's was |
| `dye-plant-color` | a dye plant's seed is the template whose planting effect names the color its plant's NPC table names, and its plant item the one plant item of its plant's name (`record`: the seed) |
| `dye-plant-name` | a dye plant's pollen is the pollen template of its plant's name, and the pollen's name the plants' text of that name |
| `worn-class-name` | a worn look is one the template's class names by file name, its id what the same name answers elsewhere (a class's pile appearance with its template's, another template's worn properties), else a look the 2017 servers sent for the template, else the male look for the female (`record`: the template) |
| `item-spot-regen` | an item a camp keeps lying whose return no recording timed comes back as the timed spots of its template did, else 20 s after its taking, as every timed quest item lying alone did |

## Record kinds

A field marked † is read from the install when left out.

**`[[object]]`**: a person or an object of the world.

| field | | meaning |
|---|---|---|
| `key` | required | unique in its landblock |
| `kind` | required | `npc` (a person the server numbers) or `static` (an object with an id of its own) |
| `id` | statics | the world id (the live servers' own, for the seed's) |
| `template` | required | what it is |
| `cell`, `at`, `rotation` / `heading` | `at` required | where it stands |
| `scale` | | how large it stands, in place of the scale its template gives; a compile keeps the template's, with a warning, when it isn't above 0 |
| `name`, `name_text` | | a name the server gives it (a portal named for where it leads); else the template's |
| `to` | | the place using it takes a player to; a person says its line for a use as it does |
| `landings` | | a lifestone's recall spots: `{ cell, at, heading, seen }` |
| `scene` | | a door's scene: the `[[scene]]` a player plays on the way to `to`, in place of portal space |
| `locked` | statics | a locked door: from its front a plain use is refused and only its key opens it (it locks again as it closes); from behind it opens. Locked with `to`, a portal takes a player only on its key, refusing a plain use from every side: the key of a portal door (a door, or a portal that stands as one) is used up unless its kind keeps it, and what the door's kind names for its use moves its user's quests; a vault's glyph is used up. A static is locked with an `id` or without one |
| `lock` | | a locked door's or portal's key id: the id (a key's `Lock_KeyID`) a key must carry to open it; none known: no key does |
| `route`, `route_start`, `route_direction` | people | the `[[route]]` a person walks (`key`, or `pack:key`), the waypoint it sets out toward (from 0) and `forward` or `backward`, as a camp's creatures do |
| `recall`, `summon` | statics | a portal a player who used it may recall to (`recall = true`: a recall to the last portal used returns there) and summon a portal to (`summon = true`); left out, neither |
| `requires` | statics | the quest a player must hold to use it (a portal this placement keeps closed, over its template's): `{ quest = Q, done = true }` (completed), `{ quest = Q, underway = true }` (under way at any phase), `{ quest = Q, phase = N }` (under way at that phase) or `{ quest = Q, had = true }` (failed, completed or under way); a use or a walk-in it keeps out is refused at once |
| `min_level` | statics | the least level a player must be to use it, over its template's; its examination names it, and a use or a walk-in of a portal below it is refused at once |
| `hero` | statics | true: only a hero may use it; its examination says so, and anyone else's use or walk-in of a portal is refused at once |
| `kingdom` | statics | the kingdom a player must be of to use it, by the number a character's description names it: 1, 2 or 4; its examination names it, and anyone else's use or walk-in is refused at once |
| `event` | | the `[[event]]` (its `key`) it stands for: it is in the world only while the event is on, made for those who see it as the event starts and forgotten as it ends; while it is off a use of it, a walk into it or a give to it finds nothing |

A chest whose template's class goes once closed (the install's chest that deletes itself on closing: the prospectors'
corpses, a map's cargo chest, a nut hoard's stump) leaves the world as its first opener closes it. One a row
places is kept from the world until the server starts again; to have such a chest come back now and then, let a
`[[camp]]` keep it.

**`[[camp]]`**: a spawn camp.

| field | | meaning |
|---|---|---|
| `key` | required | |
| `cell`, `at` | `at` required | the center |
| `radius` | | outdoors, how far from the center a creature appears (m) |
| `spots` | | indoors, the points creatures appear at: `{ cell, at }` |
| `population` | required | how many it keeps alive |
| `regen` | required | seconds from a death to its replacement |
| `spawns` | | what it makes: `{ template, weight }`; an item's template (one with a value, no creature) it keeps lying at its place, a new one `regen` seconds after the last is taken; a chest's template it keeps standing there, anyone's to open, a new one `regen` seconds after the last is gone (one of a kind that goes once closed: a dead prospector that comes back now and then, with a long `regen`) |
| `profile`, `profile_name` | | the generator profile it stands for |
| `parent` | | a master camp (`pack:key`, the pack whose row of it stands, or `key` in this pack; `@XXYY` for another landblock): this camp keeps its creatures only while the master keeps one; as the master's last dies they leave the world at once, with no fall and no corpse, and the camp fills again, all at once, when the master makes another. A master camp keeps no master of its own |
| `movement` | | how its creatures may move, over their template's: `stationary` (never moves nor fights), `turn-only` (turns where it stands), `constrained-to-home` (kept near home: the default), `constrained-to-master` (follows a master), `free-range` (no distance from home ends a fight) |
| `wanders`, `wander_range`, `wander_chance` | | over their template's: whether they wander at rest (default true), how far from home (m, default 25), the chance a wander sets out when one falls due (default 0.1) |
| `homesick`, `perception` | | over their template's: the distance from home they keep to (m, default 40; under 5 they never wander), how near a player must come to be noticed (m, default 20) |
| `uses_doors` | | over their template's: whether they open doors (default true) |
| `route` | | the `[[route]]` its creatures walk at rest (`key`, or `pack:key`), in place of wandering, indoors too |
| `route_start`, `route_direction` | | the waypoint they set off toward (from 0; default 0) and which way they go on: `forward` (default) or `backward` |
| `name` | | the name its creatures are told by, examined by and their corpses named after, in place of their template's: `{ table, string }`, a string of the install (a creature of an ordinary kind that a quest names as one) |
| `event` | | the `[[event]]` (its `key`) it keeps its creatures for: none while the event is off, filled as it starts, and its creatures leave the world as it ends |

**`[[place]]`**: a destination. `key`, `cell`, `at`, `rotation` / `heading`, `named_by` (templates
whose destination names it: a portal's, or a surveyor's map's, whose holder a person who sends players by
maps sends here; a template is named by one place at most), `destination` (that name, as text: the name an
effect that sends a player to a named place, a city's recall, looks it up by; one place to a name), `row`
and `holds` (a room of a row of like rooms, and the cell its creature stands in: a step that leads to any
room of a row sends a player to one of them, free of players and with its creature standing if it can).

**`[[allegiance_hall]]`**: the stone a monarch binds its allegiance at, in a hall. `key`, `stone` (the
placed stone, `key@XXYY` or `pack:key@XXYY`, in no other such row), `place` (a `[[place]]`, `key` or
`pack:key`: where the allegiance's recall takes a member once bound), `cost` (the money its monarch
pays; 0 when left out). Anyone but a monarch is refused at once; a monarch is walked to the stone,
refused where the quest its template needs keeps it out, told it has not enough money when short of
`cost`, and otherwise pays, binds its whole allegiance there in place of any hall before, and the use
goes on as the stone's own: its template's quest effects for a use, then its steps. The allegiance's
export names the hall by the place's `destination`. How soon a monarch may bind again is the `retry` of
the quest the stone needs.

**`[[loot]]`**: what a dead creature leaves. `profile` and `profile_name` (its death-loot profile),
`counts` (the chance of 0, 1, 2, ... items), `items` (`{ template, weight }`, what a draw picks
from), `extras` (`{ template, chance }`, items with a chance of their own). A creature's trophies
are its template's and are not rows. A chest's row may name `level` and `value` (`[low, high]`): what it
draws is then treasure of that level, each piece worth a draw from that band; its extras aren't.

**`[[keeper]]`**: a storekeeper. `template`, `store`† (the store template it opens), `greeting` /
`greeting_text`.

**`[[sale]]`**: what a store's listing shows that the store template lacks. `store`, `ordinal`,
`stack`, `icon` (`{ layer, picture, color }`), `product`†, `cost`†, `currency`†, `name`† /
`name_text`. Who a sale is for (a race, a least level, quests at a status, or a quest a player could be given now:
not under way, and never had or its wait to be given again over) and whether its store
hides from a player the sales the player may not have (else shows them restricted) are the
install's.

**`[[consignments]]`**: how many consignments a player holds at one broker, on sale, expired, or sold and
not yet collected. `at_a_broker` (from 0). A player at that many is refused another there; its effects of extra
consignments add to it. A world has one at most; with none, or `at_a_broker` left out, a player is held to
nothing of the world's own. Each broker's own limit for an account is the install's either way.

```toml
# <pack>/server/stores.toml
[[consignments]]
at_a_broker = 3
prov = { from = "authored", by = "you" }
```

**`[[quest]]`**: a quest's server values. `id` and `id_name`, `state`† (its definition), `challenge`,
`duration` (s of the player's time in the world, 0 for none), `timed_phase` (the one phase the duration runs in, from when that phase comes, shown and able to fail the quest in that phase only; left out, every phase from its giving), `retry` (s, by the calendar, in the world or not), `cancel_wait` (s, by the calendar, from 0: the wait after its player cancels it before it is given again; left out, 300, except that a world whose rows name none has the server's own five hours for the quests 2017 gave them), `xp` (left out, as the quest's setup in the install says), `xp_share` (in place of an amount, the
share of what the player's level takes to reach the next that its completion pays, whole; left out, as the setup says), `xp_share_level` (the level
at and above which that share pays no more), `xp_least`, `xp_most` (the least and the most that share pays), `xp_whole` (true: an amount is paid whole, whatever the quest's challenge against the player's level; left out, as the setup says), `cancellable`, `visible`† (false: the quest is kept for
its player but never shown, in no journal and no update; left out, a quest is shown when its
definition has a description), `min_level` (the least level a player is given it at; a person whose
step would give it says its refusal of the quest, a `refuse-use` line naming it, to a player under
it), `fails_on_death` (true: it fails when its player dies; left out, as the quest's setup in the install says), `fails_on_logout` (true: it fails when its player leaves the world; left out, as the setup says), `fails_on_teleport` (true: it fails when its player goes through portal space, by a portal, a door, a recall or any sending but a dead player's return; left out, as the setup says), `duration_by_calendar` (true: its `duration` runs on the calendar, its player in the world or not, and a player away as it runs out finds the quest failed on entering; left out, false), `ends_as_given` (true: it runs out as it is given, failing at once, untold if hidden, with its `retry` wait from then, so an item that needs it able to be given waits that long between uses; it names no `duration`; left out, false), `once` (true: given only once, done never given again; false: given again;
left out, as the quest's setup in the install says), `fellows` (true: a kill's move on it reaches the killer's fellows; false: only the killer; left out, as the quest's setup in the install says, and only the killer for a quest with no setup). Its name, description, icon, journal
and the effects each of its updates puts on the player are the definition's; a name whose text the
install doesn't hold (its table, or the table the name's entry sends it on to, is missing) is said
in the words of the quest's name in the install's quest enumeration (`Quest_AnExampleHunt`: An
Example Hunt). A phase the definition
says is done by other quests (subquests) gives them with it, kept hidden: steps move them, each
move told as the quest's own record with its phase kept, and the quest moves on to its next phase
once all of them (or one, where the definition says one is enough) are done; from its last phase it
is done, the person who took the last of them saying its `complete` line. A quest that failed
or was cancelled is given again only once its wait is over (a cancelled one's its `cancel_wait`), as a done one is; a done quest with no wait (`retry`
0 or left out) is given again at once, unless it is done once (its setup in the install says it may be done one
time, or the row says `once`). A person who gives several quests gives one of them at a
use, picked at random, none while one is under way, and, when none of them has a wait, none for two hours of the player's
time in the world after the last it gave (it says its `too-soon` line).

**`[[step]]`**: what moves a quest on. `key`, `quest`, `needs` (the phase it must be at; 0 for not
under way), `trigger`, `tell` / `tell_text` (what the person says), `update` (`bestow`, `advance`,
`complete`, `fail`: a step that fails its quest needs it under way; `none`: it moves no quest, and only says, gives and sends), `phase` (for `advance`), `xp`, `xp_share` (a share of what the player's level takes to reach the next, whole), `least_level`, `most_level` (the levels it runs for),  `gives` (templates), `counts` (how many of each item
given, in order; 1 when left out), `requires`, `takes`, `to`, `effects` (the effects it puts on the
player, by their saved states: a blessing, a recipe learned or forgotten), `text` (a text shown
after the effects, `{ table, string }`), `recipes` (recipes it teaches, by id: the install's, or the world's
`[[recipe]]` rows'; learned after its update and its effects), `skills` (skills it trains, by their numbers: each
trained for good after its recipes, at level 1 by the grant, unraisable and at no cost, told as an effect's grant of a
skill is; a player who holds one already gains nothing), `fellows` (true: the update is made for each of the
player's fellows in the world as well, each told it alone; what the step takes and gives is the player's alone, and a fellow
needs only the phase and what the step requires), `out_of_turn` (true, with `update = "none"` and `needs` above 0: it runs
when its quest is under way at any phase but `needs`, saying and putting on what it names and moving no quest: a stop of a
course used out of its turn; used at `needs`, the quest's own step for it runs instead), `to_fellows` (true, with `to`: each of the player's fellows in the
world goes there too, through portal space, wherever it is, as the player goes, and for a kill at the kill; a fellow who is
dead, whose scene isn't drawn yet or who is already on its way somewhere stays; where `to` is a room of a row, each goes to
a room of its own; it moves no fellow's quest, which `fellows` does), `gives_one_of` (one more item it gives, one of several
picked by weight each time it runs: at least two `{ template, weight }`, each a whole weight above 0), `races` (the races it is for, by number: 1 human, 2
Lugian, 4 Tumerok, 8 Drudge, 16 Empyrean; every race when left out), `effects_last` (true: the
quest's update is told before the effects and their text, not after them), `effects_quiet` (true: the effects tell
none of their own lines, as a recipe or a skill they grant would, and the `text` is still told; only with
`effects`), `effects_spellcraft` (above 0: the spellcraft the effects go on at; 1 when left out; only with `effects`),
`effects_lasts` (seconds, above 0: how long each record the effects make lasts, in place of each effect's own duration,
so an effect with none of its own makes a record too; left out, their own; only with `effects`), `told_refused` (true, on a step that gives its quest: when the quest is under way or its wait to be taken
again is not over, the step still says its line once its pause is over, and the player is told the giving was refused
and why), `wants` (for a give, exactly how many of the item it wants: any other count is refused and handed
back, with the person's `refuse-give` line naming the quest and the `item` if it has one, else its plain refusal; left out, it runs for whatever is given and takes it all), `transforms` (a give's step that makes its player a hero: `{ seconds, fx, behavior, text, name }`, below), `chance` (above 0 and at most 1: the chance it runs each time it may, drawn once it may; one that does not come up is passed over for the rest of that moment, as if it could not run; left out, every time), `pause` (seconds, above 0 and at most 60: the step says and does nothing until so long after its trigger, then all of it; meanwhile no other step of its quest runs for the player, and one who leaves the world has it done then; a step with `to`, or one run by a kill, a hurt or a take, takes none), `permissions` (`{ grant, revoke }`, either or both, no bit in both: bits added to and taken from the permissions the player always lets through, after its effects, every client that knows the player told; `grant = 0xC0000` lets players of other kingdoms who hold it too fight the player anywhere, peace areas included).

| `trigger` | moves the quest when the player |
|---|---|
| `{ use = T }` | uses a person or an object of template T (or a held item of it) |
| `{ use = I, on = T }` | uses a held item of template I on an object of template T |
| `{ give = I, to = T }` | gives an item of template I to a person or an object of template T (drags it onto it) |
| `{ arrive = T }` | arrives through a portal of template T |
| `{ arrive = T, from = O }` | arrives through the one placed portal O (its `id`), of template T |
| `{ take = T }` | takes an item of template T |
| `{ kill = T }` | kills a creature of template T (the effects its template names at its death need no step: they move their quests whatever a step says, on any quest no step moved at that kill) |
| `{ kill = T, camp = K }` | kills a creature of template T that the one camp K made: its `key`, or `key@XXYY` where camps of several landblocks share the key; the camp must make T. A quest a step of T alone moved at that kill isn't moved again |
| `{ kill = T, within = M }` | is within M meters (a whole number above 0) of a creature of template T as it dies, whoever kills it (another creature too): every player in the world, out of portal space and alive that near is moved, each alone |
| `{ hurt = T, within = M }` | is within M meters (a whole number above 0) of a creature of template T as it loses health, whoever hurts it (another creature too): every player in the world, out of portal space and alive that near is moved, each alone, at each such hurt, so a player at the step's phase moves at the first one it is near for |
| `{ done = Q }` | completes quest Q |
| `{ given = Q }` | is given quest Q, shown or kept hidden, by whatever gives it |

`requires` lists other quests the step needs, each `{ quest = Q, phase = N }` (under way at that
phase; phase 0: not under way), `{ quest = Q, done = true }`, `{ quest = Q, free = true }` (free to
be given: not under way, and never had or its wait over) or `{ quest = Q, failed = true }` (failed, by a
step or its time run out, and for a step of a quest under way, given since that quest was: a hidden
timer given along the way is waited on until it runs out, and one from an earlier time through the quest
does not count); `{ event = "key" }`, an `[[event]]` that
must be on for the step to run; `{ craft = S, at_least = N }`, a craft skill (its saved state) at level N (above 0) or
above as a making reads it, with what the player's effects add, or `craft = [S, ...]` for any one of several (a bestowing
step a player meets all else of but this says its person's `refuse-use` line for the quest, as one under the quest's least
level does); `{ untraining = true }`, an untraining under way: the player has begun untraining a skill
and not yet finished or cancelled it (a give it keeps from a player hands the item back with the person's
`refuse-give` line for that item); `{ hero = true }`, for heroes alone (a bestowing step a player meets all else of but
this says its person's `refuse-use` line for the quest, as for a craft skill; a give it keeps from a player hands the
item back with the person's line for it); and `{ act = A }`, an act the player must hold whole: seven of its scenes, its hidden
ones aside (a scene of the act must be served; a give names none). A use of a person whose steps don't run says its
own line at a use, as one that moves nothing does. `takes` lists templates of items taken from the player's
pack, which the player must hold (a hand-in); a give's step that takes the item given keeps it (the rest of a
stack stays), one that does not hands it back after its update, and a give no step takes is handed back with the
person's refusal of a give (its `refuse-give` line). The items a give's step gives come from the person, and one
that moves a quest when taken (`{ take = T }`) moves it after the step's update. A give's step that `transforms` its
player keeps the gift at once and plays the appearances `fx` and the `behavior` on the player, and runs `seconds` (from 0)
after the give's answer, if it still may (at once if the player leaves the world first): the player is then made a hero,
before its effects, and told `text` (`{ table, string }`), its name in the text's variable `name` (only with a text). A world
whose steps name no `transforms` has the server's own on a give's step putting on the hero's transformation (`0x6F001C6F`):
25.59 s, as 2017's; a world with any has its rows alone. `to` names a place the step takes the player to,
through portal space: an item's use on an object makes its update on arrival; a use of a person or
an object tells its update at once and takes the player after. A recall the quest's definition names for an update
takes the player itself, through portal space, the update told as the player comes out; a step with `to` takes the player
to `to` instead, and the recall stays put.

A step's or a give's `requires` may also name one kingdom, `{ kingdom = "order" }`: `neutral`, `shadow`,
`order` or `dominion`. It then runs only for players of that kingdom, a player in no kingdom counting as of
the neutral one, as at a faction shrine, and only when its other requirements are met too. A give it
refuses is refused as any other, the item handed back. Any other word, or a second kingdom, is a problem.

**`[[give]]`**: what a person or an object does with an item given it that moves no quest (a toll is a
quest, even one kept hidden, and is a step). `key`, `to` (the template given to), `item` (the template
given; left out, any item), `wants` (exactly how many of it: any other count is refused, the stack handed
back, with the person's `refuse-give` line naming the item if it has one, else its plain refusal; left out,
whatever is given is taken whole), `gives`, `counts` (what it gives in its place, from the person), `gives_one_of`
(as a step's), `effects`,
`text` (what it puts on the player, cast by the person, and a text after them), `effects_quiet`, `effects_spellcraft`,
`effects_lasts` (as a step's),
`fx` (what the person or the object plays as it takes the item), `requires` (as a step's; not met, the item is refused). A step the give
runs comes first, and a row for the item comes before one for any item. The person says its `accept` lines at a
give naming the item and no quest, in their `order`, else one of those naming no item.

**`[[talk]]`**: a line a person (or a creature) says, and when. One row per line; a person says the
lines of its rows whose moment and quest match, picking at random among several.

| field | | meaning |
|---|---|---|
| `key` | required | unique in its pack |
| `who` | required | the template that says it |
| `object` | | one placed person only (`key@XXYY`) |
| `line`, `line_text` | one of them | the line: a string reference, in the person's own string table, or new prose |
| `line_name` | | the token name of `line`'s string id |
| `role` | | what it does: `offer`, `remind`, `advance`, `accept`, `complete`, `fail`, `refuse-use`, `refuse-give`, `too-soon`, `use`, `near`, `idle`, `combat`, `death`, `teleport` (said as a person sends a map's holder where it leads), `refuse-map` (said of a map it does not send anyone with) |
| `how` | | `tell` (to the player, naming the speaker; the default), `say` (aloud, to everyone near), `emote` (text naming the speaker), `broadcast` (read by every player in the speaker's landblock and the eight around it, indoors its own landblock, whether their clients know the speaker or not), `notice` (read by every player in the world, naming no speaker) |
| `when` | required | the moment: `use`, `give`, `attack`, `death`, `near`, `idle`, `event` (as the one event its `requires` names starts: said, broadcast or a notice, by each placed person of `who` standing in the world, or by none for a notice) |
| `quest`, `update`, `phase` | | the quest update the line comes with (`bestow`, `advance` and its phase, `complete`, `fail`) |

A `remind` line names its `quest` and no `update`: it is said at a plain use with that quest under way, at the `phase` it names if it names one.
| `item` | | the item given, for a line said when one is: at a give it is said of that item and no other, before the person's plain refusal |
| `order` | | its place in a speech of several lines (0 first) |
| `pause` | | for a line said with a quest update: seconds, above 0 and at most 60, that the rest of its step (its later lines, its items, its update) waits after it; the item given such a step is kept at once |
| `after_update` | | for a line said with a quest update: seconds, above 0 and at most 60, after that update that it is said, holding nothing; never with `pause` |

A person with a `teleport` line said at a give sends the holder of a surveyor's map given it to the place that names
the map's template (`[[place]]` `named_by`), handing the map back: a map of its own land (the land its template's table
names), or one its `teleport` lines name as their `item`. Any other map, or one no place names, is handed back with its
`refuse-map` line.

**`[[craft]]`**: a craft skill (`skill`, its saved state) or a recipe (`recipe`) every new character
starts with, at level 1 for a craft skill. One of the two.

**`[[tool]]`**: what a gathering tool (a knife or a mining tool) yields when it was not made: `template` (the
tool's) and `yield` (a count). A made tool's yield is its own; a tool that was not made and that no row names yields
1, except a mining tool of a world with no `[[mine]]` rows, which yields what the server's own say.

**`[[mine]]`**: what the nodes of a mining craft skill do. One row per skill.

| field | | meaning |
|---|---|---|
| `skill` | required | the craft skill (its saved state); a node mined by it is the row's |
| `behavior` | required | the behavior a miner plays with none of the skill's tools in hand |
| `tools` | | the skill's own tools: one in the miner's hand plays its own use behavior, adds its yield (`[[tool]]`) to a summoned node's units, and wears |
| `answer`, `rich_answer` | required | string references: what a use answers, plain and when it finds twice the units |
| `delving` | | `{ effect, node }`: the name of the effect a stone's use conjures the skill's node by, and the node (a template the install gives a material when mined) |
| `lodestones` | | `{ from, template }`, levels rising from 0: the lodestone a find unearths, the last whose `from` the finder's level reaches |
| `find_chance` | | from 0 to 1: how often a use of the skill's node a map led to is a find in place of its material; 0 when left out |
| `finds` | | `{ template, share }`: the other items a find may be, each by its share of finds, above 0 and at most 1 in all; the rest are lodestones |

A world with no `[[mine]]` rows has the server's own, those of the five mining skills as 2017 had them; a world
with any has its rows alone.

```toml
# <pack>/server/mines.toml
[[mine]]
skill = 0x6F00069C
behavior = 0x4100014D
tools = [0x47000CC1, 0x47000CC2]
answer = { table = 0x25000CEC, string = 0x79C276DB }
rich_answer = { table = 0x25000CEC, string = 0x53EE7371 }
delving = { effect = "Eff_SummonMine_Copper_Hills", node = 0x47000C8C }
lodestones = [{ from = 0, template = 0x47000C16 }, { from = 25, template = 0x47000C14 }]
find_chance = 0.05
finds = [{ template = 0x4700052F, share = 0.25 }]
prov = { from = "authored", by = "you" }
```

**`[[map_region]]`**: the nodes a region's surveyor's maps lead to. `region` (a key: lowercase letters, digits and
hyphens) and `nodes`, at least one `{ effect, node }`: the name of an effect a map's use names, and the node it
conjures where the map leads (a template the install gives a material when mined). A map whose effects no row names
is no map. A world with no `[[map_region]]` rows has the server's own, Linvak's, Omishan's and Osteth's; a world with
any has its rows alone.

An item whose template gives a rectangle to be used in and whose use names no surveyor's node (a reckoning gem, a
map to buried goods) needs no row to lead to its place: it leads to one in its rectangle as a surveyor's map does, and only
there does its use go on, its quest steps or its effects (what `[[effect_rule]]` `places` and `[[death_spawn]]` rows
say it makes among them).

**`[[map_recipes]]`**: a region's surveyor's map recipes, which wait together. One row per region.

| field | | meaning |
|---|---|---|
| `region` | required | a key: lowercase letters, digits and hyphens |
| `drawn` | required | the effect (its saved state) a drawing of one of the region's maps puts on its drawer: every recipe of the row then waits `wait` seconds, told in one call |
| `found` | required | the name of the effect a find of one of the region's maps puts on: every recipe of the row may then be drawn again |
| `recipes` | required | at least one recipe (its saved state), in the order the call lists them |
| `wait` | | seconds of game time, from 0; 300 when left out |
| `deletes` | | the effect (its saved state) a drawing puts on that throws away every map of the region its drawer held before (the maps whose find puts on `found`); none thrown away when left out |

A world with no `[[map_recipes]]` rows has the server's own, Linvak's, Omishan's and Osteth's five each; a world
with any has its rows alone.

```toml
# <pack>/server/maps.toml
[[map_recipes]]
region = "hills"
drawn = 0x6F00170C
found = "Eff_ResetHillsResetTimers"
recipes = [0x6F00109B, 0x6F001099, 0x6F00109C, 0x6F00109D, 0x6F00109A]
wait = 300.0
prov = { from = "authored", by = "you" }
```

**`[[spellbinding]]`**: the totem spellbinding makes of a sort of item taken apart. `sort` (`weapon`, `shield` or
`armor`: a shield by its class, and anything that is neither weapon nor shield counts as armor), `template` (the totem's) and `word` (the
string id its profile shows for what it goes on). One row per sort. A totem goes only on an item of its sort, and a
sort no row names makes no totem. A world with no `[[spellbinding]]` rows has the server's own three; a world with any
has its rows alone.

**`[[refining]]`**: what a refining recipe yields. `recipe` (the name of the recipe's script package, such as
`SteelRefiningRecipe`; every recipe of that package is the row's), `product` (the template of what it yields, added to
the player's stack), `full_at` (a craft skill level from 2 at which a refining yields all it takes; 150 when left out)
and `start` (a percent from 0 to 100: what a refining yields of what it takes before any skill; 34 when left out). The
yield grows evenly from `start` to all of it at `full_at`, rounded down: 34 and 150 give 34 of 100 at level 2 and 78 at
level 100. A refining recipe no row names makes nothing of its own. A world with no `[[refining]]` rows has the
server's own ten; a world with any has its rows alone.

```toml
# <pack>/server/crafting.toml
[[refining]]
recipe = "SteelRefiningRecipe"
product = 0x47000B40
full_at = 150
prov = { from = "authored", by = "you" }
```

**`[[recipe]]`**: a recipe the world defines where the install holds none, made from an install recipe. `recipe` (its
id: a saved state id from `0x6F7E0000` to `0x6F7EFFFF`, the world's recipes' own, which no record of the install holds;
a shop's copy of its store template takes one below them, from `0x6F100000` to `0x6F7DFFFF`, so the two never share
one), `like` (the install recipe it is made from, its saved state), `name` (a string reference), `description` (a string
reference; none when left out), `ingredients` (its slots, in order, at least one: `{ items, count, name }`, the
templates any of which goes in it, how many it takes, 1 when left out, and a string reference for what the slot says it
wants, none when left out), `product` (the template of what it makes), `count` (above 0; 1 when left out), `skill` (its
craft skill, a saved state) and `category` (its category in its craft skill, by number), each the install recipe's when
left out. Everything else (its animation, checks and cost) is the install recipe's. Its outcomes make the row's product,
stamp it with its maker and use up each of its slots; whatever else the install recipe's outcomes did is left out. A
client is sent its record when it asks for one. A step's `recipes` teaches it.

```toml
# <pack>/server/crafting.toml
[[recipe]]
recipe = 0x6F7E0001
like = 0x6F0002BE
name = { table = 0x25002007, string = 0x00DD730E }
ingredients = [{ items = [0x47001600] }, { items = [0x47001609], count = 2 }]
product = 0x47001601
prov = { from = "authored", by = "you" }
```

**`[[combination]]`**: what a recipe that works out its own product (a card meld, an install recipe of the
`SecretRecipe` kind, whose record names no product) makes of one set of ingredients. `key` (lowercase letters, digits
and hyphens); `recipe` (the install recipe, its saved state); `items` (the templates its slots hold, at least one, one
a slot in any order, a template twice where two of it go in); `product` (the template of what it makes) and `count`
(above 0; 1 when left out). A making whose slots hold a row's templates makes its product in the maker's pack and uses
up each slot as the recipe's outcome says; one whose slots make no row of its recipe makes nothing, says "You fail to
produce anything.", and uses up and pays nothing. The first row of the recipe the slots make is taken.

```toml
# <pack>/server/crafting.toml
[[combination]]
key = "twin-moons"
recipe = 0x6F001ABB
items = [0x470013D0, 0x470013D8]
product = 0x470013B5
prov = { from = "authored", by = "you" }
```

**`[[scene]]`**: a scene of the story, as a client plays it.

| field | | |
|---|---|---|
| `id` | required | the scene's id (an enumeration's value, such as `0x40000021`) |
| `act`, `number` | `act` required | its act and its place in the act |
| `name` | required | its name, a string reference |
| `hidden`, `playable` | | a scene no story page lists (default false); one a player may replay (default true) |
| `keyframes` | | its steps in order: `{ seconds, picture, music, voice, subtitle, tracks }`; `picture`, `music` and `voice` data ids, `subtitle` a string reference, `tracks` which of them the step defines (picture 0x1, music 0x2, voice 0x4, subtitle 0x10) |
| `at_start` | | its place among the scenes every new character holds from its first entry |

**`[[shard]]`**: `object`, a story shard's world id, and `scene`, the scene using it bestows (the
shard's destination is its `[[object]]` row's `to`).

**`[[butchery]]`**: what butchering a corpse yields, by its creature's butchery profile: `profile`
(the profile's saved state), `items` (the materials' templates) and `weights` (each one's share, in
order), and `empty` (the share of butcheries that find nothing, against the weights; none when left
out). One material is cut per butchery.

**`[[weapon]]`**: the weapon a creature wields, where the name its templates give it (an identifier
of the install) is no template of the install's own. `name`, `template`
(the template it is made of), `two_share` (of the creatures whose template asks two of it, the share
given two, the rest one; every one is given two when left out) and `stance` (the stance it is fought
with, where its template sets none).

**`[[death_spawn]]`**: what a creature's death effect makes around its killer, or an item's use effect around its user, where the install names it by a name it doesn't resolve; or what the death of any creature of a template makes, where the install names no death effect for it. `effect` (the death effect, as creatures' templates name it) or `creature` (the creatures' template, whose death makes it wherever their killer stands), one of them; `template` (what it makes), `count` (how many it tries to make; 1 when left out), `chance` (that each is made; 1 when left out) and `offset` (where each stands, in meters from the killer as the killer faces, `[x, y, z]`, on the ground; a `creature` row's from where the creature died, as it faced, `[0, 0, 0]` when left out), `at` (a `creature` row's, in place of `offset`: the `[[place]]`, `key` or `pack:key`, each stands at, facing as it does; one of the row's stands there at a time, and a death while it stands makes none), `to` (a portal's: the `[[place]]` it leads to, in place of where its template's destination names), and `lasts` (how long each stands, in seconds). They stay until killed when it's left out; a kill's make no more than 24 of one effect's at once, and a use has no such limit. A `template` that names a destination makes a portal, and so does any other that is no creature on a row with `to`; a portal leads to its `to`, else to the `[[place]]` whose `named_by` holds the template, else the one whose `destination` is the template's destination's name; with none of them it makes nothing, and the item whose use names it is kept. Left without `lasts` the portal stands until the server stops. `kingdom` (1 Shadow, 2 Order, 4 Dominion) keeps a portal to players of that kingdom. `killer_kingdom` (1, 2 or 4) makes the row only where the killer is of that kingdom; a death makes its effect's or creature's rows for any killer and those for its killer's kingdom, so one effect or creature may have a row for each kingdom beside one for any killer; a killer in no kingdom, and an item's use, make none of a kingdom's. `key` (lowercase letters, digits and hyphens) names a row of its own, so one effect or creature (or its rows for one kingdom) may have several, and a death makes every one of them. `event` (an `[[event]]`'s `key`), in place of `template`, makes nothing; the death turns the event on for everyone from the next step for the row's `lasts`, which it then needs, and a death while it is on starts that time again (nothing of it is kept across a restart). Such a row names no `count`, `offset`, `at`, `to`, `kingdom` or name. `name` (a string reference) or `name_text` (new prose), one of them, is what each it makes is called and examined as, in place of its template's name; a creature is named by a reference alone (its corpse is named after it). Anyone may use the portal while it stands, as a placed portal of its template: its least level, its heroes-only flag, the quest it needs and its use effects are the template's, and its portal flags say whether its user may recall to where it leads.

**`[[death_treasure]]`**: a fixed item a creature leaves at its death, or a chest at an opening, at a chance of its own. `key`; `template` (every creature or chest of it) or `camp` (every creature the camp keeps: `key@XXYY`, or `pack:key@XXYY` in another pack), one of them; `item` (the item's template) and `chance` (above 0, at most 1). Each is rolled once as the corpse is made, after the rest of what the creature leaves, and a full corpse still holds it. Only a creature a camp keeps leaves one, so it comes no faster than the camp makes the creature again, or one a `[[death_spawn]]` row made, which leaves its template's rows' (it comes no faster than the deaths that make it); a chest's comes only with an opening its key paid for, as a chest is filled anew at every opening. A corpse or chest holds an item once, and two rows giving the same creatures or chests one item are refused.

A `[[loot]]` row may draw its items from treasure pools instead of `items`: `draws` (`{ pool, weight, least, most }`, each draw one of them by weight among those whose window holds the level of the item; `least` and `most` may be left out), and `rare` (`{ pool, chance }`, rolled once a corpse). The level of the item is the creature's loot base, its loot quality in tens, else its level. Its `counts` and the template's bounds give how many items, its extras among them and its template's trophies beside them.

**`[[treasure_pool]]`**: a named pool treasure is drawn from. `name` (the install's name for it, `GP_...`); `pools` (`{ pool, weight, least, most }`) and `items` (`{ template, weight, least, most }`): a draw takes one of them by weight among those whose window holds the level of the item and goes on down until it reaches a template, giving nothing where none holds the level; `race` (`human`, `lugian`, `tumerok`, `drudge`, `empyrean`) and `own` (a share): a draw from its parent by a killer of its race takes this pool at that share outright, the rest drawn by weight. A pool may not lead back to itself, and a draw goes at most eight pools deep.

**`[[pet]]`**: what a pet effect makes, or what a contract hires, as the effect's description gives it and
the recordings show it fight. One row for each effect.

| field | | meaning |
|---|---|---|
| `effect` | required | the pet effect's saved state, or the contract's template, or for a pet only items make (one with `item_effects` and no pet effect of the install) the item's template |
| `template` | required | what it makes; a compile refuses a template the install lacks |
| `flags` | | the flags of its pet data as its owner is told them; 0 when left out |
| `count` | | how many the effect makes at once, at least 1; 1 when left out |
| `stays` | | true: it stays where it is made and never follows, taking on what comes within its reach |
| `health` | | its greatest health at levels, `{ level, health }`, levels going up: between two the line, beyond the first and last held; its template's when left out |
| `armor` | | its armor against a creature's hit at levels, `{ level, armor }`, levels going up, each 0 or more: between two the line, beyond the first and last held. A creature's hit on it takes this off, as a player's armor does; left out, the hit is a share of the creature's by the pet's level. A world where no row gives it is told so as the server starts |
| `per_level_squared`, `variance`, `lands` | | what a hit of it takes: `per_level_squared` times its level squared (0.05 when left out), varied by `variance` either side (0.35), less the target's armor; `lands` is the share of its strikes that land, from 0 to 1 (0.8) |
| `swing` | | hits a swing on its one target, at least 1; 1 when left out |
| `area` | | its missile lands on every creature this many meters from where it falls; left out, on its target alone |
| `taunts` | | true: its strikes taunt, and the creature may turn on it; whether they harm is its skill's |
| `ends_on_strike` | | true: it ends as its first strike lands, what the strike carries landing first |
| `death_attack` | | the attack it uses as it is killed, one its template names (or a compile refuses the row): before it falls it uses it where it stands, on every creature its owner may harm within the attack's area, what lands hurting them and leaving its skill's target effects at once; an attack that does no damage of its own lands by `lands`, for the effects it leaves. It never uses it alive, and a pet that dies by an order or with its owner uses nothing |
| `vigor_per_level` | | its greatest vigor for each level; the pets' own when left out |
| `vigor_per_second` | | it pays its attacks' vigor, which comes back this much a second; left out, its attacks cost it nothing |
| `outdoors_only` | | true: it can't be set down indoors, and a summoning there fails |
| `attacks` | | the attacks it uses, `{ skill, weight }`, each skill once and each weight at least 1: of those that reach its target it draws one by weight. Each skill must be one its template names, or a compile refuses the row. Left out: every attack its template names, all alike |
| `corpse_after` | | seconds after its death its corpse comes; 1.5 when left out |
| `no_corpse` | | true: it leaves no corpse |
| `tends` | | whom it tends: `{ whom = "owner" or "owners-pets", effect, every, below }`, the effect it puts on them at its own level, every `every` seconds, while their health is below the share `below` of the whole |
| `hire` | | a contract's terms, the row's `effect` being the contract's template: `{ class, seconds, level }`, the mercenary's class of pet, how many seconds it stays and its level. On a row with `item_effects` whose `effect` is no pet effect of the install, the terms the item's pet is made on, and the row is no contract |
| `item_effects` | | names of effects an item's use may name that no install holds, each making this pet as its own effect does |

**`[[pet_limit]]`**: how many pets a summoning skill allows its user. `skill` (the skill's id) and `limits`,
at least one `{ most, classes }`: a use is refused while its user has `most` pets of a class sharing a bit
with `classes`, a pet's class being its effect's. A skill no row names goes by each kind of pet's own limit
of its class; a pet an item's use makes keeps to the limits of a skill that makes the same pet; and no
player has more pets in all than the server allows.

**`[[plant]]`**: a species of plant a seed plants. One row per plant.

| field | | meaning |
|---|---|---|
| `plant` | required | the template of the plant a seed plants |
| `seed` | required | the template of its seed: a seed no row names plants nothing |
| `pollen` | | the template of the pollen a ripe plant gives with its plant item, and that may be brushed onto any plant; with `name` or not at all |
| `name` | | the pollen's name among the plants' texts (its string id), which a plant it is brushed onto shows |
| `harvest` | required | the template of the plant item a ripe plant gives; it comes to hand as an item taken, moving the quests its taking moves |
| `count` | | how many plants one seed plants, spread across the planter's heading; 1 when left out |
| `ripe` | | seconds from its planting until it is ripe, above 0; 180 when left out |
| `tended` | | false: it needs no water or fertilizer, never withers and keeps its own look until harvested; true when left out |
| `water`, `fertilizer` | | the templates of the items whose use on it lowers its need for water or for fertilizer by a level; the garden plants' own can and fertilizer when left out. Only for one `tended` |
| `garden` | | `{ template, planted, busy }`: its seed plants nothing where it is used, but is given to an object of `template`, which keeps it and says `planted` as the plant stands where the object stands, facing as it faces; while that plant stands, a seed given to it is handed back with `busy`. The lines are string references `{ table, string }`, each left out or given. A quest step the give triggers runs instead |
| `texts` | | `{ table, mature, harvest }` and any of `maturity_in`, `not_mature`, `not_yours`, `withers`, `stages` and `conditions`: the string table of its lines and the ids in it of its examination's countdown label (no countdown when left out), its line once ripe, its harvest's line, its refusals of a harvest too early and by another player, and its line as it withers (each of those three the garden plants' id in its table when left out); `stages`, three ids, its examination's line at each growing stage; `conditions`, `{ healthy, dry, overwatered, hungry, overfed }`, the lines its examination shows of how it fares in place of its needs and its pollen; healthy, or each that holds (dry or hungry from the fifth of the need levels on, overwatered or overfed at the second or below). A plant with `texts` keeps its own look as it grows. The garden plants' when left out; `stages` and `conditions` only for one `tended` |

Planting moves the quests the seed's template names for its use.

A world with no `[[plant]]` rows has the server's own thirteen; a world with any has its rows alone.

```toml
# <pack>/server/plants.toml
[[plant]]
plant = 0x47003420
seed = 0x47001454
pollen = 0x47001448
name = 0x811B71D6
harvest = 0x47000FF9
prov = { from = "authored", by = "you" }
```

A plant of its own, grown in a garden with care items of its own:

```toml
# <pack>/server/plants.toml
[[plant]]
plant = 0x47001B4A
seed = 0x47001B48
harvest = 0x47001B46
water = 0x47001B51
fertilizer = 0x47001B49
garden = { template = 0x47003393, planted = { table = 0x25002ADA, string = 0xC84AF9AA } }
texts = { table = 0x25002ADF, mature = 0x979A5B8B, harvest = 0x54AC9502, stages = [0xA8AE7D4D, 0x2B64913D, 0xAFA119CC], conditions = { healthy = 0xF312FCF9, dry = 0xCD52FC4E, overwatered = 0x99448784, hungry = 0x28A10E7C, overfed = 0xFCA8EFAF } }
prov = { from = "authored", by = "you" }
```

**`[[plant_cross]]`**: what a ripe plant pollinated with a pollen gives in place of its plant item and pollen.
`plant` and `pollen` (the plant's template and the pollen's; one row per pair), `seeds` (the template of the seeds it
gives) and `count` (1, 2 or 3, as the plants' texts say). A pollinated plant of a pair no row names gives its plant
item and pollen. A world with no `[[plant_cross]]` rows has the server's own two; a world with any has its rows alone.

```toml
# <pack>/server/plants.toml
[[plant_cross]]
plant = 0x47003420
pollen = 0x47001451
seeds = 0x47001453
count = 3
prov = { from = "authored", by = "you" }
```

**`[[worn]]`**: a look an item of a template gives its wearer, where the template's data names none. One row per
template, races and sexes.

| field | | meaning |
|---|---|---|
| `template` | required | the item's template |
| `races` | required | the races it fits, a mask (1 human, 2 lugian, 4 tumerok; `0xFFFFFFFF` every race) |
| `sexes` | required | the sexes it fits, a mask (`0x1000` male, `0x2000` female; `0xFFFFFFFF` both) |
| `appearance` | required | the appearance it gives them |

A wearer takes the first of its template's rows that fits it, in the order they stand, and a dye colors the first.
A template holds 16 at most. A template whose data names its own worn looks keeps those, and the build warns of
its rows. A world with no `[[worn]]` rows has the server's own, 147 looks of 75 templates, and its server says so at
start; a world with any has its rows alone, so an item of a template no row names changes nothing on the body.

```toml
# <pack>/server/worn.toml
[[worn]]
template = 0x4700051E
races = 0x1
sexes = 0x1000
appearance = 0x20000016
prov = { from = "authored", by = "you" }
```

**`[[treasure_value]]`**: what treasure a creature of a level leaves is worth. `level` (the creature's level) and `values` (whole numbers, at least one): each treasure item the creature leaves carries one of them as its own value, drawn evenly, so a value listed twice comes twice as often; selling it pays that. A level with no row draws from the nearest level that has one (the lower of two as near); a world with none has the server's own instead, a band of values for each ten levels up to 50. A rare and a trump of the tarot never carry one. Where the world has `[[treasure_unit]]` rows, weapons, shields, armor and jewels are worth their units instead.

**`[[treasure_unit]]`**: what a treasure weapon, shield, armor or jewel a creature leaves is worth by its own least level. `least` (from 1: the least level it applies from, up to the next row's), `low` and `high` (whole numbers, `low` at least 1 and at most `high`): the item's unit is drawn evenly from `low` to `high`, and the item is worth the unit times one more than the enchantments it drew. An item with no least level of its own (a plain jewel) takes the level its dropper's treasure is drawn at; one below the first row takes the first. A rare and a trump of the tarot keep their template's value, and other treasure keeps its `[[treasure_value]]`.

**`[[corpse_find]]`**: something any creature's corpse may hold beside its loot, rolled once at each kill a player made. `key`; `chance` (above 0, at most 1); `bands` (`{ from, items }`, levels rising from 0, each with at least one template): the item is one of the band's, drawn evenly, the last band whose `from` the killer's level reaches. Its gates, each left out when not given: `never` (a template property of the install: a creature whose template sets it true leaves none), `least_level` (the least level of a creature that leaves it), `below_killer` (how many levels below its killer a creature that leaves it may be, at most) and `hero_cap` (`true`: only for a killer whose hero skill credits, held and spent, are under the cap the level table gives its level, so none below level 45). The item is no treasure: it keeps its template's value.

```toml
[[corpse_find]]
key = "lodestones"
chance = 0.006
never = "NPC_NeverDropLodestones"
below_killer = 1
bands = [{ from = 0, items = [0x47000C16, 0x47000C04] }, { from = 25, items = [0x47000C14, 0x47000C02] }]
prov = { from = "authored", by = "you" }
```

**`[[route]]`**: places creatures (and people that name it) walk at rest in turn. `key`; `waypoints` (`{ cell, at, rest }`, `rest`
the seconds a creature stands there, else the route's); `shape`, `back-and-forth` (turn back at either
end, the default) or `loop` (on from the last to the first); `gait`, `walk` (the default) or `run`;
`speed` (meters a second for a creature of scale 1, when not the gait's own pace); `forward` (the
forward motion byte a creature on it is shown walking with, `0x80` to `0xFE`, when not the gait's own:
`0xBF` for a walk, `0xFE` for a run); `rest` (seconds, for waypoints that set none; 0 when left out).
Several camps may share one route, each with its own start.
A creature that gives up a fight goes back to its route's nearest waypoint and carries on from there.

**`[[area]]`**: the kind of player conflict a landblock allows. `landblock` (`0xXXYY`, outdoors or a
dungeon's), `conflict`: `peace` (no player may fight another), `controlled` (players of different
kingdoms may fight, neutral players stay out of it), `kingdom-vs-kingdom` (players of different kingdoms
may fight) or `free-for-all` (any player may fight any other). A landblock no row names is a peace
area. Players are told the kind of where they are as they enter, walk or arrive; who may fight whom
there is the client's own rule.

**`[[points_bonus]]`**: what an effect does to the kingdom points of the player it is put on (by a give or a
quest step), where the install's record of the effect gives no amount. `effect` (its saved state, one the install
holds), `add` (above 0) and `up_to` (kingdom points, a whole number the points can hold): the points rise by
`add`, never above `up_to`, and points already at or above it stay as they are. A give that gives nothing and
whose only effects are such bonuses, the player's points already at or above every one's `up_to`, is refused as a
give no row takes: the item is handed back. A player's points start at 500
and are kept with the character. After the rise, the kingdom skills the player's own kingdom's shrine grants
at those points are granted at once, as a use of the shrine grants them. One row per effect.

```toml
# <pack>/server/kingdoms.toml
[[points_bonus]]
effect = 0x6F00188E
add = 200
up_to = 1500
prov = { from = "authored", by = "you" }
```

**`[[kingdom_join]]`**: what a kingdom's faction shrines ask of a player who would join the kingdom there.
`kingdom` (`neutral`, `shadow`, `order` or `dominion`); each of the rest is asked only when given: `least_level`
(the least level it is joined at), `sworn_refused` (`true`: a player sworn to another kingdom than the neutral one is
refused, so it must go neutral first), `wait` (seconds by the calendar, kept while the player is away, since the
player last left a kingdom other than the neutral one) and `costs` (`{ from, gold }`, levels rising from 0: the gold
a join costs from each level on). They are asked as the join would be made, in that order, and the first one failed
is told and nothing changes; otherwise the gold is paid, told with the join. A kingdom no row names asks nothing.
One row per kingdom.

```toml
# <pack>/server/kingdoms.toml
[[kingdom_join]]
kingdom = "neutral"
least_level = 10
costs = [{ from = 0, gold = 0 }, { from = 21, gold = 15000 }]
prov = { from = "authored", by = "you" }
```

**`[[popup]]`**: a tip a player is shown once, in a box of its own, the first time a moment comes for its
character. `on`, the moment: `first-entry` (the character's first entry into the world, as its session starts),
`level-up` (its first level gained, after the level's own line) or `glyph` (when a glyph first comes into its
hands, taken or given, before any quest the glyph moves); `effect`, the saved state of an effect of the install,
whose description is the tip (`yalain world check --dats <install>` holds it to the install and to having a
description). Each moment comes once per character, a tip or none: a tip added later is not shown for a moment a
character passed before it, and a character kept before tips were shown has passed them all. One row per moment.

```toml
# <pack>/server/popups.toml
[[popup]]
on = "level-up"
effect = 0x6F001925
prov = { from = "authored", by = "you" }
```

**`[[away_regen]]`**: what a vital regains while its character is out of the world. `vital` (`health`, `vigor`
or `focus`), `every` (seconds, above 0) and `points` (above 0): the character regains `points` for each whole `every`
seconds since it left the world, given back as it enters again and carried in its description, never past its
greatest. Time it spends in the world counts for nothing, and only a vital the character holds regains (focus, a
hero's). A vital no row names regains nothing while away. One row per vital.

```toml
# <pack>/server/vitals.toml
[[away_regen]]
vital = "focus"
every = 600
points = 1
prov = { from = "authored", by = "you" }
```

**`[[clearing]]`**: ground in a landblock kept free of what the land grows, written in
`server/landblocks/XXYY.toml`. `key` (unique in its landblock in its pack), `at` (`[x, y, z]`, x and y in
meters within the landblock, from 0 up to 160), and its shape, one of: `radius` (a circle) or `size`
(`[x, y]`, a rectangle along its own axes), each above 0 and at most 240 meters; `heading` turns a
rectangle, in degrees clockwise from north. The world builder builds it into the client's data; the
server has no use for it.

**`[[effect_name]]`**: the saved state an effect's name stands for, where the install names the effect
(an item's use, a wearer's or a death's effect) and the server can't resolve the name: `name` (the name, as
text) and `state` (the saved state, `0x6F...` or `0x70...`). A name the server already resolves (by its effect
enumeration's value and the install's one effect of that value, or by a package of the name) can't be given a
row: `yalain world check --dats <install>` says which state it resolves to.

**`[[effect_rule]]`**: what an effect of the install does where its own data says nothing. `effect` (its saved
state, one the install holds), and a `ward`, a `vitae_share`, a `vitae_restore`, a `then`, a `reset`, `untrains`, a `skill`
or more than one. `vitae_share`: the share of its player's vitae
the effect takes when it is put on, above 0 and at most 1, the effect's own appearance played on the player; a world
whose rules name none has the server's own (the tap `0x6F001C64`, a tenth), one with any its rows alone.
`vitae_restore`: `{ points, most, fellows }`, the vitae the effect gives back when it is put on, `points` above 0 and
at most 100, or with `most` a whole number of points drawn evenly from `points` to `most` each time it is put on (both
whole, `most` at most 100), never above full, to its player and, with `fellows = true`, to each of the player's fellows
in the world (left out, false); one at full has nothing, and each who gains plays the effect's own appearance. An
effect no row names gives no vitae back.
`ward`: `{ classes, effects, chance }`, what a player holding it keeps off:
effects of these classes and these effects (saved states the install holds), at least one of either, each kept off
by `chance`, above 0 and at most 1, at any spellcraft. Of a player's wards of one class only the top one draws. A
ward whose own data names what it keeps off needs no row; one whose data names nothing keeps off nothing without
one. `then`: the effect is an immunity under way, hidden from its holder, and leaves this effect (a saved state the
install holds, not its own) as it ends; that effect's own row gives its `ward`. A world whose rules name no `then`
has the server's own twelve crowd control immunities, each with its long effect's ward; one with any its rows alone.
`reset`: `skills` or `hero-skills`, putting it on grants its player one complete reset of that kind, which
`/skills reset` or `/heroskills reset` uses. `holds_back`: `{ quality, except }`, while its player holds it, every rise
other effects give `quality` (`type << 16 | quality`, as an effect's change names it: speed is `0x30127`), an amount above
0 added or a factor above 1, counts for nothing, but those of the effects `except` names (saved states; none when left
out); a lowering still counts. `pick`: `{ effects = [{ effect, weight }], fellows, reach }`, putting it on puts one
of `effects` (saved states, at least one, each with a whole `weight` above 0) on in its place, drawn by weight, at the
spellcraft it was cast at; with `fellows = true` its player's fellows in the world have the same, and with `reach`
(whole meters above 0) only those that near it and out of portal space. `untrains`: true, putting it on finishes its player's untraining
under way at once, as earning its experience again would: the skill untrained, its credits back and its
experience given back to spend, the player told so; a player untraining nothing gains nothing. `skill`: a skill, by its number (one the install has): putting the effect
on a player trains it that skill for good, at level 1 by the grant, unraisable and at no cost, told with the effect's
own line and appearance; a player who holds it already gains nothing. `drops_threat`: a chance from 0 to 1, a detaunt
landing on a creature makes it drop all its threat on its caster at that chance, turning to another that hurt it or,
with none, giving up and going home; it takes the caster on again only once struck by it, or once the caster has left
its perception and come back; failing, the detaunt takes from the caster's weight as ever. `places`: a template, putting the effect on (by
name: using an item whose template names it, after the use is answered) makes an object of it standing in the world
at its player, no one's to take or use; one of a chest's template is a chest anyone may open, filled from its
generator profile at each opening (a map's cargo chest), and what it holds goes with it; with it `offset`,
`[across, ahead]` meters from the player as it faces, on the ground (`[0, 0]` when left out), and `lasts`, the seconds
it stands, above 0 (left out, until a `[[tally]]` that `clears` it resets, or the server stops). One row per effect.

```toml
# <pack>/server/effects.toml
[[effect_rule]]
effect = 0x6F002672
ward = { classes = [48, 1119, 5013], chance = 0.15 }
prov = { from = "authored", by = "you" }

[[effect_rule]]
effect = 0x6F001C64
vitae_share = 0.1
prov = { from = "authored", by = "you" }

[[effect_rule]]
effect = 0x6F000DCC
vitae_restore = { points = 2.0, fellows = true }
prov = { from = "authored", by = "you" }

[[effect_rule]]
effect = 0x70000720
then = 0x70000721
prov = { from = "authored", by = "you" }

[[effect_rule]]
effect = 0x70000721
ward = { classes = [55, 100], chance = 1.0 }
prov = { from = "authored", by = "you" }
```

**`[[treasure_rules]]`**: what every treasure item draws by, whatever its sort. `above_base`: weights of an item's
own least level standing 0, 1, 2, ... above its dropper's base (numbers from 0, at least one above 0);
`above_base_override` (optional): the same for a dropper whose base is its loot quality override, `above_base` when
left out; `most_level`: the highest least level an item's own may be (1 or more); `lore = { above, from, to }`: an
item needs lore to use only when its dropper's base is above `above`, read through the game's lore table at a level
drawn evenly from the base plus `from` to the base plus `to` (`from` at most `to`); `potion_tiers`: the least
dropper level of each of a treasure potion's five tiers, from 0 and rising; `potion_spellcraft = [least, most]`: a
potion's spellcraft, drawn evenly; `look = { glow_most, round_chance, round_from, round_tenths }`: a glow is drawn
evenly up to `glow_most`, and a color whose key's highest is `round_from` or more is, by `round_chance`, one of the
first `round_tenths` round tenths (0, 0.1, ...), else drawn in hundredths up to its key's highest (the first three
from 0 to 1, `round_tenths` 1 or more). A world has one row, or none and the server's own.

**`[[treasure_sort]]`**: the numbers one sort of treasure item draws by. `sort` (`weapon`, `armor`, `shield` or
`jewelry`) and `counts`: bands of the item's own level, `[{ from, weights }]`, `from` the band's least level (the
first 0, then rising), `weights` how often an item of the band has 0, 1, 2, ... enchantments (from 0, at least one
above 0); weapons, armor and shields have six bands, as the words before their names are drawn by the same bands.
Beside them, each sort has its own fields and no others:

- weapons and shields: `damage_share = [least, most]`, their greatest damage as a share of a made weapon's at their
  level, drawn evenly; `damage_scale`, which may be left out, what that share is times by level, as points `[[level,
  times], ...]` (levels from 0 and rising, each above 0 and at most 2) in proportion between them and held past the
  ends; `vigor`, bands of the vigor they cost, `[{ from, least, most, every }]` (`from` the first 0
  and rising, `least` 1 or more and at most `most`), each drawn evenly from `least` to `most`; `every`, only on the
  last band, adds one to both for each that many levels above its `from`;
- shields: `span = [least, most]`, their span of damage when their template names none, drawn evenly;
- weapons, armor and shields: `delays = { from, weights }`, how often each delay between blows from `from` (0 or
  more) up is drawn;
- armor and shields: `rating_share`, their rating as a share of a made one's at their level, as points `[[level,
  share], ...]` (levels from 0 and rising, shares above 0 and at most 2) in proportion between them and held past the ends;
  `rating_spread`, how far either side of it each is drawn, evenly; `slot_chance`, how often one has an
  enchantment slot (robes always have three, weapons one).

Other shares and chances are from 0 to 1, least at most most. A world gives all four sorts or none: a world with none
has the server's own, and one with some but not all is refused. A sort's families of enchantments and its words
are the server's own.

```toml
# <pack>/server/treasure.toml
[[treasure_sort]]
sort = "jewelry"
counts = [{ from = 0, weights = [9.0, 1.0] }, { from = 25, weights = [1.0, 1.0] }]
prov = { from = "authored", by = "you" }
```

**`[[treasure_word]]`**: a word before treasure items' names. `sort` (`weapon`, `armor` or `shield`); `order`, its
place in the order its sort's words are drawn in (each once in a sort); `word`, its string in the install's table of
these words (`0x2500035F`); `delays = [least, most]`, the delays between blows it goes with; `weights`, its weight in
each band of its sort's `counts`, one a band (the world's bands, or the server's own six), from 0 and at least one
above 0. Once its effects have changed an item's numbers, the item takes one of the words that go with its delay, by
their weights in its level's band, else one of its band's; with none weighted in the band, the plain word. A world
whose sorts' counts have other bands than the server's own six gives its own words. The check warns of a band no word
of a sort is weighted in.

```toml
# <pack>/server/treasure_words.toml
[[treasure_word]]
sort = "weapon"
order = 0
word = 0xEF4F89B9
delays = [7, 18]
weights = [0.0, 136.0, 149.0, 29.0, 0.0, 0.0]
prov = { from = "authored", by = "you" }
```

**`[[treasure_look]]`**: the look a template's treasure items draw. `template`; `table`, the appearance table it is
drawn in (a record of the install); `keys`, one to three `{ key, most }`, each key and the highest value it draws, from
0 to 1, drawn as `[[treasure_rules]]`'s `look` says. A template with no row draws no look of its own.

**`[[treasure_potion]]`**: a kind of treasure potion. `kind` (lowercase letters, digits and hyphens), `order` (its
place in the order the kinds are drawn in, each once) and `states`, its effect's saved state at each tier from the
lowest, one a tier of `[[treasure_rules]]`'s `potion_tiers` (the world's, or the server's own five). A treasure potion
draws its kind evenly and takes its dropper's tier.

**`[[treasure_family]]`**: a family of enchantments one sort of treasure item draws from. `sort` (`weapon`,
`armor`, `shield` or `jewelry`); `order`, its place in the order its sort's families are drawn in; `when` (`permanent`,
on the item itself; `equipped`, on whoever wields or wears it; `hit`, on what it hits); `weight`, how often it is
drawn against its sort's others (0 or more: a family of weight 0 comes only as another's pair); `by_level`, whether an
item's level takes the family's one tier it reaches last, else any tier it reaches, evenly; and `tiers`, at least one,
each `{ least, state, puts_on, chance, glow, pair, named }`: `least`, the least level of an item that reaches it (from 0, and
rising in a family by level); `state`, the enchantment (a saved state of the install, a tier of one family alone);
`puts_on`, what it puts on what the item hits, only in a family of `hit` (left out: nothing); `chance`, how often it
does, from 0 to 1; `glow`, the glow it gives weapons (0 for none), from 0 to 1; `pair`, an enchantment (a tier's
state in some family) that comes with it in the same draw; `named = false`, never the one an item is named for. An
item draws no family twice. A world that gives any families gives every sort's it means to: a sort with none draws no
enchantments. `yalain world check` warns of the server's own enchantments a world's families leave out: an item that
carries one keeps it, but it puts nothing on what the item hits and shows as the item's own.

```toml
# <pack>/server/treasure_families.toml
[[treasure_family]]
sort = "jewelry"
order = 0
when = "equipped"
weight = 1.0
by_level = false
tiers = [
    { least = 44, state = 0x6F000664, chance = 1.0, glow = 0.0 },
]
prov = { from = "authored", by = "you" }
```

A world with no rows of one of these kinds plays the server's own of that kind, those fit to the 2017 servers'
items, and its server says so at start. A kind's rows are taken whole, never mixed with the server's.

**`[[item_use]]`**: what an item's use does where its template names no effect for it. `template`;
`effects`, `[{ effect, spellcraft }]`, at least one: each effect (a saved state or a package's, `0x6F...` or
`0x70...`; `yalain world check --dats <install>` holds it to the install) put on its user in order, after any its
template names, at its spellcraft (from 0; 1 when left out); `behavior`, what its use plays where its template names
none (a use with none is carried out at once); `wears`, above 0: it wears by its uses rather than going at its first,
down one a use, gone at the last, this many when it was not made with a durability of its own. One row per template.

```toml
# <pack>/server/items.toml
[[item_use]]
template = 0x47000845
effects = [{ effect = 0x6F002255, spellcraft = 40 }, { effect = 0x6F002251, spellcraft = 40 }]
behavior = 0x41000023
wears = 5
prov = { from = "authored", by = "you" }
```

**`[[examination]]`**: what examining an object of a template says, where its template names nothing (a name and a
page its script gives it from a table of its own): a placed object's, and an item's. `template`, `name` and
`description`, each a string reference (`{ table, string }`); `description` may be left out (the page the install
holds, if any, stands). One row per template.

**`[[book]]`**: what an item or a person of a template shows when used, where its template names nothing.
`template`, and one of: `table`, the string table of a book's pages, shown with its page controls (a person used in
reach answers the use first; an item from the pack opens it, then answers); or `picture`, shown with no page controls
(a card from the pack, kept). One row per template.

**`[[start_item]]`**: what every new character is given as it first enters, beside its race's starting pack.
`template`, and `count` (above 0; 1 when left out). A character that has entered before is given nothing. One row
per template.

A world with no rows of one of these three kinds has the server's own of that kind (the food and the training
hall's potions, the four cards and the two people, the guide book), and its server says so at start. A kind's rows
are taken whole, never mixed with the server's.

**`[[interaction]]`**: what an item used on another makes, where the item's interaction table lets it be used so and
the table's outcome names nothing made (an emblem imprinted from one of the weapons its user holds). `key`
(lowercase letters, digits and hyphens); `item`, the template of the item used; one of `on`, a template it is used
on, or `on_class`, a class (a script package, by number) the item's table names, any template of which counts;
`gives`, the template of what it makes, or `gives_one_of`, one of several picked by weight each use (as a step's: a
meld making one of a fortune card's two sets), one of them; `gated_gives` or `gated_gives_one_of`, what it makes instead
where the interaction the use met is for some characters only (`gives` when left out); and `count` (above 0; 1 when left out). The user is given it after the
quest steps the use triggers and before the item is used up. A row may instead, or as well, name what the use makes
standing in the world at the object it was used on: `places`, at least one `{ template, offset, lasts }`, each at its
`offset` `[across, ahead]` meters from the object as the user faces (`[0, 0]` when left out), on the ground, for `lasts`
seconds above 0 (left out, until it is killed, cleared or the server stops): a chest anyone may open, filled from its
generator profile; another object, no one's; a creature, until it is killed (a machine used on the spot a reckoning
gem reveals uncovers a cache and the guards it wakes). Where the item's table plays a behavior of its own the use
plays it first; where the table's outcome uses up the object, an object an effect placed (the spot the gem revealed) leaves the
world. A use takes the row for the item that names the target's
template, else the first that names a class the target counts in. One row per key.

An item's table may hold interactions for some characters only: those whose number (the low word of the character's
id) leaves a given remainder when divided by a given number. A use takes the table's first interaction naming the
target that its user's character may have, so a character always meets the same one, and one the table names only for
other characters is refused, the item kept. A card meld's table names each lesser trump (Ace 0 to King 13) for the
characters whose number leaves its rank when divided by 14, then each suit for anyone: one row a suit, `gives` for
anyone and `gated_gives` for a character on its own rank, covers the suit.

**`[[object_states]]`**: the states the world's objects of some templates hold. `key` (lowercase letters, digits and
hyphens); `templates`, `{ template, start }`: a template whose objects hold a state and the state they start in;
`states`, the states' names (lowercase letters, digits and hyphens), two or more, each once; `reverts`, seconds after
its last change an object goes back to its first state (above 0; never when left out); `changes`, `{ item, from, to }`:
an item given to an object in state `from` puts it in state `to`, an item and a state once. The item is handed back,
nothing used up; an item no change names is answered as any other give. The state is the object's, the same for every
player. A template holds the states of one row at most.

**`[[sequence]]`**: uses in an order, judged against the used objects' states. `key`; `quest`, whose phase counts the
right uses a player has made; `uses`, `{ use, state }` in order: the template used and the state its object must be in
(an `[[object_states]]` row loaded before names it; any state when left out); `right` and `wrong`, what the object used
says at a right use and a wrong one (`{ table, string }`); `to`, the place the last right use takes the player to,
through portal space (`key`, or `pack:key`), in place of a recall the quest's definition names for that update (without
`to`, such a recall takes the player). A use of the next in the state named moves the quest on a
phase, the first giving it, with what its definition names for that update, and the last takes the player to `to`; a use of any other object the row names,
or of the next in another state, takes the quest away from a player who has it under way, and the order starts over.
Every row naming the object used is judged at each use, so one use may move several on. A row whose quest is past its
last use, or done and not to be given again, is not judged. The object says the `right` line of the first row a use
moved on, else the `wrong` line of the first it judged; a use of an object a row names runs no quest step of its own. `uses` may also name one placed object, `{ object = "key@XXYY", state }` (or `pack:key@XXYY`), so objects of
one template each take their own turn; `wrong_starts_over = false` starts the order over only at a use of an
object already used, a use of one further on told `wrong` and moving nothing, so the order may be found by
trying. With no `quest`, the row keeps a count of its own: one for each fellowship, which every fellow's uses move and a
fellow's wrong use starts over for them all, and one for each player in none; it gives and takes no quest, and
once every use is made judges no more of their uses until the count is forgotten, `forgets_after` seconds after
its last right use (never when left out). A step or a give waits on it with `requires = [{ sequence = "key",
done = true }]` or `{ sequence = "key", at = N }` (N at most its uses), read for the player's fellowship, or the
player in none. Such counts are not kept across a restart.

**`[[lever]]`**: placed objects whose pulls open doors of the world for everyone. `key`; `levers`, the placed objects
pulled, and `opens`, the doors they open, at least one each, `key@XXYY` (or `pack:key@XXYY` in another pack); `open_for`,
the seconds the doors stay open (above 0; until a use closes them when left out); `within`, the seconds a pull waits for
the row's other levers (above 0; as long as it takes when left out). A player who uses a lever is walked to within three
meters of it and pulls it; once every lever of the row is pulled, its doors open as a use opens them, whatever their
locks, and stay open the row's time in place of a door's own ten seconds; a pull while they stand open holds them so
again from then. A door `locked` whose `lock` is left out is one no key opens: from its front only a lever opens it, from behind
anyone may. A lever may be in several rows, and one pull counts in each.

**`[[offering]]`**: a placed object that takes a set of items from players and then opens the way for a while. `key`;
`object`, the placed object given to (named as a lever's); `takes`, at least one `{ item, shows }`, each item once: an
item of the set and the placed object that stands only while the offering holds it (none when left out); `opens`, the
placed objects that stand once it holds the whole set, at least one; `lasts`, how long they stand, in seconds above 0.
An item of the set it does not hold, given while it is not open, is kept (gone from the giver and the world), whoever
gives it, and the object says its `accept` lines for a give; one it holds already, or any while it is open, is handed
back. As the last comes, the stand-ins go and `opens` stand for everyone for `lasts` seconds, then go, and it holds
nothing again. What it holds lasts over a restart. A quest step the give triggers runs instead; an item not of the set
is the object's as any other give. An object takes one offering.

**`[[guarded]]`**: placed objects usable only while every creature of a camp is dead, such as a rift nobody may
close while its keeper stands. `key`; `camp`, the camp whose creatures guard (`key@XXYY`, or `pack:key@XXYY` in
another pack); `objects`, the placed objects they guard, at least one, named as a lever's; `refused`, what an object
says to a use it refuses (`{ table, string }`; nothing when left out); `hidden` (true: the objects stand only while
every creature of the camp is dead); `gone_for`, the seconds above 0 a use carried out takes an object from the
world for. A camp's creatures are dead once it has made them and keeps none alive now; until it first fills, its
objects are guarded. A use of a guarded object while one of the camp's creatures lives is refused where the
player has walked to it: the object says `refused` to the player and no quest step runs. Hidden objects come for
everyone as the camp's last creature dies and go as one comes back; one taken by `gone_for` comes back after its
time, unless the camp's creature is back and the row hides it. What is gone or hidden is not kept across a restart.

**`[[shifting]]`**: placed objects of which one stands at a time, moving to another of their places after each use,
such as remains that crumble once searched and lie somewhere else next time. `key`; `objects`, the placed objects, at
least two, named as a lever's, none in another `[[shifting]]` row; `gone_for`, the seconds above 0 none stands after
a use (the next stands at once when left out); `moves_after`, the seconds above 0 one stands unused before it moves on
(until it is used when left out). As the world starts one of them, picked at random, stands; the others are kept from
the world. A use of the one standing that is carried out (for an object a quest step makes a person, a use whose step
ran) takes it from the world for everyone, and another of them, never the same, stands in its place. What stood is not
kept across a restart.

**`[[wanting]]`**: placed objects that each want one item of a set, drawn at random, such as crystals that each take
one of three serums, and no other, until repaired. `key`; `objects`, the placed objects, at least one, named as a
lever's, none in another `[[wanting]]` row; `items`, the set, at least two `{ template, weight }`, each template once
and each weight above 0; `refused`, what an object says to an item of the set it does not want (`{ table, string }`;
nothing when left out). The first item of the set used on an object or given to it draws the object's want by the
weights; the object keeps it, the same for every player and apart from the row's other objects. Another item of the
set is refused where the player has walked to it: the object says `refused`, the item stays in the player's pack
(handed back, for a give) and no quest step runs. The item wanted goes on as any use or give: once it runs a quest
step (or, given, a `[[give]]` row takes it), the want is met and forgotten, and the next item of the set to come
draws again. An item outside the set is not judged. Wants are not kept across a restart.

```toml
# <pack>/server/puzzles.toml
[[object_states]]
key = "lamps"
templates = [{ template = 0x470030DE, start = "dark" }]
states = ["dark", "lit"]
reverts = 60
changes = [{ item = 0x4700159D, from = "dark", to = "lit" }]
prov = { from = "authored", by = "you" }

[[sequence]]
key = "lamps-lit"
quest = 0x800001A3
uses = [{ use = 0x470030DE, state = "lit" }]
prov = { from = "authored", by = "you" }

[[lever]]
key = "gate"
levers = ["west-lever@048E"]
opens = ["gate-door@048E"]
open_for = 60
prov = { from = "authored", by = "you" }

[[offering]]
key = "shrine"
object = "shrine@04B9"
takes = [{ item = 0x4700131F, shows = "eye-flare@04B9" }, { item = 0x47001321 }]
opens = ["way-up@04B9"]
lasts = 300
prov = { from = "authored", by = "you" }

[[guarded]]
key = "rift"
camp = "keeper@04C1"
objects = ["rift@04C1"]
refused = { table = 0x250028EF, string = 0xC844788A }
gone_for = 30
prov = { from = "authored", by = "you" }

[[shifting]]
key = "remains"
objects = ["remains-east@5973", "remains-west@5A74"]
gone_for = 120
prov = { from = "authored", by = "you" }

[[wanting]]
key = "crystals"
objects = ["crystal-a@01BB", "crystal-b@01BB"]
items = [{ template = 0x470013E9, weight = 1 }, { template = 0x470013EA, weight = 1 }]
prov = { from = "authored", by = "you" }
```

**`[[event]]`**: a named state of the world, on for its times. `key` (lowercase letters, digits and
hyphens); `game_event`, a value of the install's game events it stands for (optional; `yalain world check
--dats <install>` holds it to them); `when`, at least one window: `{ from, until }`, a dated one, each a UTC time
`YYYY-MM-DDTHH:MMZ` (seconds may follow), the end after the start and not included; or `{ days, from, until }`,
a weekly one, `days` from `mon`, `tue`, `wed`, `thu`, `fri`, `sat`, `sun` and the times of day `HH:MM`, UTC,
running into the next day when `until` is not after `from` (the same time: a whole day); or by the game's own
clock: `{ game = "day" }` and `{ game = "night" }`, while the part of the game's day is not night, or is, by
the world's calendar, and `{ game = "hours", from, until }`, each game day from one hour to another of a
24-hour clock of the game's day (`HH:MM`, into the next day when `until` is not after `from`); a world with no
calendar keeps these shut, and an effect such an event puts on lasts to its window's end; `on_players`, effects
(saved states) every player in the world holds while it is on, each put on at spellcraft 1 and running out as
the event ends, and given to a player who comes into the world while it is on (one already holding a running
record of the effect isn't given a second); `ended_by`, quests whose completion by any player ends it at once, for
everyone, for the rest of the window it is on in (the first to complete one holds what it stood for; it comes on again with
its next window). A weekly window's times may name seconds, `HH:MM:SS`. Times are UTC for every world, whoever plays it. An event
may have no window of its own where a death starts it, a `[[death_spawn]]` row's `event`. What an event
gates names it: a camp's or an object's `event`, a step's `requires = [{ event = "key" }]`; each must name an
event of the world. A world with no events gates nothing.

```toml
# <pack>/server/events.toml
[[event]]
key = "harvest-fair"
when = [{ days = ["sat", "sun"], from = "18:00", until = "02:00" }]
on_players = [0x6F001C71]
prov = { from = "authored", by = "you" }
```

**`[[concealing]]`**: what creatures make of the holder of a concealing effect. `effect` (the effect, one the install
holds), `class` (the creatures' class of behavior, a value of their `AI_AISuperClass`; left out, every creature) and
`regard`: `spares` (they come at the holder only once it hurts them) or `hates` (they come at it, even those that never
attack a player first). Where a player's effects give both for a creature, hate wins. One row per effect and class:
an effect for two classes has a row for each.

**`[[npc_table]]`**: what the world says of the creatures of a behavior table, by its `name` (the install's table,
their `AI_NPCTable`): `heals_kin` (true: a healer of the table heals its badly hurt kin as well as itself) and `skips`
(the attack skills, by number, its creatures never use though their templates hold them; a skipped basic missile never
makes one shoot). A row gives at least one of the two; rows of one table in several packs merge field by field, each
field keeping the provenance of the row it came from.

**`[[friend_table]]`**: what the world says of the creatures of a friend table, by its number (`table`, their
`AI_LoveTable`): `attacks_first` (false: they never attack a player first, only one that attacks them or that a
concealing effect makes hated) and `fights` (the friend tables, by number, whose creatures they take on: the nearest
within their perception, nearer than any player they would take on, while a player is in their landblock or one beside
it; they strike it as a pet is struck, and turn from it only to a player that hurts them). A row gives at least one of
the two. A creature whose template says it never attacks first never does, whatever its table.

**`[[creature]]`**: what the world says of the creatures of a `template`: its shooting rhythm, `shot_gap` (the gap
between its shots, times its shot's time scale) and `windup` (from the start of its shot until the missile leaves,
at the creatures' median time scale 1.296), in seconds above 0, the two together; `marks`, an effect (its saved state)
it puts on each player that comes within its perception, once each time the player comes in, whether it rests or
fights, with `mark_lines`, the line it says aloud as it does, naming the player: `{ race, line }`, one to a race (1
human, 2 Lugian, 4 Tumerok, 8 Drudge, 16 Empyrean; with no race, for any other), `line` a string reference `{ table,
string }`; `only_hated` (true: it takes on only a player a concealing effect makes it hate, not one that strikes
it nor one another creature near it fights, and gives up on one that no longer holds the effect); and
`players_kept_out` (true: players and their pets may not harm it, an attack or a skill on it refused), with
`kept_out_line`, the line a player's attack on it is told (a string reference `{ table, string }`); and `aligned_for`,
seconds above 0 that one of its creatures holds the kingdom its template names (its faction) from its first moment,
shown as its own: players of that kingdom may not harm it meanwhile, then it holds none and is told anew to the
clients that know it (a template that names no kingdom holds none). A row gives at least one of these. A shooter with no rhythm shoots with a gap of 1.63 and a windup of 0.55.

**`[[ai_class]]`**: what the world says of the creatures of an AI class, by its number (`class`, a value of their
`AI_AISuperClass`): `idle_every`, the mean gap in seconds (above 0) between the idle behaviors one plays at rest, the
gaps falling as chance spaces them; `notice_idle`, the chance (from 0 to 1) that one plays an idle as it notices a
player, going after the player once the idle is through; `special_term`, for one with no sub class (`AI_AISubClass`),
how much likelier than a generic monster it is to use a special: a number from -20 to 20 added to each special's
`[[special]]` weight on the logit scale. A row gives at least one of the three. A class with no `idle_every` idles every
450 s on average, one with no `notice_idle` never plays an idle as it notices a player, and one with no `special_term`
uses its specials as the generic monsters do.

**`[[special]]`**: how often creatures use a special as they attack, by its `skill` (the skill's number): `weight`, the
chance (from 0 to 1) that a generic monster (one with an `AI_AISubClass`) uses it at an attack with it at hand, which a
creature of another class moves by its class's `special_term`. At each attack every special a creature has at hand (in
range, off its bar and paid for in vigor) has its chance; none is used with the product of their misses, else one is
drawn by chance. A skill with no row has the weight 0.087.

**`[[defense]]`**: a device creatures come to attack while it stands, and what it leaves once it has stood long
enough (a device an item's use sets down). A creature of the `device` template, however it comes into the world (a
`[[death_spawn]]` an item's use names, a camp), fights nothing and keeps the row's attackers about it as a camp keeps
its creatures: `spawns`, at least one `{ template, weight }` of a creature's template, each weight above 0;
`population` of them at once (at least 1), each killed replaced `regen` seconds after its death (above 0; the
device's template's generator period when left out, else 30), each appearing `radius` meters from it (10 when left
out) in a direction picked at random and going at it at once, turning from it only to a player that hurts it. Once it
has stood `holds` seconds (above 0) it goes, with no fall and no corpse, and `then` stands where it stood for
`then_lasts` seconds (above 0; left out, a portal until the server stops, a creature until killed, an object until a
tally clears it): a portal leading where its template names, anyone's to use as a placed one is; a creature; or
another object, no one's. Killed first, it leaves nothing; what it made stays until killed. It says aloud of itself,
heard by everyone who sees it, its `says` lines (`{ at, line }`, a string reference said `at` seconds after it came,
0 as it comes, none after `holds`, in order of their times), its `hurt_line` once as its health first falls below
half, and its `held_line` as it holds. One row to a device. Nothing of this is kept across a restart. Players are
kept from harming a device by its template's `[[creature]]` row (`players_kept_out`), not by this one.

**`[[round]]`**: one creature at a time going round places in order, each death bringing the next stop's, such as a
guardian that moves on from shrine to shrine as it is killed. `key`; `stops`, at least two in the order the creature
goes round them, each `{ at, template, shadow, order, dominion }`: the `[[place]]` it stands at (`key`, or
`pack:key`), facing as the place does, the creature that stands there, and the creature it stands instead after a
killer of each kingdom, `shadow`, `order` and `dominion` (each left out, `template`); and `gap`, seconds above 0 from a death to
the next stop's creature (at once when left out). As the world starts the first stop's creature stands at its place,
made as a camp makes one but kept by no camp; outdoors, on the ground under the place. When it dies, whoever kills it,
the next stop's creature stands, the first's after the last. A creature taken from the world otherwise than by a death
stands again where it stood. Nothing of this is kept across a restart, and the round starts again at its first stop.

```toml
# <pack>/server/creatures.toml
[[concealing]]
effect = 0x6F001C46
class = 0x17
regard = "spares"
prov = { from = "authored", by = "you" }

[[npc_table]]
name = "NPCTable_RiverHealers"
heals_kin = true
prov = { from = "authored", by = "you" }

[[friend_table]]
table = 0x0E
attacks_first = false
prov = { from = "authored", by = "you" }

[[creature]]
template = 0x47002398
shot_gap = 2.37
windup = 0.79
prov = { from = "authored", by = "you" }

[[creature]]
template = 0x47002794
marks = 0x6F001F31
mark_lines = [{ race = 1, line = { table = 0x2500261D, string = 0xC9EA911E } }]
prov = { from = "authored", by = "you" }

[[creature]]
template = 0x47002C40
only_hated = true
prov = { from = "authored", by = "you" }

[[friend_table]]
table = 0x4B
fights = [0x16, 0x4C]
prov = { from = "authored", by = "you" }

[[creature]]
template = 0x4700163D
players_kept_out = true
kept_out_line = { table = 0x250025F5, string = 0x383D0528 }
prov = { from = "authored", by = "you" }

[[ai_class]]
class = 0x06
idle_every = 295
notice_idle = 0.06
prov = { from = "authored", by = "you" }

[[defense]]
device = 0x470029A1
holds = 180
spawns = [{ template = 0x47002D35, weight = 2 }, { template = 0x470021CD, weight = 1 }]
population = 4
radius = 15
then = 0x47001304
then_lasts = 300
says = [{ at = 0, line = { table = 0x250026BE, string = 0x8B69133E } }]
held_line = { table = 0x250026BE, string = 0xFF1D266D }
prov = { from = "authored", by = "you" }
```

A world with no rows of one of these kinds has the server's own of that kind (those of `creature-regard/` and
`creature-rhythm/`), and its server says so at start. A kind's rows are taken whole, never mixed with the server's.
A world whose `[[creature]]` rows give no `marks` has no creature mark a player, one whose rows give no
`only_hated` has none that takes on only the hated, and one whose rows give no `players_kept_out` has none players
may not harm; one whose `[[friend_table]]` rows give no `fights` has no creature fight another that is not a pet; its
server names such a field at start.

**`[[remove]]`**: `items` (or `item`), the items a pack takes away.

## What a row never holds

- the game's own text: names, descriptions, lines, journals (referenced by string id instead);
- bytes of the client's records, or values a compile reads from the install;
- names of players or characters, chat, or anything identifying a recording or the person who made
  it;
- anything from other projects' databases.
