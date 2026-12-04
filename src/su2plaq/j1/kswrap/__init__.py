"""Wrap loop of the KS link basis at j_max = 1 (prompts/505; docs/METHODS.md 14.14).

A wrap is a circuit post . core . pre around the pinned spin-network core of M13, judged as a whole KS-link step on all 38 416 inner codes
by the composition verdict (`compose.evaluate_wrap`).  Own registry and own hash: nothing here edits `su2plaq.j1.wrap`, `su2plaq.j1.compress`
or the M16 KS-link files.  Steps 17.0-17.2 of prompts/505 section 5: `compose.py` is implemented, the other modules are stubs
(`NotImplementedError`) until their step."""
