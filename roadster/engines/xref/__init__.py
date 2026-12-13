"""Resolve cross-references against extracted captions and titles.

A claim whose ``attribute`` is ``cross_reference`` carries a reference phrase in its
``value_text`` (for example ``Table 5.3``, ``Drawing No. X-12``, ``Annexure 4``).
The engine resolves each reference against the targets present in the package
(tables by caption, drawings by number, sections by heading). An unresolved
target is recorded in Coverage because extracted captions alone cannot prove it is missing.
"""
