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
| PROV-SHOULDER-PAVED-OPEN-MORTH-2015 | Paved shoulder width, open country, 1.5 m (secondary, R21) | MORTH_CIRCULAR | 2015 (day/month not read) | https://morth.nic.in/sites/default/files/circulars_document/Width%20of%20shoulder%20(Paved%20and%20Earthen)%20for%20two%20laning%20of%20National%20Highways.pdf | — | C | public web; not read | illustrative, unverified |
| PROV-SHOULDER-PAVED-OPEN-SP73-2018 | IRC:SP:73-2018, paved shoulder open country, 2.5 m (secondary, R21) | IRC_CODE | 2018 (day/month not read) | https://morth.nic.in/sites/default/files/circulars_document/Width%20of%20shoulder%20(Paved%20and%20Earthen)%20for%20two%20laning%20of%20National%20Highways.pdf | — | C | public web; not read | illustrative, unverified |
| PROV-PENDING-MIN-RADIUS | Minimum horizontal radius vs design speed (R22 lists conflicting values) | — | — | — | — | C | — | pending: not sourced; RC-DESIGN-SPEED-RADIUS DISABLED |
| PROV-PENDING-MAX-SUPERELEVATION | Maximum superelevation | — | — | — | — | C | — | pending: not sourced; RC-MAX-SUPERELEVATION DISABLED |
| PROV-PENDING-GRADIENT-TERRAIN | Gradient limits by terrain | — | — | — | — | C | — | pending: not sourced; RC-GRADIENT-TERRAIN DISABLED |
