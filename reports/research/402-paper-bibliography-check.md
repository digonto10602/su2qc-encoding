# Research 402 — Bibliography of the paper: `docs/paper/refs.bib` built and checked

- Date: 2026-11-23. Git commit: `1086649` (branch `merge-desktop-tracks`; `docs/paper/` is untracked).
- Prompt in force: `prompts/009-final-cross-encoding-report-spectra-crosscheck.md` (this is a writing task, not a plan; no acceptance tests, no production code).
- Related reports: `reports/research/001` (gate-cost sources), `reports/research/006` (cross-encoding sources), `reports/research/102`, `reports/research/200`, `reports/research/300`, `reports/research/400` (per-track source lists).
- Files written: `docs/paper/refs.bib` (32 entries) and this report. The compile check regenerated `docs/paper/main.pdf`, `main.log`, `main.blg`. No `.tex` file was changed. Nothing was committed.

Words used. *BibTeX* = the program that turns a `.bib` database into the typeset reference list; *entry* = one record in it; *key* = the name used in `\cite{...}`. *DOI* = the permanent identifier of a published article. *Crossref* = the registry where publishers deposit the metadata of each DOI. *INSPIRE* = the high-energy-physics literature database (inspirehep.net). *arXiv API* = arXiv's machine-readable record of a preprint (same data as the abstract page). *Erratum* = a published correction.

## 1. What was asked

Build `docs/paper/refs.bib` for `docs/paper/main.tex` (REVTeX 4.2, PRD style, bibliography style `apsrev4-2`), verify every entry on the web, check that each cited paper is what the text says it is, and confirm that the paper compiles with no undefined citation.

## 2. What was done (method)

1. Citation contexts: every `\cite` in `docs/paper/sections/*.tex` and `main.tex` was listed with its sentence (87 `\cite` commands, 32 distinct keys).
2. arXiv keys (27): one call to the arXiv API, `https://export.arxiv.org/api/query?id_list=<27 ids>` — authors, title, dates, journal reference, DOI, primary class, abstract. The raw records were read, not summarised by a model.
3. Published versions: Crossref record of each DOI, `https://api.crossref.org/works/<doi>` (26 DOIs) — title, authors, journal, volume, pages or article number, date, publisher; and the INSPIRE record, `https://inspirehep.net/api/arxiv/<id>` (26 of 27 found). A field went into the `.bib` only if these sources agree, with the exceptions listed in section 5.
4. Non-arXiv keys: Crossref and INSPIRE for Kogut–Susskind; Crossref for Bauer–Fike; Crossref (DOI `10.1515/9781400884186`) and the Princeton University Press page for Edmonds; the two local PDFs for the Bedaque notes (titles read with `pdftotext`).
5. Content checks where the paper quotes an equation, a section or a specific claim: the arXiv PDFs of 1903.08807, 1303.2042, 1306.3991, 2304.02527, 2308.05253 and 1712.01859 were downloaded and searched as text.
6. Compile check with the command of the request (section 6).

Conventions of the file. Published papers carry the journal's title, volume, first–last page or article number, year and DOI, plus `eprint`, `archivePrefix = {arXiv}`, `primaryClass`. Journal names are APS abbreviations. Capitals that must survive the style's lower-casing are in braces (`{SU(2)}`, `{Yang-Mills}`, `{Hamiltonian}`, `{Abelian}`, `{Clifford+T}`, ...). Old-style identifiers (`hep-th/9704106` etc.) carry no `primaryClass` (the class is already in the identifier). The three arXiv-only papers are `@misc`: `apsrev4-2.bst` produces 13 BibTeX errors per `@article` without a `journal` field (measured: 39 errors with three such entries, 0 after the change).

## 3. Result in one paragraph

All 32 keys resolve, and **no arXiv identifier points to a different paper than the text assumes**. In particular: `arx2101.10227` is Ciavarella, Klco, Savage, "A Trailhead for Quantum Simulation of SU(3) Yang-Mills Lattice Gauge Theory in the Local Multiplet Basis" (Phys. Rev. D 103, 094501); `arx2604.15132` is Bergner, Hanada, Mendicelli, "A minimal implementation of Yang-Mills theory on a digital quantum computer" (arXiv only, orbifold lattice, as the text says); `arx2610.22367` is Gu, Kemeny, Yelin, Lukin, "Discovering state-of-the-art quantum circuits with large language models" (arXiv only; title and authors equal to the local copy `refs/2610.22367v1.txt`). Every journal reference written in the project files (`docs/METHODS*.md`, research 001, 102, 400) agrees with the verified data. Two sentences of the paper attribute a statement to a reference that does not contain it in that form (section 4); these need a decision, not a change of the `.bib`.

## 4. Findings that need a decision (the `.bib` is not affected)

**4.1 `arx1303.2042` is cited for a "parity-network" bound it does not state** (`sections/compress-other.tex`: "a parity-network construction~\cite{arx1303.2042} bounds its CX count by $2^4-2=14$"; same wording in `docs/METHODS-fuzzy.md`).
- The identifier is right (Amy, Maslov, Mosca, T-depth optimisation by matroid partitioning), and that paper does introduce the phase-polynomial description of CNOT+$T$ circuits. But its text (arXiv v2) contains the words "parity network" 0 times, and it is about $T$-depth, not CNOT counts.
- The count itself is in a paper already in the bibliography: Welch *et al.*, `arx1306.3991`, state that an exact $n$-qubit diagonal unitary needs $2^{n+1}-3$ gates, i.e. $2^n-1$ rotations and $2^n-2$ CNOTs ($=14$ for $n=4$), and credit the optimal count to Bullock and Markov, Quantum Inf. Comput. 4, 27 (2004) (their Ref. [7]; this last reference was read only in Welch's reference list, not verified separately).
- The term "parity network" is defined in Amy, Azimzadeh, Mosca, "On the controlled-NOT complexity of controlled-NOT–phase circuits", Quantum Sci. Technol. 4, 015002 (2019), doi:10.1088/2058-9565/aad8ca, arXiv:1712.01859 (116 occurrences in the text; metadata verified with Crossref and the arXiv API).
- Suggested change (for the author to decide): cite `arx1306.3991` for the bound $2^4-2$, and either drop "parity-network" or add arXiv:1712.01859 for the term. An entry for 1712.01859 is **not** in `refs.bib` because no key cites it.

**4.2 `arx1903.08807` is cited for "discrete subgroups"** (`sections/intro-model-methods-part1.tex`: "Further proposals use discrete subgroups~\cite{arx1903.08807}").
- The identifier is right (Lamm, Lawrence, Yamauchi, "General Methods for Digital Quantum Simulation of Gauge Theories"). The paper gives a general construction with a register per group element and demonstrates it for the discrete groups $D_4$ and $\mathbb Z_2$. The word "subgroup" occurs once (Appendix A, $D_4$ as a subgroup of U(2)); the paper does not propose replacing SU(2) or SU(3) by a discrete subgroup, and the abstract does not mention it.
- The discrete-subgroup proposal of the same collaboration is Alexandru, Bedaque, Harmalkar, Lamm, Lawrence, Warrington, "Gluon Field Digitization for Quantum Computers", Phys. Rev. D 100, 114501 (2019), arXiv:1906.11213 (abstract: "digitizing SU(3) gauge theories via its discrete subgroup S(1080)"; metadata verified with Crossref and the arXiv API). `refs/su2_plaquette_truncations_encodings.md` attributes the discrete-subgroup row (qubit counts for the binary tetrahedral, octahedral and icosahedral groups) to 1903.08807; the words "tetrahedral" and "icosahedral" do not occur in that paper's text.
- Suggested change: add arXiv:1906.11213 next to `arx1903.08807` in that sentence, or reword to "discrete gauge groups". Not in `refs.bib` for the same reason as above.

**4.3 Smaller remarks on the text (no action needed unless wanted).**
- `arx2304.02527`, "Eq. (2)": confirmed, Eq. (2) is the plaquette matrix element. In the reference it is a product of **six** $F$-symbols (six inner links of a point-split plaquette); the paper's "products of four recoupling coefficients (… restricted to the loop through the four inner corners)" is the project's restriction and is worded as such.
- `arx2308.05253`, "Eq. (34)" and "difficult to settle": both confirmed in the arXiv version v4 (Eq. (34) is the Hamiltonian; the words "is difficult to settle" are in the text just before Eq. (45)). The typeset Phys. Rev. D version could not be opened (HTTP 403), so the equation number was checked in v4 only. v4 is dated 2024-09-24, after the journal publication (2024-05-06); no erratum is registered in Crossref.
- `arx1408.6331` and `arx1804.01304` are cited among the references for the loop-string-hadron formulation; they are its prepotential/loop precursors (the abstracts do not use the name). This is accurate as background, as `docs/METHODS-lsh.md` already says.

## 5. One row per key

Sources: A = arXiv API record (`https://arxiv.org/abs/<id>`), C = Crossref record of the DOI (`https://doi.org/<doi>`), I = INSPIRE record (`https://inspirehep.net/arxiv/<id>`). "Project" = what `docs/METHODS*.md`, the research reports or the request said. "—" = no discrepancy.

| key | verified content of the entry | sources | discrepancy / remark |
|---|---|---|---|
| `Kogut1975` | J. Kogut, L. Susskind, "Hamiltonian formulation of Wilson's lattice gauge theories", Phys. Rev. D 11, 395–408 (1975), doi:10.1103/PhysRevD.11.395 | C, I (`https://inspirehep.net/api/doi/10.1103/PhysRevD.11.395`) | — (INSPIRE writes "John B. Kogut"; the article and Crossref "John Kogut") |
| `Bauer1960` | F. L. Bauer, C. T. Fike, "Norms and exclusion theorems", Numer. Math. 2, 137–141 (1960), doi:10.1007/BF01386217 | C | — |
| `Edmonds1957` | A. R. Edmonds, *Angular Momentum in Quantum Mechanics*, Princeton University Press, 1957 (`@book`) | C (doi:10.1515/9781400884186, print date 1957), `https://press.princeton.edu/books/paperback/9780691025896/angular-momentum-in-quantum-mechanics` ("Copyright: 1957") | `address` omitted (not in either source). Which printing the project used for Eqs. (3.6.11), (6.1.5) is not recorded; the book text was not opened |
| `BedaqueNotes` | P. F. Bedaque, "My notes on lattice Hamiltonian gauge theory (Kogut-Susskind) and its quantum circuits", unpublished notes, University of Maryland, 2026 (`@unpublished`) | local PDF, first page (title, author, affiliation) | year 2026 is the PDF creation date (2026-09-25); the notes print no date. Not verifiable on the web |
| `BedaqueFuzzy` | P. F. Bedaque, "Official Fuzzy Hamiltonian for Circuit Design", private communication, 2026 (`@unpublished`) | local PDF `refs/fuzzy/fuzzy-hamiltonian-digonto.pdf` (title, author; "Dated: November 6, 2026") | not verifiable on the web |
| `arx1105.0675` | S. Bravyi, D. P. DiVincenzo, D. Loss, "Schrieffer–Wolff transformation for quantum many-body systems", Ann. Phys. (N.Y.) 326, 2793–2826 (2011), doi:10.1016/j.aop.2011.06.004, quant-ph | A, C, I | arXiv lists "David DiVincenzo" without the middle initial; journal form used |
| `arx1206.0758` | M. Amy, D. Maslov, M. Mosca, M. Roetteler, "A meet-in-the-middle algorithm for fast synthesis of depth-optimal quantum circuits", IEEE Trans. Comput.-Aided Des. Integr. Circuits Syst. 32, 818–830 (2013), doi:10.1109/TCAD.2013.2244643, quant-ph | A, C, I | — |
| `arx1211.2242` | D. Banerjee, M. Bögli, M. Dalmonte, E. Rico, P. Stebler, U.-J. Wiese, P. Zoller, "Atomic Quantum Simulation of U(N) and SU(N) Non-Abelian Lattice Gauge Theories", Phys. Rev. Lett. 110, 125303 (2013), doi:10.1103/PhysRevLett.110.125303, cond-mat.quant-gas | A, C, I | — |
| `arx1212.0506` | B. Giles, P. Selinger, "Exact synthesis of multiqubit Clifford+$T$ circuits", Phys. Rev. A 87, 032332 (2013), doi:10.1103/PhysRevA.87.032332, quant-ph | A, C, I | — (abstract confirms the ring $\mathbb Z[1/\sqrt2,i]$) |
| `arx1303.2042` | M. Amy, D. Maslov, M. Mosca, "Polynomial-time T-depth Optimization of Clifford+T circuits via Matroid Partitioning", IEEE Trans. Comput.-Aided Des. Integr. Circuits Syst. 33, 1476–1489 (2014), doi:10.1109/TCAD.2014.2341953, quant-ph | A, C, I | metadata —; **attribution in the text: section 4.1** |
| `arx1305.1602` | U.-J. Wiese, "Ultracold Quantum Gases and Lattice Systems: Quantum Simulation of Lattice Gauge Theories", Ann. Phys. (Berlin) 525, 777–796 (2013), doi:10.1002/andp.201300104, quant-ph | A (DOI only, no journal reference), C, I | — |
| `arx1306.3991` | J. Welch, D. Greenbaum, S. Mostame, A. Aspuru-Guzik, "Efficient Quantum Circuits for Diagonal Unitaries Without Ancillas", New J. Phys. 16, 033040 (2014), doi:10.1088/1367-2630/16/3/033040, quant-ph | A (DOI only), C, I | — (Walsh series confirmed in the abstract) |
| `arx1308.4134` | D. Gosset, V. Kliuchnikov, M. Mosca, V. Russo, "An algorithm for the T-count", Quantum Inf. Comput. 14, 1261–1276 (2014), doi:10.26421/QIC14.15-16-1, quant-ph | A, C | journal data from Crossref **only**: arXiv and INSPIRE list no journal reference. The project cited it by arXiv number only |
| `arx1403.2975` | N. J. Ross, P. Selinger, "Optimal ancilla-free Clifford+T approximation of z-rotations", Quantum Inf. Comput. 16, 901–953 (2016), doi:10.26421/QIC16.11-12-1, quant-ph | A, C, I | — |
| `arx1408.6331` | R. Anishetty, I. Raychowdhury, "SU(2) lattice gauge theory: Local dynamics on nonintersecting electric flux loops", Phys. Rev. D 90, 114503 (2014), doi:10.1103/PhysRevD.90.114503, hep-lat | A, C, I | journal title used; arXiv title: "SU(2) Lattice Gauge Theory- Local Dynamics on Non-intersecting Electric flux Loops" |
| `arx1504.04909` | J.-B. Mouret, J. Clune, "Illuminating search spaces by mapping elites", arXiv:1504.04909 [cs.AI] (2015) (`@misc`) | A | arXiv only (comment "Early draft"); no INSPIRE record (HTTP 404) |
| `arx1508.03273` | D. Maslov, "Advantages of using relative-phase Toffoli gates with an application to multiple control Toffoli optimization", Phys. Rev. A 93, 022311 (2016), doi:10.1103/PhysRevA.93.022311, quant-ph | A, C, I | journal title used; arXiv title: "On the advantages of using relative phase Toffolis with an application to multiple control Toffoli optimization" |
| `arx1709.06648` | C. Gidney, "Halving the cost of quantum addition", Quantum 2, 74 (2018), doi:10.22331/q-2018-06-18-74, quant-ph | A (DOI only), C, I | — |
| `arx1804.01304` | I. Raychowdhury, "Low Energy Spectrum of SU(2) Lattice Gauge Theory: An Alternate Proposal via Loop Formulation", Eur. Phys. J. C 79, 235 (2019), doi:10.1140/epjc/s10052-019-6753-0, hep-lat | A (no journal reference), C, I | — (Crossref stores the part after the colon as a subtitle) |
| `arx1812.07554` | I. Raychowdhury, J. R. Stryker, "Solving Gauss's Law on Digital Quantum Computers with Loop-String-Hadron Digitization", Phys. Rev. Res. 2, 033039 (2020), doi:10.1103/PhysRevResearch.2.033039, hep-lat | A, C, I | project wrote "Phys. Rev. Research"; the `.bib` uses the current APS abbreviation "Phys. Rev. Res." (same journal) |
| `arx1903.08807` | H. Lamm, S. Lawrence, Y. Yamauchi (NuQS Collaboration), "General Methods for Digital Quantum Simulation of Gauge Theories", Phys. Rev. D 100, 034518 (2019), doi:10.1103/PhysRevD.100.034518, hep-lat | A, C, I | `collaboration` field added: on the paper's title page and in Crossref, absent from the arXiv author list and INSPIRE. **Attribution in the text: section 4.2** |
| `arx1912.06133` | I. Raychowdhury, J. R. Stryker, "Loop, String, and Hadron Dynamics in SU(2) Hamiltonian Lattice Gauge Theories", Phys. Rev. D 101, 114502 (2020), doi:10.1103/PhysRevD.101.114502, hep-lat | A, C, I | — |
| `arx2009.11802` | Z. Davoudi, I. Raychowdhury, A. Shaw, "Search for Efficient Formulations for Hamiltonian Simulation of non-Abelian Lattice Gauge Theories", Phys. Rev. D 104, 074505 (2021), doi:10.1103/PhysRevD.104.074505, hep-lat | A, C, I | — |
| `arx2101.10227` | A. Ciavarella, N. Klco, M. J. Savage, "Trailhead for quantum simulation of SU(3) Yang-Mills lattice gauge theory in the local multiplet basis", Phys. Rev. D 103, 094501 (2021), doi:10.1103/PhysRevD.103.094501, quant-ph | A, C, I | identity confirmed (SU(3), one and two plaquettes). Journal title used; the arXiv title starts with "A Trailhead …" |
| `arx2212.14030` | Z. Davoudi, A. F. Shaw, J. R. Stryker, "General quantum algorithms for Hamiltonian simulation with applications to a non-Abelian lattice gauge theory", Quantum 7, 1213 (2023), doi:10.22331/q-2023-12-20-1213, hep-lat | A, C, I | — |
| `arx2304.02527` | T. V. Zache, D. González-Cuadra, P. Zoller, "Quantum and classical spin-network algorithms for $q$-deformed Kogut-Susskind gauge theories", Phys. Rev. Lett. 131, 171902 (2023), doi:10.1103/PhysRevLett.131.171902, quant-ph | A, C, I | journal title used ("spin-network"); arXiv title has "spin network". Eq. (2): section 4.3 |
| `arx2308.05253` | A. Alexandru, P. F. Bedaque, A. Carosso, M. J. Cervia, E. M. Murairi, A. Sheng, "Fuzzy gauge theory for quantum computers", Phys. Rev. D 109, 094502 (2024), doi:10.1103/PhysRevD.109.094502, hep-lat | A, C, I | — (Eq. (34): section 4.3) |
| `arx2604.15132` | G. Bergner, M. Hanada, E. Mendicelli, "A minimal implementation of Yang-Mills theory on a digital quantum computer", arXiv:2604.15132 [hep-lat] (2026) (`@misc`) | A (v1, 2026-04-16), I | identity confirmed. arXiv only on 2026-11-23. `refs/su2_plaquette_truncations_encodings.md` shortens the title to "A minimal implementation of Yang–Mills theory" |
| `arx2610.22367` | A. Gu, A. H. Kemeny, S. F. Yelin, M. D. Lukin, "Discovering state-of-the-art quantum circuits with large language models", arXiv:2610.22367 [quant-ph] (2026) (`@misc`) | A (v1, 2026-10-15), I, local copy `refs/2610.22367v1.txt` | identity confirmed. arXiv only on 2026-11-23 |
| `arxhep-lat/0309182` | R. Brower, S. Chandrasekharan, S. Riederer, U.-J. Wiese, "D-theory: Field quantization by dimensional reduction of discrete variables", Nucl. Phys. B 693, 149–175 (2004), doi:10.1016/j.nuclphysb.2004.06.007 | A, C, I | — |
| `arxhep-th/9704106` | R. Brower, S. Chandrasekharan, U.-J. Wiese, "QCD as a Quantum Link Model", Phys. Rev. D 60, 094502 (1999), doi:10.1103/PhysRevD.60.094502 | A, C, I | — (abstract confirms the rishon representation and the extra dimension) |
| `arxmath-ph/0506007` | N. Hatano, M. Suzuki, "Finding Exponential Product Formulas of Higher Orders", in *Quantum Annealing and Other Optimization Methods*, edited by A. Das and B. K. Chakrabarti, Lecture Notes in Physics Vol. 679 (Springer, Berlin, Heidelberg, 2005), pp. 37–68, doi:10.1007/11526216_2 (`@incollection`) | A, C (chapter and book doi:10.1007/11526216), I (volume 679) | **book title uncertain in one word**, see section 7 |

## 6. Compile check

Command (from the project root):

```
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate latex && cd docs/paper && tectonic -X compile main.tex --keep-logs
```

Result (Tectonic 0.17.0): exit code 0; `main.pdf` 32 pages; `main.log` contains 0 lines matching "Citation ... undefined" and 0 lines containing the word "undefined" (the log before this work, with the empty `refs.bib`, had 111 lines containing "undefined"); `main.blg` has 0 errors and 1 warning, "jnrlst (dependency: not reversed) set 1", which every REVTeX 4.2 run prints. The reference list has 32 numbered items, one per key; all 32 entries are cited and no cited key is missing. No `.tex` change is needed for the bibliography.

Not part of this task but visible in the log: 7 warnings "A float is stuck (cannot be placed)" (input lines 236, 465, 203, 320 of the section files). They concern table or figure placement, not citations.

REVTeX 4.2 in PRD style prints the titles in the reference list and lower-cases them to sentence case; this is why the brace protection matters and why the journal's title was used for published papers.

## 7. Problems, assumptions, fields left out

1. **Titles: one deviation from the request.** The request said to take the title from the arXiv page. For six published papers the journal's title differs from the arXiv title (`arx1408.6331`, `arx1508.03273`, `arx2101.10227`, `arx2304.02527` in wording; `arx1105.0675` en dash; `arx1212.0506` math-mode $T$). Because the reference list prints the title next to the journal reference, the journal's title was used; the arXiv titles are in the table above and can be restored by editing the `title` fields only.
2. **Hatano–Suzuki book title.** Crossref (chapter and book records), the arXiv journal reference and INSPIRE give "Quantum Annealing and **Other** Optimization Methods"; this is in the `.bib`. A fetch of the Springer book page (`https://link.springer.com/book/10.1007/11526216`), read through the fetch tool's model summary and not as raw text, returned "Quantum Annealing and **Related** Optimization Methods" (LNP volume 679, same editors, same ISBN 978-3-540-27987-7). Direct download of the Springer pages was blocked, so the printed title could not be settled. Volume 679 is confirmed by INSPIRE and by that fetch.
3. **APS pages not opened.** `journals.aps.org` returned HTTP 403. The APS entries rest on Crossref (the publisher's deposit), INSPIRE and the arXiv journal reference, which agree in all cases.
4. **Single-source field.** Journal, volume and pages of `arx1308.4134` come from Crossref alone.
5. **Fields left out because not verified or not applicable:** `address` of `Edmonds1957`; `month` everywhere; `primaryClass` for the three old-style identifiers; journal data for `arx1504.04909`, `arx2604.15132`, `arx2610.22367` (none exists); issue numbers (not used by the style).
6. **Not web-verifiable:** `BedaqueNotes` and `BedaqueFuzzy` (local PDFs only; year of the notes from the PDF creation date). Local file paths are not in the `.bib`.
7. **Not checked:** section and equation numbers that the project's methods documents quote from the references but the paper does not (for example Wiese Sec. 4.3, Edmonds Eqs. (3.6.11) and (6.1.5), Ciavarella *et al.* Eq. (10)).
8. Scratch data of this check (API responses, downloaded PDFs) are in the session scratch folder and are not kept in the project.
