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
| PROV-SHOULDER-PAVED-OPEN-MORTH-2015 | Paved shoulder width, open country, 1.5 m (secondary, R21) | MORTH_CIRCULAR | 2015 (day/month not read) | https://morth.nic.in/sites/default/files/circulars_document/Width%20of%20shoulder%20(Paved%20and%20Earthen)%20for%20two%20laning%20of%20National%20Highways.pdf | — | C | public web; primary fetch failed 2026-12-09 (see below) | illustrative, unverified |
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
