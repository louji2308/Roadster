"""Cross-reference graph: dangling and wrong-target references become candidates.

A claim whose ``attribute`` is ``cross_reference`` carries a reference phrase in its
``value_text`` (for example ``Table 5.3``, ``Drawing No. X-12``, ``Annexure 4``).
The engine resolves each reference against the targets present in the package
(tables by caption, drawings by number, sections by heading). An unresolvable
reference is a dangling reference and is reported with the unresolved target in
its reason code. A reference that resolves is left alone (hard negative).
"""