"""Results of milestone M18 (prompts/506 §4.3): the cross-encoding report at j_max = 1.

Results mode (about 14 min, 1.9 GB, one process; run through tools/run-capped):

    PYTHONPATH=src tools/run-capped python scripts/m18_results.py [--root R] [--skip-robust-pairs]

writes under <root>/results/j1/crosscheck/: robust-pairs.json, truncation.json, gate-table.json, tables.md (the five blocks between their
markers), growth.pdf, tradeoff.pdf, truncation.pdf.  `--skip-robust-pairs` keeps an existing robust-pairs.json (trial runs only, never
for step 18.5: the three files must come from one clean commit).  Provenance records the command line.

Embed mode (about 1 s):

    PYTHONPATH=src python scripts/m18_results.py [--root R] --embed docs/report-15-jmax1-cross-encoding.md --html docs/report-14-plaquette-explainer.html

only rewrites the marked blocks of the given Markdown files (`--embed`) and the data element of the given HTML files (`--html`); the result
files are neither recomputed nor rewritten.  Prints `embed FILE True|False` per file (True = the file changed).
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=None, help="project root holding results/ and compress/ (default: this checkout)")
    ap.add_argument("--skip-robust-pairs", action="store_true", help="keep an existing robust-pairs.json (trial runs only; 14 min otherwise)")
    ap.add_argument("--embed", nargs="+", action="extend", default=[], metavar="FILE", help="Markdown file(s): rewrite the five m18 blocks, nothing else")
    ap.add_argument("--html", nargs="+", action="extend", default=[], metavar="FILE", help="HTML file(s): rewrite the m18-data element, nothing else")
    args = sys.argv[1:] if argv is None else list(argv)
    a = ap.parse_args(args)
    from su2plaq.crosscheck import j1_report as R
    from su2plaq.crosscheck import report as R11

    root = pathlib.Path(a.root) if a.root else None
    command = "python scripts/m18_results.py" + "".join(f" {x}" for x in args)
    if a.embed or a.html:                                      # embed mode: the result files are NOT recomputed or rewritten
        for f in a.embed:
            print("embed", f, R.embed(f, root=root))
        for f in a.html:
            print("embed", f, R.embed_html(f, root=root))
        return
    out = R._root(root) / R.OUT_DIR
    git = R11.git_snapshot(root)           # once, before the first write (the first write would otherwise dirty the tree for the second)
    if not (a.skip_robust_pairs and (out / "robust-pairs.json").exists()):
        p = R.robust_pairs(root=root, command=command, git=git)
        print("robust-pairs.json", {e: (r["n_ok"], r["declined"]) for e, r in p["records"].items()})
    R.truncation_results(root=root, command=command, git=git)
    t = R.gate_table(root=root, command=command, git=git)
    for r in t["rows"]:
        print(f"gate-table.json: {r['encoding']:11s} {r['status'][:150]}")
    blocks = R.render(root=root)
    (out / "tables.md").write_text("\n\n".join(f"<!-- m18:begin {k} -->\n{v}\n<!-- m18:end {k} -->" for k, v in blocks.items()) + "\n")
    print("wrote", [str(f) for f in R.figures(root=root)], "and", out / "tables.md")


if __name__ == "__main__":
    main()
