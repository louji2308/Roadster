# Registry sources

Status (2026-12-08, `ecb2570`): no primary-sourced provision is recorded in this file. All four rule cards in `registry/rulecards/` carry provenance C: `RC-SHOULDER-WIDTH` is ADVISORY_ONLY, and the other three are DISABLED. The table below is the P2/L2B snapshot; its rows were not re-checked.

Every provision/rule card must
record the source URL, retrieval date, page/section, authority, edition, applicability window,
provenance grade and licence status before it can be evaluated. Secondary-only values are
Advisory. Licensed IRC text and expert sign-off remain human gates.

P2 / L2B status: no primary text was browsed. The two shoulder-width provisions below carry
secondary values quoted in docs/Idea.md §F4 (reference list R20, R21). They are provenance C,
illustrative, and used only to demonstrate the resolver's AUTHORITY_CONFLICT path. Day and
month of issue are not read. Cards marked pending stay DISABLED until a primary source is recorded.

Assumed authority rank (roadster/registry/resolver.py): STATUTE > MORTH_CIRCULAR > NHAI_CIRCULAR
> IRC_CODE > PROJECT_SCHEDULE. Idea §6.3 names the levels without ranking them. Confirm before any
Critical or Major finding relies on it.

| ID | Document / provision | Authority | Edition/date | URL | Page | Provenance | Licence / access | Status |
|---|---|---|---|---|---:|---|---|---|
| PROV-SHOULDER-PAVED-OPEN-SP73-2018 | IRC:SP:73-2018, paved shoulder open country, 2.5 m (secondary, R21) | IRC_CODE | 2018 (day/month not read) | https://morth.nic.in/sites/default/files/circulars_document/Width%20of%20shoulder%20(Paved%20and%20Earthen)%20for%20two%20laning%20of%20National%20Highways.pdf | — | C | public web; primary fetch failed 2026-12-09 (see below) | illustrative, unverified |
| PROV-PENDING-MIN-RADIUS | Minimum horizontal radius vs design speed (R22 lists conflicting values) | — | — | — | — | C | — | pending: not sourced (websearch HTTP 402, 2026-12-09); RC-DESIGN-SPEED-RADIUS DISABLED |
| PROV-PENDING-MAX-SUPERELEVATION | Maximum superelevation | — | — | — | — | C | — | pending: not sourced (websearch HTTP 402, 2026-12-09); RC-MAX-SUPERELEVATION DISABLED |
| PROV-PENDING-GRADIENT-TERRAIN | Gradient limits by terrain | — | — | — | — | C | — | pending: not sourced (websearch HTTP 402, 2026-12-09); RC-GRADIENT-TERRAIN DISABLED |

## P3-05 sourcing attempt (2026-12-09)

The brief gave 2026-12-08; the system clock on the retrieval run read 2026-12-09, so 2026-12-09 is recorded.
Value read from document: none. No page number was read for any card.

| Card | Source attempted | Result | Provenance now |
|---|---|---|---|
| RC-SHOULDER-WIDTH | MoRTH letter "Width of shoulder (Paved and Earthen) for two laning of National Highways" (URL in the table above). Attempts: webfetch (text), webfetch (markdown), one direct download. | FAILED. Every attempt returned the MoRTH site HTML shell (title "Ministry of Road Transport & Highways, Government Of India", 40,934 bytes), not the PDF. No page was read. | C, ADVISORY_ONLY |
| RC-DESIGN-SPEED-RADIUS | One websearch (IRC / MoRTH minimum radius vs design speed). | not sourced: websearch returned HTTP 402 (search service unavailable). No primary source reached. | C, DISABLED |
| RC-MAX-SUPERELEVATION | One websearch (IRC maximum superelevation). | not sourced: websearch returned HTTP 402. No primary source reached. | C, DISABLED |
| RC-GRADIENT-TERRAIN | One websearch (MoRTH maximum gradient by terrain). | not sourced: websearch returned HTTP 402. No primary source reached. | C, DISABLED |

## P3-06 shoulder-width provisions (2026-12-09)

- PROV-SHOULDER-PAVED-OPEN-MORTH-2015: edition "2015" and the 1.5 m value are from the secondary reference only. Effective windows and applicability window are null because the source text was not read. Provenance C, page null.
- PROV-SHOULDER-PAVED-OPEN-SP73-2018: edition "IRC:SP:73-2018" and the 2.5 m value are from the secondary reference only. Windows null. Provenance C, page null.
- Timeline outcome: `tests/registry/test_edition_timeline.py` uses synthetic windows, not registry values, to check the rule. When two provisions disagree and the bid date is inside both windows, the result is AUTHORITY_CONFLICT. When only one window contains the bid date, that provision governs. The shipped records carry no windows, so both always apply and the shipped result is AUTHORITY_CONFLICT for any bid date.
- Authority rank in `roadster/registry/resolver.py` is still the assumed order and is not confirmed.

## P3-06 primary source located (10 Dec 2026)

- **Shoulder width (RC-SHOULDER-WIDTH): primary MoRTH letter found.** Title: 'Width of shoulder (Paved and Earthen) for two laning of National Highways'. Issued by MoRTH S&R(P&B), dated 17 July 2020, reference RW/NH-33044/22/2020-S&R(P&B). Section 5: open country with isolated built-up area: paved 1.5 m, earthen 1.0 m, total 2.5 m on either side, for plain and rolling terrain. The letter states it supersedes the IRC:SP:73-2018 widths for this purpose (section 2 to 5).
- Source used: Internet Archive copy of the official MoRTH URL (capture 12 Apr 2024). The official URL returns a blank page to a browser. SHA-256 77b9a8a447b048101f211c792e87612742ef51f376e95f6673dd6550841b63a3, 196,904 bytes, 3 pages, saved as data/public/r21_morth_shoulder_width_letter.pdf (git-ignored).
- Not yet recorded as a provision: the registry still holds the two secondary shoulder rows. Adding this letter as the primary provision, and its provenance grade, is an owner decision (TODO P3-06).
- Radius (302.11 compendium), superelevation and gradient: no archived copy found (Wayback has no capture of the compendium URL under morth.gov.in or morth.nic.in; web search unavailable, HTTP 402). IRC:SP:73 and IRC:73 are copyrighted, and the registry says licensed IRC text is a human gate.

## P3-05 / P3-13 primary sources located (11 Dec 2026)

Files are in data/public/ (git-ignored) with checksums in data/public/MANIFEST.csv. The user downloaded them from the official MoRTH and IRC sites.

| Card | Source | Page | Value read | Edition / date |
|---|---|---|---|---|
| RC-DESIGN-SPEED-RADIUS | MoRTH D.O. letter PL-30(68)/82, ref. 302.11, 'Geometric design standards for National Highways (rural sections) proposed under the World Bank aid' (radius-morth-302-11.pdf, SHA-256 7589ad08...) | p.2, item 8 | Ruling / minimum radius (m): flat 360 / 230; rolling 230 / 155; mountainous non-snowbound 80 / 50; mountainous snowbound 90 / 60 | 26 Jul 1984 |
| RC-DESIGN-SPEED-RADIUS | IRC:SP:73-2018 (irc-sp-73-2018.pdf, SHA-256 04f8d991...) | p.26, Table 2.5 | Minimum radius (m): plain and rolling desirable 400, absolute 250; mountainous and steep desirable 150, absolute 75 | 2018 |
| RC-MAX-SUPERELEVATION | 302.11 (1984) | p.2, item 8 | Maximum superelevation: plain and rolling 7%; hilly snowbound 7%; hilly non-snowbound 10% | 1984 |
| RC-MAX-SUPERELEVATION | IRC:SP:73-2018 | p.26, section 2.9.3 | 7% if radius is less than the desirable minimum; 5% if radius is above the desirable minimum and in specified sections | 2018 |
| RC-GRADIENT-TERRAIN | IRC:SP:73-2018 | p.28, Table 2.7 | Ruling / limiting gradient: plain and rolling 2.5% / 3.3%; mountainous 5.0% / 6.0%; steep 6.0% / 7.0% | 2018 |
| RC-GRADIENT-TERRAIN | 302.11 (1984) | p.2 | No gradient row found in the table read | 1984 |
| RC-SHOULDER-WIDTH | MoRTH letter RW/NH-33044/22/2020-S&R(P&B), 17 Jul 2020 (see section above) | p.2 and item 5 | Open country: paved 1.5 m, earthen 1.0 m, total 2.5 m | 2020 |

Conflicts the product must show (not resolved here):
- Radius: the 1984 table gives 230 m for rolling terrain; the 2018 standard gives 400 m desirable and 250 m absolute. Both are official, so the edition timeline (P3-16) must decide which applies to a given bid date.
- Superelevation: the 1984 limit is 10% for hilly non-snowbound terrain; the 2018 standard gives 7% and 5% by radius. Terrain classes differ between the two.
- Shoulder: the 2020 letter (2.5 m total) supersedes the 2018 standard (4.0 m total, open country). The 1984 table lists different shoulder widths again.

Licence (owner decision): IRC:SP:73-2018 is an IRC publication. The copy is stored locally only, is not in git, and is not in the archive. The registry rule says licensed IRC text needs human approval before use. Only the values and page references above are recorded.

Provenance: the values are primary text, but the provenance grade (D-06) is not set here. Proposed: A for the 2020 MoRTH letter and the 1984 MoRTH letter; B for IRC:SP:73-2018 (a standard, not a circular). Owner approval needed before any Critical or Major finding relies on them (P3-05).

## Downloads of 11 Dec 2026 (second batch): shoulder edition and DPR inputs

Files in data/public/ (git-ignored), checksums in MANIFEST.csv rows r24 to r28.

### Shoulder width: newer circular found (supersedes the 2020 letter for new bids)
- MoRTH circular, EFile RW/NH-33044/22/2020-S&R(P&B), dated 4 June 2024 (shoulder-morth-2024-circular.pdf, SHA-256 c853e620...). Three pages; read from the page images.
- Its reference list: the 17 July 2020 letter; circular of 6 Feb 2023 (EFile RW/NH-33044/10/2021); IRC:73-2023 (as the basis for the 2 lane values quoted in para 2).
- Para 6: applies to new projects for which bids are received 60 days after the date of issue (so for bids from about early August 2024). Para 7: supersedes earlier Ministry guidelines and IRC 73-2023 for this purpose.
- Annexure, plain and rolling terrain (2/4/6/8 lane), width in metres per side (paved / earthen / total):
  - open country with isolated built-up area: 1.5 / 1.0 / 2.5 (extra earthen 1.0 for barriers and signs, not counted)
  - built-up area: 2.5 / - / 2.5 (includes 0.5 shyness)
  - approaches to grade-separated structures with full-height RS wall: 2.5 / - / 2.5
  - approaches to bridges and RoB with free slope: 1.5 / 1.0 / 2.5
- Annexure, mountainous and steep terrain (hilly area), hill side / valley side:
  - open country: hill 1.0 / - / 1.0; valley 1.0 / 0.5 / 1.5 (extra earthen 1.0)
  - built-up: 1.0 / - / 1.0 both sides (includes 0.5 shyness)
  - approaches with RS wall: 1.0 / - / 1.0 both sides
  - approaches with free slope: hill 1.0 / - / 1.0; valley 1.0 / 0.5 / 1.5 (extra earthen 1.0)
- Note 2: a change in paved shoulder width is tapered at 1:15.
- Para 4 and 5: culvert clear width and bridge deck width equal the roadway width (carriageway + paved + earthen shoulders + median).

Shoulder timeline now (primary sources):
1. IRC:SP:73-2018, open country: 2.5 paved + 1.5 earthen = 4.0 total. (superseded for new bids by item 2)
2. MoRTH letter, 17 Jul 2020: open country 1.5 + 1.0 = 2.5 total.
3. MoRTH circular, 4 Jun 2024: open country 1.5 + 1.0 = 2.5 total, with hilly-terrain and structure approach values. Applies to bids from about early Aug 2024.
Correction to the earlier note: the 2020 letter is no longer the latest. The registry should carry the 2024 circular as the current primary source for shoulder width, with the 2020 letter and IRC:SP:73-2018 as earlier editions (P3-06, P3-16).

### DPR RFP circular, 29 Sep 2025 (dpr-rfp-morth-2025-circular.pdf, 422 pages)
- MoRTH circular RW/NH-33044/29/2021-S&R(P&B), revised RFP for appointing consultants for a DPR. It sets a DPR content list, not numeric design rules.
- Pages 139 to 151 and 190 name the items a DPR must carry: shoulder surfacing type and width every 500 m, design speed of the existing road, gradients and lengths of slopes, camber and superelevation conditions. The circular gives no numeric values for superelevation, gradient or shoulder width; it refers to the standards.
- Use: a checklist for what the DPR must show (coverage of the DPR-stage checks), not a rule source.

### Project schedules (public NHAI tender schedules; P3-22)
- schedules-nh17-kerala-six-lane.pdf: Schedule A to D, six-laning of NH-17 (New NH-66), Thaliparambha to Muzhapkillangad, Kerala, hybrid annuity mode. Design chainage from km 134+650 to km 164+958; total design length 29.948 km. 68 pages.
- schedules-nh206-package1.pdf: technical schedules, Package 1, four-laning of NH-206, km 12+310 to km 66+540 (design km 65+195); total length 54,230 m in a stated table. 60 pages.
- schedules-two-four-lane-shoulder.pdf: technical schedules for a two/four-lane project with paved shoulders; Package I total 4,090 m and Package II 6,460 m. 123 pages.
These give project limits and structure lists, which P3-22 needs. None of the downloads matched the sample's file names or the sample identifiers in their text (checked by count, never shown).

### Circular 302.6 (24 Dec 1977)
- Camber by surface type and rainfall (page 1). Not one of the four rule cards; kept for a future camber rule.

## Provisions loaded in the registry (11 Dec 2026, D-38, D-39)

| ID | Document / provision | Authority | Edition/date | URL | Page | Provenance | Licence / access | Status |
|---|---|---|---|---|---:|---|---|---|
| PROV-SHOULDER-OPEN-MORTH-2024 | Paved shoulder, open country, 1.5 m (MoRTH circular 4 Jun 2024, Annexure) | MORTH_CIRCULAR | 2024-06-04, effective from 2024-08-03 | https://morth.nic.in/sites/default/files/circulars_document/NH-Circular-Width-of-Shoulder-for-NH_0001.pdf | 3 | A | public government circular; local copy git-ignored | current for new bids; card ADVISORY_ONLY until owner approves activation |
| PROV-SHOULDER-OPEN-MORTH-2020 | Paved shoulder, open country, 1.5 m (MoRTH letter 17 Jul 2020, para 5) | MORTH_CIRCULAR | 2020-07-17, effective to 2024-08-02 | https://web.archive.org/web/20240412154534/https://morth.nic.in/sites/default/files/circulars_document/Width%20of%20shoulder%20(Paved%20and%20Earthen)%20for%20two%20laning%20of%20National%20Highways.pdf | 2 | A | public government letter; archive copy | earlier edition |

**Follow-up (11 Dec):** the two provisions above are loaded but not yet linked to RC-SHOULDER-WIDTH. The card still points at the 2015 and 2018 pair, because tests/registry/test_compliance_engine.py uses that pair as its shoulder authority-conflict example (5 known-answer tests). Move the card to PROV-SHOULDER-OPEN-MORTH-2024 and PROV-SHOULDER-OPEN-MORTH-2020 only after those tests are rewritten on inline inputs (AGENTS 2.3). Grade A on the card follows then.

| PROV-RADIUS-MORTH-1984-FLAT | Minimum radius, flat terrain, 230 m (MoRTH 302.11, item 8) | MORTH_CIRCULAR | 1984-07-26 | https://morth.nic.in/comprehensive_compendium_circulars (index; copy supplied by owner) | 2 | A | owner copy, git-ignored | DISABLED card |
| PROV-RADIUS-MORTH-1984-ROLLING | Minimum radius, rolling terrain, 155 m (MoRTH 302.11) | MORTH_CIRCULAR | 1984-07-26 | as above | 2 | A | as above | DISABLED card |
| PROV-RADIUS-MORTH-1984-MOUNTAINOUS | Minimum radius, mountainous, not snowbound, 50 m (MoRTH 302.11) | MORTH_CIRCULAR | 1984-07-26 | as above | 2 | A | as above | DISABLED card |
| PROV-RADIUS-MORTH-1984-MOUNTAINOUS-SNOWBOUND | Minimum radius, mountainous, snowbound, 60 m (MoRTH 302.11) | MORTH_CIRCULAR | 1984-07-26 | as above | 2 | A | as above | DISABLED card |
| PROV-RADIUS-IRC-SP73-2018-PLAIN-ROLLING | Absolute minimum radius, plain and rolling, 250 m (IRC:SP:73-2018 Table 2.5) | IRC_CODE | 2018 | https://www.irc.gov.in | 26 | B | owner copy, git-ignored | DISABLED card |
| PROV-RADIUS-IRC-SP73-2018-MOUNTAINOUS-STEEP | Absolute minimum radius, mountainous and steep, 75 m (IRC:SP:73-2018 Table 2.5) | IRC_CODE | 2018 | https://www.irc.gov.in | 26 | B | owner copy, git-ignored | DISABLED card |

**Radius edition (PLAN D-44, 11 Dec 2026):** IRC:SP:73-2018 governs minimum radius for bids after its issue; MoRTH 302.11 (1984) is the earlier edition, ending 31 Dec 2017. The 2018 issue month is not printed on the cover, so 1 Jan 2018 is a placeholder. The 2018 classes (plain and rolling; mountainous and steep) are the classes the product uses. IRC:73-2023 was not used (paid or not available here).

**Gradient and superelevation (PLAN D-44, 11 Dec 2026):** IRC:SP:73-2018 Table 2.7 (PDF page 28): limiting gradient plain and rolling 3.3%, mountainous 6.0%, steep 7.0%. Section 2.9.3 (PDF page 26): superelevation 7% if the radius is below the desirable minimum, 5% if above it and in the sections specified. Provenance B. Cards stay DISABLED.

| PROV-GRADIENT-IRC-SP73-2018-PLAIN-ROLLING | Limiting gradient, plain and rolling, 3.3% (IRC:SP:73-2018 Table 2.7) | IRC_CODE | 2018 | https://www.irc.gov.in | 28 | B | owner copy, git-ignored | DISABLED card |
| PROV-GRADIENT-IRC-SP73-2018-MOUNTAINOUS | Limiting gradient, mountainous, 6.0% (IRC:SP:73-2018 Table 2.7) | IRC_CODE | 2018 | https://www.irc.gov.in | 28 | B | owner copy, git-ignored | DISABLED card |
| PROV-GRADIENT-IRC-SP73-2018-STEEP | Limiting gradient, steep, 7.0% (IRC:SP:73-2018 Table 2.7) | IRC_CODE | 2018 | https://www.irc.gov.in | 28 | B | owner copy, git-ignored | DISABLED card |
| PROV-SUPERELEVATION-IRC-SP73-2018-BELOW-DESIRABLE | Maximum superelevation 7%, radius below desirable minimum (IRC:SP:73-2018 section 2.9.3) | IRC_CODE | 2018 | https://www.irc.gov.in | 26 | B | owner copy, git-ignored | DISABLED card |
| PROV-SUPERELEVATION-IRC-SP73-2018-ABOVE-DESIRABLE | Maximum superelevation 5%, radius above desirable minimum (IRC:SP:73-2018 section 2.9.3) | IRC_CODE | 2018 | https://www.irc.gov.in | 26 | B | owner copy, git-ignored | DISABLED card |
