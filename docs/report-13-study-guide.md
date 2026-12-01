# Report 13 — Study guide to the su2qc-encoding project

- **Date:** 2026-11-30
- **Git commit:** `50323b6` (branch `merge-desktop-tracks`)
- **Request in force:** the user's request of 2026-11-30: "write me a full report which includes all the information of this project and repository, i am going to study this". The project plans in force are listed per track in `notes/STATUS.md`.
- **Related documents:**
  - `docs/report-12-final-project-report.md`: the whole-project final report, checked in `reports/tests/450`.
  - `docs/report-11-cross-encoding-comparison.md`: the final cross-encoding numbers.
  - `docs/paper/main.pdf` (31 pages): the Phys. Rev. D–style paper, reviewed in `reports/audits/310` and `311` and number-checked in `reports/tests/452` and `453` (tested at `622a152`). `docs/paper/short.pdf` (5 pages, commit `40e6037`) was condensed from it and has had no separate review or number check (`reports/audits/311` §8).
  - `docs/METHODS*.md`: every method, equation, convention and source.

---

## How to use this guide

This guide collects everything in the project and the repository in one place, written to be studied from start to finish. It adds no new numbers; its only unsourced physical remark is marked as such in Chapter 1 §11.3.

- Every number carries its source in square brackets, for example [Report 11 Table 1b].
- "Report N" means `docs/report-N-*.md`, and "METHODS" means `docs/METHODS.md`.
- "§" numbers refer to sections *within the same chapter*. For example, "§5" inside Chapter 2 means Chapter 2, Section 5.

The guide has four chapters, followed by a glossary and a list of known inconsistencies:

| Chapter | Content | Read it when you want to know … |
|---|---|---|
| 1. Physics | Lattice gauge theory, the plaquette, the Trotter step, the five encodings, and the exact relations between the three models | what is being simulated, and why the encodings differ |
| 2. Methods and results | The exact evaluator, the cost model, the Lean proofs, the LLM-guided compression loop, every result, and the limits | how a circuit is judged, and what was found |
| 3. Repository | Folders, the Python package, Lean, tests, data, scripts, commands, and branches | where things are, and how to rerun them |
| 4. Process and history | The agent workflow and its rules, the timeline, the plans, the reports, your decisions, problems met, and open items | how the work was done and what is still open |
| Glossary | Short definitions of every recurring term | when you meet a word you do not recognise |
| Known inconsistencies | Every disagreement between sources found while writing | before you quote a number from a raw file |

### Suggested study plan

1. **Day 1, the physics (Chapter 1, §§1–4).**
   - Read about the Hamiltonian, Gauss's law, and why there are 433 physical states. Work through the closed-sector example (Chapter 1 §1.10) by hand.
   - Then read the plaquette geometry and the Trotter step.
2. **Day 2, the encodings (Chapter 1, §§5–9).** Read one encoding at a time. For each, open its METHODS file and its general-circuit report (Reports 1, 3, 5, 7, 9) alongside.
3. **Day 3, the relations between models (Chapter 1, §§10–11).**
   - Read the three blocks, and why gate counts cannot be compared across blocks.
   - Then read the four exact relations; the rishon large-determinant limit is the deepest of them.
4. **Day 4, the methods (Chapter 2, §§1–4).** Read the evaluator, the cost model, Lean, and the compression loop. Read Gu *et al.* (arXiv:2610.22367, in `refs/`) for the original idea.
5. **Day 5, the results (Chapter 2, §§5–7).**
   - Go through the master table and the per-encoding findings.
   - Then read the CX-against-$T$ trade-off and the list of limits.
   - Compare with the paper's tables in `docs/paper/main.pdf`.
6. **Day 6, the repository (Chapter 3).** Run the fast checks yourself (Chapter 3 §7). Open one result JSON file and read its provenance block. Open one compression program in `compress/programs/`.
7. **Day 7, the process (Chapter 4).** Read the workflow, the timeline, and the open items, then decide what to do next (Chapter 4 §8).

---

## The project in one page

**Goal.** Take one SU(2) plaquette with eight outer links: 12 links in total, with four corners where four links meet, truncated at $j_{\max}=\tfrac12$. For each of five qubit encodings:
1. build a circuit for one first-order Trotter step, $U_B(\beta)\,U_E(\alpha)$;
2. check it exactly on the physical (gauge-invariant) states (rishon: via the 1296 inner codes; composed fuzzy step: on 40 seeded inputs);
3. count its cost in CX gates (two-qubit CNOT gates) and $T$ gates (the expensive gates of a fault-tolerant quantum computer);
4. compress it with a search in which a large language model (LLM) proposes circuits, following Gu, Kemeny, Yelin and Lukin (arXiv:2610.22367) [`notes/STATUS.md` Goal; Report 12 §1].

**The five encodings fall into three blocks** [Report 11 §1; Chapter 1 §10]:

| Block | Model | Encodings | Physical states |
|---|---|---|---|
| A | Kogut–Susskind (KS) SU(2) | twelve-qubit (Paulo Bedaque's), spin network, loop-string-hadron (LSH) | 433 |
| B | SU(2) quantum link model plus a determinant term | rishon | 38 432 |
| C | fuzzy gauge theory | fuzzy | 101 197 218 |

Gate counts can be compared only *within* a block, because blocks B and C are different physical models.

**Main results.** All are at the nominal angles $(\alpha,\beta)=(0.37,0.61)$. $\bar T$ is the mean $T$ count over 20 angle pairs, at accuracy $\varepsilon=10^{-6}$ per rotation, $\pm$ the standard error [Report 11 Tables 1a–1c; paper tables tab:headline and tab:compare]:

| Encoding | CX, general $\to$ compressed | $\bar T$, general $\to$ compressed | Error of compressed circuit (tolerance $10^{-10}$) |
|---|---|---|---|
| twelve-qubit | $294\to111$ | $943.2\pm2.3\to927.4\pm2.7$ | $1.0\times10^{-13}$ |
| spin network | $54\to31$ | $560.6\pm1.6\to1092.0\pm3.1$ | $5.1\times10^{-15}$ |
| LSH | $94\to68$ | $592.6\pm1.6\to1417.4\pm8.0$ | $1.4\times10^{-14}$ |
| rishon $U_BU_E$ | $10\,102\to216$ | $20\,620.2\pm58.8\to829.8\pm2.2$ | $1.35\times10^{-13}$ |
| rishon $U_BU_DU_E$ | $10\,134\to248$ | $21\,121.0\to1330.6$ | $1.54\times10^{-13}$ |
| fuzzy inner step | $1862\to131$ | $5336.2\pm17\to3149.6\pm16$ | $1.2\times10^{-14}$ (on 40 seeded inputs) |

**Exact relations between the models.** These are results of this project, as attributed on 2026-11-20 [Report 11 §3.4; Chapter 1 §11]:
1. The KS link at $j_{\max}=\tfrac12$ is an exact compression of the rishon link and of the fuzzy link. This holds for the link operators only; the full model Hamiltonians do not reduce to KS.
2. The rishon model reaches KS in a large-determinant limit with coefficient $13/(4g^4)$. This needs a three-coupling family in which the electric coupling is negative.
3. With only the first fuzzy kinetic term ($r=0$), exactly 2 of the 16 fuzzy flavour sectors match KS.
4. There is no fuzzy-to-KS limit inside $\xi_1\mathcal K_1+\xi_2\mathcal K_2$.

**Limits** [Chapter 2 §7]:
- No search reached a proven optimum, and each encoding had only one search.
- Every circuit is exact only on the physical subspace, so it relies on Gauss's law being satisfied by its input.
- The composed fuzzy step was checked as a whole on 40 seeded inputs only.
- The rishon three-layer step is certified in Lean only by composing two certificates.
- Only the first-order step was compressed.

**Where the work stands.** All milestones (M0–M11) are done and tagged; the last is `milestone-11` [Chapter 4 §3]. The long paper is written and reviewed; the 5-page short version has had no separate review or number check. The paper commits are local and not pushed [Chapter 4 §8].

---

---

# Chapter 1 — Physics background, the model, and the five encodings

This chapter explains the physics that the whole project rests on: what system is simulated, which Hamiltonian is used and with which normalisation, why the Hilbert space is truncated, where the number 433 comes from, how one time step is split into gates, how each of the five encodings stores the states in qubits, and which exact relations connect the three different models that the five encodings describe.

**How numbers are quoted in this chapter.**

- Every number comes from a committed project file, named in square brackets, e.g. [Report 11 §3.1]. Nothing was recomputed for this chapter, except three one-line checks of arithmetic that are marked "(arithmetic)" (§1.9, §1.10, §3.3), the arithmetic in §11.2, and one marked remark in §11.3.
- State counts, gate counts and qubit counts are exact integers, so they carry no uncertainty.
- Energies and Hamiltonian levels are in lattice units: the lattice spacing is set to 1, so they are dimensionless numbers.
- Circuit errors are dimensionless operator norms. The operator norm of a matrix is the largest factor by which it can stretch a unit-length vector, so an "error" is the largest possible deviation of a circuit's output from the exact target over all normalised inputs. The standard pass tolerance is $10^{-10}$ [METHODS §6].
- Angles are in radians.
- Short names used in brackets: "Report N" is `docs/report-N-*.md`; "METHODS" is `docs/METHODS.md`; "METHODS-rishon", "-spinnet", "-lsh" and "-fuzzy" are the per-track files in `docs/`; "paper" is `docs/paper/sections/*.tex`.

---

## 1. Lattice gauge theory in the Hamiltonian formulation

### 1.1 What problem is being solved

A *gauge theory* is a field theory whose equations do not change under a separate symmetry transformation at every point of space (a *local* symmetry). Quantum chromodynamics, the theory of quarks and gluons, is a gauge theory with symmetry group SU(3). This project studies the simpler group SU(2), the group of $2\times2$ unitary matrices with determinant 1. SU(2) is the smallest *non-Abelian* group, meaning that its elements do not commute with each other. It already shows the features that make non-Abelian gauge theories hard.

*Lattice gauge theory* replaces continuous space by a grid of points (*sites*) joined by edges (*links*). In the *Hamiltonian formulation* due to Kogut and Susskind (Phys. Rev. D 11, 395 (1975); cited in the paper as `Kogut1975`), only space is a lattice and time stays continuous. The state of the system is a vector in a Hilbert space, and it evolves in time with $e^{-iHt}$. This is exactly the form that a quantum computer can simulate. A classical computer struggles with real-time dynamics of such a theory, because the Hilbert space grows exponentially with the number of links.

### 1.2 Links, group elements and the two kinds of generators

- Each link $\ell$ carries one SU(2) matrix $U_\ell$, called the *link variable*. In the quantum theory the state of a link is a wavefunction $\Psi(U)$ of this matrix. So the Hilbert space of one link is the space of square-integrable functions on the group SU(2), which is infinite-dimensional.
- A gauge transformation acts on a link by $U_\ell\to g_{\rm start}\,U_\ell\,g_{\rm end}^\dagger$, where $g$ is one SU(2) element per site. Each link therefore feels two independent rotations, one at its starting site and one at its end site.
- The operators that generate these two rotations are the *left generators* $L_a$ (rotations at the start of the link) and the *right generators* $R_a$ (rotations at the end), with $a=1,2,3$. In the project's convention [METHODS §3; paper Sec. "Truncation and link Hilbert space"]:

$$
[L_a,U_{ij}]=-(T_aU)_{ij},\qquad [R_a,U_{ij}]=+(UT_a)_{ij},\qquad T_a=\frac{\sigma_a}{2},
$$

  where $\sigma_a$ are the Pauli matrices and $U_{ij}$ ($i,j\in\{1,2\}$, the two *colour* indices) is the operator that multiplies the wavefunction by the matrix element $U_{ij}$.
- In words: $L_a$ rotates the left (row) index of $U$ and $R_a$ rotates the right (column) index.

### 1.3 The electric field and the Casimir $j(j+1)$

The generators $L_a$ and $R_a$ play the role of the *electric field* on the link: they measure how the link transforms under rotations, just as the electric field in electrodynamics generates gauge transformations of the vector potential.

The *Casimir operator* is the sum of squares of the generators. It commutes with every generator, so it labels the irreducible representations (irreps) of SU(2). For a link, the left and right Casimirs are equal:

$$
\sum_a L_a^2=\sum_a R_a^2=j(j+1),\qquad j\in\{0,\tfrac12,1,\tfrac32,\dots\}.
$$

The *electric basis* diagonalises this Casimir. A link basis state is $|j,m_L,m_R\rangle$: one spin $j$ and one magnetic quantum number for each end of the link. Its wavefunction is $\sqrt{2j+1}\,D^j_{m_Lm_R}(U)$, where $D^j$ is the Wigner rotation matrix of spin $j$ [METHODS §3]. That these functions form a complete orthonormal basis of all link wavefunctions is the Peter–Weyl theorem.

**Why the electric energy is $j(j+1)$.** In the continuum the electric energy density is $\tfrac12E^2$. On the lattice $E^2$ becomes the Casimir $\sum_aL_a^2$, whose eigenvalue in the irrep $j$ is $j(j+1)$. A link with spin $j$ therefore costs energy proportional to $j(j+1)$. A spin-0 link has no electric flux. A spin-$\tfrac12$ link carries one unit of flux and costs $\tfrac34$.

### 1.4 The link operator $U$

The operator $U_{ij}$ multiplies the wavefunction by $D^{1/2}_{ij}(U)$. By the rule for multiplying representations, this changes the spin by $\pm\tfrac12$. In the electric basis its matrix elements are products of two Clebsch–Gordan coefficients, one per end of the link [METHODS §3, Edmonds Eq. (3.6.11)]:

$$
\langle j'm_L'm_R'|U_{ij}|j\,m_Lm_R\rangle=\sqrt{\frac{2j+1}{2j'+1}}\;C^{j'm_L'}_{\frac12 i;\,j m_L}\;C^{j'm_R'}_{\frac12 j;\,j m_R}.
$$

Physically, $U$ creates or removes one unit of flux on the link. The Clebsch–Gordan coefficients are in the Condon–Shortley phase convention.

### 1.5 The plaquette and the magnetic energy

A *plaquette* is the smallest closed loop of the lattice: the four links of one square. Its *plaquette operator* is the trace of the ordered product of the four link matrices around the loop. A link that is traversed against its orientation enters as $U^\dagger$:

$$
U_P=U_bU_rU_t^\dagger U_l^\dagger,\qquad W=\mathrm{Tr}\,U_P=\sum_{abcd}U^{(b)}_{ab}\,U^{(r)}_{bc}\,(U^{(t)}_{dc})^\dagger\,(U^{(l)}_{ad})^\dagger
$$

[METHODS §1, §4]. Here $b,r,t,l$ are the bottom, right, top and left links (§2 below). The trace makes $W$ gauge invariant: the matrices $g$ at the four corners cancel in pairs around the loop.

The *magnetic energy* is built from $W$. In the continuum the magnetic field is the curl of the vector potential, i.e. the circulation around a small loop. On the lattice the plaquette trace plays that role. $W$ moves flux around the loop: applied to the state with no flux it creates a closed loop of spin $\tfrac12$ on all four inner links.

### 1.6 The Kogut–Susskind Hamiltonian, with the exact project normalisation

The project uses the Kogut–Susskind (KS) Hamiltonian in the normalisation of Paulo Bedaque's unpublished notes, Eq. 16 (lattice spacing 1, equal space and time couplings) [METHODS §2; paper Eq. (H)]:

$$
H=\frac{g^2}{2}\,H_E+\frac{1}{g^2}\,H_B,\qquad
H_E=\sum_{\ell=1}^{12}j_\ell(j_\ell+1),\qquad
H_B=-\big(\mathrm{Tr}\,U_P+\mathrm{Tr}\,U_P^\dagger\big).
$$

- $g^2$ is the coupling constant (dimensionless here).
- The sum in $H_E$ runs over all 12 links, inner and outer.
- **Why two terms with opposite coupling dependence.** At *strong coupling* ($g^2$ large) the electric term dominates. The ground state then has no flux on any link, and flux costs energy. At *weak coupling* ($g^2$ small) the magnetic term dominates. The ground state then favours $\mathrm{Tr}\,U_P$ near its maximum. Weak coupling is the direction of the continuum limit.
- **Normalisation warning.** Standard textbooks write the magnetic term as $-\frac{1}{2g^2}(\mathrm{Tr}\,U_P+{\rm h.c.})$. The project's $H_B$ is twice that. This changes only the map from $(g^2,\delta t)$ to the Trotter angles of §3, not the physics [METHODS §2].

### 1.7 Gauss's law and physical states

In the Hamiltonian formulation one fixes the *temporal gauge* (the time component of the gauge field is set to zero). The continuum equation $\nabla\cdot E=\rho$ then no longer follows from the dynamics. It becomes a *constraint* on states: *Gauss's law*. With no matter fields (pure gauge theory) the charge $\rho$ is zero everywhere. At each corner $c$ the Gauss generator is the total rotation generator of all link ends that meet there [METHODS §3; paper Eq. (gauss)]:

$$
G^a_c=\sum_{\ell\ \text{starting at}\ c}L_{a,\ell}+\sum_{\ell\ \text{ending at}\ c}R_{a,\ell},\qquad
G^a_c|\psi\rangle=0\quad(a=1,2,3;\ c=0,\dots,3).
$$

A state that obeys this at all corners is called *physical* (or *gauge invariant*). Equivalently, the link ends at every corner combine to an SU(2) *singlet* (total spin 0, "zero net colour charge").

**Why this matters for the whole project.**

- The Hamiltonian commutes with every $G^a_c$, so a physical state stays physical.
- Only the physical states carry physics. A circuit needs to be correct only on them; on non-physical inputs it may do anything.
- The project's evaluator therefore judges a circuit on the physical states only. For the three KS encodings it checks all 433 of them; for the rishon circuits it checks the 1296 inner codes, and a written inequality extends this to all 38 432 states; for the fuzzy step it checks each layer exactly and the composed step only on 40 seeded inputs (Chapter 2 §§1.8–1.9; audit 310 B1) [METHODS §6; METHODS-rishon R6].
- Several of the cheapest circuits exploit this. For example, the compressed LSH headline differs from the exact step by up to 2.0 (operator norm) on non-physical inputs [Report 12 §4, audit 308].

### 1.8 Why truncation is needed, and why $j_{\max}=\tfrac12$

A link's Hilbert space is infinite-dimensional (all $j=0,\tfrac12,1,\dots$), but a quantum computer has finitely many qubits. Every digital simulation must first *truncate*: keep a finite subspace.

The project keeps $j\le j_{\max}=\tfrac12$ on every link. One link then has the $j=0$ state plus the four states $|\tfrac12,m_L,m_R\rangle$, i.e. $1+2^2=5$ states. At $j_{\max}=1$ it would have $1+4+9=14$ states [Digonto's note `refs/su2_plaquette_truncations_encodings.md` §2].

**Why the truncation is reasonable.** Large $j$ costs electric energy $\tfrac{g^2}{2}j(j+1)$, so high-$j$ states are suppressed at strong coupling. Toward weak coupling (the continuum) $j_{\max}$ must grow [Digonto's note §2].

**What truncation does to the operators.** $U_{ij}$ is projected onto $j\le\tfrac12$. It maps $j=0$ to $j=\tfrac12$ and back, and the would-be $j=1$ images are dropped [METHODS §3]. At this truncation $j(j+1)\in\{0,\tfrac34\}$, so the electric energy of a link is a single phase on its $j=\tfrac12$ states [paper Sec. "Truncation"].

**Why $\tfrac12$ and not more.** The plan fixed $j_{\max}=\tfrac12$ for all five encodings (`prompts/001`). At $j_{\max}=1$ the KS model would have 65 250 physical states instead of 433 [METHODS §4]. For the three KS encodings the 433 physical states can be enumerated, so every KS circuit is checked against all of them.

### 1.9 Where "433 physical states" comes from

The physical states are not found by diagonalising anything on the $5^{12}$-dimensional product space. They are built directly as tensor products of corner singlets [METHODS §4; paper Sec. "Gauss's law and physical states"].

**Step 1: one corner.** Four link ends meet at each corner: two inner links $(j_a,j_b)$ and two outer links $(j_1,j_2)$. Couple the two inner spins to a total $J$, and the two outer spins to the same $J$. Then couple the two $J$'s to zero. This is possible exactly when both triangles $(j_a,j_b,J)$ and $(j_1,j_2,J)$ are allowed (triangle rule $|j-j'|\le J\le j+j'$). So the number of singlets at the corner is

$$
n_c=\big|\,T(j_a,j_b)\cap T(j_1,j_2)\,\big|,\qquad T(0,0)=\{0\},\quad T(0,\tfrac12)=\{\tfrac12\},\quad T(\tfrac12,\tfrac12)=\{0,1\}
$$

[METHODS §11.3]. So $n_c\in\{0,1,2\}$. Two singlets ($J=0$ or $J=1$) occur only when all four links at the corner carry $j=\tfrac12$.

**Step 2: the whole plaquette.** Sum over all spin assignments of the 12 links:

$$
N_{\rm phys}=\sum_{j\in\{0,\frac12\}^{12}}\ \prod_{c=0}^{3}n_c(j)=433
$$

[METHODS §4; Report 12 Terms]. The far end of each outer link touches nothing, and its magnetic index is fixed (§2).

**Structure of the 433 states** [METHODS §4; paper Sec. "Gauss's law"]:

- They spread over 256 distinct link-spin strings. 95 of these strings carry two or more states, because some corners have two singlets.
- 2 states are *closed*: all outer links at $j=0$.
- Without fixing the far ends the dimension is 17 362. Correctness on the 433 states implies correctness on the 17 362, because no operator acts on the far-end index.
- The largest Gauss residual of the constructed states is $5\times10^{-16}$ (dimensionless norm).
- Lean proves the count 433 by kernel evaluation, with no extra axioms; the run takes about 60–70 s [METHODS §11.3].

**A teaching point from Digonto's note.** An encoding that stores only one spin label per link (12 qubits) captures 256 of the 433 states, not all of them. The 177 missing ones (arithmetic) are the second singlets at corners where four spin-$\tfrac12$ links meet. That is why the spin-network encoding (§6) needs one extra qubit per corner [Digonto's note, header].

### 1.10 The closed sector: the simplest exact example

With all outer links at $j=0$, Gauss's law forces the two inner links at each corner to have the same spin. So all four inner links are either 0 (the *electric vacuum* $|0000\rangle$) or $\tfrac12$ (the *loop state*). In this 2-dimensional subspace [METHODS §4; paper Eq. (Hclosed)]:

$$
H_{\rm closed}=\begin{pmatrix}0&-2/g^2\\[2pt]-2/g^2&3g^2/2\end{pmatrix}.
$$

- The diagonal entry $3g^2/2$ is $\tfrac{g^2}{2}\times4\times\tfrac34$: four excited links.
- The off-diagonal entry is $-2/g^2$ because $\mathrm{Tr}\,U_P$ maps the vacuum to the normalised loop state with amplitude 1 (Paulo Eq. 37). For SU(2) the trace of a group element is real, so $\mathrm{Tr}\,U_P^\dagger$ contributes the same amplitude again, and $H_B$ has the entry $-2$.
- The eigenvalues are $\tfrac34g^2\pm\sqrt{\tfrac9{16}g^4+4g^{-4}}$ [METHODS-rishon R4, KS line]. The lowest level at $g^2=1$ is $-1.3860$ [Report 11 §3.4 3d], which this formula reproduces (arithmetic).
- This $2\times2$ block is the yardstick against which the rishon and fuzzy models are compared in §11.

**The plaquette spectrum on all 433 states.** $H_B$ has the seven eigenvalues $-2,-1,-\tfrac12,0,\tfrac12,1,2$ with multiplicities $16,96,16,177,16,96,16$ [paper Sec. "Gauss's law"; Report 11 §3.4 3a]. The large zero eigenspace (177 states) consists of the *dark* states, which the plaquette annihilates (§6).

---

## 2. The geometry: one plaquette with outer links

### 2.1 The diagram

The system is one square plaquette plus the eight links that leave its four corners [METHODS §1; paper Fig. "plaquette"]:

- **4 inner links**:
  - $b$ (bottom), $(0,0)\to(1,0)$;
  - $r$ (right), $(1,0)\to(1,1)$;
  - $t$ (top), $(0,1)\to(1,1)$;
  - $l$ (left), $(0,0)\to(0,1)$.
- **8 outer links** $o_0,\dots,o_7$, two per corner, in the orientation of the underlying square lattice:
  - $o_0$ and $o_1$ enter $c_0$;
  - $o_3$ enters and $o_2$ leaves $c_1$;
  - $o_4$ and $o_5$ leave $c_2$;
  - $o_6$ enters and $o_7$ leaves $c_3$.
- **4 corners** $c_0,\dots,c_3=(0,0),(1,0),(1,1),(0,1)$. Each is *four-valent*: four links meet there.
- **Loop orientation**: $[(b,+1),(r,+1),(t,-1),(l,-1)]$, i.e. $U_P=U_bU_rU_t^\dagger U_l^\dagger$.

### 2.2 Why outer links at all

Without outer links each corner would be two-valent. Gauss's law would then force both links at a corner to carry the same spin, and the whole theory would collapse to the 2-state closed sector of §1.10. With two outer links per corner, every corner is four-valent, as in the bulk of an infinite two-dimensional lattice [paper Sec. "Lattice"; Digonto's note §1].

Three features of a real 2D lattice then appear:

- corners can hold two independent singlets (the 433 against 256 count);
- the corner structure matters for the encodings, e.g. the choice of how to split a corner in the spin-network and LSH encodings;
- the circuits must cope with the outer links as controls, at least in principle.

It is the smallest system on which all five encodings can be written with the local structure of a 2D lattice [paper Introduction].

### 2.3 Why the outer register is read-only

- The plaquette operator acts on the inner links only.
- The electric energy of the outer links commutes with every term of $H$, so it factors out exactly [METHODS §2]:

$$
e^{-iHt}=e^{-iH_E^{\rm outer}g^2t/2}\;e^{-i\left(\frac{g^2}{2}H_E^{\rm inner}+\frac1{g^2}H_B\right)t}.
$$

- The spins of the outer links are therefore conserved during the evolution. They enter only through Gauss's law at the corners.
- The outer electric phases are reported as a separate "outer row", not part of the compared unit [Report 11 §3.2].
- The circuits may *read* outer qubits as controls but may never *write* them. The evaluator rejects any gate that is not diagonal on an outer qubit, with verdict `writes_outer` [METHODS §6].
- In the spin-network and LSH bases the plaquette does not even need to read the outer qubits (§6, §7). Of the compressed KS headline circuits, only the twelve-qubit and LSH ones read outer qubits: 4 and 2 qubits [Report 11 §3.2].
- Two exceptions in the different models:
  - the rishon *outer det row* writes the outer register, so it is certified separately, link by link [METHODS-rishon R14];
  - the fuzzy outer kinetic factors are genuine 4-qubit blocks, not phases [paper Sec. "Register and Trotter step" (fuzzy)].

### 2.4 The fixed far end

The far end of an outer link is touched by no term of $H$, so it is a *spectator*. The project fixes its magnetic index (to $m=+\tfrac12$ in the Clebsch–Gordan convention) [METHODS §3]. This is why 433 rather than 17 362 states are needed (§1.9). The rishon and fuzzy models make the same choice: rishon fixes the far end of each outer link [METHODS-rishon R2], and the fuzzy count $101\,197\,218$ is quoted with fixed far ends [METHODS-fuzzy F4].

### 2.5 The closed sector

The *closed sector* is the set of states with no flux on the 8 outer links [Report 11 Terms]. Its size depends on the model:

| model | closed sector | source |
|---|---|---|
| KS | 2 states (vacuum and loop) | [METHODS §4] |
| rishon | $4352=2^8\times17$ states; per choice of outer singlets, 16 electric vacua plus one loop state | [METHODS-rishon R3] |
| fuzzy | defined as a Krylov (cyclic) subspace grown from a start state: 9 states at $r=0$, 12 at $r=1$ | [METHODS-fuzzy F7] |

A *Krylov* or *cyclic subspace* is the span of $v, Hv, H^2v,\dots$ for a start vector $v$. The fuzzy definition differs from the other two, which is why statement A of §11.3 uses its own per-pattern closed sector.

---

## 3. Time evolution: the Trotter step

### 3.1 Why a product formula

$H_E$ and $H_B$ do not commute, so $e^{-iH\delta t}$ cannot be written as a simple product of their exponentials. A *product formula* (or *Trotter step*) approximates it by alternating exponentials of the parts. Each part is easier to turn into gates:

- $H_E$ is diagonal in the electric basis, so $e^{-i\alpha H_E}$ is a set of phases;
- $H_B$ acts on four links at once, and its exponential is the expensive part.

### 3.2 The project's step and angle map

[METHODS §2; paper Eq. (trotter)]

$$
U_1(\alpha,\beta)=U_B(\beta)\,U_E(\alpha),\qquad
U_E(\alpha)=e^{-i\alpha H_E^{\rm inner}},\qquad
U_B(\beta)=e^{-i\beta H_B},\qquad
\alpha=\frac{g^2\delta t}{2},\quad\beta=\frac{\delta t}{g^2}.
$$

- The angles absorb the couplings: $e^{-i\frac{g^2}{2}H_E\delta t}=e^{-i\alpha H_E}$ and $e^{-i\frac1{g^2}H_B\delta t}=e^{-i\beta H_B}$.
- The electric layer acts first in the circuit, which is why it stands on the right in the formula.
- At $j_{\max}=\tfrac12$, $U_E(\alpha)$ multiplies each inner link in $j=\tfrac12$ by $e^{-3i\alpha/4}$. In gates this is `p(-3α/4)` on the qubit that records $j$, with $P(\lambda)={\rm diag}(1,e^{i\lambda})$ [METHODS §2].
- **Translation to Paulo's circuits.** His circuits implement $e^{+i\alpha_P\,{\rm Re\,Tr}\,U_P}$, so $\alpha_P=2\beta$ [METHODS §2].

### 3.3 Nominal and alternate angles

- Every circuit is built as a function of $(\alpha,\beta)$.
- It is judged at the *nominal* pair $(\alpha,\beta)=(0.37,0.61)$ and at two *alternates*, $(0.91,0.23)$ and $(1.70,1.00)$ [`prompts/001` §1; METHODS §2].
- None is a multiple of $\pi/4$. Such an angle would turn a rotation into a Clifford gate by accident and hide its T cost.
- Requiring the same gate skeleton at three angle pairs stops a circuit from being tuned to one special angle [METHODS §9].
- The nominal pair corresponds to $g^2=\sqrt{2\alpha/\beta}=1.1014$ and $\delta t=\sqrt{2\alpha\beta}=0.6719$ [METHODS-rishon R13; arithmetic confirms].
- These are generic test values, not a physics choice.

### 3.4 Why first order

The *first-order* step $U_1$ has a local error of order $\delta t^2$ per step. The *second-order* (symmetric) step

$$
U_2=U_E(\tfrac\alpha2)\,U_B(\beta)\,U_E(\tfrac\alpha2)
$$

has local error of order $\delta t^3$ (Hatano–Suzuki, arXiv:math-ph/0506007) [METHODS §2]. The spin-network check measured log–log slopes of 1.977 and 2.980 for the two orders [paper App. "General circuits"].

Both orders were built and verified, but only $U_1$ was compressed [Report 12 §4]. The sources fix this as the comparison unit in `prompts/001` and do not argue for it further. Two facts make the choice cheap:

1. $U_1$ is the smallest unit that contains both non-commuting layers.
2. For a two-layer split, $n$ second-order steps equal $n$ first-order steps sandwiched by two half electric layers. METHODS-rishon R13 states this identity for the rishon model, $U_2^{\,n}=L(\tfrac12)\,U_1^{\,n}\,L(-\tfrac12)$ (measured $3\times10^{-15}$). So a cheap $U_1$ also gives a cheap $U_2$ evolution.

### 3.5 What is compared across encodings

The *unit* is the first-order step $U_1$ on the 4 inner links, at the nominal angles; outer rows are separate [Report 11 §3.2]. Two models need an extension:

- Rishon adds a third layer for the determinant term (§8).
- The fuzzy step factorises into a plaquette unit and one kinetic unit per link (§9).

---

## 4. How an encoding is judged (the vocabulary of §§5–9)

- **Encoding.** A rule that stores the physical states in qubits, plus circuits for $U_E$ and $U_B$ [paper Sec. "Five encodings"].
  - **Code.** The computational-basis bit string assigned to a state.
  - **Valid code.** A code that occurs in some physical state.
  - **Don't-care code.** An unused bit string. A circuit may do anything there, because physical inputs never contain it.
- **Data, outer and ancilla qubits.** *Data* qubits hold the inner links. *Outer* qubits hold the outer links (read-only, §2.3). An *ancilla* is a helper qubit that must start and end in $|0\rangle$.
- **Qubit counts, two conventions.** A per-track result file `results/<enc>/step.json` counts data plus ancillas. The evaluator and Report 11 count data plus the whole outer register plus ancillas. Both are quoted below where they differ [Report 12 §2.2].
- **CX (CNOT).** The two-qubit controlled-NOT gate. It is the costly gate on present hardware, and the project ranks CX first [Report 12 Terms].
- **T gate and $T(\varepsilon)$.**
  - The *Clifford+T* gate set $\{H,S,{\rm CX},T\}$ is the gate set of an error-corrected machine. $T={\rm diag}(1,e^{i\pi/4})$ is its expensive gate.
  - Each rotation by a continuous angle is approximated to operator-norm accuracy $\varepsilon$ by the program pygridsynth 1.2.0 (Ross–Selinger algorithm, arXiv:1403.2975).
  - The count is $T(\varepsilon)=T_{\rm fixed}+\sum_rT_r(\varepsilon)$, where $T_{\rm fixed}$ counts the T gates already in the circuit.
  - Each rotation costs about $3\log_2(1/\varepsilon)$ T gates: 62–64 measured for the KS circuits at $\varepsilon=10^{-6}$ [METHODS §7]; the per-circuit mean is 62 to 66 over all five encodings (fuzzy $U_E$: 66.0) [paper §IV.B]. The project quotes $T(10^{-6})$.
- **$\bar T$.** The mean of $T(10^{-6})$ over 20 fixed random angle pairs (seed 20261107), quoted $\pm$ its standard error. It removes the luck of one angle pair [Report 11 Terms].
- **Evaluator.** One program judges every circuit [METHODS §6]:
  - it simulates the circuit exactly on all physical states (KS encodings; see Chapter 2 §§1.8, 1.9 for rishon and fuzzy);
  - it removes one global phase;
  - it bounds the operator-norm distance to the exact target, including amplitude that leaks out of the code space (*leak*) or out of the physical span (*span leak*), plus a certified bound on the simulator's rounding;
  - it checks Gauss's law of the outputs.
  - It passes a circuit if the total is $\le10^{-10}$ for exact angles.
- **Lean status.** Lean 4 is a proof assistant.
  - *Kernel-checked*: proved by Lean's small trusted core.
  - *Native-certified*: a compiled checker accepted an exact certificate of the circuit's action on every physical state, for all angles of its *angle-linear* gate family. Angle-linear means every rotation angle is $c_\alpha\alpha+c_\beta\beta$ with rational coefficients. The trust root is the Lean compiler plus the checker source.
  - `n_a`: no certificate exists [Report 12 Terms; METHODS §11].

---

## 5. Twelve-qubit encoding (Paulo Bedaque's KS circuits) — block A

### 5.1 The idea

Store each inner link directly in the electric basis, with three qubits per link holding $(j,m,m')$. This follows Paulo Bedaque's unpublished notes and notebook (`refs/paulo/`); the choice of 3 qubits per inner link was Digonto's decision of 2026-11-04 [Report 12 Terms]. It is the most literal encoding: what the Hamiltonian acts on is what the qubits hold.

### 5.2 Register

Per inner link, qubits $(q_{m'},q_m,q_j)$; codes written $q_jq_mq_{m'}$ [METHODS §3.2; paper Sec. "Twelve-qubit encoding"]:

$$
|0\rangle\to000,\quad|{+}{+}\rangle\to111,\quad|{+}{-}\rangle\to110,\quad|{-}{+}\rangle\to101,\quad|{-}{-}\rangle\to100.
$$

- The codes $001,010,011$ are don't-care. So 625 of the $2^{12}=4096$ inner codes are valid and 3471 are free.
- Each outer link uses 2 read-only qubits $(m_{\rm near},j)$: 16 outer qubits in total.
- **Paulo's basis.** It differs from the Clebsch–Gordan basis of §1.4 by a symmetric signed permutation per link, the adapter $V_P$. The cause is that Paulo expands in $D^{j*}$ rather than $D^j$ [METHODS §3.1]. Residual of the conversion: $2\times10^{-16}$ [paper].
- **Key structural fact.** A physical state is the image of a product of corner singlets. In this basis it is a *superposition* of inner codes entangled with the outer register: 3153 of the $3^8=6561$ outer patterns occur, each with 1 to 17 inner states, and together they span all 625 inner codes [paper; METHODS §4]. This is what makes the circuit expensive (§5.5).

### 5.3 How $H_E$ and $H_B$ act

- $U_E$ is one phase gate $P(-3\alpha/4)$ on the $q_j$ qubit of each inner link: 0 CX and 4 rotations [paper].
- $U_B$ is a port of Paulo's notebook, which implements $e^{+i\alpha_P{\rm Re\,Tr}U_P}$ with $\alpha_P=2\beta$. It runs in four stages:
  1. a Clifford-plus-Toffoli basis change of the colour indices at each corner, conditioned on the two $j$ qubits;
  2. Boolean flags computed on 22 clean ancillas: link-pair parities, an eight-input AND chain of relative-phase Toffolis, and pair-class flags;
  3. three controlled $X$ rotations with angles $-4\beta,-2\beta,-\beta$ on one link qubit;
  4. uncompute.
- The notebook's two two-control rotations were replaced by the exact sequence ${\rm rccx}\cdot{\rm crx}\cdot{\rm rccx}$ through one scratch ancilla. Here rccx is the relative-phase Toffoli: 3 CX and 4 T (Maslov, arXiv:1508.03273). Each crx lowers to 2 CX and 2 rotations, so $U_B$ has 6 rotations [paper]. Lean proves the identity ${\rm rccx}\cdot{\rm crx}\cdot{\rm rccx}={\rm ccrx}$ (`rccx_crx_rccx_eq_ccrx`) [METHODS §11.1].

### 5.4 General circuit counts and verification

| quantity | value | source |
|---|---|---|
| CX, first-order step | 294 | [Report 11 Table 1a] |
| rotations | 10 (4 electric + 6 magnetic) | [paper; Report 11 Table 1a] |
| $T_{\rm fixed}$ | 312 | [Report 11 Table 1a] |
| $T(10^{-6})$ at nominal angles | 952 | [Report 11 Table 1a] |
| $\bar T$ | $943.2\pm2.3$ | [Report 11 Table 1a] |
| qubits | 34 = 12 data + 22 ancillas; 50 with the 16 outer qubits | [Report 12 §2.2; Report 11 Table 1a] |
| error on all 433 states | $2.7\times10^{-13}$ (tolerance $10^{-10}$); leak 0; Gauss residual $3.9\times10^{-15}$ | [paper App. "General circuits"] |
| Lean | native-certified; the 433 count is kernel-checked | [Report 11 Table 1a; paper App. "Lean details"] |

- **Rejection tests.** Wrong targets are rejected with errors of order one: the opposite sign of $\alpha$ or $\beta$, the swapped product $U_EU_B$, and the second-order target [paper App. "General circuits"].
- **Like-for-like with Paulo's compiled $U_B$.** Both were run at $\beta=1$ through the same Qiskit Clifford+T pass at $\varepsilon=10^{-6}$. Both have 294 CX; the project's needs 662 T against 1162 T. The saving comes from 14 rotations reduced to 6, at the price of 16 extra fixed T [Report 1 §3.4; paper].

### 5.5 Why it is the most expensive general KS circuit we built

The plaquette must act on superpositions of 625 inner codes. In the spin-network basis it acts on 47 single codes. The general twelve-qubit circuit needs about 5.4 times the spin-network CX count [paper Sec. "Loop-string-hadron encoding", last paragraph].

---

## 6. Spin-network encoding — block A

### 6.1 The idea

Use a basis that is gauge invariant by construction. Label each physical state by the spins of the links plus, at each corner, *how* the four link ends are coupled to a singlet. This extra label is the *intertwiner*. With it, every physical state becomes one single basis code, and the plaquette becomes a simple pairing of codes.

The plaquette matrix elements come from SU(2) *recoupling* coefficients: the $6j$ symbols, which convert between two ways of coupling three spins. The source is Zache, González-Cuadra and Zoller, arXiv:2304.02527, PRL 131, 171902 (2023), Eq. (2) [METHODS §5]. The register follows Paulo's notes Sec. IV.B [METHODS-spinnet §1].

### 6.2 Point splitting and register

- **Point splitting.** Each corner $c$ is split into two three-valent vertices: one holds the two inner links, the other the two outer links. They are joined by a virtual link of spin $J_c$, the coupled spin of the inner pair, which equals that of the outer pair. The project calls this the *(inner $|$ outer) pairing* [METHODS §5; paper].
- **Register.** One qubit per link ($j=0\to|0\rangle$, $j=\tfrac12\to|1\rangle$) and one qubit per corner holding $[J_c=1]$ [METHODS-spinnet §1]:
  - 8 data qubits: 4 inner links and 4 corners;
  - 8 read-only outer qubits.
- **Why one corner qubit suffices.** $J_c=1$ needs all four links at the corner to be $\tfrac12$. The admissible $J$ at a corner never include both 0 and $\tfrac12$, so the map from labels to codes is injective. Lean proves both facts: `corner_jbit_injective`, `corner_bit_needs_four_half` [METHODS-spinnet §1].
- The 433 states are 433 distinct unit codes. 47 of the 256 data patterns occur; the other 209 are don't-care [METHODS-spinnet §1].

### 6.3 How $H_B$ acts: a matching

In this basis $H_B=-(\mathcal P+\mathcal P^{\mathsf T})$. The matrix element of $\mathcal P$ is a product of four recoupling coefficients $F$, one per corner [METHODS §5]:

$$
\langle\mathbf j',\mathbf J|\mathcal P|\mathbf j,\mathbf J\rangle=\prod_{c=0}^{3}F^{\,J_c\,j_{p(c)}\,j_{n(c)}}_{\;\frac12\;j'_{n(c)}\;j'_{p(c)}},\qquad
F^{\,j_1j_2j_{12}}_{\;j_3\,J\,j_{23}}=(-1)^{j_1+j_2+j_3+J}\sqrt{(2j_{12}+1)(2j_{23}+1)}\begin{Bmatrix}j_1&j_2&j_{12}\\j_3&J&j_{23}\end{Bmatrix}.
$$

The measured structure [METHODS §5; METHODS-spinnet §2; paper Eq. (sn-couplings)]:

- **Outer-blind.** $H_B$ is block-diagonal in the 8 outer spins, and every block is a restriction of one $47\times47$ matrix $K$, to $2.7\times10^{-17}$. A circuit exact on the 47 inner codes is therefore exact on all 433 states. This confirms the claim of Paulo's Fig. 2 for this pairing.
- **A matching.** $K$ pairs each of the 16 *bright* codes $y$ with $y\oplus1111$: all four inner spins flip and the corner bits stay. It annihilates the 31 *dark* codes, those with some $J_c=1$. The couplings are

$$
\kappa=-2\ \text{(vacuum pair }0000\leftrightarrow1111),\qquad-\tfrac12\ \text{(alternating pair }0101\leftrightarrow1010),\qquad+1\ \text{(six other pairs)}.
$$

- **Same operator as the electric basis.** The spin-network $H_B$ equals the electric-basis $H_B$ up to a diagonal sign matrix with 64 entries $-1$ (residual $2.7\times10^{-15}$) [paper]. The two are the same model in two bases.
- **The sign of $\beta$ is a convention.** The centre element $-\mathbb 1$ of SU(2) acting on one inner link maps $H_B\to-H_B$ and leaves $H_E$ and Gauss's law unchanged. So $U_B(-\beta)$ and $U_B(\beta)$ differ by a basis-sign choice. A "$-\beta$ rejected" test pins the codec's sign convention, not the physical sign of the coupling [METHODS-spinnet §2, audit 100 N1].

### 6.4 General circuit

On a bright pair the target is $e^{-i\beta\kappa X}$, where $X$ flips all four link bits. The construction has four parts [METHODS-spinnet §4; paper Sec. "Spin-network encoding"]:

1. **Frame.** Three CX gates on the link qubits write $q_0=j_b$, $q_1=j_b\oplus j_r$, $q_2=j_b\oplus j_t$, $q_3=j_r\oplus j_l$. The four-link flip becomes a single $X$ on $q_0$, and a Hadamard on $q_0$ turns it into $R_z(2\beta\kappa)$.
2. **Flags.** Seven clean ancillas hold Boolean functions of the data: bright, vacuum pair, alternating pair, and intermediate ANDs. They are computed with 14 relative-phase Toffolis.
3. **Phase walk.** Four $R_z$ rotations on $q_0$ between CX toggles from the flags. This is a Walsh series of the diagonal phase (Welch et al., arXiv:1306.3991):

$$
\theta(y)=\theta_{\rm c}+\theta_0(-1)^{f_0(y)}+\theta_1(-1)^{f_1(y)}+\theta_2(-1)^{f_2(y)},\qquad(\theta_{\rm c},\theta_0,\theta_1,\theta_2)=\big(-\tfrac72,-1,3,\tfrac32\big)\beta.
$$

   The angles are *solved* at build time, never typed in. They give phase 0 on dark codes, so no amplitude leaks into their invalid partners; $2\beta$ on the six ordinary pairs; $-4\beta$ on the vacuum pair; and $-\beta$ on the alternating pair. Least-squares residual: $4\times10^{-15}$.
4. **Undo.** Flags, Hadamard and frame are undone.

$U_E$ is $P(-3\alpha/4)$ on each inner-link qubit.

### 6.5 Counts, verification, Lean

| quantity | value | source |
|---|---|---|
| CX, first-order step | 54 ($14\times3$ from rccx + 12 plain CX) | [paper; Report 11 Table 1a] |
| rotations | 8 | [Report 11 Table 1a] |
| $T_{\rm fixed}$ | 56 | [Report 11 Table 1a] |
| $T(10^{-6})$ nominal | 566 | [Report 11 Table 1a] |
| $\bar T$ | $560.6\pm1.6$ | [Report 11 Table 1a] |
| qubits | 15 = 8 data + 7 ancillas; 23 with the outer register | [Report 12 §2.2; Report 11 Table 1a] |
| error on 433 states | $1.1\times10^{-14}$; leak 0; Gauss residual $5.5\times10^{-16}$; Qiskit-Aer statevector check $\le4.0\times10^{-15}$ | [paper App. "General circuits"] |
| Lean | "certified (compiled checker)" (= native-certified; paper tab:lean, audit 310 N21); the most complete Lean status of the five | [Report 11 Table 1a; paper App. "Lean details"] |

**What Lean proves for the spin network** [paper App. "Lean details"; METHODS-spinnet §7, §9]:

- the counts (47 inner codes, 16 bright, 31 dark, 8 pairs, 433 states) are kernel-checked;
- Lean computes $K$ from Racah's $6j$ formula in exact arithmetic and proves that it equals the circuit's table;
- the theorem `ub_exact_all_codes` states, as a Laurent-polynomial identity in $z=e^{i\beta/4}$, that the 48-gate $U_B$ list maps every valid inner code exactly to $e^{-i\beta K}$ applied to it, for every real $\beta$;
- the $H_B$ spectrum multiplicities $16,96,16,177,16,96,16$ are checked through 433 explicit eigenvectors.

What remains numerical: the agreement of the recoupling and electric-basis constructions, and the correspondence between Lean's gate matrices and Qiskit's.

**Comparison with Paulo's 15-qubit spin-network circuit**, at his angle $\beta=0.05$. Both have 4 rotations and 7 ancillas. The project's circuit has 54 against 68 CX, $T(10^{-6})=304$ against 316, and depth 67 against 90. Paulo's circuit equals $U_B(-\beta)$ in the project's signs, i.e. it uses the sign convention $(-1)^{2j_l}$ on the left link [paper; Report 3 Table, rows `paulo15` and `ours_beta_0_05`].

---

## 7. Loop-string-hadron (LSH) encoding — block A

### 7.1 The idea

The LSH formulation of Raychowdhury and Stryker (arXiv:1912.06133, Phys. Rev. D 101, 114502 (2020); qubit truncation in arXiv:1812.07554) rewrites SU(2) gauge theory so that every site carries only gauge-invariant integers. Its building blocks are *Schwinger bosons* (also called *prepotentials*): two harmonic oscillators at each link end, from which $U$ and $E$ are built. For pure gauge theory the integers are *loop numbers* $\ell_{ij}$, the units of flux running through a three-valent site from leg $i$ to leg $j$ [METHODS-lsh, jargon and L1].

Background sources listed in METHODS-lsh L1: arXiv:1804.01304 (pure-gauge point splitting), arXiv:1408.6331, arXiv:2009.11802 and arXiv:2212.14030 (LSH in 1+1 dimensions, formulation comparison and circuits). No published gate-level circuit for the 2+1-dimensional pure-gauge LSH plaquette was found (search of 2026-11-10), so the circuit is the project's own construction [METHODS-lsh L1].

### 7.2 Register and the Abelian Gauss law

- **Point splitting.** The same (inner $|$ outer) splitting as the spin network [METHODS-lsh L1].
- **Flux from loop numbers.** At a site with legs $(1,2,3)$ the fluxes $N_i=2j_i$ are [METHODS-lsh L2]

$$
N_1=\ell_{31}+\ell_{12},\qquad N_2=\ell_{12}+\ell_{23},\qquad N_3=\ell_{23}+\ell_{31}.
$$

- **Qubits.** With $j\le\tfrac12$ on physical links and $J\le1$ on virtual links, every loop number is 0 or 1, so each site uses 3 qubits:
  - 12 data qubits (four in-sites);
  - 12 read-only outer qubits (four out-sites);
  - 24 qubits in total [METHODS-lsh L2].
- **Flux cap.** Five site codes satisfy it: $\ell_{31}\ell_{23}\ell_{12}\in\{000,001,010,100,110\}$.
- **Abelian Gauss law (AGL).** The non-Abelian Gauss law is already built into the loop numbers. What remains is a simple Abelian condition: the flux of each inner and virtual link must agree at its two ends.
- **Counts by brute force** over the $5^8=390\,625$ site-valid states [METHODS-lsh L3]:
  - exactly **433** physical codes, the images of the 433 states of the other KS encodings;
  - 47 inner codes (16 bright, 31 dark);
  - without the flux cap, the AGL alone would admit 5920 states, so the cap is part of the rule.
- Both counts are kernel-checked in Lean from the LSH rules alone. The number 433 is thus proved twice, by the corner-fusion rule and by the LSH rule [paper; METHODS-lsh L10].

### 7.3 How $H_B$ and $H_E$ act

- **$H_B$.** The plaquette is built from the LSH loop operators, ladder factors and vertex factors of arXiv:1912.06133 alone, without $6j$ symbols or the electric basis [METHODS-lsh L4]:

$$
\mathrm{Tr}\,U_P=\mathrm{tr}\big(\mathcal V_{c_0}\mathcal V_{c_1}\mathcal V_{c_2}\mathcal V_{c_3}\big).
$$

  On the 47 inner codes the result equals the spin-network $K$ entry by entry: $\max|K_{\rm LSH}-K_{6j}|=1.8\times10^{-15}$, with no sign change. An independent Schwinger-boson Fock-space rebuild agrees to $3.6\times10^{-15}$ [paper].
- **$H_E$.** $H_E=\sum_\ell\tfrac{N_\ell}{2}(\tfrac{N_\ell}{2}+1)$, read off the loop numbers. Virtual links carry no electric energy [METHODS-lsh L4].
- **Why the splitting matters.** In the uniform splitting of Raychowdhury–Stryker, $H_B$ has the same spectrum (to $3.3\times10^{-15}$) but has 400 non-zero entries instead of 256, depends on the outer spins and touches 6 sites (18 qubits). No circuit was built for it [paper; METHODS-lsh L1].

### 7.4 General circuit: the transcoder

On a bright in-site the plaquette move is $s\mapsto s\oplus(1,0,0)\oplus w(s)(1,1,1)$ with $w=N_v\bmod2$. The eight bright pair classes have eight different 12-bit difference vectors. So no relabelling by CX gates alone reduces the move to a single $X$ (kernel-checked) [paper; METHODS-lsh L7].

The project therefore built a reversible map, which **the project calls the *transcoder*** $\mathcal T$. On each in-site, with $(x,y,z)=(\ell_{pn},\ell_{nv},\ell_{vp})$, it applies ${\rm cx}(y\to z)$, ${\rm cx}(y\to x)$ and ${\rm rccx}(z,x\to y)$:

$$
z'=w_c,\qquad x'=2j_{n(c)},\qquad y'=[J_c=1].
$$

After $\mathcal T$ the data register holds the spin-network code plus four redundant parities. $\mathcal T$ costs 5 CX and 4 T per site: 20 CX and 16 T in total, with no ancilla. Then [paper Eq. (lsh-UB)]

$$
U_B=\mathcal T^\dagger\,\big[\mathcal F\,H\,\mathcal G\,\Omega\,\mathcal G^{-1}\,H\,\mathcal F^{-1}\big]\,\mathcal T,
$$

i.e. the spin-network construction of §6.4 on the transcoded wires, with the same angles $(-\tfrac72,-1,3,\tfrac32)\beta$.

The electric layer inside the step acts on the four transcoded link wires. This is allowed because $\mathcal T$ permutes basis states up to a diagonal phase [paper].

### 7.5 Counts, verification, Lean

| quantity | value | source |
|---|---|---|
| CX, first-order step | 94 (54 spin-network core + 40 for $\mathcal T,\mathcal T^\dagger$) | [paper; Report 7 §3.4] |
| rotations | 8 | [Report 11 Table 1a] |
| $T_{\rm fixed}$ | 88 (56 core + 32 transcoders) | [Report 11 Table 1a; paper] |
| $T(10^{-6})$ nominal | 598 | [Report 11 Table 1a] |
| $\bar T$ | $592.6\pm1.6$ | [Report 11 Table 1a] |
| qubits | 19 = 12 data + 7 ancillas; 31 with the outer register | [Report 12 §2.2; Report 11 Table 1a] |
| error on 433 states | $1.6\times10^{-14}$; leak 0; Gauss residual $5.4\times10^{-16}$ | [paper App. "General circuits"] |
| Lean | native-certified (31-qubit circuit, 252 gates); kernel-checked: $\mathcal T$ is a bijection from the 47 LSH codes onto the 47 spin-network codes, the coupling tables agree, the ancillas return clean | [Report 11 Table 1a; paper App. "Lean details"] |

The register overhead of LSH over the spin network is exactly the transcoder, $+40$ CX and $+32$ T, for every spin-network circuit placed inside it. This was verified for five designs, whose wrapped $U_B$ have 74 to 94 CX [paper; METHODS-lsh L8].

---

## 8. Rishon encoding: SU(2) quantum link model plus determinant term — block B, a different model

### 8.1 The idea, and why it is a different model

A *quantum link model* (QLM) replaces the link variable by operators on a finite-dimensional link space *from the start*. There is no truncation of an infinite space. Here the link space is built from fermions called *rishons* that sit at the two ends of the link. Sources [METHODS-rishon R1; paper Sec. "Rishon encoding"]:

- Brower, Chandrasekharan and Wiese (BCW), arXiv:hep-th/9704106, Secs. 2 and 4;
- Wiese, arXiv:1305.1602, Sec. 4.3;
- Banerjee et al., arXiv:1211.2242 (the $N=2$ determinant).

**Why it is a different theory.** Each link has 4 fermion modes, $c_{L,i}$ and $c_{R,i}$ ($i=1,2$ is the colour; $L$ is the start, $R$ the end), and the rishon number is fixed to 2. That leaves $\binom42=6$ states per link, against 5 for KS at $j_{\max}=\tfrac12$. The extra state is a *second singlet*. The three ways two rishons sit on a link are labelled by **the project's names "link types"** [METHODS-rishon jargon]:

- $A$: both rishons at the start;
- $B$: both at the end;
- the quartet $Q$: one at each end, $j_L=j_R=\tfrac12$.

$A$ and $B$ are both singlets ($j=0$).

**What QLMs need to reach ordinary gauge theory.** Quantum link models reach ordinary gauge theory only through dimensional reduction from an extra dimension (BCW, arXiv:hep-th/9704106; Brower et al., arXiv:hep-lat/0309182), not on one fixed plaquette [Report 11 §3.1; METHODS §13.5].

### 8.2 Link algebra and Hamiltonian

The link operators are [METHODS-rishon R1; paper Eq. (rishon-link)]:

$$
U_{ij}=c_{L,i}\,c^\dagger_{R,j},\qquad L_a=\sum_{ij}(T_a)_{ij}c^\dagger_{L,i}c_{L,j},\qquad R_a=\sum_{ij}(T_a)_{ij}c^\dagger_{R,i}c_{R,j},\qquad \det U=2\,c_{L1}c^\dagger_{R1}c_{L2}c^\dagger_{R2}.
$$

These satisfy the same commutators with $L_a$ and $R_a$ as in KS (§1.2). $U$ moves one rishon from the start to the end: $A\to Q\to B\to0$.

The Hamiltonian, in the normalisation of §1.6 [METHODS-rishon R13; paper Eq. (rishon-H)]:

$$
H=\frac{g^2}{2}H_E+\frac{1}{g^2}H_B+\lambda_DH_D,\qquad
H_E=\sum_\ell\tfrac12\sum_a(L_a^2+R_a^2)_\ell,\qquad
H_D=\sum_{\ell=1}^{12}\big(\det U_\ell+\det U_\ell^\dagger\big).
$$

- **$H_E$** equals $j(j+1)$ on every link: 0 on $A$ and $B$, $\tfrac34$ on $Q$. The electric layer therefore has the KS form.
- **$H_B$** has the KS form $-({\rm Tr}\,U_P+{\rm h.c.})$ with the rishon $U$.
- **The determinant ("det") term and why it is there.** Without it, the dynamics conserves an extra U(1) charge at every corner. The model is then the U(2) rather than the SU(2) QLM [paper; Wiese arXiv:1305.1602]. The det term breaks that U(1) and keeps the SU(2) Gauss law: $[L_a,\det U]=[R_a,\det U]=0$. Digonto decided on 2026-11-10 that it is part of the model [METHODS-rishon R13].
- **What the det term does on one link.** $H_D=2(|A\rangle\langle B|+|B\rangle\langle A|)$: it moves both rishons to the other end. Its eigenvalue is $+2$ on $(A+B)/\sqrt2$, $-2$ on $(A-B)/\sqrt2$ and 0 on the quartet. It commutes with $H_E$.
- **Only $|\lambda_D|$ matters.** A map $S$ sends $H_D\to-H_D$ and leaves $H_E$ and $H_B$ unchanged (checked to $2\times10^{-16}$) [paper].
- **Gauss's law.** Only the SU(2) Gauss law is imposed, built from the rishon end bilinears [METHODS-rishon R1].

### 8.3 Register: Jordan–Wigner

The *Jordan–Wigner (JW) map* is the standard way to represent fermion modes on qubits: one qubit per mode, plus a string of $Z$ gates that produces the fermionic minus signs. Here [METHODS-rishon R2; paper]:

- **Size.** 12 links $\times$ 4 modes = **48 qubits**: 16 for the inner links and 32 for the outer links.
- **Link-contiguous ordering.** The modes of each link sit on consecutive qubits $(L_1,L_2,R_1,R_2)$. With this ordering every bilinear of one link ($U_{ij}$, $L_a$, $R_a$, $\det U$) is a 4-qubit operator on that link alone, because the JW strings cancel outside the link. Lean proves this property, called *string-freeness*.
- **Valid codes.** 6 of the 16 bit patterns per link are valid: $A=1100$, $B=0011$ and four quartet codes. So there are $6^4=1296$ valid inner codes, which the project calls the *inner codes*.
- **Inner span.** The span of the inner parts of all physical states is the whole 1296-dimensional code space [METHODS-rishon R3].

### 8.4 Physical-state count: 38 432

The link type fixes the end spins ($A,B\to0$, $Q\to\tfrac12$). So the Gauss kernel factorises over corners, and the corner count is the KS fusion count. Because every $j=0$ link has two singlet types [METHODS-rishon R3; paper Eq. (rishon-count)]:

$$
N_{\rm phys}=\sum_{j\in\{0,\frac12\}^{12}}\ \prod_c n_c(j)\;2^{\#\{\ell:\,j_\ell=0\}}=38\,432 .
$$

In words: the 433 KS states, each weighted by $2^{n_0}$, where $n_0$ is the number of singlet links. The count was confirmed by three numerical routes and by a Lean kernel computation (`card_rishon_physical`). The closed sector has $4352=2^8\times17$ states, also kernel-checked [METHODS-rishon R8].

### 8.5 Structure of $H_B$ and the closed block

- **Heights.** **The project defines *heights*** $h(A)=0$, $h(Q)=1$, $h(B)=2$ on $b,r$ and the reverse on $t,l$. Then $W$ raises all four heights by one, so $W^3=0$ [METHODS-rishon R4].
- **Bright pairs.** On the 1296 inner codes $H_B$ decomposes exactly into 81 *bright pairs* with couplings $\kappa_p\in\{1\,(32\times),\ 2\,(48\times),\ 4\sqrt2\,(1\times)\}$. It does not touch the remaining 990 codes. So $U_B(\beta)$ is a product of 81 commuting two-level rotations by angles $2\kappa_p\beta$ [METHODS-rishon R4; paper Eq. (rishon-pairs)].
- **The closed bright block** is $\{|{\rm vac}_A\rangle,|\ell\rangle,|{\rm vac}_B\rangle\}$, with $\langle\ell|{\rm Tr}\,U_P|{\rm vac}_A\rangle=4$ against 1 in KS. The closed levels at $\lambda_D=0$ are therefore

$$
0\quad\text{and}\quad\tfrac34g^2\pm\sqrt{\tfrac9{16}g^4+32g^{-4}}\qquad\text{instead of KS's}\qquad\tfrac34g^2\pm\sqrt{\tfrac9{16}g^4+4g^{-4}}
$$

  [METHODS-rishon R4]. $\beta$ is deliberately *not* rescaled to absorb the factor 4; the models are compared at equal angles only as a convention [paper].

### 8.6 Trotter step with three layers

The det layer has the angle $\eta=\lambda_D\,\delta t$. Because $[H_D,H_E]=0$ there are still only two non-commuting groups [METHODS-rishon R13; paper Eq. (rishon-step)]:

$$
U_1=U_B(\beta)\,U_D(\eta)\,U_E(\alpha).
$$

- Nominal triple: $(\alpha,\beta,\eta)=(0.37,0.61,0.29)$; alternates $(0.91,0.23,0.53)$ and $(1.70,1.00,1.07)$.
- The nominal $\eta$ corresponds to $\lambda_D=0.4316$ at $g^2=1.1014$. This is a generic test value, not a physical coupling [Report 5 addendum §5; paper].
- The two-layer unit $U_BU_E$ is the $\lambda_D=0$ limit, and it is what the compression loop worked on [Report 11 §3.6].

### 8.7 General circuit

[METHODS-rishon R7, R14; paper Sec. "General circuit" (rishon)]

- **$U_E$.** On a valid code a link is of type $Q$ exactly when $n_{L_1}\oplus n_{L_2}=1$. The layer is CX, $P(-3\alpha/4)$, CX per inner link: 8 CX and 4 rotations.
- **$U_B$.** For each bright pair:
  1. a Clifford frame maps $u_p,v_p$ to two codes that differ in one pivot bit;
  2. $R_x(-2\kappa_p\beta)$ acts on the pivot, controlled on the bits that distinguish the pair from every other valid code;
  3. the frame is undone.

  The multi-controls use a Toffoli ladder on 10 clean ancillas. Cost: 10 094 CX, 162 rotations, $T_{\rm fixed}=10\,218$. The circuit is exact at every $\beta$ by construction.
- **$U_D$.** A per-link gadget with 8 CX, 2 rotations and no ancilla. Two rotations per link is the minimum, because the link operator has three distinct eigenphases; 8 CX is not proved minimal. The inner layer costs 32 CX, 8 rotations and $T(10^{-6})=496$.

### 8.8 Counts, verification, Lean

| quantity | two layers $U_BU_E$ | three layers $U_BU_DU_E$ | source |
|---|---|---|---|
| CX | 10 102 | 10 134 | [Report 11 Table 1a] |
| rotations | 166 | 174 | [Report 11 Table 1a] |
| $T_{\rm fixed}$ | 10 218 | 10 218 | [Report 11 Table 1a] |
| $T(10^{-6})$ nominal | 20 650 | 21 146 | [Report 11 Table 1a] |
| $\bar T$ | $20\,620.2\pm58.8$ | $21\,121.0$ (no s.e. quoted) | [Report 11 Table 1a] |
| qubits | 26 touched (16 data + 10 ancillas); 58 with the 32 outer qubits | 58 | [Report 12 §2.2; Report 11 Table 1a] |
| error | $4.1\times10^{-13}$ | $5.0\times10^{-13}$ | [Report 12 §2.2] |
| Lean | native-certified (three-angle checker) | certified by composition of two certificates (not a single Lean theorem) | [Report 11 Table 1a; METHODS-rishon R16] |

**Why the general circuit is so long.** Each of the 81 two-level rotations is a multi-controlled rotation over the 16-qubit inner register. Report 6 shows that this is not intrinsic: the compression loop reduced the unit to 216 CX [paper; Report 11 Table 1b].

**Verification on the inner codes.** The dense physical-state check would need more than 20 GB of memory at 38 432 states. Instead, for a circuit that never touches the outer qubits, the output parts belonging to different outer patterns are orthogonal. So an error bound on the 1296 inner codes bounds the error on every physical state [paper Eq. (rishon-inner); METHODS-rishon R6]. Because the inner span is the full code space, the condition is also necessary. Gauss's law of the outputs is checked in addition on 273 sampled states (seed 20261104) [paper].

**Lean.** Kernel-checked [paper App. "Lean details"; METHODS-rishon R8]:

- the counts 38 432 and 4352;
- the anticommutation relations, string-freeness, the 6-state sector, $U$ as the ladder $A\to Q\to B$, and $\det U=2U_{11}U_{22}$;
- $U_E$ on all 1296 codes.

Native-certified: the bright-pair decomposition. The three-angle checker needs a third formal variable $z_\gamma=e^{i\sqrt2\beta/d}$ for the angle $8\sqrt2\beta$.

---

## 9. Fuzzy encoding: fuzzy gauge theory — block C, a different model

### 9.1 The idea, and why it is a different model

The *fuzzy gauge theory* of Alexandru, Bedaque, Carosso, Cervia, Murairi and Sheng (arXiv:2308.05253) replaces the link wavefunction $\Psi(U)$ by a finite complex matrix $\Psi\in\mathbb C^{4\times4}$. Each matrix element of $U$ becomes a $4\times4$ matrix. The link space is therefore 16-dimensional from the start and maps onto 4 qubits with no unused codes [METHODS-fuzzy F1; paper Sec. "Fuzzy encoding"].

- **Design aim.** Unlike truncated KS, the model is built so that its energy gap *closes* at weak coupling [paper]. §11.4 checks this on one plaquette.
- **Continuum limit.** Whether the model has the correct continuum limit is, by its authors' account, a conjecture that is difficult to settle (arXiv:2308.05253, Secs. IV and VI). One plaquette cannot test it [Report 11 §3.1].
- **Hamiltonian source.** The project uses the Hamiltonian of a one-page note by Bedaque (`refs/fuzzy/fuzzy-hamiltonian-digonto.pdf`). It is the paper's Hamiltonian (Eqs. 34–37) including its second kinetic term [METHODS-fuzzy header; Report 9 §1].

### 9.2 Link operators

Following arXiv:2308.05253 [METHODS-fuzzy F2; paper]:

- The building blocks are $\Gamma_0$, $\Gamma_A$, $\Gamma_5={\rm diag}(1,1,-1,-1)$, $T^A_R=\tfrac12{\rm diag}(\sigma^A,0)$ and $T^A_L=\tfrac12{\rm diag}(0,\sigma^A)$.
- The generators act by commutators, $\mathcal J^A_{L,R}\Psi=[T^A_{L,R},\Psi]$. METHODS-fuzzy writes $\mathcal T$ where the paper writes $\mathcal J$.
- The link operator acts by left multiplication, $\mathcal U_{ij}\Psi=\mathbb U_{ij}\Psi$, with $\mathbb U_{ij}=\delta_{ij}\Gamma_0-i\sigma^A_{ij}\Gamma_A$.
- **Representation content.** The link space decomposes as $2(0,0)\oplus2(\tfrac12,\tfrac12)\oplus(1,0)\oplus(0,1)$ under SU(2)$\times$SU(2): *two* singlets, *two* flux quartets, and two "spin-1" triplets that KS at $j_{\max}=\tfrac12$ does not have.
- **Two kinetic terms**, in Pauli form on $(q_1q_2|q_3q_4)$:

$$
\mathcal K_1=\tfrac32-\tfrac14(X_2X_4-Y_2Y_4+Z_2Z_4)(1+Z_1Z_3),\qquad
\mathcal K_2=-X_1X_3+Y_1X_2Y_3X_4-Y_1Y_2Y_3Y_4+Y_1Z_2Y_3Z_4 .
$$

  - Spectra: $\mathcal K_1\in\{0^{(2)},\tfrac32^{(8)},2^{(6)}\}$ and $\mathcal K_2\in\{-4,-2^{(4)},0^{(6)},2^{(4)},4\}$.
  - The two commute, $[\mathcal K_1,\mathcal K_2]=0$.
- **Flavour.** The *flavour* operator is $F=Z_3$, i.e. $\Psi\mapsto\Psi\Gamma_5$. It commutes with $\mathcal U$, $\mathcal J$ and $\mathcal K_1$ but anticommutes with $\mathcal K_2$. This fact drives statement A of §11.3.

### 9.3 Hamiltonian and its choices

[METHODS-fuzzy F3; paper Eq. (fuzzy-H)]

$$
H^{\rm fz}=\frac{g^2}{4}\sum_{\ell=1}^{12}\big(\mathcal K_1(\ell)+r\,\mathcal K_2(\ell)\big)-\frac{2}{g^2}\,\square,\qquad
\square=\sum_{ijkm}\mathcal U_{ij}(b)\,\mathcal U_{jk}(r)\,\mathcal U_{mk}(t)^\dagger\,\mathcal U_{im}(l)^\dagger .
$$

- **Electric normalisation.** On a flux link $\tfrac{g^2}{4}\mathcal K_1=\tfrac38g^2$, exactly the KS cost of $j=\tfrac12$. The $(1,0)$ and $(0,1)$ states cost $\tfrac12g^2$, a value KS at $j_{\max}=\tfrac12$ does not have [paper].
- **The ratio $r$.** $r=\kappa_2/\kappa_1$ is fixed by neither the paper nor the note. The project takes $r=1$ and also tests $r=0$, the $\mathcal K_1$ theory.
- **Plaquette sign.** The project takes $H_B^{\rm fz}=-(\square+\square^\dagger)=-2\square$, the KS sign.
- Both choices are coordinator defaults that Digonto accepted on 2026-11-22 [Report 12 §4; Report 9 §5].
- **Gauss orientation.** The orientation of the paper is not a free convention. With it, $\square$ commutes with all corner generators on the full 65 536-dimensional inner space; the reversed orientation gives a commutator of norm 1.0 [paper].

### 9.4 Physical-state count: 101 197 218

$\mathcal K_2$ breaks flavour, so the physical set is the full Gauss kernel: both flavour sectors, and all 4 qubits per link are needed. Counted by a corner rule and independently by a Haar-measure character integral, the counts are [METHODS-fuzzy F4; paper]:

| sector | physical states |
|---|---|
| isolated plaquette (no outer links) | 50 |
| outer-vacuum sector | 12 800 |
| 12 links, far ends fixed | **101 197 218** |
| far ends weighted by their dimension | 6 767 266 914 |

Lean kernel-checks the corner-rule evaluation of all four counts. That the corner rule equals the dimension of the Gauss kernel is a Clebsch–Gordan argument, checked numerically by two routes but not in Lean [paper App. "Lean details"].

### 9.5 Register and Trotter step

- **Register.** Link $\ell$ occupies qubits $4\ell,\dots,4\ell+3$ in the order $b,r,t,l,o_0,\dots,o_7$: **48 qubits**, 16 for the inner links [METHODS-fuzzy F1].
- **Layers** [METHODS-fuzzy F3; paper Eq. (fuzzy-layers)]:

$$
U_E(\alpha)=\bigotimes_\ell e^{-i\frac{\alpha}{2}\mathcal K_1(\ell)},\qquad
U_K(\alpha_2)=\bigotimes_\ell e^{-i\alpha_2\mathcal K_2(\ell)},\ \ \alpha_2=\frac{r\alpha}{2},\qquad
U_B(\beta)=e^{+2i\beta\square}.
$$

  METHODS calls $\alpha_2$ "$\kappa_2$". The first-order step is $U_BU_KU_E$, with the kinetic layers first.
- **Outer kinetic factors.** They commute with everything and form a separate outer row. Unlike KS, they are genuine 4-qubit blocks, because $\mathcal K_1$ and $\mathcal K_2$ are not diagonal in the computational basis [paper].

### 9.6 General circuit

[METHODS-fuzzy F5; paper Sec. "General circuit" (fuzzy)]

- **Kinetic layers.** Per link, a fixed Clifford basis change diagonalises the Pauli strings, followed by one $R_z$ per string in a CX ladder:
  - $U_E$: 18 CX and 6 rotations per link;
  - $U_K$: 18 CX and 4 rotations per link.
- **Magnetic layer.**
  - $\square$ acts on the 8 row qubits of the inner links only.
  - It is a sum of 64 Pauli strings with coefficients $\pm\tfrac18$, with spectrum $\{0^{(174)},\pm1^{(16)},\pm2^{(24)},\pm4\}$.
  - Three CX expose three conserved parities $p_k=q_1^b\oplus q_1^{\ell_k}$. In each of the 8 parity sectors, $\square$ is a flag flip times a fixed matrix $A_p\Sigma_pB_p^\dagger$.
  - The fixed sector unitaries $A_p$, $B_p$ turned out to be Clifford, so the only angle-dependent gates are 8 controlled $R_x(-4\beta\sigma)$, i.e. 16 rotations. 7 work qubits are returned clean.
  - A generic synthesis of the same $256\times256$ unitary was estimated at about 31 000 CX and 37 000 rotations and not pursued.
  - The circuit targets the *exact* exponential. A four-cluster factorisation of the plaquette is not a substitute: it lies at distance 1.989 from $e^{2i\beta\square}$ at $\beta=0.61$ [paper].

### 9.7 Counts, verification, Lean

| circuit (inner links, $r=1$, nominal angles) | qubits | CX | rotations | $T_{\rm fixed}$ | $T(10^{-6})$ | source |
|---|---|---|---|---|---|---|
| $U_E$ | 16 | 72 | 24 | 0 | 1584 | [paper Table "fuzzy-general"] |
| $U_K$ | 16 | 72 | 16 | 0 | 992 | [same] |
| $U_B$ | 23 (as a unit: 8 row + 7 work = 15) | 1718 | 16 | 1826 | 2822 | [same; Report 12 §3.1] |
| first-order step | 23 (16 data + 7 work) | 1862 | 56 | 1826 | 5398 | [same; Report 11 Table 1a] |
| outer row (8 links) | +32 | 288 | 80 | 0 | 5152 | [same] |

- **$\bar T$ of the step.** $5336.2\pm17$. This is a sum of per-unit means ($2821.0+4\times628.8$), not one average over a common angle set [Report 11 Table 1a, §3.6].
- **Verification.** Exactness as a full unitary on the data space implies exactness on every physical state, so the $10^8$ physical states are never enumerated.
  - The one-link kinetic circuits are checked as complete $16\times16$ unitaries: errors $4.3\times10^{-16}$ ($U_E$) and $1.5\times10^{-15}$ ($U_K$).
  - $U_B$ is checked as a complete $256\times256$ block: error $3.8\times10^{-14}$.
  - The 16-qubit composed step is too big for a dense check. It is verified layer by layer and, as a whole, on 40 seeded inputs (seed 20261104): error $1.0\times10^{-14}$, Gauss residual $5.2\times10^{-15}$. The composed step is therefore *sampled*, not exactly verified [paper App. "General circuits"; Report 12 §2.2].
- **Lean.** 18 kernel-checked theorems over exact Gaussian-integer matrices establish the link algebra, and 5 more establish the counts. **No per-circuit certificate exists (`n_a`)**: the certificate exporters were not ported to this encoding [paper App. "Lean details"].
- **Provenance caveat.** The general fuzzy numbers come from a commit with uncommitted changes (`8e71c38`, "dirty tree"). Tester 301 reproduced them to identical numbers [Report 12 §4].

---

## 10. Same model or different models: the three blocks

### 10.1 The definition

The paper defines [paper Sec. "Gauss's law and physical states", last paragraph]:

- two encodings describe the **same model** if their physical states and Hamiltonians are related by a change of basis, so that every spectrum and transition amplitude agrees;
- otherwise they describe **different models**.

| block | encodings | model | physical states | source |
|---|---|---|---|---|
| A | twelve, spin network, LSH | KS, $j_{\max}=\tfrac12$ | 433 each | [Report 11 §3.1] |
| B | rishon | SU(2) QLM with det term $\lambda_DH_D$ | 38 432 | [Report 11 §3.1] |
| C | fuzzy | fuzzy gauge theory, $\mathcal K_1+r\mathcal K_2$, $r=1$ | 101 197 218 (far ends fixed) | [Report 11 §3.1] |

### 10.2 Evidence that block A is one theory

[Report 11 §3.4 3a; paper Sec. "Same model"]

- **Spectra.** The 433 sorted levels of $H(g^2)$, built by the three encodings' own code, agree to $2.8\times10^{-14}$, $1.2\times10^{-14}$ and $2.7\times10^{-14}$ at $g^2=0.5,1,2$ (tolerance $10^{-10}$).
- **Bases differ by signs only.** The spin network and LSH each carry 64 minus signs relative to the twelve-qubit basis. A target is moved between conventions as $T_{s\to d}=D_sD_dV_sD_dD_s$, with $D={\rm diag}(\pm1)$.
- **Cross-verdicts** (**a project label**: one encoding's circuit judged against another encoding's target). All nine pass, with errors $\le2.7\times10^{-13}$.
- **Negative control.** A foreign target shifted to $\beta+10^{-6}$ is rejected at the predicted $2.0\times10^{-6}$ (window $[1.9,2.1]\times10^{-6}$).
- **Caveat** (audit 309 N5). A cross-verdict follows from the circuit's own verdict plus the agreement of targets, by the triangle inequality. It is a consistency check, not independent evidence [Report 12 §3.3].

### 10.3 Why gate counts cannot be compared across blocks

The rishon step acts on 38 432 states with a different Hamiltonian; the fuzzy step on 101 197 218 states with yet another; a KS step on 433. The circuits implement *different unitaries on different registers* [Report 11 §3.2, §3.5].

A statement like "rishon needs 216 CX where the spin network needs 31" compares the costs of simulating two different physical systems. It says nothing about which way of *encoding the same physics* is cheaper. The reports therefore print the warning **"Ratios between rows of different blocks are not efficiency statements"** [Report 12 §3.1] and quote percentages only within one row.

Within block A the comparison is like for like, with one caveat: the registers differ (50, 23 and 31 qubits for the general circuits). That difference is part of what an encoding is [Report 11 §3.5].

### 10.4 What else is not comparable

Each item below differs because the physics differs, not because an encoding is defective [Report 11 §3.4 3e; METHODS §13.5; paper Sec. "What is not comparable"]:

- the state counts;
- closed-sector spectra at equal $g^2$, outside the relations of §11. For example, the lowest closed level at $g^2=1$ is $-1.3860$ (KS), $-4.9564$ (rishon, $\lambda_D=0$), $-6.5251$ (fuzzy, $r=0$) and $-6.6389$ (fuzzy, $r=1$) [Report 11 §3.4 3d];
- one-step unitaries at equal angles: the rishon step lies at operator-norm distance 1.990 from the KS step at the nominal angles;
- shared observables after one step, which differ at order one;
- gate counts across blocks;
- any continuum-limit claim.

---

## 11. Exact relations between the models (project results, attribution decided 2026-11-20)

Four derivations were made in the project's planning research (`reports/research/006`), checked numerically (`reports/tests/421`, `422`), and — for the rishon coefficient — re-derived by hand in audit 305. Digonto decided on 2026-11-20 to state them as results of this project. None was found in the literature searched [Report 11 §4; Report 12 §3.4]. For the rishon link, the representation content (two singlets and one quartet) is already known (arXiv:hep-th/9704106). What the project adds there is the explicit isometric embedding with its exact identities and leaks [paper Introduction, item 5].

Vocabulary [Report 11 Terms]:

- An *isometry* is a matrix $V$ (the paper writes $\iota$) with $V^\dagger V=\mathbb 1$. It embeds a small space into a larger one without changing lengths.
- The *compression* of an operator $X$ is $V^\dagger XV$: what $X$ looks like seen from inside the small space.
- The *leak* is $(\mathbb 1-VV^\dagger)XV$: the part of $X$ acting on the small space that lands outside it.

### 11.1 Derivation 1: the KS link is an exact compression of the rishon link and of the fuzzy link

**The idea.** Both model links are 16-dimensional:

- for rishon, the full 4-mode Fock space of 4 qubits, of which 6 states form the 2-rishon sector;
- for fuzzy, the $4\times4$ matrices.

Both contain gauge-invariant singlets. Pick one normalised singlet $s$ as the image of the KS vacuum. Define the images of the four KS flux states by acting with the model's own $U_{ab}$ on $s$. Then everything the KS link operators do is reproduced exactly inside the 5-dimensional image [METHODS §13.2; paper Sec. "The KS link as an exact compression"].

**Construction.** $V$ ($16\times5$) is defined by

$$
V|0\rangle=s,\qquad V\,\sqrt2\,U^{\rm KS}_{ab}|0\rangle=\sqrt2\,U_{ab}\,s/c\qquad(|c|=1).
$$

**Result.** To rounding:

$$
V^\dagger V=\mathbb 1,\quad V^\dagger U_{ab}V=c\,U^{\rm KS}_{ab},\quad V^\dagger L_aV=L_a^{\rm KS},\quad V^\dagger R_aV=R_a^{\rm KS},\quad V^\dagger H_E^{\rm link}V=j(j+1),\quad[VV^\dagger,L_a]=[VV^\dagger,R_a]=0.
$$

The plaquette carries exactly one factor of $U$ per link, and the phases $c\,c\,\bar c\,\bar c$ cancel around the loop. So

$$
(V^{\otimes4})^\dagger\,W\,V^{\otimes4}=W^{\rm KS}.
$$

**Numbers.** Six embeddings were checked [Report 11 §3.4 3b; paper Table "rel-embed"]:

| model, image of the vacuum $s$ | residual of the identities | squared link leak | squared plaquette leak |
|---|---|---|---|
| rishon, $(A\pm B)/\sqrt2$ | $4.7\times10^{-16}$ | $\tfrac12$ | 15 |
| fuzzy, $\tfrac12\mathbb 1$ or $\tfrac12\Gamma_5$ | $3.1\times10^{-16}$ | $\tfrac12$ | $\tfrac{33}{8}$ |
| fuzzy, $(\mathbb 1\pm\Gamma_5)/(2\sqrt2)$ | $4.7\times10^{-16}$ | 1 | 4 |

- The tolerance for the residuals is $10^{-12}$; the exact leak values are checked to $10^{-6}$.
- An independent tester rebuilt each $V$ by solving the intertwiner equations $L_aV=VL_a^{\rm KS}$, $R_aV=VR_a^{\rm KS}$ as a null-space problem. It reproduced $V$ to $\le1.9\times10^{-14}$ [paper].

**What this does and does not say. This is the most important caveat of the chapter.**

- Restricted to the 433 embedded states, the *link operators* and the KS parts $H_E$ and $H_B$ of both models equal the KS ones exactly.
- But the *full model Hamiltonians do not reduce to KS* [paper Sec. "The KS link as an exact compression"]:
  - the rishon det term adds $\pm2\lambda_D$ per singlet link;
  - the fuzzy term $\tfrac{g^2}{4}r\mathcal K_2$ adds $\tfrac{g^2}{4}r[8j(j+1)-4]$ per link on the $\tfrac12\mathbb 1$ copy and the opposite on the $\tfrac12\Gamma_5$ copy.
- Above all, $H_B$ *leaks* out of the embedded space, and the leaks are of order one, not small. On the 38 432 rishon states the two-sided leak is $\|(\mathbb 1-P)H_BP\|_2=\sqrt{28}\simeq5.29$. At the nominal angles the rishon one-step unitary is at distance 1.990 from the KS step [Report 11 §3.4 3b; paper].
- So: the models share the link algebra after compression, but have different dynamics.

### 11.2 Derivation 2: rishon reaches KS in a large-determinant limit

**The idea.** The rishon link has one state too many: two singlets $(A\pm B)/\sqrt2$ against one in KS. The det term is diagonal in exactly that singlet pair, with eigenvalues $\pm2$. So a large det coupling can push one singlet far up in energy and leave a KS-like low-energy band. This is possible because the rishon link has a free gauge-invariant operator ($H_D$) that distinguishes the two singlets [METHODS §13.3].

**The three-coupling family.** Give the rishon Hamiltonian three independent couplings, $H=c_EH_E+c_BH_B+\lambda_DH_D$, on the 38 432 states. The gauge-invariant link operators are spanned by the projectors $P_+$, $P_-$ and $P_Q$ onto $(A+B)/\sqrt2$, $(A-B)/\sqrt2$ and the quartet, with

$$
H_E^{\rm link}=\tfrac34P_Q,\qquad H_D^{\rm link}=2(P_+-P_-).
$$

Choose [Report 11 §3.4 3c; paper Eq. (rel-limit)]:

$$
\lambda_D=-L,\qquad c_E=\frac{g^2}{2}-\frac{8L}{3},\qquad c_B=\frac{1}{g^2},\qquad L>0 .
$$

**Why these choices.** One link then costs:

- $-2L$ in $P_+$: no electric energy, det eigenvalue $+2$ times $\lambda_D=-L$;
- $\tfrac34c_E=\tfrac38g^2-2L$ in $P_Q$: the det term is zero on the quartet;
- $+2L$ in $P_-$: det eigenvalue $-2$ times $\lambda_D=-L$.

After a shift of $+2L$ per link the link levels are $\{0,\ \tfrac38g^2,\ 4L\}$. That is the KS link at $j_{\max}=\tfrac12$ (singlet at 0, flux at $\tfrac{g^2}{2}\cdot\tfrac34$) plus one extra state at $4L\to\infty$. The $-\tfrac{8L}{3}$ in $c_E$ exists precisely to keep the quartet level at the KS value while the singlet is pulled down. The shift for all 12 links is $24L$, hence "$H+24L$".

**First order.** By derivation 1 with $s=(A+B)/\sqrt2$, the effective Hamiltonian on the band with no link in $P_-$ is *exactly* KS.

**Second order.** The leading correction comes from the Schrieffer–Wolff transformation. This is degenerate perturbation theory that eliminates the coupling between a low-energy band and high-energy states order by order (Bravyi, DiVincenzo, Loss, arXiv:1105.0675). The term is

$$
-\frac{1}{g^4}\,P\,H_B\,\bar P\,(H_0-E)^{-1}\,\bar P\,H_B\,P=O(1/L),
$$

where $P$ projects on the band, $\bar P=\mathbb 1-P$, $H_0=c_EH_E+\lambda_DH_D$, and $E$ is the band energy. So the 433 lowest levels of $H+24L$ tend to the 433 KS levels with error $\propto1/L$ [paper].

**The coefficient $\tfrac{13}{4g^4}$.** In the closed sector the KS loop state couples with amplitude $2c_B$ to six vacuum combinations at energy $8L$ and to one at $16L$. Second-order perturbation theory (amplitude squared over energy denominator, summed) gives [paper Eq. (rel-coef); METHODS §13.3]

$$
L\big(\lambda_k(L)-\lambda_k^{\rm KS}\big)\;\longrightarrow\;-(2c_B)^2\Big(\frac{6}{8}+\frac{1}{16}\Big)w_k=-\frac{13}{4g^4}\,w_k,\qquad w_k=|\langle{\rm loop}|\lambda_k^{\rm KS}\rangle|^2 .
$$

Here $w_k$ is the weight of the loop state in the $k$-th level of the KS closed block (§1.10). The arithmetic is $4/g^4\times13/16=13/(4g^4)$.

**Numerical check** on the full 38 432-state space, split into 305 dynamical blocks of at most 4352 states [Report 11 §3.4 3c; paper Table "rel-limit"]:

| $g^2$ | $L\cdot$dev at $L=128$ | slope of $\ln$dev vs $\ln L$ (64$\to$128) | predicted $\tfrac{13}{4g^4}w_{\rm upper}$ | agreement |
|---|---|---|---|---|
| 0.5 | 7.0947 | $-0.9973$ | 7.1067 | 0.17 % |
| 1.0 | 2.1972 | $-1.0010$ | 2.1956 | 0.08 % |
| 2.0 | 0.7465 | $-1.0043$ | 0.7443 | 0.30 % |

- Locked tolerances: slope within 0.02 of $-1$; coefficient within 1 %; gap to the next band inside $[4L-12,4L]$. The measured gap is $4L-7.3$ to $4L-9.6$.
- In the $17\times17$ closed sector alone the prediction holds to 0.17 % at $L=256$ and 0.04 % at $L=1024$.
- An independent fit $a/L+b/L^2$ over $L\in\{32,\dots,256\}$ reproduces the coefficient to $5.3\times10^{-4}$ relative [paper].

**The restriction — read carefully.**

- The limit needs an electric coupling $c_E<0$ once $L>\tfrac3{16}g^2$. It is a property of the *three-coupling model family*, not of the project's nominal point ($c_E=g^2/2$, $\lambda_D=0.43$), where the two theories differ at order one (step distance 1.990).
- It is also not a continuum-limit statement. QLMs reach ordinary gauge theory through an extra dimension, not through a limit of the link space on a fixed lattice [Report 11 §3.4 3c; paper].
- The mirror limit $\lambda_D\to+\infty$ selects $P_-$ and gives the same spectrum [METHODS §13.3].

### 11.3 Derivation 3 (statement A): at $r=0$ only 2 of the 16 fuzzy flavour sectors match KS

**Setup.**

- The flavour $F_\ell=\pm1$ of a fuzzy link is the sign of $\Psi\mapsto\Psi\Gamma_5$.
- With $\mathcal K_1$ alone ($r=0$), flavour is conserved on every link, because only $\mathcal K_2$ anticommutes with $F$ (§9.2). The plaquette therefore splits into $2^4=16$ flavour patterns $(F_b,F_r,F_t,F_l)$.
- For each pattern, the closed sector is defined as the cyclic subspace grown from its flavour vacuum $\bigotimes_\ell(\mathbb 1+F_\ell\Gamma_5)/(2\sqrt2)$ by $\sum_\ell\mathcal K_1$ and $\square$ [Report 11 §3.4 3c; paper Sec. "Fuzzy gauge theory against KS"].

**Result** [Report 11 §3.4 3c]:

| pattern | closed-sector dimension | KS closed block reproduced? |
|---|---|---|
| $(+,+,-,-)$ and $(-,-,+,+)$ | 2 | yes, to $1.8\times10^{-15}$ (tolerance $10^{-10}$), at $g^2=0.5,1,2$ |
| $(+,-,-,+)$ and $(-,+,+,-)$ | 4 | no; nearest KS level at distance 3.69, 1.48, 0.608 |
| the other twelve | 3 | no; nearest KS level at distance 4.17, 2.27, 1.15 |

- The locked bound requires the smallest distance to be $\ge0.5$; the measured value is 0.608.
- An independent construction with its own sparse $65\,536\times65\,536$ operators reproduces the eigenvalues to $7.1\times10^{-15}$.

**Why.**

- An $F=+$ link has its spin-1 states at its $R$ end; an $F=-$ link has them at its $L$ end.
- In the two aligned patterns no corner can pair spin-1 ends of two links, so the closed sector stays two-dimensional and equals the KS block [METHODS §13.4(a)].
- Remark by the guide's author, not in any source and not checked: the two matching patterns $(+,+,-,-)$ and $(-,-,+,+)$ are exactly the loop orientation list $(+1,+1,-1,-1)$ of $b,r,t,l$ and its negative.
- This also explains an earlier unexplained observation of Report 9 §3.5. The $r=0$ closed spectrum grown from the uniform start state $\bigotimes\tfrac12\mathbb 1$ contains both KS levels, because that state is a superposition of all 16 patterns [Report 11 §3.4 3c].

### 11.4 Derivation 4 (statement B): no fuzzy-to-KS limit inside $\xi_1\mathcal K_1+\xi_2\mathcal K_2$

The paper writes the general kinetic family as $\xi_1\mathcal K_1+\xi_2\mathcal K_2$; Report 11 and METHODS write $a\mathcal K_1+b\mathcal K_2$.

**The question.** Rishon has a KS limit (§11.2). Can some choice of the two fuzzy kinetic couplings similarly push the non-KS states away and leave KS as the low-energy band?

**The answer is no** [paper Sec. "Fuzzy gauge theory against KS", statement B; METHODS §13.4(c)]:

- There are two embedded KS copies, on $\tfrac12\mathbb 1$ and on $\tfrac12\Gamma_5$.
- $\mathcal K_2$ takes the values $-4,2,2,2,2$ on $\tfrac12\mathbb 1$ and its four flux copies, and $+4,-2,-2,-2,-2$ on $\tfrac12\Gamma_5$ and its flux copies.
- The plaquette has no matrix element between the two copies.
- On the $\tfrac12\mathbb 1$ copy alone, $\mathcal K_2=8j(j+1)-4$ is an affine function of the Casimir, so that copy by itself is KS-like for any $(\xi_1,\xi_2)$.
- What fails is that no $(\xi_1,\xi_2)$ makes one copy the *isolated low-energy band* with a finite electric coupling:
  - for $\xi_2\neq0$, the lower singlet and the lower flux quartet belong to *different* copies, and the plaquette cannot connect them;
  - at $\xi_2=0$, the spin-1 states sit at the fixed ratio $2:\tfrac32$ above the flux states and cannot be pushed away.
- The fuzzy link has no free invariant that could push the extra states up — unlike the rishon link and its det term.
- **Explicit scan.** With $\xi_1=1-\tfrac43\xi_2$, the link levels of $\xi_1\mathcal K_1+\xi_2\mathcal K_2+4\xi_2$ are

$$
\{0,\ (\tfrac32)^{\times4},\ (2+\tfrac43\xi_2)^{\times6},\ (\tfrac32+4\xi_2)^{\times4},\ 8\xi_2\}.
$$

  The states at $\tfrac32$ are the $\Gamma_5$ flux copy, which the plaquette cannot reach from the singlet at 0. The reachable flux copy ($\tfrac32+4\xi_2$) moves up with $\xi_2$. At $g^2=1$, $\xi_2=32$ the lowest closed levels are $-0.031$ and $1.299$, against KS $-1.386$ and $2.886$: the trivial limit. The choice $\xi_1=1-4\xi_2$ instead places the $\mathbb 1$ flux copy at the KS energy, but then levels run to $-\infty$ [paper].
- The paper's third kinetic term $\mathcal K_3$ (built from $\Gamma_5$; arXiv:2308.05253 Eq. 38) is not in the project's model and was not examined [Report 11 §3.4 3c].

### 11.5 The fuzzy gap slope 7 (agreement with arXiv:2308.05253)

This is a check of a literature claim, not a new derivation. It is computed on the 50 Gauss-law states of the four inner links alone, with $H=\tfrac{g^2}{4}\sum_\ell(\xi_1\mathcal K_1+\xi_2\mathcal K_2)-\tfrac{2}{g^2}\square$. This differs from Eq. 34 of arXiv:2308.05253 by constant factors, which do not change exponents [Report 11 §3.4 3c; paper App. "Further comparisons"].

| kinetic term | result | source |
|---|---|---|
| $\mathcal K_1$ only | ground level twofold degenerate at every $g^2$ tried (splitting $\le5.1\times10^{-15}$), as the paper's Sec. IV B says | [Report 11] |
| $\mathcal K_2$ only | gap $\propto(g^2)^7$; exponent $7.0004$ between $g^2=0.15$ (gap $8.405\times10^{-9}$) and $0.2$ (gap $6.297\times10^{-8}$) | [Report 11] |
| $\mathcal K_1+\mathcal K_2$ ($r=1$, project) | exponent $7.0286$ (tolerance $7\pm0.06$); doubling the $\mathcal K_2$ coefficient multiplies the gap by $16.003$ (tolerance $16\pm0.32$); at strong coupling gap$/2g^2=0.9999973$ at $g^2=16$ | [Report 11; tests/422 F2] |
| KS closed block, for contrast | gap $2\sqrt{\tfrac9{16}g^4+4g^{-4}}$: 26.7 and 20.0 at $g^2=0.15,0.2$; diverges as $4/g^2$; tends to $\tfrac32g^2$ at strong coupling | [METHODS §13.4] |

**Reading it.**

- The factor 16 for a doubled coupling is $2^4$, the signature of a fourth-order process in $\mathcal K_2$ [paper].
- The exponent 7 agrees with the "slope of 7" in Fig. 3 of arXiv:2308.05253 [Report 11].
- The fuzzy gap closes at weak coupling while the KS gap diverges. This is the design aim of the fuzzy model and the opposite of KS. It is consistent with statement B: a model whose gap behaves oppositely at weak coupling cannot have KS as a low-energy limit inside the same family.
- It is a statement about one isolated plaquette, not about the continuum [Report 11 §3.4 3c; paper App.].

---

## 12. One-page summary

| | twelve | spin network | LSH | rishon | fuzzy |
|---|---|---|---|---|---|
| block / model | A / KS | A / KS | A / KS | B / SU(2) QLM + det | C / fuzzy, $r=1$ |
| link states | 5 | 5 | 5 | 6 (in 16) | 16 |
| data qubits per inner link | 3 | 1 (+1 per corner) | 3 per in-site | 4 | 4 |
| physical states | 433 | 433 | 433 | 38 432 | 101 197 218 |
| general CX (first-order unit) | 294 | 54 | 94 | 10 102 (10 134 with det) | 1862 |
| general $T(10^{-6})$ nominal | 952 | 566 | 598 | 20 650 (21 146) | 5398 |
| verified on | all 433 | all 433 | all 433 | 1296 inner codes (covers all) | layers exact; step on 40 inputs |
| Lean, general circuit | native-certified | certified (compiled checker) (= native-certified) | native-certified | native-certified; three-layer by composition | `n_a` |

Sources: Report 11 Tables 1a and §3.1; Report 12 §2.2.

Compressed numbers are the subject of later chapters. For orientation only, the headlines are 111, 31, 68, 216 (248 with det) and 131 CX [Report 11 Table 1b].

---

## 13. Where to read more

- `docs/report-12-final-project-report.md` — Terms; §2.2 (per-encoding general circuits); §3.3–3.4 (relations).
- `docs/report-11-cross-encoding-comparison.md` — §3.1 (blocks); Tables 1a–1c; §3.4 (all spectra and relation numbers); §3.5 (what may be compared).
- `docs/METHODS.md` — §1–§5 (geometry, Hamiltonian, link space, 433 states, spin-network route); §6 (evaluator); §11 (Lean); §13 (cross-model relations and their derivations).
- `docs/METHODS-spinnet.md` §1–§4, `docs/METHODS-lsh.md` L1–L7, `docs/METHODS-rishon.md` R1–R4, R7, R13–R14, R17, `docs/METHODS-fuzzy.md` F1–F5, F10.
- `docs/report-1-twelve-qubit-general-circuit.md`, `docs/report-3-spinnet-general-circuit.md`, `docs/report-5-rishon-general-circuit.md` (+ `-addendum-det.md`), `docs/report-7-lsh-general-circuit.md`, `docs/report-9-fuzzy-general-circuit.md`.
- Paper: `docs/paper/sections/intro-model-methods-part1.tex` (model), `encodings-ks.tex`, `encodings-other.tex`, `results-b.tex` (Sec. "Relations between the models"), `app-details.tex` (verification, Lean, fuzzy gap).
- Background notes: `refs/su2_plaquette_truncations_encodings.md` (Digonto's note on truncations and encodings); `refs/paulo/` (Paulo's notebook and circuits; provenance in `SOURCE.md`); `refs/fuzzy/fuzzy-hamiltonian-digonto.pdf` (Bedaque's fuzzy Hamiltonian note).
- Derivation details: `reports/research/006-cross-encoding-spectra-and-final-tables.md`; checks in `reports/tests/421`, `422`; hand re-derivation in `reports/audits/305`.

---

# Chapter 2 — Methods (verification, cost, Lean, LLM-guided compression) and all results

This chapter explains how every circuit in the project was checked, how its cost was counted,
what the Lean proofs add, how the language-model search that compressed the circuits works,
and what came out of it for each of the five encodings.
The encodings themselves are built in another chapter; here they are only named:

- **Block A** (one theory, Kogut–Susskind, written three ways, 433 physical states each):
  **twelve-qubit** (Paulo's encoding, 3 qubits per inner link), **spin network**, **LSH** (loop-string-hadron).
- **Block B** (a different model, the SU(2) quantum link model with a determinant term, 38 432 physical states): **rishon**.
- **Block C** (a different model, the fuzzy gauge theory, 101 197 218 physical states): **fuzzy**.

**How to read the numbers.** Every number carries its source in square brackets.
"Report N" means `docs/report-N-*.md`; "paper" means the reviewed paper sources in `docs/paper/sections/`
(reviewed in `reports/audits/310`, `311` and number-checked in `reports/tests/452`, `453`).
Gate counts (CX, T, rotations, qubits) are exact integers and carry no uncertainty.
Errors are dimensionless operator norms (defined in §1.3). The only statistical uncertainty in the
whole project is the standard error of $\bar T$ (defined in §2.4). Angles are in radians.
Where Report 11/12 and the paper disagree in wording, the paper's corrected wording is used.

---

## 1. The exact evaluator: how a circuit is checked

### 1.1 Why the project needed its own evaluator

A *quantum circuit* is a list of *gates* (elementary unitary operations) applied to *qubits*
(two-level quantum systems). The project writes circuits in **Qiskit**, IBM's open-source Python
library for building and simulating circuits.

The question the evaluator answers is: *does this circuit implement exactly the Trotter step
$U_B(\beta)U_E(\alpha)$ on every allowed (physical) state?* A *Trotter step* is one factor of the
product formula that approximates the time evolution $e^{-iHt}$ by applying the electric part
$U_E(\alpha)=e^{-i\alpha H_E}$ and then the magnetic (plaquette) part $U_B(\beta)=e^{-i\beta H_B}$.
The *nominal angles* are $(\alpha,\beta)=(0.37,0.61)$; the two *alternate* pairs are $(0.91,0.23)$ and
$(1.70,1.00)$ [Report 12, Terms].

Three facts make a standard "simulate and compare" check inadequate:

1. **The circuit only has to be right on a subspace.** A *physical state* is one that obeys *Gauss's
   law*: at each corner of the plaquette the SU(2) charges of the meeting links add to zero.
   Only these states matter. On non-physical inputs a circuit may do anything, and the compressed
   circuits exploit this (§7). So the check must be restricted to the physical subspace.
2. **Helper qubits must come back clean.** An *ancilla* is a helper qubit that starts in $|0\rangle$
   and must end in $|0\rangle$. A circuit that leaves an ancilla excited has "leaked" information.
3. **Overall phase is unobservable.** Two unitaries that differ by a constant factor $e^{i\varphi}$
   (a *global phase*) give identical physics, so one global phase must be removed before comparing.

The evaluator is one piece of code used both by the locked acceptance tests and by every
compression loop [Report 12 §2.1; METHODS §6; code `src/su2plaq/evaluate/evaluator.py` and
`sparse_sim.py`]. Using the same judge everywhere means a "valid" circuit in the search is valid
in exactly the same sense as a circuit in the tests.

### 1.2 The six steps

The inputs are a Qiskit circuit, an encoding, and the target $V$: the exact time-evolution operator
restricted to the physical states ($433\times433$ for the Kogut–Susskind encodings) [paper §IV.A].
Let $\Psi$ be the matrix whose columns are the physical states written in the encoding's qubit code,
with all ancillas in $|0\rangle$. $\Psi$ is an **isometry**: a matrix with $\Psi^\dagger\Psi=\mathbb 1$,
i.e. it embeds a small space (the physical states) into a larger one (all qubit strings) without
distorting lengths or angles.

The evaluator then [paper §IV.A; METHODS §6]:

1. **Lowers** the circuit to the simulator's basic gate set at Qiskit optimisation level 0.
   *Lowering* (Qiskit calls it *transpiling*) rewrites composite gates into basic ones.
   Level 0 means "no optimisation", so the circuit is tested *as written*, not as Qiskit would improve it.
2. **Protects the outer links.** Every gate that touches an outer-link qubit must be diagonal on it,
   checked numerically as $[O,Z_q]=0$ to $10^{-12}$. Why: a circuit may *read* the outer links as
   controls, but must never *change* them (they belong to neighbouring plaquettes).
3. **Simulates.** For each pattern of the outer qubits that the circuit actually reads, it specialises
   the circuit and propagates all compatible inner codes at once with an exact batched *sparse
   state-vector simulator* in double precision (a simulator that stores only the non-zero
   *amplitudes*, i.e. complex coefficients of the state in the qubit basis).
4. **Assembles the physical block** $A=\Psi^\dagger U\Psi$ (what the circuit does inside the physical
   space) and removes one global phase, $\varphi=\arg\mathrm{tr}(V^\dagger A)$.
5. **Splits the output into three orthogonal pieces**,
   $$U\Psi=\Psi A+S+X,$$
   where $X$ lies *outside the code space* (an ancilla left in $|1\rangle$, or a data bit pattern that is
   not a valid code word) and $S$ lies *inside the code space but outside the span of the physical
   states* (a valid code word that violates Gauss's law). The project calls $\|X\|_2$ the *leaked
   amplitude* and $\|S\|_2$ the *span leak*.
6. **Computes the Gauss residual** of the decoded outputs, $\max_{k,c,d}\|G^d_cU\psi_k\|$, where
   $G^d_c$ is the $d$-th Gauss generator at corner $c$ and $\psi_k$ the $k$-th physical state.

### 1.3 The error bound $\delta_{\rm tot}$

The **operator norm** (also called spectral norm) $\|M\|_2$ of a matrix is the largest factor by which
it can stretch a unit-length vector. An operator-norm error of $\delta$ therefore means: *for every
normalised physical input, the output differs from the exact one by at most $\delta$ in length.* It is a
worst-case, not an average, statement.

Because the three pieces of step 5 are mutually orthogonal, the deviation of the circuit from the
target on the physical subspace is bounded by [paper Eq. (error); METHODS §6]
$$\big\|(U-e^{i\varphi}\Psi V\Psi^\dagger)\Psi\big\|_2\;\le\;\delta_{\rm tot},\qquad
\delta_{\rm tot}=\|A-e^{i\varphi}V\|_2+d+\|X\|_2+\|S\|_2 ,$$
where $d$ is a rigorous bound on the error caused by the simulator's pruning (§1.5).
In the code the four terms are `block_error`, `dropped_total`, `leak_amplitude` and `span_leak`;
the first three add up to `op_norm_error`, and all four to `total_error` [METHODS §6].

**Why leak is judged as an amplitude, not a weight.** If a fraction $\delta$ of *amplitude* leaks out
of the physical block, the block error $\|A-e^{i\varphi}V\|_2$ sees it only at order $\delta^2$ (the
lost *weight*, i.e. squared amplitude). A weight criterion at $10^{-12}$ would therefore let amplitude
errors of order $10^{-6}$ pass [paper §IV.A; METHODS §6, decision of 2026-11-04 in `prompts/004`].
Counting $\|X\|_2$ directly closes this hole.

**Why the span leak is computed as residuals.** $S^\dagger S$ could be obtained as a difference of two
*Gram matrices* (matrices of inner products), but such a difference cancels catastrophically and
bottoms out near $6\times10^{-8}$, far above the $10^{-10}$ tolerance. Each term of $S^\dagger S$ is
therefore formed directly as a residual per outer pattern [paper §IV.A; METHODS §6]. The exact
span-leak norm was added in the consolidation `prompts/008` (see §4.8); before that $\|S\|$ was
controlled only indirectly via the Gauss residual, $\|s_k\|\le4\times$ (Gauss residual) [METHODS §6].

### 1.4 Tolerances and the Gauss residual

A circuit is **valid** only if both [paper §IV.A]
$$\delta_{\rm tot}\le\tau\quad\text{and}\quad\max_{k,c,d}\|G^d_cU\psi_k\|\le\tau_G ,$$
with $\tau=\tau_G=10^{-10}$ for circuits with exact rotation angles.

For a circuit in which each of its $N_{\rm rot}$ rotations is replaced by a Clifford+T word of
operator-norm accuracy $\varepsilon$ (§2.2), the errors of a product of unitaries add at most linearly
(triangle inequality), so the whole distance is at most $N_{\rm rot}\varepsilon$, and the tolerance becomes
$\tau=\tau_G=N_{\rm rot}\varepsilon+10^{-9}$ [paper §IV.A; METHODS §6]. That bound holds for the best
global phase; the evaluator's trace-chosen phase could add up to about as much again, which could only
cause false rejections, and none occurred [paper §IV.A; audit 310 N8(a)].

**Why the Gauss residual is mandatory.** A gauge-breaking error of amplitude $\delta$ appears as $\delta$
in the Gauss residual but only as $\delta^2$ in the block error. So the Gauss residual is the
*first-order* detector of gauge-breaking errors and is required in every verdict [paper §IV.A; METHODS §6].

### 1.5 The pruning bound

The sparse simulator would become slow if it kept every tiny amplitude, so after every branching gate
(a gate that can split one basis state into several) it drops amplitudes smaller than $10^{-14}$ times
the largest amplitude of the same input column. It does not forget them: by the triangle inequality it
adds the $L^2$ norm of everything dropped to a per-column bound $d_c$ [paper §IV.A; METHODS §6].
Because the pruning error is block-diagonal in the outer pattern, its operator norm is bounded by
$$d=\max_r\Big(\sum_c d_c^2\Big)^{1/2},$$
the maximum over groups $r$ of outer patterns simulated together [paper §IV.A].
A verdict is rejected if $d>10^{-2}\tau$ (rishon: $10^{-1}\tau$, see §1.8), so the simulator uses at most
1 % (10 %) of the error budget. Measured headroom on the exact-angle twelve-qubit circuits is a factor
6.6 to 8.3 [paper §IV.A; METHODS §6, `results/twelve/*.json` @ `0495049`].
A rejection by the pruning cap of a circuit whose error is otherwise inside tolerance is a
"stop and ask" condition, never a reason to loosen the cap [METHODS §6].

### 1.6 Three angle pairs, one skeleton

Every circuit is judged at the nominal pair and at both alternates, and the three lowered circuits must
have the same **skeleton**: the same gate names on the same qubits, only the angles may differ
[paper §IV.A]. Why: this excludes circuits that are right only at special angles (for example, one
that happens to need no rotation at $\beta=0.61$). The headline of every archive was in addition
re-verified at two further seeded angle pairs (seed 20261110), with the nominal skeleton and
$\delta_{\rm tot}\le10^{-10}$ [paper §IV.E; METHODS §12.4, test M2C-G4]. The argument why a few points
suffice: for an *angle-linear* program (all angles of the form $c_\alpha\alpha+c_\beta\beta$) with a fixed
skeleton, the error is a trigonometric polynomial in $(\alpha,\beta)$, so a non-zero error is detected
with probability one at a point chosen independently of the program [paper §IV.E]. A Lean certificate
(§3) proves all angles outright.

### 1.7 What "valid" means — the complete checklist

A circuit is *verified* (the project's word for a passing numerical verdict; *certified* is reserved for
Lean) when all of the following hold [paper §IV.A, §IV.D; METHODS §6, §9]:

| Condition | Threshold | Why |
|---|---|---|
| $\delta_{\rm tot}$ (block + pruning + leak + span leak) | $\le10^{-10}$ (exact angles) or $\le N_{\rm rot}\varepsilon+10^{-9}$ (synthesised) | worst-case distance on physical states |
| Gauss residual | same as above | first-order gauge-breaking detector |
| pruning bound $d$ | $\le10^{-2}\tau$ ($10^{-1}\tau$ rishon) | simulator may not eat the budget |
| outer qubits | only read, never written ($[O,Z_q]=0$ to $10^{-12}$) | neighbours' links are not ours |
| ancillas | returned to $|0\rangle$ (part of $\|X\|_2$) | clean helpers |
| angle pairs | nominal + 2 alternates, identical skeleton | no special-angle luck |
| engine certified | engine accuracy $\le$ tolerance | an approximate engine cannot certify $10^{-10}$ |

In the compression loop four more conditions are added: only allowed gates, at most 32 qubits beyond the
data and outer registers, and fixed wall-time budgets (300 s for the nominal verdict, 120 s for each
alternate verdict and 120 s for the build) [paper §IV.D; METHODS §9]. A timeout can only reject a correct
program, never accept a wrong one [METHODS §9].

### 1.8 Rishon specifics: 1296 inner codes instead of 38 432 states

The dense physical-state check of §1.2 would need more than 20 GB at 38 432 states [paper encodings-other;
METHODS-rishon R6]. The rishon circuits never touch the outer qubits, so $U=U_{\rm in}\otimes\mathbb 1_{\rm outer}$.
Write the simulated inner action on the code space as $M+X$, with $M$ the code-space block and $X$ the part
that leaves the code space or dirties an ancilla. For any physical state $\Psi=\sum_o|o\rangle\otimes\psi^o$
(outer patterns $o$, inner parts $\psi^o$) the outputs for different $o$ are orthogonal, so
$$\big\|(U-e^{i\varphi}V_{\rm in}\otimes\mathbb 1)\Psi\big\|\le\|M-e^{i\varphi}V_{\rm in}\|_2+\|X\|_2+d$$
[paper Eq. (rishon-inner); METHODS-rishon R6]. A pass on all **1296 inner codes** therefore verifies the
circuit on all 38 432 physical states; because the inner span is the full code space, the condition is
also necessary. The Gauss law of the outputs is checked in addition on **273 sampled physical states**
(17 closed reference states + 256 seeded ones, seed 20261104) [paper encodings-other]. That inequality is a
written argument, not a Lean theorem (§7).

The rishon pruning cap was raised from $10^{-12}$ to $10^{-11}$ (10 % of the tolerance) after round 4 of
its loop, with Digonto's approval, because the rigorous pruning bound grows with the number of
branching gates ($\approx5\times10^{-16}$–$1.1\times10^{-15}$ per gate) and had rejected exact seeds at
$2.7$–$3.8\times10^{-12}$. The archive was replayed under the new rule; all 16 previously valid entries kept
identical keys. The cap decided none of the proposer programs: their largest pruning bound was
$1.96\times10^{-13}$ [paper app-details "Rishon: seeds, prune cap and replay"; METHODS-rishon R15].

### 1.9 Fuzzy specifics: layer by layer, plus 40 seeded inputs

The fuzzy step acts on a space with about $10^8$ physical states, too large to score as a whole
[paper §V.B fuzzy]. The step factorises exactly into link layers and a plaquette layer, so the evaluator
verifies **each layer as a full unitary** on its own register: the plaquette unit $U_B$ as the full
$256\times256$ block on 8 row qubits, the link unit as the full $16\times16$ block on 4 qubits
[paper §IV.A, §V.B fuzzy]. The **composed step** is then checked only on **40 seeded inputs**
(random product states and physical states, seed 20261104) [paper app-details "Fuzzy encoding"].
The Gauss law is not re-checked per unit, because every unit code is physical and both unit targets
commute with all Gauss generators $\mathcal J^A$, so full block exactness implies Gauss-law preservation
[paper §V.B fuzzy]. The project's label for this status is `blocks_certified_composition_sampled`
[Report 12 §2.2].

### 1.10 The second engine (matrix-product states) and independent re-checks

A **matrix-product state (MPS)** is a compressed representation of a many-qubit state as a chain of small
tensors; Qiskit Aer (Qiskit's high-performance simulator) offers an MPS simulator. It can handle circuits
too wide for the sparse engine, but it is accurate only to about $2\times10^{-10}$ per amplitude, so it
cannot certify a $10^{-10}$ verdict and was used only where $\tau\ge10^{-9}$, e.g. for synthesised
circuits such as Paulo's compiled circuit [paper §IV.A; METHODS §6]. Each verdict records which engine
produced it, and a verdict counts only if `ok and certified` [METHODS §6].

Every delivered circuit was in addition re-checked by an *independent* implementation: Qiskit Aer
state vectors on specialised circuits of at most 24 qubits, or the testers' own simulators
[paper §IV.A; Report 12 §2.1]. Examples: the spin-network general step, Aer $\le4.0\times10^{-15}$
[paper app-details]; the rishon headline, an independent sparse engine $1.98$–$2.02\times10^{-14}$ at four
angle pairs and Aer $1.18\times10^{-14}$, with all 578 single-gate *mutants* (deliberately broken copies)
detected [paper app-details "Rishon"].

**Negative controls** show the check is not blind. For the twelve-qubit general step, the opposite sign of
$\alpha$ or $\beta$, the swapped product $U_EU_B$ and the second-order target are all rejected with errors
of order one [paper app-details]. For the spin network, the wrong Trotter order is rejected at
$\ge0.515$, the reversed product at $\ge0.869$, the target at $-\beta$ at $1.878$ (nominal pair)
[paper app-details]. For the twelve headline, deleting one T gate, dropping one ancilla CX or changing an
angle gives errors $0.39$, $1.0$ and $1.18$ [paper app-details].

### 1.11 What a valid verdict says about the spectrum (Bauer–Fike, one-sided)

The target $e^{i\varphi}V$ is unitary, hence *normal* (it commutes with its adjoint). The **Bauer–Fike
theorem** (Numer. Math. 2 (1960) 137) says that for a normal matrix, every eigenvalue of a perturbed
matrix lies within the perturbation norm of some eigenvalue of the original. Applied here
[paper Eq. (bauerfike); METHODS §13.1]:
$$\min_{\lambda\in\mathrm{spec}(e^{i\varphi}V)}|\mu-\lambda|\le\|A-e^{i\varphi}V\|_2\le\delta_{\rm tot}
\quad\text{for every eigenvalue }\mu\text{ of }A .$$
In words: every eigenvalue of the circuit's physical block lies within $\delta_{\rm tot}$ of an eigenvalue
of the target, up to the one common phase. **This inclusion is one-sided**: it goes from circuit
eigenvalues to target eigenvalues. The project does not extract eigenvalues from the circuits
separately [paper §IV.A; wording per audit 310 N1].

---

## 2. The cost model: what is counted and in which order

### 2.1 Gate vocabulary

- **CX (CNOT)**: the two-qubit controlled-NOT gate. It flips a target qubit if a control qubit is $|1\rangle$.
  On present-day (noisy) hardware two-qubit gates are the most error-prone, so CX count is the
  natural cost there.
- **Clifford gates**: H (Hadamard), S (phase gate $\mathrm{diag}(1,i)$), CX and their products. They are
  "cheap" on an error-corrected machine.
- **T gate**: $\mathrm{diag}(1,e^{i\pi/4})$. It is not Clifford, and on an error-corrected machine it is the
  expensive gate (it needs a resource called magic-state distillation). **Clifford+T** = the gate set
  $\{H,S,CX,T\}$ and inverses; any unitary can be approximated arbitrarily well with it.
- **Toffoli**: the doubly controlled NOT. A **relative-phase Toffoli** (Qiskit `rccx`) does the same up to
  phases on some inputs; it is cheaper and is fine whenever it is later undone.
- **$R_z(\theta)=\mathrm{diag}(e^{-i\theta/2},e^{i\theta/2})$**: a rotation about the $z$ axis. Arbitrary
  angles cannot be written exactly in Clifford+T and must be approximated (§2.2).

### 2.2 CX count and logical counts after lowering

Counts are taken after lowering at optimisation level 0 to the basis
$\{CX,H,S,S^\dagger,T,T^\dagger,X,Z,R_z\}$ with a fixed transpiler seed (20261104) [paper §IV.B; METHODS §7].
Three numbers are recorded:

- the number of CX gates;
- $N_{\rm rot}$, the number of $R_z$ whose angle is **not** a multiple of $\pi/4$ (these must be synthesised);
- $T_{\rm fixed}$, the number of $T$ and $T^\dagger$ gates already present, including $R_z$ at odd
  multiples of $\pi/4$.

Multi-qubit macros have fixed lowerings, written (CX, $T_{\rm fixed}$, $N_{\rm rot}$)
[paper §IV.B; METHODS §7]:

| Macro | (CX, $T_{\rm fixed}$, $N_{\rm rot}$) |
|---|---|
| Toffoli | (6, 7, 0) |
| relative-phase Toffoli | (3, 4, 0) |
| controlled-$Z$ | (1, 0, 0) |
| controlled-$H$ | (1, 2, 0) |
| controlled $R_z$, controlled $R_x$ | (2, 0, 2) |
| controlled phase | (2, 0, 3) |
| Toffoli with $k\ge3$ controls ($k-2$ clean ancillas) | $(6+6(k-2),\ 7+8(k-2),\ 0)$ |

Measurement-based uncomputation (Gidney, arXiv:1709.06648) was not used [paper §IV.B].

### 2.3 T count: Ross–Selinger synthesis at $\varepsilon=10^{-6}$ per rotation

Each rotation is turned into a Clifford+T *word* (a gate string) by the **Ross–Selinger algorithm**
(arXiv:1403.2975), implemented in **pygridsynth 1.2.0** (the version is pinned; "never upgrade")
[paper §IV.B; CLAUDE.md]. The word approximates $R_z(\theta)$ to operator-norm error at most
$\varepsilon$, up to a global phase. The **T count at accuracy $\varepsilon$** is
$$T(\varepsilon)=T_{\rm fixed}+\sum_{r=1}^{N_{\rm rot}}T_r(\varepsilon),$$
where $T_r$ is the number of T gates in the word of rotation $r$ [paper Eq. (Tcount)].
Typically $T_r\approx3\log_2(1/\varepsilon)+O(\log\log(1/\varepsilon))$; at $\varepsilon=10^{-6}$ the mean
of $T_r$ per circuit lies between 62 and 66 T [paper §IV.B]. The project uses $\varepsilon=10^{-6}$ per
rotation throughout and writes $T(10^{-6})$.

How the count grows with accuracy, for the general Kogut–Susskind steps
[paper Table tab:ks-teps; Reports 1, 3, 7 §3.3]:

| | twelve | spin network | LSH |
|---|---|---|---|
| $N_{\rm rot}$ | 10 | 8 | 8 |
| $T_{\rm fixed}$ | 312 | 56 | 88 |
| $T(10^{-4})$ | 736 | 406 | 438 |
| $T(10^{-6})$ | 952 | 566 | 598 |
| $T(10^{-8})$ | 1148 | 724 | 756 |
| $T(10^{-10})$ | 1352 | 884 | 916 |

**A caveat on fixed per-rotation $\varepsilon$.** Because $\varepsilon$ is fixed *per rotation*, circuits with
different $N_{\rm rot}$ have different *total* accuracies. At a fixed total budget each rotation would need
about $3\log_2N_{\rm rot}$ more T, i.e. 2–3 T per rotation between circuits with 13 and 22 rotations,
small against the differences reported below [paper §IV.B; audit 310 N8(b)].

**Second implementation.** Qiskit's Clifford+T pass manager agrees with pygridsynth within $\pm6$ T per
rotation [paper §IV.B; METHODS §7].

### 2.4 $\bar T$: removing the luck of one angle pair

The word length of one rotation depends on its angle, so the T count at a single angle pair is partly luck.
The project therefore also quotes the mean over 20 fixed angle pairs, drawn once with a seeded generator
(`default_rng(20261107)`, $\alpha_i\sim\mathcal U(0.05,2.0)$, $\beta_i\sim\mathcal U(0.05,1.2)$)
[paper Eq. (Tbar); METHODS §12.4]:
$$\bar T=\frac1{20}\sum_{i=1}^{20}T_{10^{-6}}(\alpha_i,\beta_i),\qquad\sigma_{\bar T}=\frac{s}{\sqrt{20}},$$
with $s$ the sample standard deviation of the 20 values. The quoted $\pm$ is this **standard error**: it
describes how the T count scatters with angle; the synthesis itself is deterministic. The 20 pairs were
fixed before any headline was selected; the paper calls such data sets *pre-registered* [paper §IV.B].
A different draw of 20 pairs would move $\bar T$ by about its standard error [Report 11 §4].

### 2.5 Tie-breakers and the cost order (a choice)

For tie-breaking two more numbers are recorded [paper §IV.B; METHODS §7]:
- $\mathrm{depth}_{\rm CT}$: the depth (number of time layers) of the circuit after every non-Clifford rotation
  has been replaced by its Clifford+T word;
- qubits = data qubits + the whole outer-link register of the evaluator + ancillas.

The **cost order**, fixed before any circuit was built [`prompts/001` §1], is:
$$\text{CX first, then }T(10^{-6}),\text{ then }\mathrm{depth}_{\rm CT},\text{ then qubits}.$$
**Putting CX first is a choice, not a consequence of physics** [paper §IV.B]. It suits noisy hardware;
on an error-corrected machine T would come first. §6.2 shows how much the answer depends on this choice.

**Qubit-count convention, read carefully.** Two conventions appear in the project's files
[Report 12 §2.2; Report 11 §3.2]: `results/<enc>/step.json` counts only the register qubits of the step
(twelve 34, spin network 15, LSH 19, rishon 26), while Report 11, the paper and `robust.json` add the
evaluator's whole outer-link register (16, 8, 12, 32 qubits) whether or not the circuit reads it.
This chapter uses the second convention (e.g. twelve general = 50 = 12 + 16 + 22).

### 2.6 The robust key (project label)

The archive of the search (§4) is ranked by the nominal-angle key $(CX,\,T(10^{-6}),\,\mathrm{depth}_{\rm CT},\,\text{qubits})$.
But the nominal T count of one program scatters by 12 to 53 T over angle pairs (for 10 to 28 rotations), and
an exact rewrite such as $R_z(\theta)=R_z(\theta\pm\pi/4)\,T^{\mp1}$ can lower the nominal count while raising
the average: in one spin-network round, $-24$ T at the nominal pair but $+13.2\pm2.3$ T averaged over the
20 pairs [paper §IV.E; METHODS §12.4; `reports/tests/115`]. So the project selects the circuit it *quotes*
by a second key, which **the project calls the robust key** [paper Eq. (robustkey)]:
$$\Big(CX,\ \sum_{i=1}^{20}T_{10^{-6}}(\alpha_i,\beta_i),\ \rho,\ \sum_{i=1}^{20}\mathrm{depth}_{\rm CT}(\alpha_i,\beta_i),\ \text{qubits}\Big),$$
compared **lexicographically** (first component first; later components only break ties). Here
$\rho=0$ if every rotation angle equals $c_\alpha\alpha+c_\beta\beta$ (to $10^{-9}$) with no constant term, at
all 20 pairs and the nominal pair (*angle-linear*), and $\rho=1$ otherwise. An entry whose skeleton changes
inside the set has no robust key. The robust key was deliberately **not** made the search key: the search
key was locked in four milestones and CX leads the search either way [METHODS §12.4].

---

## 3. Lean 4 certification

### 3.1 What Lean is and the two trust levels

**Lean 4** is a *proof assistant*: a programming language in which mathematical statements and proofs are
written and checked by a small trusted core called the *kernel*. The project uses toolchain v4.35.0 with
the **Mathlib** library (Lean's mathematics library) of the same tag [paper §IV.C; METHODS §11].

- **Kernel-checked**: Lean's kernel verifies the proof using only Lean's three standard axioms. This is the
  strongest level.
- **Native-certified**: the statement is decided by *compiled* Lean code (the `native_decide` tactic, or a
  compiled checker program). The trust root is then the Lean compiler plus the checker source.

The rule: *verified* = a passing evaluator verdict; *certified* = Lean only. **The numerical evaluator
remains the ground truth; Lean adds proofs and exact certificates but never decides validity**
[paper §IV.C; METHODS §11].

### 3.2 What is certified

**Generic theorems (kernel-checked)** [paper §IV.C; METHODS §11.1]: the inequality chain behind
$\delta_{\rm tot}$ (§1.3) for any isometry and unit phase (`verdict_sound`); the synthesis bound
$\|U_1\cdots U_N-V_1\cdots V_N\|\le\sum_i\|U_i-V_i\|$ for factors of norm at most one; gate identities such as
"a relative-phase Toffoli pair around a controlled rotation equals a doubly controlled rotation"; and the
commutation of the outer electric energy with $H$. Every rewrite rule of the deterministic polishing
passes used in the search names one of these theorems.

**Structure of the problem.** The state counts are kernel-checked by evaluating the corner fusion rule
with `decide`: 433 physical states (about 60–70 s of kernel time), 256 link-spin strings, 2 closed states,
17 362 with free far ends, 3153 outer patterns with support; $38\,432$ rishon and $101\,197\,218$ fuzzy
states; the LSH count of 433 is proved twice by different rules [paper §IV.C]. A native structure
certificate recomputes $H_B$ from exact physical states and verifies Gauss's law, orthonormality, block
structure and the spectrum multiplicities $16,96,16,177,16,96,16$. Completeness of the 433 states rests on
these counts plus one unformalised lemma (kernels of sums of positive operators on disjoint tensor factors)
[paper §IV.C; METHODS §11.3].

**Per-circuit certificates (native-certified)** [paper §IV.C; METHODS §11.2]. The key idea is exact
arithmetic:

1. Clifford+T matrix entries lie in $\mathbb Z[\tfrac1{\sqrt2},i]$ (Giles–Selinger, arXiv:1212.0506); the
   physical states and plaquette operator have coefficients in $\mathbb Q(\sqrt2,\sqrt3)$. So all exact data live
   in the *number field* (a finite extension of the rationals in which one can add, multiply and divide
   exactly) $\mathbb K=\mathbb Q(i,\sqrt2,\sqrt3)$.
2. Every rotation angle is written as an integer multiple of a base angle $\theta_\alpha=\alpha/d_\alpha$ or
   $\theta_\beta=\beta/d_\beta$. Then each gate of an angle-linear circuit is a **Laurent polynomial** (a
   polynomial allowing negative powers) over $\mathbb K$ in $z_\alpha=e^{i\theta_\alpha}$ and
   $z_\beta=e^{i\theta_\beta}$, and so is the target (written through exact spectral projectors of $H_B$).
3. A compiled checker replays the gate list on all physical states and accepts iff
   $U\psi_k=c\sum_{k'}V_{k'k}\psi_{k'}$ holds **exactly** for every $k$, with a unit $c=u\,z_\alpha^pz_\beta^q$
   ($u\in\mathbb K$, $|u|=1$).
4. An identity of Laurent polynomials holds for **all real angles**, so one certificate proves block
   exactness, zero leak, clean ancillas and Gauss's law for every $(\alpha,\beta)$ — stronger than the three
   numerical angle pairs.

**Not certifiable** (status `n_a`): angles that are not rational multiples of $\alpha$ or $\beta$ with
denominator at most 64; opaque `unitary` gates; phases outside $\mathbb K$. Exporters (programs that
translate a Qiskit circuit into a certificate) exist for twelve, spin network, LSH and rishon, **not for
fuzzy** [paper §IV.C].

The rishon circuits need a third formal variable $z_\gamma=e^{i\sqrt2\beta/d_\gamma}$, because one closed
bright pair rotates by $8\sqrt2\beta$; the project built a three-variable checker for them
[paper app-details "Lean details"].

### 3.3 Which circuits are certified

[paper Table tab:lean; Report 11 Tables 1a/1b. K = kernel-checked, N = native-certified,
C = by composition of two native certificates, – = none]

| Encoding | Counts | Structure | General step | Headline |
|---|---|---|---|---|
| twelve | K | N | N | N |
| spin network | K | K | N ($U_B$ also K) | N |
| LSH | K | K | N | N |
| rishon $U_BU_E$ | K | K, N | N | N (three-variable checker) |
| rishon $U_BU_DU_E$ | | | C | C |
| fuzzy | K | K | – | – |

Selected details [paper app-details "Lean details"]:
- **Twelve headline**: a certificate that the 432-gate list on 31 qubits maps each of the 433 states exactly
  to its target for every real $(\alpha,\beta)$ of its angle-linear family.
- **Spin network** (the most complete Lean status): Lean computes the recoupling matrix $K$ from Racah's
  $6j$ formula in exact arithmetic; the theorem `ub_exact_all_codes` states, for every real $\beta$, that the
  48-gate $U_B$ list is exact (kernel-checked). Headline: 87 gates, 17 qubits, base angles $\alpha/4$ and
  $\beta/8$; ten deliberately tampered certificates were rejected.
- **LSH**: kernel-checked that the transcoder is a bijection from the 47 LSH inner codes onto the 47
  spin-network codes; general step native-certified (31 qubits, 252 gates); headline native-certified
  (215 gates, 24 qubits).
- **Rishon**: headline native-certified by the three-variable checker; run on 1994 mutated certificates,
  the checker accepted no wrong one. The three-layer step is certified only **by composition**: the unit and
  the det layer each have a certificate, and the composite follows by linearity and $[H_D,H_E]=0$, a written
  argument rather than one Lean theorem [paper §V.B rishon; METHODS-rishon R16].
- **Fuzzy**: 18 kernel-checked theorems on the link algebra and five on the counts; no per-circuit
  certificate, because the exporters were not ported. Both fuzzy headline units are angle-linear and would
  be certifiable in principle [paper §V.B fuzzy].

### 3.4 Limits of the certificates

1. The exact physical states and target blocks are produced in Python; inside Lean they are pinned by
   cryptographic hashes (SHA-256 fingerprints) and tied to the floating-point construction by a
   pre-registered test at the $10^{-12}$ level, **not derived from the Hamiltonian by a Lean proof**.
2. "For all angles" holds for the angle-linear gate family read off the circuit at the nominal angles; that
   the generating *program* emits this family at every angle is checked numerically at a finite set of
   angle pairs (25 in Report 6 §3.0, 23 in METHODS-rishon R12), **not proved**
   [paper §IV.C; Report 12 §4].

In the loop, certificates were produced for the round-0 general circuit, every new global best and the
final best of the twelve, spin-network, LSH and rishon loops, within a separate budget of at most 1200 s
of Lean time per round, and without influence on any verdict [paper §IV.D; METHODS §11.4].

---

## 4. The compression loop (after Gu, Kemeny, Yelin, Lukin, arXiv:2610.22367)

### 4.1 The idea

Gu, Kemeny, Yelin and Lukin (arXiv:2610.22367) let large language models (*LLMs*, text-generating AI
models) propose circuit-building programs, and judged each with a fixed evaluator; good programs became
parents for the next proposals. The project follows this design with its own implementation
[paper §IV.D; METHODS §9].

A candidate is a Python program `build(spec)` that returns a circuit **for any angle pair**, through a small
builder interface (allocation of clean ancillas, the gate set of §2) [paper §IV.D]. **Why programs rather
than gate lists:** loops, subroutines and named registers stay visible, so one conceptual change (a new
basis frame, a new walk order) can reorganise the whole circuit; and a program that builds the circuit at
any angle is what the three-angle skeleton check (§1.6) needs.

### 4.2 Proposers and briefs

Each proposal is written by a fresh LLM agent session (**Claude Code** with the Claude Opus 5.5 model); the
project calls these sessions **proposers** [paper §IV.D]. Each proposer gets a **brief** (a written task
package) holding:
- the task specification (encoding, target, angles, tolerances, gate set, cost key, structural facts proved
  in Lean);
- a **parent** program with its evaluator feedback;
- two or three alternative programs with their costs;
- short notes of earlier sessions.

The session may run drafts in a *trial mode* (64 seeded physical inputs at the nominal angles; trial mode
never decides validity) and query an oracle for entries of the exact target. It submits **one** program with
at most three recorded insights. Proposers cannot start sub-agents and never see the full search history;
information passes between sessions only through archived programs, verdicts and notes [paper §IV.D].

### 4.3 Rounds and families

- **Round 0** evaluates *seeds* (starting circuits): the general circuit, the general circuit after
  deterministic polishing passes, a Qiskit level-3 optimisation with a fixed seed, and, where available,
  circuits imported from earlier work [paper §IV.D].
- One **ideation** session proposes up to five distinct circuit architectures from the specification alone.
  Each founds a **family**; the labels **F1–F5 are the project's**. A family is a design line.
- In every later round, one fresh proposer works on each active family, with the family's best program as
  parent: up to five families in rounds 1 and 2, the best three afterwards; a family without a valid program
  after round 2 is dropped. Every third round the global best is offered as an alternative parent
  (*migration* between families) [paper §IV.D; METHODS-spinnet 10.5].
- A coordinating session evaluates all submissions with the full evaluator, archives the valid ones and
  writes the next briefs [paper §IV.D].

Archive entries are named `rRR-FN-PPP`: e.g. `r05-F2-005` is program 005 of family F2 in round 5;
round-0 seeds are `r00-seed-NNN` [paper §V.B].

### 4.4 The archive: MAP-Elites over (CX, T)

**MAP-Elites** (Mouret and Clune, arXiv:1504.04909) is a search strategy that keeps not one best solution but
a grid of "elites", one per cell of a feature space, so that solutions with different trade-offs survive.
Here the $(CX,T)$ plane is divided into cells
$$\big(\lfloor8\log_2(CX+1)\rfloor,\ \lfloor8\log_2(T+1)\rfloor\big),$$
each about 9 % wide (since $2^{1/8}\approx1.09$), and each cell keeps its program of smallest key
$(CX,T(10^{-6}),\mathrm{depth}_{\rm CT},\text{qubits})$ at the nominal angles [paper §IV.D; METHODS §9].
Why: a circuit with few CX but many T, and one with many CX but few T, both stay available as parents.
Invalid programs are never archived.

### 4.5 Stop rules and the deviations that actually happened

**Rules** [paper §IV.D; METHODS §9]: stop after 8 rounds (6 for the first encoding), or after three
consecutive rounds without a better key, or after 20 proposer sessions.

**What happened** (no loop reached a proven optimum) [paper Table tab:loops; Report 12 §2.3]:

| Loop (unit) | Rounds | Programs / candidates / valid | Sessions | Why it stopped | Headline |
|---|---|---|---|---|---|
| twelve (step) | 0–5 | 17 / 22 / 22 | 17 | **by decision**: coordinator judgement ("plateau", three families at 111 CX), accepted by Digonto 2026-11-10, before any rule fired | `r05-F2-005` |
| spin network (step) | 0–5 | 16 / 23 / 23 | 18 of 20 | **rule**: three rounds without a better robust key | `r02-F1-002` |
| rishon (unit $U_BU_E$) | 0–6 | 19 / 24 / 23 | 20 | **rule**: 20-session limit; round 6 still improved | `r06-F3-006` |
| LSH (step) | 0–6 | 19 / 29 / 29 | 20 of 20 | **rule**: 20-session limit (`max_sessions`) | `r05-F3-005` |
| fuzzy ($U_B$ unit) | 0–13 | – / 42 / 41 | – | **by decision**: resumed past the round and session caps; closed by Digonto 2026-11-14 ("stop fuzzy since it did not move"; CX and T unchanged since round 9) | `r10-F1-010` |
| fuzzy (link unit) | 0–2 | – / 5 / 4 | – | exhaustive search in the proposer's coset model found no 11-CX circuit | `r02-F2-001` |

(A *program* is one file written by a proposer; a *candidate* is one circuit submitted to the evaluator,
seeds included [paper app-loopstats]. Twelve sessions: [paper app-details "Course of the searches"].)

### 4.6 Provenance and replay

Every archive entry stores SHA-256 hashes (fingerprints) of its program, of the evaluator code and of the task
specification, plus commit, package versions, seeds and machine. Results are cached under the evaluator
hash, so any change of the evaluator invalidates every cached verdict [paper §IV.D; METHODS §9, §12.2].
A **replay** re-evaluates the recorded rounds of an archive, in order, under changed code; it must keep every
valid entry valid with an unchanged key [METHODS §12.3]. The LLM proposals themselves cannot be replayed
(model sampling and version); every archived program, verdict and brief can [paper §VII].

### 4.7 The headline rule, the T-first pick and Pareto points

- The **headline** (project label) of an archive is its valid entry with the **smallest robust key** (§2.6),
  i.e. CX first [paper §IV.E; METHODS §12.4]. It is the circuit every report quotes.
- The **archive best** is the entry with the smallest *nominal* key; it can differ from the headline
  (spin network: archive best `r04-F1-004` has the same CX but $\rho=1$; fuzzy $U_B$: archive best
  `r12-F1-012` has Clifford offsets) [Report 11 Table 1b; summary table notes].
- The **T-first pick** (project label) swaps the first two robust-key components: smallest $\sum_iT_i$, then
  smallest CX [paper §IV.E].
- A **Pareto point** is an entry not beaten in both CX and $\bar T$ by another entry; the set of Pareto points
  is the **Pareto front**, the curve of best possible trade-offs among the archive entries [paper §IV.E].
  When several entries share a point it is labelled by the tied entry with the smallest robust key
  [Report 11 §3.3; audit 309 §4.3].

Only entries with a robust key are ranked: twelve and LSH each have one more valid entry, the Qiskit-transpiled
seed `r00-seed-qiskit_l3`, with no robust key, so 21 of 22 and 28 of 29 valid entries are ranked
[Report 11 §3.3].

### 4.8 The consolidation (`prompts/008`)

The five tracks were developed partly on two machines and merged. `prompts/008` (2026-11-10) consolidated
the shared machinery [prompts/008 §1–2; METHODS §12]:
1. one **registry** (a table saying, per encoding, which evaluator hooks, seeds, certifier and headline
   function to use) instead of three incompatible run-time patches ("shims");
2. the **span leak** as an exact operator norm in every verdict (§1.3);
3. the **robust-key headline rule for all encodings** (adopted for reporting, *rejected* as the search key);
4. a Gauss residual that was not computed is stored as NaN, never 0 (audit 301 A1);
5. the two extra seeded angle pairs for every headline (test M2C-G4, §1.6);
6. a per-encoding evaluator hash, and **one replay of every archive** under the new code.

### 4.9 The fuzzy headline rule (`prompts/010`) and Clifford offsets

A constant term $k\pi/2$ in the angle of an uncontrolled $z$-rotation is a Clifford factor
[paper Eq. (clifford-offset)]:
$$R_z\big(\theta+k\tfrac\pi2\big)=e^{-ik\pi/4}R_z(\theta)\,S^k ,$$
so it costs no T gate (for controlled rotations only multiples of $\pi$ have this property). **The project calls
this a Clifford offset.** In 11 of the 41 valid fuzzy $U_B$ entries (rounds 9–13), including the archive best
`r12-F1-012`, rotations carry such offsets [paper §V.B fuzzy; METHODS §12.4 amendment].

`prompts/010` (2026-11-16) decided: **keep** $\rho=1$ for any constant term, so that "angle-linear" means the same
for every encoding and matches what the Lean exporters accept; **classify** offsets (`linear`,
`clifford_offset`, `non_clifford_offset`, `non_affine`) instead of rewarding them; print "no (Clifford offsets)"
in tables; compose the quoted fuzzy step from the *headline* units (`results/fuzzy/compressed_step_headline.json`)
[METHODS §12.4 amendment; Report 11 §4]. **The choice changes no reported number**: counting offsets as linear
selects the same headline `r10-F1-010` [paper §IV.E].

### 4.10 How this differs from Gu et al.

[paper §IV.D, from `refs/2610.22367v1.txt`]

| | Gu et al. | This project |
|---|---|---|
| Targets | reversible classical functions | unitaries with continuous angles on a constrained (Gauss-law) subspace |
| Check | computational-basis inputs | full operators on all physical states (fuzzy: per layer), at three angle pairs, same skeleton |
| Score | Toffoli count $\times$ qubit count | lexicographic, CX first (then T, depth, qubits) |
| Framework | OpenEvolve | own loop implementation |
| Proposers | could start sub-agents | could not delegate subtasks |

---

## 5. Results per encoding

All counts: first-order step $U_B(\beta)U_E(\alpha)$ on the 4 inner links at $(0.37,0.61)$, $\varepsilon=10^{-6}$
[paper §V]. Every error below lies under the $10^{-10}$ tolerance by a factor of at least 200 (largest:
$5.0\times10^{-13}$) [paper §V; `reports/tests/452` item 1].

### 5.1 Master table: general against headline

General [Report 11 Table 1a; paper Table tab:general]:

| Block | Encoding (unit) | Qubits | CX | $N_{\rm rot}$ | $T_{\rm fixed}$ | $T(10^{-6})$ | $\bar T$ | Error | Lean |
|---|---|---|---|---|---|---|---|---|---|
| A | twelve (step) | 50 (12+16+22) | 294 | 10 | 312 | 952 | $943.2\pm2.3$ | $2.7\times10^{-13}$ | N |
| A | spin network (step) | 23 (8+8+7) | 54 | 8 | 56 | 566 | $560.6\pm1.6$ | $1.1\times10^{-14}$ | N |
| A | LSH (step) | 31 (12+12+7) | 94 | 8 | 88 | 598 | $592.6\pm1.6$ | $1.6\times10^{-14}$ | N |
| B | rishon $U_BU_E$ | 58 (16+32+10) | 10 102 | 166 | 10 218 | 20 650 | $20\,620.2\pm58.8$ | $4.1\times10^{-13}$ | N |
| B | rishon $U_BU_DU_E$ | 58 | 10 134 | 174 | 10 218 | 21 146 | $21\,121.0$ (no s.e.) | $5.0\times10^{-13}$ | C |
| C | fuzzy inner step | 23 (16+0+7) | 1862 | 56 | 1826 | 5398 | $5336.2\pm17$ | $1.0\times10^{-14}$ (40 inputs) | – |
| C | fuzzy $U_B$ unit | 15 (8+0+7) | 1718 | 16 | 1826 | 2822 | 2821.0 | $3.8\times10^{-14}$ | – |
| C | fuzzy link unit | 4 | 36 | 10 | 0 | 644 | 628.8 | $3.4\times10^{-15}$ | – |

Headline [Report 11 Table 1b; paper Table tab:headline]:

| Block | Encoding (unit) | Entry | Qubits | CX | $N_{\rm rot}$ | $T_{\rm fixed}$ | $T(10^{-6})$ | $\bar T$ | Error | Lean |
|---|---|---|---|---|---|---|---|---|---|---|
| A | twelve | `r05-F2-005` | 31 (12+16+3) | 111 | 13 | 104 | 912 | $927.4\pm2.7$ | $1.0\times10^{-13}$ | N |
| A | spin network | `r02-F1-002` | 17 (8+8+1) | 31 | 17 | 16 | 1086 | $1092.0\pm3.1$ | $5.1\times10^{-15}$ | N |
| A | LSH | `r05-F3-005` | 24 (12+12+0) | 68 | 22 | 24 | 1396 | $1417.4\pm8.0$ | $1.4\times10^{-14}$ | N |
| B | rishon $U_BU_E$ | `r06-F3-006` | 52 (16+32+4) | 216 | 10 | 196 | 832 | $829.8\pm2.2$ | $1.35\times10^{-13}$ | N |
| B | rishon $U_BU_DU_E$ | `r06-F3-006` + $U_D$ | 52 | 248 | 18 | 196 | 1328 | 1330.6 | $1.54\times10^{-13}$ | C |
| C | fuzzy inner step | $U_B$ + 4 $\times$ link | 18 (16+0+2) | 131 | 49 | 72 | 3214 | $3149.6\pm16$ | $1.2\times10^{-14}$ (40 inputs) | – |
| C | fuzzy $U_B$ unit | `r10-F1-010` | 10 | 83 | 9 | 72 | 638 | $634.4\pm3.2$ | $5.4\times10^{-14}$ | – |
| C | fuzzy link unit | `r02-F2-001` | 4 | 12 | 10 | 0 | 644 | $628.8\pm3.8$ | $5.5\times10^{-15}$ | – |

All headlines are angle-linear ($\rho=0$) [paper Table tab:headline]. Changes within one row
[Report 11 Table 1c; paper Table tab:compare]:

| Encoding | CX general $\to$ headline | $\bar T$ general $\to$ headline |
|---|---|---|
| twelve | $294\to111$ ($\times2.65$, $-62.2\%$) | $943.2\to927.4$ ($-1.7\%$) |
| spin network | $54\to31$ ($\times1.74$, $-42.6\%$) | $560.6\to1092.0$ ($+94.8\%$) |
| LSH | $94\to68$ ($\times1.38$, $-27.7\%$) | $592.6\to1417.4$ ($+139.2\%$) |
| rishon $U_BU_E$ | $10\,102\to216$ ($-97.9\%$) | $20\,620.2\to829.8$ ($-96.0\%$) |
| rishon $U_BU_DU_E$ | $10\,134\to248$ ($\times40.9$, $-97.6\%$) | $21\,121.0\to1330.6$ ($-93.7\%$) |
| fuzzy inner step | $1862\to131$ ($\times14.2$, $-93.0\%$) | $5336.2\to3149.6$ ($-41.0\%$) |
| fuzzy all 12 links | $2150\to227$ ($-89.4\%$) | – |

The outer-link rows (electric phases of the 8 outer links; rishon det row; fuzzy kinetic row) are the same for
every circuit of an encoding and are listed separately: e.g. twelve 8 phase rotations, 0 CX, $T(10^{-6})=512$
[Report 11 Table 1c].

### 5.2 Twelve-qubit (headline `r05-F2-005`)

**Course of the search** [paper §V.B twelve; Report 2 §2, §4]: five seeds, the best a 162-CX plaquette circuit
imported from an earlier, unpublished design study; four families F1–F4. Best CX by round 0–5:
$162\to126\to120\to112\to111\to111$, while the nominal T rose from 660 to 912 in round 2 and stayed.
Ideas crossed families: a five-CX corner frame (F3) was combined with an AND computed inside the phase walk
(F2, F4), and three families converged independently on $(CX,T)=(111,912)$.

**What structure the search found** [paper §V.B twelve; Report 2 §5] (explanations are the proposers',
checked at the level of the argument by an independent physics review):
1. The 433 states split into 128 **bright pairs** (on which $H_B$ is a $2\times2$ block between a state and its
   partner with all four inner $j$ flipped) and 177 **dark** states with $H_B=0$: $2\cdot128+177=433$.
2. At a "diff" corner (two inner links with different $j$), Gauss's law gives
   $t_c=j_\ell\oplus j_{\ell'}=j_o\oplus j_{o'}$ ($\oplus$ = XOR): $t_c$ can be read from the two outer links.
   The bright coupling has modulus $|\kappa|=2\cdot2^{-n_1/2}\in\{2,1,\tfrac12\}$ for $n_1\in\{0,2,4\}$ diff corners.
3. A five-CX gadget per corner makes the flip of the four inner $j$ bits flip a single pivot qubit $q_\star$;
   the bright block becomes $\kappa X_{q_\star}$.
4. $e^{-i\beta\kappa X_{q_\star}}$, with $\kappa$ a function of four bits, is a sum of nine parity terms (a
   *Walsh series*: an expansion in products of $\pm1$ bit-parities), applied by a 15-CX **Gray-code walk**
   (a sequence of CX toggles that visits each needed parity once, changing one bit at a time) as nine $R_z$.

Totals: $N_{\rm rot}=13$ (9 walk + 4 electric), CX $=2\times48+15=111$; reads four outer qubits as controls, never
writes them.

**Cost and trade-off** [paper §V.B twelve]: $T_{\rm fixed}$ $312\to104$, but rotation T $640\to808$, so $\bar T$ fell
only $1.7\%$; at $\varepsilon=10^{-10}$ the balance reverses, $1352\to1456$ ($+7.7\%$). Pareto front: $(111,927.4)$,
$(121,745.6)$, $(162,666.6)$. The proposers' floor statements (no smaller Walsh support without extra Toffolis,
etc.) are search results, not proofs. Synthesised at $\varepsilon=10^{-6}$: error $3.7\times10^{-6}$ vs budget
$1.3\times10^{-5}$ [paper app-details].

**Tie note.** Five entries tie at the archive key (111, 912) and on the first three robust components
$(111,18\,548,0)$; the depth sum (34 384 vs 34 404) selects `r05-F2-005`, and the order is the same if $X$ is
counted as one gate (34 099 vs 34 119) [paper app-loopstats; Report 11 Table 1b note].

### 5.3 Spin network (headline `r02-F1-002`)

**Course** [paper §V.B spin network; app-details]: seven seeds incl. four earlier designs (34–44 CX). Best CX
34 $\to$ 32 (round 1) $\to$ 31 (round 2); nothing below 31 later. In round 3 two programs lowered the nominal T by
$R_z(\theta\pm\pi/4)T^{\mp}$ rewrites tuned at the nominal pair ($-24$ T there, $+13.2\pm2.3$ T on average): the
episode that motivated the robust key. By the robust key rounds 3–5 brought nothing, so the stop rule fired.

**Structure found** [paper §V.B spin network; Report 4 §3.6]:
- Three CX turn the four-link flip into an $X$ on one pivot $y_b$ and leave
  $e=y_b\oplus y_r$, $u=y_b\oplus y_t$, $v=y_r\oplus y_l$.
- In this frame the bright coupling is $\kappa=1-\chi(\tfrac94+\tfrac34Z_e)$ with $\chi=[u=0][v=0]$: $\kappa=1$
  ($\chi=0$), $-2$ (vacuum pair), $-\tfrac12$ (alternating pair).
- One clean ancilla holds $[c_0=0][c_2=0]$; $\chi$ is added in place by a relative-phase Toffoli on a non-clean
  target whose phase cancels on uncompute — removing a flag and its ancilla.
- The **phase walk**: after a Hadamard on the pivot, a 13-CX Gray-code walk applies 13 $R_z$ with angles in
  $\{\pm\beta,\pm\tfrac12\beta,\pm\tfrac14\beta,\pm\tfrac34\beta\}$; plus 4 electric phases = 17 rotations.
- CX $=3+6+13+1+6+2=31$; four relative-phase Toffolis give $T_{\rm fixed}=16$. Reads no outer qubit.

**Trade-off** [paper §V.B spin network]: per rotation still $\approx$63 T; the general circuit computed seven flags
(56 fixed T) and walked over four terms; the headline drops most flags and walks over 13 terms, so
$T_{\rm fixed}$ $-40$, rotation T $+560$. $T(10^{-10})$: $884\to1784$. Floors claimed (no 30-CX walk in the two-AND
space; no 31-CX design with fewer than 13 walk rotations) are limited to the spaces searched.

**Robust key per round** [paper app-loopstats]: $(34,16\,948,0,33\,064,19)$ $\to$ $(32,16\,948,0,33\,256,18)$ $\to$
$(31,21\,840,0,46\,024,17)$ (headline); rounds 3–4 had the same $\sum T$ but $\rho=1$; round 5 an angle-linear tie
$(31,21\,840,0,46\,104,17)$ that lost on depth.

### 5.4 LSH (headline `r05-F3-005`)

**What the loop could gain** [paper §V.B LSH; Report 8 §1]: in the (inner | outer) corner splitting, the LSH basis
is the spin-network basis in another bit code. The **transcoder** (project label) $\mathcal T$ rewrites LSH bits into
spin-network bits (`cx, cx, rccx` per site: 5 CX and 4 T per site, 20 CX and 16 T for 4 sites; the pair
$\mathcal T,\mathcal T^\dagger$ costs 40 CX and 32 T) [Report 12 §2.2]. So the best circuit known in advance is the
spin-network headline wrapped between $\mathcal T$ and $\mathcal T^\dagger$: $31+40=71$ CX. The LSH loop measures how
much of the transcoder cost is forced by the LSH register.

**Course** [paper §V.B LSH; app-details]: ten seeds; the wrapped 71-CX headline was best. Families: *transcoding*
(F1, F5: recode all sites, then a spin-network-style walk) and *native* (F2, F3, F4: work on raw loop-number bits
without forming the spin-network code) — "our terms" in the paper. The gains came from a native frame: with an exact
shortest tour (**Held–Karp**, a dynamic-programming algorithm for the travelling-salesman problem) of 24 walk toggles,
70 CX (round 3); with a 22-toggle walk found by **simulated annealing** (a randomised optimisation that sometimes
accepts worse moves to escape local minima), 68 CX (round 4). Round 5 only moved electric phases (depth-only tie).

**Structure found** [paper §V.B LSH; Report 8 §3.5]: a 23-CX frame each way folds the raw parity
$p=\bigoplus_{c=0}^3\ell_{nv}(c)$ into site 0; on bright codes $p$ is the class bit (kernel-checked). Toffolis of
Margolus type (3 CX, 4 T; real phases) replace the relative-phase Toffoli; six of them give $T_{\rm fixed}=24$.
A 22-toggle Gray-code walk applies 18 rotations $R_z(\pm\tfrac14\beta)$, a Walsh series over $\mathbb F_2^6$. The walk
reads two outer qubits of site 0 as controls, using the Gauss-law identity $\ell_{v1}(0)=\ell_{2v}(0)\oplus e$; deleting
or rerouting those controls gives error 2.0. Totals: $N_{\rm rot}=18+4=22$, CX $=46+22=68$.

**Trade-off** [paper §V.B LSH]: the loop removed 3 of the 40 transcoder CX; **37 survive** (68 vs 31 for the spin
network). Versus the wrapped seed, the native frame halves $T_{\rm fixed}$ ($48\to24$) but needs 22 rotations instead of
17, so $\bar T$ rises 26.1 %. $T(10^{-10})$: $916\to2312$. The headline has the **largest** $\bar T$ on its 7-point front;
going from 72 to 68 CX costs $+538.0$ in $\bar T$.

**The one independently confirmed negative result** [paper §V.B LSH; Report 8 §4 item 6]: in the walk space of the
headline frame, no walk of at most 21 toggles reproduces the target on the 37 relevant labels. A complete depth-first
enumeration of $9.81\times10^9$ plus $9.55\times10^7$ search nodes found none; an independent session reran it and
checked its floating-point feasibility test against exact modular rank on about $3\times10^7$ calls with no mismatch.
Hence no 67-CX circuit exists **inside this frame's walk space** — not a lower bound for LSH in general.

**Headline robust key per round** [paper app-loopstats]: `r00-seed-005` $(71,22\,480,0,46\,384,25)$ $\to$
`r02-F1-002` $(71,22\,320,\dots)$ $\to$ `r03-F3-003` $(70,27\,086,0,60\,193,24)$ $\to$ `r04-F3-004` $(68,28\,348,0,63\,598,24)$ $\to$
`r05-F3-005` $(68,28\,348,0,63\,378,24)$. It ties `r04-F3-004` and `r05-F5-005` on CX, $\sum T$, $\rho$ and qubits and
is chosen by depth sum.

### 5.5 Rishon (headline `r06-F3-006`)

**Task** [paper §V.B rishon]: the loop compressed the two-layer unit $U_B(\beta)U_E(\alpha)$ (validity on all 1296 inner
codes at three angle pairs, §1.8; no outer qubit read or written). Angle linearity was tested with three variables,
$(m_\alpha\alpha+m_\beta\beta+m_\gamma\sqrt2\beta)/d$ with $d\le64$.

**Structure found** — the central discovery is that **81 two-level rotations become one rotation**
[paper §V.B rishon; Report 6 §3.5]:
- The general $U_B$ is a product of 81 commuting two-level rotations, one multi-controlled rotation per bright pair.
- Round 1 (F1): a fixed reversible frame of CX and Toffoli gates maps every bright pair to two codes that differ on the
  same pivot qubit $q_\star$; the closed pair needs its own 16-CX gadget. In that frame the 81 rotations become **a single
  rotation on $q_\star$** whose angle is selected by a few flag qubits (a uniformly controlled rotation, 8 terms, 8 CX).
  This alone took the unit from 6874 to 256 CX.
- Round 2 (F3): an involution $\Pi$ (an operator with $\Pi^2=\mathbb 1$) exchanging pair members, with $e^{i\theta\Pi}$ done
  as controlled-$\Pi$, a rotation on a test qubit, controlled-$\Pi$ (a Hadamard-test identity).
- Round 3: controlled-$\Pi$ became $\mathcal HZ_t\mathcal H$ with four controlled Hadamards.
- Round 4: F1 and F3 found independently that the angle depends on only two flags (three values $-2\beta$, $-\beta$,
  $4\sqrt2\beta$), so 6 Walsh terms instead of 10, a 6-CX walk.
- Rounds 5–6: local rewrites (e.g. $CZ\cdot CX=S\cdot CY$; two relative-phase Toffolis $\to$ one relative-phase
  three-control $X$).

These explanations are the proposers'; independent sessions confirmed exactness and counts, not the explanations.

**Headline** [paper §V.B rishon]: 216 CX, 10 rotations (4 electric $-\tfrac34\alpha$ + 6 Walsh), $T_{\rm fixed}=196$,
$\mathrm{depth}_{\rm CT}=1350$; as built $130+3\cdot26+8=216$ (130 CX, 26 relative-phase Toffolis, 8 controlled
Hadamards). Unlike block A, **this is not a trade of CX for T**: the headline has both the smallest CX and the smallest
nominal T among 23 valid entries. Versus the cheapest valid seed (6874 CX): factor 31.8.

**Three-layer step** [paper §V.B rishon]: because $[U_D,U_E]=0$ the det layer goes in front: $216+32=248$ CX,
$T(10^{-6})=832+496=1328$, $\bar T=829.8+500.8=1330.6$ (det mean over 20 values of $\eta$, seed 20261110); errors
$1.54$, $1.59$, $1.57\times10^{-13}$ at three triples. The det layer (13 % of CX, 37 % of T) was not optimised.

**Per round** [paper Table tab:loops-rounds]: $(6874,17\,694,\dots)\to(256,1020)\to(252,1120)\to(232,1090)\to(228,846)\to(220,840)\to(216,832)$
(CX, nominal T). Every round improved; the stop was a budget stop, not saturation.

### 5.6 Fuzzy (headlines `r10-F1-010` and `r02-F2-001`)

**Two units** [paper §V.B fuzzy]: the step factorises exactly as
$U=[\bigotimes_{\rm outer}U_{EK}]\,U_B\,[\bigotimes_{\rm inner}U_{EK}]$ with
$U_{EK}=e^{-i(\frac\alpha2\mathcal K_1+\alpha_2\mathcal K_2)}$. The *magnetic unit* $U_B$ (8 row qubits, judged as the full
$256\times256$ block) and the *link unit* $U_{EK}$ (4 qubits, full $16\times16$ block; its second angle slot carries
$\alpha_2$, so a valid program is valid for every ratio $r$) were compressed separately.

**Link unit** [paper §V.B fuzzy]: in a Clifford frame both kinetic terms become diagonal (10 commuting $Z$-strings), so
$U_{EK}$ is a frame plus a *phase polynomial* (a circuit of CX and $R_z$ only); the ancilla-free bound for diagonal
unitaries gives at most $2^4-2=14$ CX. Seed 36 CX (30 after clean-up) $\to$ 13 (round 1) $\to$ 12 (round 2). The rotation count
(10) is fixed by the Hamiltonian, so T is unchanged. No 10- or 11-CX circuit in the proposer's exhaustive coset search:
evidence, not proof.

**Magnetic unit: structure found** [paper §V.B fuzzy; Report 10 §4]: CX $1718$ (1596 after clean-up) $\to$ 200 (round 1) $\to$
83 (round 8); from round 9 neither CX nor nominal T changed. All three families found: after a three-CX parity frame,
each of the **8 parity sectors** becomes $\sigma_pX_f$ times Bell-pair projectors (a *Bell pair* is a maximally entangled
two-qubit state) under an $f$-controlled permutation of four wires. **The sector frames need no sector control**, so
neighbouring frames merge into 8 controlled swaps in total; four sectors share one frame and one 12-term phase
polynomial; a signed relabelling maps two sectors onto two others. Later rounds reduced the multiplexed rotation to a
9-term Walsh series with a 9-CX walk. Negative results (no routing of $\le4$ controlled swaps normalises all 8 sectors,
12.7 million routings tried; relative-phase Toffolis never pay) are search results within a design.

**Magnetic unit: headline vs archive best** [paper §V.B fuzzy]: archive best `r12-F1-012`, key $(83,638,1517,10)$, has
Clifford offsets (§4.9); its T counts equal those of `r10-F1-010` at all 20 pairs ($\sum_iT_i=12\,688$ both), and its
nominal depth advantage (1517 vs 1546) disappears in the 20-pair sum (30 908 vs 30 902). Headline `r10-F1-010`:
robust key $(83,12\,688,0,30\,902,10)$; it ties `r10-F3-010` and `r11-F3-011` on the full robust key and on the archive
key, and the entry id breaks the tie. Versus general: CX $-95.2\%$ ($1718\to83$), nominal T $-77.4\%$ ($2822\to638$).

**Composed step** [paper §V.B fuzzy; Report 11 Table 1b]: $83+4\times12=131$ CX, $9+4\times10=49$ rotations,
$T(10^{-6})=638+4\times644=3214$, $\bar T=634.4+4\times628.8=3149.6\pm16$; with outer links 227 CX, 129 rotations,
50 qubits. On the 40 seeded inputs: error $1.2\times10^{-14}$, Gauss residual $5.9\times10^{-15}$. After compression the
12 link blocks carry 144 of the 227 CX.

**Why the composed $\bar T$ needs care** [Report 11 §3.6; audit 305 N8]: $\bar T_{\rm step}=\bar T_{U_B}+4\bar T_{\rm link}$ is a
*sum of per-unit means*. The link unit is averaged over independent $(\alpha,\alpha_2)$, the $U_B$ unit over $\beta$, while
the step uses $\alpha_2=\alpha/2$. It is not the mean of the composed circuit over one angle set, and its $\pm16$ assumes
independent scatter. The difference is small because T per rotation varies by only a few units.

**Per round, fuzzy $U_B$ archive best** (CX, nominal T) [paper Table tab:loops-rounds]: 1596, 200, 172, 151, 116, 94, 87,
84, 83 (round 8), then $(83,638)$ from round 9 to 13.

### 5.7 Why rishon and fuzzy shrank most

$-97.9\%$ (rishon) and $-93.0\%$ (fuzzy) in CX [Report 11 Table 1c] does **not** mean those models are cheap or that
the search was better there. Their general circuits were built pair by pair (rishon) and sector by sector (fuzzy),
without exploiting structure shared between pairs or sectors; the searches found that unused structure
[paper §V.A, §V.C]. Their uncompressed counts therefore do not measure the intrinsic cost of the two models
[paper §VII].

---

## 6. Cross-encoding comparison

### 6.1 What can be compared: three blocks

Block A (twelve, spin network, LSH) is one theory written three ways: comparable like for like. Blocks B and C are
**different models** with other state counts (38 432 and 101 197 218 against 433), other Hamiltonians and other
registers. **Ratios between rows of different blocks are not efficiency statements** [Report 11 §3.2; Report 12 §3.1].

Within block A [Report 11 "Reading Table 1"; paper §V.C]:
- The loop cut CX by 62 % (twelve), 43 % (spin network) and 28 % (LSH), to 111, 31 and 68 CX.
- The cheapest KS circuits we found, before (54) and after (31) compression, are in the spin-network encoding (one search per encoding, no proven optimum).
- LSH ends 37 CX above the spin network because 37 of the 40 transcoder CX survive.
- **CX was bought with T** in two of three: spin network and LSH raised $\bar T$ by factors 1.95 and 2.39; twelve kept it
  about equal ($-1.7\%$). This follows from the cost order, not from physics.

### 6.2 CX first against T first

[Report 11 Table 2; paper Table tab:tradeoff]

| Archive (ranked entries) | Headline (CX, $\bar T$) | T-first pick (entry, CX, $\bar T$) | General (CX, $\bar T$) | Pareto front (CX, $\bar T$) |
|---|---|---|---|---|
| twelve (21) | 111, 927.4 | `r00-seed-001` (imported seed), 162, 666.6 | 294, 943.2 | (111, 927.4), (121, 745.6), (162, 666.6) |
| spin network (23) | 31, 1092.0 | `r01-F5-001` (not angle-linear), 46, 486.7 | 54, 560.6 | (31, 1092.0), (32, 847.4), (34, 665.6), (42, 609.1), (44, 553.1), (46, 486.7) |
| LSH (28) | 68, 1417.4 | `r00-seed-002` (wrapped spin-network design), 84, 585.1 | 94, 592.6 | (68, 1417.4), (70, 1354.3), (71, 1116.0), (72, 879.4), (74, 697.6), (82, 641.1), (84, 585.1) |
| rishon $U_BU_E$ (23) | 216, 829.8 | `r06-F1-006`, 218, 829.2 | 10 102, 20 620.2 | (216, 829.8), (218, 829.2) |
| fuzzy $U_B$ (41) | 83, 634.4 | `r13-F3-013` (Clifford offsets), 89, 520.0 | 1718, 2821.0 | (83, 634.4), (89, 520.0) |
| fuzzy link (4) | 12, 628.8 | same entry `r02-F2-001` | 36, 628.8 | (12, 628.8) |

What it means [paper §V.D; Report 11 §3.3]:
- **The answer changes in four of six archives** (twelve, spin network, LSH, fuzzy $U_B$).
- **Spin network has the widest trade-off**: CX $31\to46$ lowers $\bar T$ $1092.0\to486.7$, below even the general
  circuit's 560.6. One extra CX (32) already buys a 22.4 % lower $\bar T$; the general circuit is dominated by a seed with
  44 CX and $\bar T=553.1$ [paper §V.B spin network].
- **LSH**: the headline has the largest $\bar T$ on its front; the T-first pick costs 16 CX more and 832.3 fewer T.
- **Twelve**: T-first is the imported seed: 51 more CX, 260.8 fewer T.
- **Rishon**: practically one point (2 CX and 0.6 T apart, within the standard error).
- **Fuzzy $U_B$**: one extra AND pair (6 CX, 8 fixed T) removes two rotations, net $-124$ T nominal ($-114.4$ in $\bar T$).
  By the sum rule the composed inner step would be 137 CX, $\bar T=3035.2$, against 131 and 3149.6 — but that composed
  step was built only as an uncommitted prototype and was **not verified as a step** [paper §V.B fuzzy].
- T-first picks come from archives that a CX-first search produced; a T-first *search* could find lower T.

**The trade-off figure** (`results/crosscheck/tradeoff.pdf`, regenerated by `scripts/m11_results.py` at `328e071`;
copied to `docs/paper/figures/`): one panel per archive, CX on the horizontal axis and $\bar T$ (`T_avg`) on the vertical,
every ranked entry as a point, the Pareto front as a line, the CX-first headline as a star, the T-first pick as a diamond,
and the general circuit as the rightmost point. Panels of rishon and fuzzy are not comparable with the KS panels
[paper Fig. tradeoff].

### 6.3 Spectra cross-check

All from `results/crosscheck/spectra.json` @ `328e071` (clean tree), $g^2\in\{0.5,1,2\}$ [Report 11 §3.4; paper §VI].

**Same model (block A): exact agreement.**
- The 433 sorted levels (eigenvalues) of $H(g^2)$ built by the three encodings' own code agree to $2.8\times10^{-14}$,
  $1.2\times10^{-14}$, $2.7\times10^{-14}$ at $g^2=0.5,1,2$ (tolerance $10^{-10}$).
- Plaquette eigenvalues $-2,-1,-\tfrac12,0,\tfrac12,1,2$ with multiplicities $16,96,16,177,16,96,16$ in all three.
- Bases differ by signs only (spin network and LSH each carry 64 minus signs relative to twelve); targets transported
  between sign conventions agree to $\le3.0\times10^{-15}$.
- Nine **cross-verdicts** (project label: one encoding's circuit judged by the evaluator against another encoding's
  target) all pass: general circuits $2.7\times10^{-13}$, $1.1\times10^{-14}$, $1.6\times10^{-14}$; headlines between
  $4.8\times10^{-15}$ and $1.0\times10^{-13}$.
- **Negative control**: with the foreign target shifted to $\beta+10^{-6}$, all three general circuits are rejected with
  block errors $2.0000000012$, $2.0000000018$, $2.0000000034\times10^{-6}$, matching the prediction
  $\|H_B\|\delta=2\times10^{-6}$ (window $[1.9,2.1]\times10^{-6}$).
- Honest caveat (audit 309 N5): by the triangle inequality a cross-verdict follows from the circuit's own verdict plus the
  agreement of the transported targets, so it is a **consistency check, not new evidence**.

**KS link inside the rishon and fuzzy links: exact identity with a large leak.** A $16\times5$ isometry maps the 5 KS
link states into each model's 16-dimensional link so that compressed link and plaquette operators equal the KS ones to
$\le4.7\times10^{-16}$ (tolerance $10^{-12}$). But the *leak* (the part that leaves the embedded space) is of order one:
squared plaquette leak 15 (rishon), $\tfrac{33}{8}$ and 4 (two fuzzy embeddings). At the nominal angles the rishon step is
at operator-norm distance 1.990 from the KS step.

**Rishon $\to$ KS: a limit of a three-coupling family.** With $\lambda_D=-L$, $c_E=\tfrac{g^2}2-\tfrac{8L}3$, $c_B=\tfrac1{g^2}$,
the 433 lowest levels tend to KS with error $\propto1/L$; measured slopes $-0.9973$, $-1.0010$, $-1.0043$ (tolerance $0.02$
around $-1$); coefficient $\tfrac{13}{4g^4}w_{\rm upper}$ matched to $0.17\%$, $0.08\%$, $0.30\%$ (tolerance 1 %).
It needs $c_E<0$, so it is a property of the model family, not of the nominal point.

**Fuzzy $\to$ KS.** At $r=0$ only 2 of the 16 flavour sectors reproduce the KS closed block (to $1.8\times10^{-15}$); the others
miss by $\ge0.608$ (bound $0.5$). No KS limit exists inside $\xi_1\mathcal K_1+\xi_2\mathcal K_2$. The fuzzy gap closes at
weak coupling like $(g^2)^7$ (exponent $7.0286$, tolerance $7\pm0.06$), opposite to KS, by design of the model.

(The physics of these relations belongs to the model chapter; here the point is that they define what may be compared.)

### 6.4 What is and is not comparable

[Report 11 §3.5; paper §VI.E]

| Comparison | Status |
|---|---|
| twelve, spin network, LSH: levels, step unitaries, circuits | exact agreement; gate counts comparable like for like (registers differ: that is part of what an encoding is) |
| KS link inside rishon / fuzzy link | exact identity with a large, quantified leak |
| rishon $\to$ KS | limit of a three-coupling family only (needs $c_E<0$) |
| fuzzy ($r=0$) $\to$ KS | exactly 2 of 16 flavour sectors; no limit with $\mathcal K_2$ |
| gate counts of rishon and fuzzy vs block A | **not comparable** (different unitaries on different registers) |
| rishon three-layer vs loop unit | comparable within the rishon row only (det layer adds 32 CX, 496 T) |
| fuzzy composed $\bar T$ | a sum of per-unit means, not a common-angle mean |
| state counts, spectra at equal $g^2$ outside the relations, one-step unitaries at equal angles, continuum limit | not comparable / not testable on one plaquette |

---

## 7. Limits — an honest list

1. **No proven optimum.** No loop reached a proven optimum. Twelve and fuzzy $U_B$ were closed by decision; spin network by
   the no-gain rule; rishon and LSH at the 20-session limit (rishon still improving in its last round); fuzzy link after an
   exhaustive search within the proposer's design [Report 12 §4; paper §VII]. Floors stated by proposers are search results,
   not proofs. The one tester-confirmed negative result (no 67-CX LSH circuit) covers one walk space only.
2. **One search per encoding**, with unequal effort (2 to 13 proposer rounds). Proposer wall time and token cost were not
   recorded [paper §VII]. Different effort means block-A comparisons rest on one sample of the search each.
3. **CX-first is a choice.** All headlines are CX-first; T-first changes the answer in four of six archives; only archive
   entries were compared [Report 11 §4 (iv)].
4. **Gauss-law reliance.** Every circuit is exact on physical states only. The twelve and LSH headlines read 4 and 2 outer
   qubits as controls; **on non-physical inputs the LSH headline differs from the exact step by up to 2.0** in operator norm
   (audit 308) [Report 12 §4].
5. **Fuzzy step checked by sampling.** The composed fuzzy step (general and headline) is exact layer by layer but checked as a
   whole on **40 seeded inputs** only; no Lean certificate exists for any fuzzy circuit; validity of the fuzzy units at other
   angles rests on the three-pair skeleton check [paper §VII; Report 12 §4].
6. **Rishon three-layer step certified by composition**, not by one Lean theorem; rishon Gauss checks use 273 sampled states;
   coverage of all 38 432 states rests on the inner-code inequality, a written argument [Report 12 §4; METHODS-rishon R16].
7. **Lean trust limits**: pinned targets tied to the Hamiltonians numerically; "all angles" holds for the gate family read off
   the circuit, while the program's emission of that family is checked at finitely many pairs (25, 23) [Report 12 §4].
8. **First-order only.** Only the first-order step was compressed, at the nominal angles; second-order steps and the outer
   rows of KS and rishon were not (the fuzzy outer links reuse the compressed link unit: 96 of the 227 CX) [Report 12 §4].
9. **Blocks not comparable.** Gate counts across blocks A, B, C compare different unitaries on different registers
   [Report 11 §3.5]. The rishon det coupling $\lambda_D=0.43$ ($\eta=0.29$) is a generic test value, not physical.
10. **Synthesis dependence.** T counts depend on pygridsynth 1.2.0 and the fixed per-rotation $\varepsilon$; Qiskit's pass
    agrees to $\pm6$ T per rotation [Report 11 §4 (i)].
11. **Provenance caveat.** The fuzzy general numbers come from a dirty tree (`8e71c38`), reproduced to identical numbers by
    tester 301; they are used only as the "before" column [Report 11 §4].

---

## Where to read more

- **Final numbers and limits:** `docs/report-12-final-project-report.md` (§2.3 loops, §3 results, §4 limits);
  `docs/report-11-cross-encoding-comparison.md` (Tables 1a–1c, 2, 3; §3.6 definitions).
- **Methods:** `docs/METHODS.md` §6 (evaluator), §7 (metrics, synthesis), §9 (loop), §11 (Lean), §12 (consolidation,
  headline rule and the `prompts/010` amendment), §13 (cross-check); `docs/METHODS-rishon.md` R6, R12, R15, R16;
  `docs/METHODS-fuzzy.md` F6, F9; `docs/METHODS-spinnet.md` 10.5.
- **Per-encoding compression stories:** Reports 2 (twelve), 4 (spin network), 6 (rishon), 8 (LSH), 10 (fuzzy) in `docs/`.
- **Paper (reviewed wording):** `docs/paper/sections/intro-model-methods-part2.tex` (Methods), `compress-ks.tex`,
  `compress-other.tex`, `results-a.tex`, `results-b.tex`, `app-details.tex`, `app-loopstats.tex`.
- **Raw data:** `results/crosscheck/gate-table.json`, `results/crosscheck/spectra.json`, `results/crosscheck/tradeoff.pdf`,
  `results/summary/encodings-gate-counts.{md,json}`, `results/compress/<enc>/{summary,robust}.json`,
  `compress/discoveries/<enc>.md` (proposers' recorded insights).
- **Plans behind the rules:** `prompts/001` (cost order), `prompts/004` (leak as amplitude), `prompts/005` (pruning cap),
  `prompts/006` (Lean), `prompts/008` (consolidation), `prompts/010` (fuzzy headline rule).
- **Code:** `src/su2plaq/evaluate/evaluator.py`, `src/su2plaq/evaluate/sparse_sim.py`, `src/su2plaq/compress/`
  (loop, archive, robust key), `src/su2plaq/encodings/registry.py`, `lean/` (proofs and checker).
- **External:** Gu, Kemeny, Yelin, Lukin arXiv:2610.22367 (loop); Ross–Selinger arXiv:1403.2975 (synthesis);
  Mouret–Clune arXiv:1504.04909 (MAP-Elites); Giles–Selinger arXiv:1212.0506 (exact Clifford+T entries);
  Bauer–Fike, Numer. Math. 2 (1960) 137.

---

# Chapter 3 — The repository: layout, code, tests, data, and how to run things

This chapter is a map of the repository `/home/digimonk/Projects/su2qc-encoding` at commit `50323b6` (branch `merge-desktop-tracks`, 2026-11-23). It tells you where each kind of thing lives, what the code does and in which order, how correctness is pinned down by tests, where the numbers are stored, and the exact commands to reproduce them. The physics (the plaquette, the five encodings, the Trotter step) is covered in other chapters. Here the physics appears only as far as it explains why a folder or module exists.

The numbers in this chapter were measured on 2026-11-30 with read-only commands: `git ls-files <dir> | wc -l` for tracked file counts, `find <dir> -type f | wc -l` for files on disk, `du -sh` for sizes, and `pytest --collect-only -q <dir>` for test counts. No test was executed.

A few words used throughout:

- **Repository / git.** git is the version-control program. A *commit* is a saved snapshot of all tracked files, named by a short hash such as `50323b6`. A file is *tracked* when git records it, and *ignored* when it is listed in `.gitignore`.
- **Branch.** A movable name for a line of commits.
- **Tag.** A fixed name attached to one commit (for example `milestone-4`) that never moves.
- **Worktree.** A second working folder checked out from the same repository at another commit. The project uses one to regenerate results from a clean commit.
- **Python package / module.** A module is one `.py` file. A package is a folder of modules with an `__init__.py`.
- **Qiskit.** IBM's open-source Python library for quantum circuits. A `QuantumCircuit` is its circuit object. The *transpiler* is Qiskit's compiler, which rewrites a circuit into a given gate set and optimises it.
- **Qiskit Aer.** Qiskit's simulator package.
- **pygridsynth.** A Python implementation of the Ross–Selinger algorithm. It approximates one $R_z(\theta)$ rotation by a Clifford+T gate word to precision $\varepsilon$.
- **JSON.** A plain-text data format of nested key–value objects. Every result in this project is a JSON file.
- **SHA-256 hash.** A 64-hex-digit fingerprint of a file's bytes. If one byte changes, the hash changes.

---

## 1. Top-level layout

| Path | Tracked files / on disk | What it holds and why |
|---|---|---|
| `CLAUDE.md` | 1 | Project instructions for the AI agents: environment, commands, memory warnings, layout. It is the source of the "How to run" section below. |
| `pyproject.toml` | 1 | Package metadata (`name = "su2plaq"`, `requires-python >= 3.12`). Nothing is installed: the comment says "No installation needed: pytest.ini sets pythonpath = src". |
| `pytest.ini` | 1 | Test-runner configuration: `testpaths = tests`, `pythonpath = src`, `addopts = -p no:cacheprovider`, and one *marker* `slow` (a label you can select or deselect with `-m`). |
| `.gitignore` | 1 | Ignores `scratch/`, `should-be-deleted/`, `graphify-out/`, `compress/cache/`, `lean/.lake/`, `lean/AxiomCheck*.lean`, the Lean certificate JSONs under `compress/lean/certs/`, and `__pycache__`. |
| `src/su2plaq/` | 110 tracked | The Python package: all production code (Section 2). |
| `tests/` | 268 tracked / 459 on disk | `tests/unit/` (the builder's tests), `tests/acceptance/` (locked definition of "correct", Section 4), and `tests/independent/` (the testers' own check scripts, 94 tracked files). |
| `lean/` | 63 tracked / 148 961 on disk | The Lean 4 project: theorems, an exact certificate checker, and committed theorem files (Section 3). The on-disk count is dominated by `lean/.lake/` (7.8 GB of Mathlib and build products, ignored). |
| `results/` | 3096 tracked, 53 MB | Every number that leaves the project, as JSON with provenance, plus circuit files (`.qpy`, `.qasm3`) and rendered tables (Section 5). |
| `compress/` | 556 tracked / 12 676 on disk | Data of the LLM compression loop: proposer programs, MAP-Elites archives, briefs, specs, ideation notes, attempts and discoveries logs. `compress/cache/` (12 033 files, 48 MB) is an ignored result cache. |
| `scripts/` | 16 tracked | One-off and per-milestone drivers that write the result files (Section 6). |
| `tools/` | 7 tracked | Lock checker, memory-capped runners, usage guard (Section 6). |
| `docs/` | 37 tracked | `METHODS.md` and four track-specific `METHODS-*.md` (equations, conventions, sources), the 13 project reports `report-1-…md` to `report-12-…md` (including a report-5 addendum), and `docs/paper/` (the LaTeX paper). |
| `docs/paper/` | — | `main.tex` (long version, 31 pages per commit `622a152`), `short.tex` (5-page version, commit `40e6037`), `sections/*.tex` (12 section files), `refs.bib`, `figures/tradeoff.pdf`, and the compiled `main.pdf` / `short.pdf`. |
| `reports/<kind>/` | 194 tracked | One numbered report per agent run: `tests/` 142, `audits/` 19, `research/` 19, `benchmarks/` 13, `fixes/` 1. Names follow `NNN-short-slug.md`. |
| `prompts/` | 28 tracked | Every plan, numbered by track: 000–099 twelve-qubit and cross-track (000–010), 100–199 spin network (100–104), 200–299 rishon (200–205), 300–399 fuzzy (300–302), 400–499 LSH (400–402). In each range the highest number is the plan in force. |
| `notes/` | 11 tracked | `STATUS.md` (project state, decisions, known issues; only the coordinator edits it), the per-track STATUS files of the parallel phase (`STATUS-spinnet-m3-m4.md`, `STATUS-rishon-m5-m6.md`, `STATUS-fuzzy-m9-m10.md`), merge notes, and `wip/` (four patches held back from the consolidation). |
| `refs/` | 12 tracked | Source material: the Gu–Kemeny–Yelin–Lukin paper (arXiv:2610.22367, PDF and text), your plaquette note and script (`su2_plaquette_truncations_encodings.md`, `su2_plaquette_encodings.py`), Paulo's files in `refs/paulo/` (QASM, QPY, gate list, notebook, `SOURCE.md`), `refs/fuzzy/fuzzy-hamiltonian-digonto.pdf`, and `refs/trotter/plaquette_seeds.json` (seed circuits exported from the sibling project su2qc-trotter). |
| `env/` | 2 tracked | `python-version.txt` and `requirements-coding.txt` (a `pip freeze` of the conda environment). |
| `scratch/` | 11 tracked / 245 625 on disk, 2.2 GB | Agents' temporary work. Ignored by `.gitignore`, although 11 planner prototype files under `scratch/planner/` are tracked: they were added before the ignore rule. |
| `should-be-deleted/` | 0 tracked, 26 GB | Leftovers the coordinator judged safe to delete: old worktrees, dirty regeneration attempts, aborted test runs, a paper draft. `should-be-deleted/README.md` explains each item. Remove the registered worktrees first (see Section 8). |
| `graphify-out/` | 0 tracked, 257 MB | The knowledge graph of the repository made by the *graphify* tool (`graph.json` with 14 796 nodes, `graph.html`, `GRAPH_REPORT.md`, daily snapshots). Ask it questions with `graphify query "…"`. |
| `.claude/` | 0 tracked | `settings.local.json`: project-local Claude Code settings. |

Ignored folders you might expect but will not find: there is no `build/` or `dist/`, because the package is never installed.

---

## 2. The Python package `src/su2plaq/`

The package has 110 modules. Because `pytest.ini` and every script put `src` on the import path (`pythonpath = src` or `PYTHONPATH=src`), you import it as `import su2plaq…` without installing it. Two conventions hold everywhere:

- Qubit integers are *little-endian*: qubit 0 is the least significant bit (package docstring). This is Qiskit's convention.
- Every docstring cites the plan section (`prompts/NNN §x`) and the `docs/METHODS*.md` section it implements. Use those citations to find the equations.

### 2.1 Subpackages, one by one

**`geometry.py`** — the plaquette diagram: 12 links (4 inner and 8 outer), 4 four-valent corners, and the point-split graph. Classes `Link`, `Corner`, `Diagram`, `SplitGraph`. Functions `plaquette_diagram()` and `point_split()`. METHODS §1.

**`su2/`** — SU(2) algebra.
- `algebra.py`: `spin_matrices`, `clebsch_gordan`, `LinkSpace` (the electric-basis link Hilbert space), `paulo_U` and `paulo_adapter` (the map $V_P$ to Paulo's basis, METHODS §3.1).
- `wigner.py`: `six_j` and `f_symbol` (Wigner 6j symbols and the recoupling F-symbol).

**`exact/`** — the exact reference: what each circuit must equal. There are two independent constructions, called *route A* and *route B* (the project's own labels).
- `physical.py` (route A): the gauge-invariant states built as products of corner singlets. `physical_basis()` returns a `PhysicalBasis`. Also `gauss_residuals`, `gram`, `counts`, and the outer-pattern tools `s_o_support` and `outer_patterns`. For $j_{\max}=\tfrac12$ there are 433 physical states.
- `operators.py`: `plaquette_W`, `h_electric_inner`, `h_electric_outer`, `h_magnetic_phys`, `hamiltonian_phys`, and `target` (the exact Trotter-step unitary on the physical basis).
- `spinnet.py` (route B): spin-network labels and the 6j plaquette (`plaquette_P`, `K_inner`, `h_magnetic_phys_6j`).
- `compare.py`: `gauge_align`, `spectra_match`, `outer_block_structure` (route A against route B).

**`encodings/`** — how a physical state is written on qubits.
- `base.py`: the protocol every encoding follows (`Layout`, `EncodedBasis`, `Encoding`). It also holds `NOMINAL_ANGLES` $(\alpha,\beta)=(0.37,0.61)$ per encoding.
- One module per encoding: `twelve.py` (`TwelveQubit`: Paulo's Eq. 31 code with 3 qubits per inner link, plus a 2-qubit code per outer link), `spinnet.py` (`SpinNet`, 16 qubits), `rishon.py` (`RishonEncoding`, 48 qubits), `lsh.py` (`LSH`, 24 qubits), `fuzzy.py` (`FuzzyEncoding`, 4 qubits per link, 48 qubits).
- `registry.py`: one static table `name -> EncodingInfo` with six entries (`twelve`, `spinnet`, `rishon`, `lsh`, `fuzzy_ub`, `fuzzy_link`). Each entry lists the encoding object, the extra files that decide its verdicts, and its *hooks*. A hook is a `"module:attr"` string naming a function the shared code calls: general circuit, round-0 seeds, Lean certifier, headline rule, and so on. Lookups are `get`, `info`, `names`, `resolve`. This table replaced *monkey-patching* (track code overwriting functions inside shared modules at run time) during the consolidation (prompts/008). The test m2c locks this change.

**`circuits/`** — the *general* (uncompressed) circuits, one module per encoding. Each one exposes `build_UE` (electric layer), `build_UB` (magnetic layer), and `build_step` (one Trotter step, order 1 or 2). Extras:
- `twelve.py`: `paulo_circuit`.
- `spinnet.py`: `paulo_circuit`, `trotter_v2_circuit` (imported external circuits).
- `rishon.py`: `build_UD` and `prepend_det_layer` (the determinant term as a third layer).
- `lsh.py`: `wrap_spinnet`.
- `fuzzy.py`: `link_UE`, `link_UK`, `build_UK`.

The register order is stated in each docstring, for example "d (12), then o (16) if present, then ancillas". Here *d* is the data register of the inner links, *o* the outer links, and an *ancilla* is a helper qubit that must return to $|0\rangle$.

**`evaluate/`** — the judge. One evaluator serves the acceptance tests and the compression loop.
- `evaluator.py`: `evaluate(qc, enc, target, *, tol_err=1e-10, tol_gauss, method, engine, states, prune_fraction) -> Verdict`. It asks: "is the circuit, up to ONE global phase, the target on every physical state, with clean ancillas, no write access to the outer controls, and Gauss-law-respecting outputs?" The returned `Verdict` holds `ok`, `reason`, `op_norm_error`, `leak_amplitude`, `span_leak`, `gauss_residual`, `dirty_ancilla`, `phase`, `dropped_total` (the certified pruning bound), `certified`, `engine`, the timings, and so on. `synth_tolerances(n_rot, eps)` gives the looser tolerances $n_{\rm rot}\varepsilon+10^{-9}$ for Clifford+T-synthesised circuits.
- `sparse_sim.py`: the project's own batched sparse simulator, the default *engine*. `run_batch` and `encoded_block`. Inside, `_translate` lowers a Qiskit circuit to a standard gate list, and the Lean checker replays that same list.
- `aer_check.py`: second engines built on Qiskit Aer (`aer_statevector_block`, `aer_mps_block`). They are used as an independent cross-check.

**`metrics/`** — cost.
- `logical.py`: `logical_metrics` (CX count, rotation count, depth after lowering to the logical gate set).
- `cliffordt.py`: `pygridsynth_tcount`, `synthesize`, `t_table` (the T count at $\varepsilon\in\{10^{-4},10^{-6},10^{-8},10^{-10}\}$), `ct_compile`.
- `provenance.py`: `provenance(seeds)`, the provenance block of every result file (Section 5.2). *Provenance* means the record of where a number came from.

**`results/`** — `store.py` (`save_result` and `load_result`: one JSON file per circuit, keys in a fixed order) and `report.py` (`render`: a deterministic Markdown table made only from the JSON).

**`compress/`** — the shared compression loop. It is the project's implementation of the Gu–Kemeny–Yelin–Lukin LLM loop (METHODS §9, §12).
- `spec.py`: `TaskSpec` (encoding, kind, angles, gate set, budgets), `default_spec(encoding, kind)`, `get_encoding(name)`.
- `oracle.py`: the exact target for proposers (`target`, `column`, `element`, `codec`). A program may import it to solve its angles from the operator, so angles are never typed in by hand.
- `builder.py`: `Builder`, a circuit builder restricted to the allowed gate set (`.h`, `.s`, `.t`, `.rz`, `.crx`, `.cp`, `.mcx`, `.alloc`, …). Every proposer program uses it. Also `program_sha256` and `parse_program_header`.
- `evaluate.py`: `evaluate_program` and `evaluate_circuit`. It runs a candidate program in a fresh *worker* subprocess (`python -m su2plaq.compress.evaluate --worker`) under a write guard. Modes: *trial* (a subset of states) and *full* (every state, at the nominal and alternate angles). It returns a `ProgramResult`.
- `synth.py`: `gridsynth_T` (disk-cached) and the archive `key` and `cell` functions.
- `archive.py`: `Archive` (the MAP-Elites archive) and `Entry`. *MAP-Elites* is an evolutionary search that keeps the best candidate ("elite") in each cell of a grid of features, so that diverse solutions survive. The cost key is lexicographic $(\mathrm{CX},T_\varepsilon,\mathrm{depth_{CT}},\mathrm{qubits})$. The cell is $(\lfloor k\log_2(\mathrm{CX}+1)\rfloor,\lfloor k\log_2(T_\varepsilon+1)\rfloor)$ with $k=8$. Only valid entries are inserted.
- `baselines.py`: round-0 seeds. `general_circuit` (the general circuit as a program), `qiskit_l3` (Qiskit transpiler optimisation level 3), `general_polished`, `import_seed`, `evaluate_seed`, `verify_synthesised`.
- `passes.py`: `polish`, deterministic rewrite passes. Each rewrite rule names a Lean theorem.
- `brief.py`: `make_brief` and `make_ideation_brief`, which write the proposers' instructions.
- `round.py`: `run_round` (one loop round) and `certify_best`.
- `robust.py`: the *headline rule* (the project's own term). A report quotes the valid entry with the smallest robust key over 20 locked angle pairs (`headline`, `robust_metrics`, `angle_offsets`; METHODS §12.4).
- `replay.py`: re-evaluates all recorded rounds under the current code (METHODS §12.3).
- `report.py`: the before/after table.
- `provenance.py`: the evaluator code hash `code_hash()` and `code_hash_for(encoding)`, plus `machine()`.
- `run_candidate.py`: the command-line interface (*CLI*) a proposer calls to test a program.
- `metrics.py`: cost metrics of a candidate.

**`lean/`** — the Python side of the Lean layer (Section 3).
- `exact.py`: exact arithmetic in $K=\mathbb{Q}(i,\sqrt2,\sqrt3)$ and Laurent polynomials, exact physical states and targets.
- `certify.py`: `export_certificate`, `check_certificate`, `certify_circuit`, `write_theorem_file`.
- `pins.py`: writes `Pins.lean`, SHA-256 fingerprints of the exporter's data.
- `structure.py`: the structure certificate and `structure.json`.
- `project.py`: runs `lake`, audits axioms, scans for `sorry`.
- `lemmas.py`: per-program lemma files.
- `rules.py`: the map from polish rule to Lean theorem.

**Track subpackages.** Each encoding team ("track") kept its own physics here:
- **`spinnet/`** (track S): `walk.py` (the skeleton language and exact angle solve of the phase-walk circuits), `paulo.py` (parses Paulo's 15-qubit gate file), `trotter_v2.py` (vendored su2qc-trotter skeletons), `lean_export.py`, and `loop.py` (spin-network compression hooks; since prompts/008 a *facade*, a thin module that keeps old names and forwards to the shared code).
- **`rishon/`** (track R):
  - Physics and verification: `algebra.py` (Jordan–Wigner fermion modes, `RishonLink`), `operators.py` (inner operators on the 1296 valid codes), `physical.py` (corner kernels, `rishon_basis`), `frames.py` (design of the exact $U_B$), `observables.py`, `verify.py` (sampled Gauss check plus the evaluator on the inner view).
  - Output and Lean: `results.py`, `lean_export.py`, `lean_cert.py` (three-angle Laurent certificates).
  - `compress/`: the rishon loop facade (`spec`, `oracle`, `evaluate`, `round`, `robust`, `replay`, `three_layer`, `baselines`, `brief`, `run_candidate`, and the stub `_pending.py`).
- **`lsh/`** (track L): `operators.py` (LSH site flux, ladder amplitudes, $H_E$, $H_B$), `walk.py` (skeleton language), `rs_split.py` (Raychowdhury–Stryker point splitting), `loop.py` (LSH compression hooks: seeds, stop rule), `lean_export.py`.
- **`fuzzy/`** (track F): `link.py` (fuzzy-link operator algebra), `plaquette.py`, `gauss.py` (Gauss law, counts, seeded physical states), `targets.py` (exact $U_E$, $U_K$, $U_B$), `verify.py` (block verification adapter), `observables.py` (comparison with Kogut–Susskind), `units.py` (the two compression units `fuzzy_ub` and `fuzzy_link` as registry entries), `compress_hook.py` (composes a full step from unit circuits), `headline_step.py`.

**`crosscheck/`** — milestone M11, the cross-encoding comparison. It decides no verdict and no archive metric ("Not in any hash list").
- `ks.py`: the three Kogut–Susskind encodings (twelve, spinnet, LSH) side by side: `cross_verdict` runs one encoding's circuit against another encoding's transported target.
- `embed.py`: the KS link as a compression of the rishon and fuzzy links.
- `limits.py`: rishon$\to$KS and fuzzy limits.
- `report.py`: `spectra_results`, `gate_table`, `tradeoff_figure`.

**`_stub.py`** — `todo(name)` raises `NotImplementedError`. It was used at step 0.1 so that not-yet-built names exist. The acceptance conftest turns that error into a `PENDING:` failure.

**`_api.py` is not in the package.** It lives at `tests/acceptance/_api.py` (Section 4).

### 2.2 How the pieces connect (data flow)

```
               su2/ (CG, 6j, Paulo adapter)     geometry.py (12 links, 4 corners)
                         \                       /
                          v                     v
                 exact/  route A: physical.py (433 states) + operators.py (H, target U)
                         route B: spinnet.py (6j) ---- compare.py (A vs B)
                                     |
                                     v
     encodings/<enc>.py  (codec: physical state <-> qubit basis; registry.py = table of hooks)
                                     |
      circuits/<enc>.py build_UE / build_UB / build_step   -->  qiskit QuantumCircuit
                                     |
                                     v
      evaluate/evaluator.evaluate(qc, enc, target) --engine--> sparse_sim.py  (| aer_check.py = 2nd engine)
                                     |  Verdict(ok, reason, errors, phase, ...)
                                     v
      metrics/logical.py + cliffordt.py  (CX, depth, T(eps) via pygridsynth)
                                     |
      results/store.save_result + metrics/provenance.provenance()
                                     |
                                     v
      results/<enc>/{UE,UB,step}.json (+ .qpy/.qasm3)  <-- scripts/m1,m3,m5,m7,m9_results.py

 COMPRESSION LOOP (per encoding, rounds r = 0,1,2,...)
      compress/spec.TaskSpec + oracle.py --> compress/specs/<enc>-<kind>.md
      brief.make_brief --> compress/briefs/<enc>/round-rrr-Fk.md --> proposer agent
      proposer writes compress/programs/<enc>/<Fk>/NNN-slug.py   (uses compress.builder.Builder)
      round.run_round: compress/evaluate.evaluate_program (worker subprocess, trial/full)
           --> synth.key/cell --> archive.Archive.insert --> compress/archive/<enc>/entries/rRR-Fk-NNN.json
           --> results/compress/<enc>/round-rrr.json, compress/attempts/<enc>.jsonl, compress/discoveries/<enc>.md
           --> lean/certify (or track lean_cert/lean_export) --> Entry.lean
      robust.headline --> results/compress/<enc>/{robust.json, summary.json}
      scripts/m4,m6,m8_results.py --> results/<enc>/mN-compressed.json, mN-before-after.md, lean/certs/*-best-step.lean

 CROSS-ENCODING
      crosscheck/{ks,embed,limits,report}.py  <-- scripts/m11_results.py --> results/crosscheck/{spectra,gate-table}.json,
                                                                              tables.md, tradeoff.pdf
      scripts/summary_table.py (reads committed results only) --> results/summary/encodings-gate-counts.{json,md,pdf}
```

In one sentence: exact physics gives the target, an encoding maps it to qubits, a circuit is built, the evaluator certifies it against the target, metrics price it, and the result and its provenance go to JSON. The compression loop repeats this for many proposer programs, keeps the valid ones in an archive, and chooses a headline by a fixed rule. Lean then adds exact certificates on top, but never changes a verdict.

graphify ranks these as the most connected code objects ("god nodes"): `api()` (458 edges, the acceptance import helper), `Builder` (202), `default_spec()` (92), the `seed` fixture (91), `TaskSpec` (88), `logical_metrics()` (80), `decide()` (73), `provenance()` (70), `get_encoding()` (69), and `evaluate()` (67). Those are the places to read first.

---

## 3. The Lean 4 part

**Terms.**
- *Lean 4*: a programming language and interactive theorem prover. Its small *kernel* re-checks every proof.
- *Mathlib*: Lean's mathematics library.
- *lake*: Lean's build tool, similar to `make`.
- *elan*: the Lean version manager, installed in `~/.elan/bin`.
- *axiom*: a statement accepted without proof. The three standard axioms are `propext`, `Classical.choice`, and `Quot.sound`.
- *`sorry`*: a placeholder for a missing proof. The project rule is none.
- *`decide`*: proof by kernel evaluation.
- *`native_decide`*: proof by compiled code. It is faster, but it adds one extra axiom per theorem and trusts the compiler.

**Where it lives.** `lean/` (63 tracked files). Toolchain `leanprover/lean4:v4.35.0`, Mathlib tag `v4.35.0` (`lean/lean-toolchain`, `lean/lakefile.toml`). The ignored `lean/.lake/` holds the Mathlib checkout and build output (7.8 GB on disk).

**Two libraries and four executables** (`lean/lakefile.toml`):

| Target | Kind | Content |
|---|---|---|
| `Su2Plaq` | library, imports Mathlib | Kernel-checked theorems: generic operator-norm and pruning bounds (`Evaluator.lean`, e.g. `verdict_sound`, `pruning_triangle`, `span_leak_le_four_gauss`), synthesis bounds (`Synthesis.lean`), gate identities and rewrite rules (`Gates.lean`, `Rewrites.lean`, `Peephole.lean`), Gauss law (`Gauss.lean`), counts and commutation (`Structure/`), and per-track facts (`SpinNet/`, `Rishon/`, `LSH/`, `Fuzzy/`, each with a `Counts.lean`). |
| `Su2PlaqCert` | library, no Mathlib (so it compiles cheaply) | The exact certificate checker: field $K$ (`K.lean`), Laurent polynomials, gates, JSON parsing, SHA-256, the pinned data (`Pins.lean`), and per-track checkers (`SpinNet/`, `LSH/`, `Rishon/` with the three-angle version). |
| `su2plaq_cert`, `su2plaq_cert_spinnet`, `su2plaq_cert_lsh`, `su2plaq_rishon_cert` | executables | One compiled checker per encoding family. |

**What is proved, at three trust levels** (METHODS §11; reports always label the level):

1. *Kernel-checked* (standard axioms only). These are the generic theorems behind the evaluator's inequality chain. For example, `verdict_sound` gives $\|U\Phi-c\,\Phi V\|\le b+d+l+s$ from the separate bounds on block error, dropped weight, leak, and span leak. There are also exact counts proved by `decide`: 433 physical states, 256 link-spin patterns, 3153 supported outer patterns, and so on. The locked theorem names are listed in `src/su2plaq/lean/project.py` (`GENERIC_THEOREMS`, `COUNT_THEOREMS`).
2. *Native-certified* (compiler trust). These are per-circuit certificates. Python (`su2plaq.lean.exact`, `lean/certify.py`) exports the circuit's gate list together with exact states and targets as JSON. Each angle-linear gate is written as a Laurent polynomial in $z_\alpha=e^{i\alpha/d_\alpha}$ and $z_\beta=e^{i\beta/d_\beta}$. The compiled checker (`lake exe su2plaq_cert check <cert.json>`) replays the gates on the 433 exact states and accepts iff $U\psi_k=c\sum_{k'}V_{k'k}\psi_{k'}$ exactly. When it accepts, the statement holds for all $(\alpha,\beta)$ for that gate family. `write_theorem_file` wraps an accepted certificate into a `.lean` theorem proved by `native_decide`. The committed files are `lean/certs/{twelve-general-step, spinnet-best-step, lsh-best-step, rishon-general-step, rishon-best-step, rishon-hb-structure}.lean`. The certificate JSONs themselves (`compress/lean/certs/*.json`) are ignored; `results/lean/general_step_certificate.json` records one with provenance.
3. *Numerical*. This is the evaluator verdict. METHODS §11 states that "the numerical evaluator remains the ground truth of every verdict". Lean adds proofs but never changes a verdict.

**Limits** (METHODS §11.5): the checker trusts the exact states and targets produced in Python. They are pinned only by SHA-256 in `Pins.lean` and cross-checked against the floating-point code to $\le10^{-12}$. The claim "for all angles" covers the angle-linear gate family read off at the nominal angles, not the program text itself.

**In the loop.** `compress/lean/structure.json` (facts tagged `proved_by ∈ {decide, native, numerical}`) is shown to proposers inside the task spec. The round-0 seed, every new global best, and the final best get certificates. The archive field `Entry.lean` and the report column "Lean" record `certified`, `n_a`, `failed`, or `not_run`. The budget is at most 1200 s of Lean per round.

**Build cost.** A full `lake build` downloads and compiles Mathlib once; after that, rebuilds are incremental. Always run builds through `tools/run-capped`. The "Counts.lean ~15 GB" figure in `CLAUDE.md` is a measurement: `reports/tests/028` recorded a peak resident memory of 15.3 GB for the module of the 433-state count in a clean `lake build` (about 6.9 GB of it is memory-mapped Mathlib; the module adds about 8.4 GB). The smaller `Rishon/Counts.lean`, elaborated from source with `lake env lean`, measured 8.04 s and 8.30 GB (`reports/benchmarks/200`; 8.43 GB in `reports/benchmarks/303`) against a plan limit of 15 GB. The heaviest Lean-based acceptance file, `tests/acceptance/m3/test_spinnet_lean.py`, peaks at 7.4 GiB (CLAUDE.md). To build and check by hand:

```bash
cd /home/digimonk/Projects/su2qc-encoding/lean
export PATH="$HOME/.elan/bin:$PATH"
../tools/run-capped lake build                      # Su2Plaq, Su2PlaqCert, su2plaq_cert (default targets)
../tools/run-capped lake env lean certs/twelve-general-step.lean   # elaborate one theorem file
```

---

## 4. Tests

**Terms.**
- *pytest*: the Python test runner. It finds functions named `test_*` in files named `test_*.py`.
- *fixture*: a named input pytest builds and passes to tests. Here, `seed` (= 20261104) and `rng`.
- *conftest.py*: a file of shared fixtures and hooks.
- *pytest-xdist*: a plugin that runs tests in parallel worker processes (`-n 8` means 8 workers).
- *marker*: a label such as `slow`. `-m "not slow"` deselects tests that carry it.
- *collect*: list the tests without running them (`--collect-only -q`).

### 4.1 Unit tests — `tests/unit/`

There are 92 files and 1247 tests (`pytest --collect-only -q tests/unit`). The *builder* agent writes them next to each code step. They may change freely and are the fast check after every edit. Names follow the module under test (`test_compress_archive_unit.py`, `test_rishon_algebra_unit.py`, …). Some are tester regressions (`test_lsh_stop_state_tester436.py`, `test_audit305_cleanup_unit.py`).

### 4.2 Acceptance tests — `tests/acceptance/`

There are 407 tests in total, of which 342 are not marked `slow` and 65 are `slow` (collected 2026-11-30). These tests are the *locked* definition of "correct". Only the planner writes them, before the code exists.

Shared files:
- `conftest.py` forces BLAS threads to 1 and checks the lock at session start (`tools/check_lock.py`). It also turns `NotImplementedError` and `ImportError` from the project into a failure that starts with `PENDING:`, so tests for code that is not built yet fail instead of breaking collection. It defines the fixtures `seed` (20261104) and `rng`.
- `_api.py`: `api("module:attr")` imports a project name or fails with `PENDING`. It also holds two shared numerics: `op_norm_after_phase(A, B)` $=\min_\phi\|A-e^{i\phi}B\|_2$ with $\phi=\arg\operatorname{tr}(B^\dagger A)$, and `ross_selinger_band(eps)`, which accepts a T count in $[3\log_2(1/\varepsilon)-4,\;3\log_2(1/\varepsilon)+3\log_2\log_2(1/\varepsilon)+10]$. It also defines the two closed-plaquette labels.
- `LOCK.json`: see 4.3.

What each milestone folder checks (test ids are `M<n>_<letter><k>`; the letters are the project's own: C codec/counts, E electric, B magnetic, S step, T T-count table, R results files, L Lean, G gate on the real archive, H headline rule, P/V external circuits, O outer row or observables):

| Folder | Tests | Track / plan | What it checks |
|---|---|---|---|
| `m0` | 34 | foundation, prompts/002 | Link algebra, 6j against SymPy, Paulo adapter (A1–A3). Diagram and point-split graph (G1–G2). Physical states: dimension 433, closed states, Gauss law and Gram matrix (C1–C6, X1). Operators and targets (X2–X3, X7–X8). Route A against route B spectra and outer-block structure (X4–X6). Sparse simulator against Aer and dense matrices (E1–E2). Evaluator sensitivity: wrong outer controls, Gauss violations, leak judged as amplitude (E3–E6). Logical metrics, pygridsynth band, Qiskit Clifford+T pass manager (M1–M3). Results JSON and report (R1). |
| `m1` | 22 | twelve-qubit general circuits | Codec (C1). $U_E$, $U_B$, physical states, Gauss outputs, outer-blind and clean ancillas, step orders 1 and 2 (E1, B1–B4, S1). T-table and re-verification of synthesised circuits (T1). Outer don't-care table (O1). Paulo's QPY and counts (P1–P2). Relative prune cap (V1–V2). Results files (R1). |
| `m2` | 46 | twelve compression + Lean, prompts/002, 006 | Oracle, `Builder` gate set, macro costs, evaluator accept/reject cases (wrong gate, dirty ancilla, small leak, angle error, partial, control change), metrics against Qiskit `count_ops`, T band, archive best not worse than seed. Lean: project builds, generic theorems use standard axioms only, checker semantics equal `sparse_sim`, certificates accept/reject/`n_a`, theorem files, polish rules certified, structure certificate, counts kernel-checked. |
| `m2c` | 28 | consolidation, prompts/008 | Span leak exact against a dense reference (E1–E6). Registry content, fresh-process worker knows every encoding, facades patch nothing (R1–R3). Per-encoding code hash (P1–P2). Replay on a copy, archives replayed under current code, headline rule on every archive, best and headline valid at unseen angles (Y1, G1–G4). |
| `m3` | 24 | spin network general circuits, prompts/100 | Codec and route-B target with gauge (C1, K1). Circuits (E1, B1–B3, S1). Paulo's 15-qubit circuit and su2qc-trotter `spinnet_v2` through the evaluator (P1, V1). T-table (T1). Lean counts, structure, native certificate (L1–L3). Results (R1). |
| `m3x` | 4 | spinnet extension, prompts/102 | Kernel-checked exact structure: recoupling against Wigner, gate semantics against Qiskit matrices, spectrum and multiplicities (W1–W3, L). |
| `m4` | 19 | spinnet compression, prompts/104 | Spec, oracle, builder. Worker registration and sandbox. Seed and round dry runs. Angle set and robust metrics. Headline selection. Archive best re-verified from source and on the Aer engine. Budget, lineage, results. Lean inside the loop (L1–L5). |
| `m5` | 56 | rishon general circuits, prompts/200, 204 | Link algebra (D1). Operators on 1296 codes (X1). Physical counts by two routes (C1). Codec (C1). Verifier sensitivity (B1). Circuits (E1, B1, S1). Observables against KS (O1). Prune cap 10 % (V2). T-table (T1). Lean counts, Jordan–Wigner facts, $H_B$ certificate (L1–L3). Determinant term as third layer (DT1–DT7). Results (R1). |
| `m5x` | 8 | rishon extension, prompts/202, 204 | Kernel-checked exact rishon statements (W1–W3, L). Certified outer electric row and outer det row over all 12 links (O1, O2). |
| `m6` | 33 | rishon compression, prompts/203–205 | Spec, view, oracle (K0–K3). Evaluator (E1–E4). Seeds (S1–S3). Loop CLI (R1–R3). Gate on real archive (G1–G6). Headline (H1–H4). Lean three-angle certificates (L1–L9). Three-layer step. |
| `m7` | 29 | LSH general circuits, prompts/400 | Register, AGL counts, ladder factors from prepotentials, plaquette against routes A/B, spectra by three routes (A1, K1–K2, X1). Codec (C1–C2). Circuits (E1, B1–B3, S1). Evaluator sees abelian Gauss violations (G1). Wrapped spinnet circuits (V1). T-table, Lean (L1–L3), results. |
| `m8` | 33 | LSH compression, prompts/401, 402 | Registry entry, no patching. Spec, seeds, dry runs, stop state. Robust metrics and headline. Lean hooks. Gate tests on the real archive (G1–G4, L5, R1; G2 amended by prompts/402). Audit follow-ups (A1–A4). Uniform split (U1). |
| `m9` | 28 | fuzzy general circuits, prompts/300, 301, 007 | Link algebra, irreps, plaquette (D1–D2). Codec, Gauss generators, counts by two routes, seeded physical states (C1). $U_E$, $U_K$, $U_B$, step orders, outer row (K1, B1, S1). Observables against KS (O1). T-table (T1). Results (R1). |
| `m10` | 10 | fuzzy compression, prompts/302 | Hook installs, specs render, general seed valid, composed step equals M9 and verifies, archive best valid and not worse than seed, counts equal Qiskit, report with Lean column. |
| `m11` | 33 | cross-encoding, prompts/009, 010 | The three KS encodings agree (operators, spectra, gauge signs, transported targets, general and headline circuits against another encoding's target; K1–K4). Model limits: KS link as a compression of rishon and fuzzy links, rishon closed sector and lowest levels reach the KS spectrum, fuzzy flavour sectors and gap (E1–E3, F1–F3). Result files (R1, T1–T2). Fuzzy headline rule and "angle-linear" meaning (H1–H3). |

The `slow` tests are mostly Lean certificate runs, gate tests that re-evaluate archive bests, and T-table re-verifications. List them with `pytest --collect-only -q -m slow tests/acceptance`.

`tests/independent/` holds the testers' own verification scripts, mostly not named `test_*`. A `pytest --collect-only` on that folder did not finish within 120 s on 2026-11-30 (I stopped it). So always pass `tests/unit` or `tests/acceptance` explicitly, and never run a bare `pytest`, which would also walk `tests/independent` because `testpaths = tests`.

### 4.3 The lock

Two independent guards make sure nobody edits the definition of "correct":

1. **`tests/acceptance/LOCK.json`** has two keys:
   - `files`: 83 SHA-256 hashes, namely the 4 shared files (`conftest.py`, `_api.py`, `tools/check_lock.py`, `tools/lock.py`) and every `.py` in the locked folders.
   - `milestones`: the 15 locked folders (`m0 m1 m2 m9 m10 m3 m3x m4 m5 m5x m6 m7 m2c m8 m11`).

   `python tools/check_lock.py` recomputes every hash and also flags any unlocked `.py` inside a locked folder. It prints `LOCK OK` (as it did on 2026-11-30). `conftest.py` runs the same check at session start and aborts with `ACCEPTANCE LOCK BROKEN` on a mismatch. `tools/lock.py m<N>` adds a new milestone and refuses to re-lock an existing one ("ask Digonto before changing locked tests").
2. **git tags `acceptance-v1` … `acceptance-v23`.** `~/.claude/bin/acceptance-check` confirms that `tests/acceptance/` is byte-identical to the newest such tag. It printed `PASS: tests/acceptance matches acceptance-v23`. The tags are made only by the coordinator with `~/.claude/bin/acceptance-lock` after a planner plan.

Tag history, one line each (from `git log -1 <tag>`):

| Tag | Date | Lock |
|---|---|---|
| v1–v2 | 11-04 | m0–m2 (prompts/002); LOCK.json hashes |
| v3 | 11-04 | Gauss tolerance for synthesised circuits (prompts/003) |
| v4 | 11-04 | Leak judged as amplitude (prompts/004) |
| v5 | 11-05 | Relative prune cap (prompts/005) |
| v6–v7 | 11-05 | Lean addendum (prompts/006); fix of an in-place tampering no-op |
| v8–v11 | 11-06 | Fuzzy m9 (300), m9 amendment (301), whitespace, m10 (302) |
| v12–v13 | 11-06/07 | Rishon errata E2, E3 (prompts/203 §13) |
| v14 | 11-10 | Merged tree (tag sits on a STATUS commit) |
| v15 | 11-10 | m9 S1 factorised kron (prompts/007) |
| v16 | 11-10 | LSH m7 (prompts/400) |
| v17 | 11-10 | Rishon det term (prompts/204) |
| v18 | 11-11 | m2c consolidation (prompts/008) |
| v19 | 11-13 | LSH m8 (prompts/401) |
| v20 | 11-13 | Rishon S3 erratum (prompts/205) |
| v21 | 11-16 | 008 erratum E1 |
| v22 | 11-16 | m11 (prompts/009, 010) |
| v23 | 11-20 | LSH m8 G2 erratum (prompts/402) |

Each tag message names your approval where the change touched an existing test.

**Hard rules** (global CLAUDE.md, "Hard rules for correctness"): never weaken a test, loosen a tolerance, skip, xfail, or special-case a test input to make it pass. Tolerances change only through the planner, with a written justification, and with your approval. Never hard-code expected numbers in source code. Use fixed seeds. Use float64/complex128 for references. CPU and GPU paths must agree.

### 4.4 Memory-heavy tests (why `tools/pytest-safe` exists)

On 2026-11-09/10, `m9/test_fuzzy_circuits.py::test_M9_S1_step_orders` built a dense $65536\times65536$ complex Kronecker product (68.7 GB; 137 GB at order 2). It filled the RAM and swap, and `systemd-oomd` (the out-of-memory killer) killed the terminal and Claude Code. Prompts/007 rewrote it factor by factor (2.0 GB peak, locked as acceptance-v15). Peaks recorded in CLAUDE.md:

- pure-Python acceptance tests: at most 2.2 GB, except `M9_C1` at 5.2 GiB;
- `m3/test_spinnet_lean.py`: 7.4 GiB;
- `m2` at `-n 3`: about 10.9 GiB resident memory against the 11 GiB per-job cap, so never run a second stream beside it (reports/tests/448).

---

## 5. Data

### 5.1 `results/` (3096 tracked files)

| Subfolder | Files | Content |
|---|---|---|
| `twelve/`, `spinnet/`, `rishon/`, `lsh/`, `fuzzy/` | 13 / 680 / 721 / 23 / 19 (tracked) | General-circuit results: `UE.json`, `UB.json`, `step.json`, the order-2 step, the outer row. Each comes with circuit files `.qpy` (Qiskit's binary circuit format) and `.qasm3` (OpenQASM 3 text). Also the compression outcomes `m4-compressed.json` (spinnet), `m6-compressed.json` (rishon), `m8-compressed.json` (LSH), `compressed_step*.json` (fuzzy), the `mN-before-after.md` tables, and track extras (rishon `observables*.json`, `step3.json`, `register_rows.json`; fuzzy `shared_observables.json`, `splitting.json`). The large spinnet and rishon counts come from `tester/` and `certs/` subfolders. |
| `compress/<enc>/` | 399 | Loop records per encoding (`twelve`, `spinnet`, `rishon`, `lsh`, `fuzzy_ub`, `fuzzy_link`): `round-rrr.json` per round, `feedback/<id>.json` (what a proposer sees about its parent), `robust.json` (headline bookkeeping), `summary.json` (counts, global best, best per family, lineage, headline), `replay-008.json` plus `pre-008/` (the old files after the consolidation replay), LSH `stop.json`. |
| `crosscheck/` | 4 | `spectra.json`, `gate-table.json`, `tables.md`, `tradeoff.pdf` (M11, written by `scripts/m11_results.py`). |
| `summary/` | 3 | `encodings-gate-counts.{json,md,pdf}` (written by `scripts/summary_table.py`). |
| `lean/` | 1 | `general_step_certificate.json`. |
| `benchmarks/` | 385 | Raw benchmark data behind `reports/benchmarks/`. |
| `tester/`, `tests/`, `lsh_tester/`, `tester_logs/`, `tester_012_scripts/` and the loose `tester_m*`, `m0_step*`, `m1_*`, `evaluator_0_8_*` files at top level | ~750 | Raw outputs of independent tester checks, referenced by the numbered `reports/tests/`. |

A summary of the loop archives, read from each `results/compress/<enc>/summary.json`:

| Encoding | Rounds | Candidates | Valid | Global best (key CX, $T_{10^{-6}}$, depth, qubits) | Headline |
|---|---|---|---|---|---|
| twelve | 6 | 22 | 22 | `r05-F2-005` (111, 912, 1663, 31) | `r05-F2-005` |
| spinnet | 6 | 23 | 23 | `r04-F1-004` (31, 1062, 2173, 17) | `r02-F1-002` |
| rishon | 7 | 24 | 23 | `r06-F3-006` (216, 832, 1350, 52) | `r06-F3-006` |
| lsh | 7 | 29 | 29 | `r05-F3-005` (68, 1396, 3210, 24) | `r05-F3-005` |
| fuzzy_ub | 14 | 42 | 41 | `r12-F1-012` (83, 638, 1517, 10) | `r10-F1-010` |
| fuzzy_link | 3 | 5 | 4 | `r02-F2-001` (12, 644, 1183, 4) | `r02-F2-001` |

The headline can differ from the global best because the headline rule ranks by a robust key over 20 angle pairs, not by the key at the nominal angles (METHODS §12.4).

### 5.2 The provenance block

Every result JSON has the top-level keys `schema_version, encoding, circuit_id, kind, params, provenance, verification, metrics, files, extra`. The `provenance` block comes from `su2plaq.metrics.provenance.provenance()`. Example from `results/twelve/step.json`:

```json
"provenance": {
  "git_commit": "a9702e5",          // git rev-parse --short HEAD
  "git_dirty": false,               // were there uncommitted changes to tracked files?
  "versions": {"python": "3.12.14", "numpy": "2.5.2", "scipy": "1.18.0",
               "qiskit": "2.5.2", "qiskit_aer": "0.17.2", "pygridsynth": "1.2.0"},
  "platform": "Linux-7.2.11-arch1-1-x86_64-with-glibc2.44",
  "cpu_count": 12,                  // the machine: the 12-core laptop for this file
  "seeds": {"transpiler_logical": 20261104, "clifford_t_pass_manager": 12345, "trial_subset": 0},
  "timestamp_utc": "2026-11-05T16:14:13Z"
}
```

(The `//` comments are mine; JSON has no comments.) The machine appears as `platform` and `cpu_count` here. Archive entries store it as one string `machine` (for example `"omnicommander x86_64 cpus=20"`). Result scripts for milestones M4 and later must run on a clean commit, `git_dirty: false`, and tests such as M5-DT7 check that flag. The paper's Table "tab:commits" (`docs/paper/sections/appendices-a.tex`) lists the commit of every quoted file. The one dirty exception is the general fuzzy step at `8e71c38`, which an independent rerun reproduced to relative $10^{-9}$.

Seeds used across the project (paper App. A, METHODS §8, §12.4):
- tests and logical transpilation: 20261104;
- Qiskit Clifford+T pass manager: 12345;
- the 20 robust angle pairs: 20261107, with $\alpha_i\sim U(0.05,2.0)$ and $\beta_i\sim U(0.05,1.2)$;
- the two re-verification pairs of the headlines: 20261110.

### 5.3 `compress/` — the loop's working data

| Path | Content |
|---|---|
| `compress/specs/<enc>-<kind>.md` | The task specification a proposer reads (target, gate set, cost, "Proved structure (Lean)"), plus `<enc>-structure.json` (Lean-backed facts) and `TEMPLATE.md`. |
| `compress/ideation/<enc>.md` | The ideation session's analysis of the target and its proposed *families*. |
| `compress/briefs/<enc>/round-rrr-Fk.md` | The brief given to the proposer of family `Fk` in round `rrr` (125 tracked). `TEMPLATE.md` lists the brief's parts: task line, pointers, parent program and feedback, up to 3 archive alternatives (every third round the global best "migrates" in), the last 5 attempts of the family, discovery notes, and the output path. |
| `compress/programs/<enc>/<family>/NNN-slug.py` | The candidate programs (142 tracked). Each is a Python file that builds a circuit with `Builder` and may call `oracle`. Folder `seed/` holds the round-0 seeds. Families are `F1`…`F5`, depending on the encoding. |
| `compress/archive/<enc>/{index.json, entries/<id>.json}` | The MAP-Elites archive (259 tracked). `index.json` holds `encoding`, `n_entries`, `families`, `elites`, `best`. The `<enc>-pre-008/` and `rishon-pre-204/` folders are the archives as they were before a replay. |
| `compress/attempts/<enc>.jsonl` | One line per evaluated attempt, valid or not. *JSONL* means one JSON object per line. |
| `compress/discoveries/<enc>.md` | The proposers' DISCOVERY notes, which are fed back into later briefs. |
| `compress/lean/` | `structure.json` (tracked). `structure-cert.json` and `certs/` are ignored. |
| `compress/cache/` | Ignored evaluation and pygridsynth cache, keyed by the evaluator code hash. |

**Entry naming** (the project's own scheme): `r<RR>-<family>-<NNN>`, so `r05-F2-005` means round 5, family F2, program `compress/programs/twelve/F2/005-outer-t2-peephole.py`. Seeds are `r00-seed-<NNN>` or `r00-seed-qiskit_l3`. A *family* (the project's term) is one line of descent of proposals: one proposer session per family per round, starting from an idea in `compress/ideation/<enc>.md` and rewriting its parent. Each entry JSON stores:
- the program path and its SHA-256;
- the parent, family, and round;
- validity, reason, key, and cell;
- raw and polished metrics;
- the verdicts at the nominal and alternate angles, and whether the skeleton is the same at both (`skeleton_equal`);
- the proposer's `summary`;
- `evaluator_sha256`, `spec_sha256`, and `encoding_sha256`;
- `git_commit` and `git_dirty`, `versions`, `seeds`, `machine`, `wall_s`;
- the Lean record and pygridsynth details.

Archives identify their verdicts by the hash of the evaluator code, not by a commit. METHODS §12.2: an edit in the shared evaluator files makes every archive stale, while an edit in one encoding's own files makes only that encoding's archive stale. A stale archive is brought current by `replay`, never by editing entries.

---

## 6. `scripts/` and `tools/`

### 6.1 `scripts/` (run with `PYTHONPATH=src` from the repository root)

| Script | Writes | Notes |
|---|---|---|
| `m1_results.py` | `results/twelve/{UE,UB,step}.json` + circuits | Verifies each circuit at $(\alpha,\beta)=(0.37,0.61)$, computes the T-table at $\varepsilon\in\{10^{-4},10^{-6},10^{-8},10^{-10}\}$, and re-verifies the synthesised circuits. `--no-paulo`. |
| `m3_results.py` | `results/spinnet/{UE,UB,step}.json` | Same pattern. `--quick`. |
| `m4_results.py` | `results/spinnet/m4-compressed.json`, `m4-before-after.md`, `lean/certs/spinnet-best-step.lean` | Clean commit, after the loop stopped and `certify-best` ran. |
| `m5_results.py` | `results/rishon/*` | 4131 s (Report 5). |
| `m5_det_results.py` | rishon det-layer files | 55 531 s (Report 5 addendum). |
| `m5x_outer_row.py` | `results/rishon/UE_outer_row_certified.json` | Exhaustive per-link check. |
| `m5_ks_projection.py` | `results/rishon/ks_projection.json` | Exploratory rishon-to-KS projection. |
| `m6_results.py` | `results/rishon/m6-compressed.json`, `m6-before-after.md`, `lean/certs/rishon-best-step.lean` | Clean commit. |
| `m7_results.py` | `results/lsh/{UE,UB,step}.json` | |
| `m8_results.py` | `results/lsh/m8-compressed.json`, `m8-before-after.md` | Clean commit. |
| `m9_results.py` | `results/fuzzy/{UE,UK,UB,step,outer_row,shared_observables,splitting}.json` | `--jobs 8`. |
| `m10_round.py` | — | Thin aliases of the stock loop CLIs for `fuzzy_ub` and `fuzzy_link`. |
| `m11_results.py` | `results/crosscheck/{spectra,gate-table}.json`, `tables.md`, `tradeoff.pdf` | About 77 s: 76.9 s, range [76.3, 78.6] s over 6 runs, one core, peak 1.08 GB (benchmark 307). `--no-headline` skips the slow part. `--root R` writes into another checkout. |
| `summary_table.py` | `results/summary/encodings-gate-counts.{pdf,md,json}` | Reads committed files only and rebuilds no circuit. |
| `lean_general_cert.py` | `lean/certs/twelve-general-step.lean`, `results/lean/general_step_certificate.json` | |
| `export_trotter_seeds.py` | `refs/trotter/plaquette_seeds.json` | One-off. The only place allowed to import the sibling project su2qc-trotter. |

The compression loop itself is run through package modules, not scripts. The registry makes them work for every encoding:

```bash
python -m su2plaq.compress.oracle        --encoding twelve --kind step [--column j | --element i j | --codec]
python -m su2plaq.compress.run_candidate compress/programs/twelve/F2/005-outer-t2-peephole.py --encoding twelve --kind step --trial
python -m su2plaq.compress.round         --encoding twelve --kind step --seed                 # round 0
python -m su2plaq.compress.round         --encoding twelve --kind step --round 6 --evaluate [--dry-run] [--no-lean]
python -m su2plaq.compress.robust        --encoding twelve [--refresh]                       # headline
python -m su2plaq.compress.replay        --encoding E --kind K --tag T                       # re-evaluate all rounds
python -m su2plaq.compress.report        ...                                                 # before/after table
```

### 6.2 `tools/`

| Tool | What it does |
|---|---|
| `check_lock.py` | Recomputes the SHA-256 of each locked acceptance file against `LOCK.json` (Section 4.3). |
| `lock.py` | Adds new milestones to `LOCK.json` and refuses to re-lock. |
| `run-capped <cmd>` | Runs any command inside the systemd user *slice* `su2qc.slice` with a per-job memory cap (`PER_JOB_MEM`, default 11G), no swap, and `OOMPolicy=continue`. A *slice* is a systemd group of processes that share one memory limit enforced by the kernel's control groups (*cgroups*). If a job runs away, the kernel kills only the biggest process in the slice, never the terminal. |
| `pytest-safe <pytest args>` | `run-capped python -m pytest …`, with BLAS threads set to 1 and `~/.elan/bin` on `PATH`. Per-run cap from `PYTEST_MEM_MAX`, default 11G. |
| `usage-guard.sh` | A Claude Code *hook* (a command run automatically after each tool call). If Claude plan usage reaches 95 % (read from `scratch/usage/statusline.json`, written by `statusline-usage.sh`), it tells the coordinator to save, commit, and schedule a resume. |
| `statusline-usage.sh` | Saves the status-line usage data for the guard. |

The slice file `~/.config/systemd/user/su2qc.slice` currently says `MemoryMax=11G`, `MemorySwapMax=0`. CLAUDE.md, `run-capped`, and Report 12 describe it as 24G. See "Inconsistencies" at the end.

---

## 7. How to run things

### 7.1 Environment

A *conda environment* is an isolated folder with its own Python and libraries, switched on with `conda activate`. The project uses the environment `coding`:

```bash
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate coding
cd /home/digimonk/Projects/su2qc-encoding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1   # one BLAS thread per process (parallelism comes from xdist)
```

Pinned versions per CLAUDE.md: python 3.12, qiskit 2.5.2, qiskit-aer 0.17.2, pygridsynth 1.2.0 (never upgrade; reinstall with `--no-deps`), numpy 2.5.2, scipy 1.18, sympy 1.14, pytest-xdist 3.8. Installed on 2026-11-30 (`python -c "import …; print(__version__)"`): Python 3.12.16, numpy 2.5.4, scipy 1.18.1, qiskit 2.5.2, qiskit-aer 0.17.2, pygridsynth 1.2.0, sympy 1.14.0, pytest-xdist 3.8.0, pytest 9.2.0. The paper's App. A quotes the installed versions, since those are what `results/crosscheck/gate-table.json` recorded. T counts depend on the pygridsynth version, which is why that one must never change.

### 7.2 Checks

```bash
tools/pytest-safe -n 8 tests/unit                               # FAST: after every edit (1247 tests)
tools/pytest-safe -n 8 -m "not slow" tests/acceptance/m5        # one milestone, fast part
tools/pytest-safe -n 8 -m "not slow" tests/acceptance/m5 -k M5_C1   # named test ids
tools/pytest-safe -n 8 tests/acceptance                         # FULL (milestone gate; 407 tests)
pytest --collect-only -q tests/acceptance                       # collection must stay clean
python tools/check_lock.py && ~/.claude/bin/acceptance-check    # lock: expect "LOCK OK" and "PASS ... acceptance-v23"
graphify update .                                               # refresh the knowledge graph after code changes
```

Never use bare `pytest -n auto` or `-n 16` on acceptance tests. Do not run a second test stream beside `m2` or the Lean tests. Do not run GParted while jobs run: it crashed the kernel on 2026-11-10.

### 7.3 Regenerating results on a clean worktree

Result files must record `git_dirty: false`. So regenerate them in a separate worktree at a committed state, never in your working copy with edits. This is how the published files were made: the regeneration worktrees are still listed under `should-be-deleted/worktrees/`, e.g. `regen-m11-328e071`.

```bash
cd /home/digimonk/Projects/su2qc-encoding
git worktree add ../su2qc-regen-$(git rev-parse --short HEAD) HEAD     # clean checkout of the current commit
cd ../su2qc-regen-$(git rev-parse --short HEAD)
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python scripts/m11_results.py            # ~77 s; writes results/crosscheck/ in THIS worktree
python scripts/summary_table.py          # results/summary/
# per-encoding (long): tools/run-capped python scripts/m5_results.py --out results/rishon   (~4.1e3 s)
# compare with the main checkout, then copy and commit the files there; finally:
cd .. && git -C su2qc-encoding worktree remove su2qc-regen-<sha>
```

Report 12 §5 and the paper state that the regenerated cross-check equals the committed files in all 2243 compared values (tester report 448).

### 7.4 Building the paper

The LaTeX lives in `docs/paper/`. It is compiled with *tectonic* (a self-contained LaTeX engine that fetches packages itself) from the conda environment `latex`. The command is from `reports/research/402-paper-bibliography-check.md`:

```bash
source /home/digimonk/miniforge3/etc/profile.d/conda.sh && conda activate latex
cd /home/digimonk/Projects/su2qc-encoding/docs/paper
tectonic -X compile main.tex  --keep-logs     # long version -> main.pdf (31 pp)
tectonic -X compile short.tex --keep-logs     # 5-page version -> short.pdf
```

The paper's own reproduction recipe (App. A, `app:repro`, `docs/paper/sections/appendices-a.tex`) is:

```
python tools/check_lock.py
tools/pytest-safe -n 8 tests/unit
tools/pytest-safe -n 8 tests/acceptance
python scripts/m11_results.py
python scripts/summary_table.py
```

The repository URL in App. A is still a placeholder: "[repository URL to be added]", with a `% COORDINATOR:` comment.

---

## 8. Branches, tags, remotes

`git branch -a` on 2026-11-30:

| Branch | Head | Meaning |
|---|---|---|
| `merge-desktop-tracks` (checked out) | `50323b6` 2026-11-23 | The integration branch where the laptop's twelve/fuzzy work and the desktop's spinnet/rishon tracks were merged, followed by LSH, the consolidation, M11, and the paper. It is 8 commits ahead of `master` (the paper commits after 11-22). |
| `master` = `origin/master` = `origin/merge-desktop-tracks` | `1086649` 2026-11-22 | "STATUS: Report 12 final …". STATUS.md says "master = merge-desktop-tracks, pushed". That was true on 11-22, but the 8 paper commits are on neither `master` nor GitHub yet. |
| `origin/m9-fuzzy` | `f4b2305` 2026-11-06 | The fuzzy track's branch before the merge. |
| `spinnet/m3-spin-network`, `rishon/m5-rishon` (+ their `master`, `laptop-master`) | heads 2026-11-08 (`5a6decd`, `101a45e`); their `master` is `a2ec571` (2026-11-05) and `laptop-master` is `5111d69` (2026-11-06) | Branches of the remotes `spinnet` and `rishon`, which point to the local folders `../from_supremecommander/su2qc-{spinnet,rishon}`: the old desktop's parallel tracks before merging. |

Remotes: `origin` = `https://github.com/digonto10602/su2qc-encoding.git`, plus the two local track remotes above.

Tags:
- `acceptance-v1`…`v23`: the test locks (Section 4.3). `laptop-acceptance-v7` is the laptop's lock before the merge.
- `milestone-0`, `-1`, `-2`, `-2-gate`, `-2c`, `-3`, `-4`, `-5`, `-5d`, `-5x`, `-6`, `-7`, `-8`, `-9`, `-10`, `-11`: one per passed milestone gate. `milestone-11` = `9b83d10`, 2026-11-20, benchmark 307 PASS.
- `pre-consolidation-008` (`767699d`, 2026-11-14): the state before the prompts/008 consolidation.
- `archive-2x2-lattice` (`92a5b67`, 2026-11-04): the earlier $2\times2$-lattice work, archived when the project restarted from the plaquette note.

`git worktree list` shows 15 extra worktrees (16 lines including the main checkout), all inside `should-be-deleted/`, at detached commits: the regeneration, benchmark, and tester snapshots. They must be removed with `git worktree remove --force <path>` before deleting that folder, otherwise git keeps stale worktree records.

---

## Inconsistencies and things that looked broken (found while writing)

1. **Memory slice size.** `~/.config/systemd/user/su2qc.slice` has `MemoryMax=11G`. CLAUDE.md, the `run-capped` comment, and Report 12 §5 say 24G. Also, the `pytest-safe` header comment says the per-run default is 22G, while the code uses 11G. The effective limits today are therefore 11G per job **and** 11G for all su2qc jobs together. Under that ceiling, two parallel streams cannot both reach the stated peaks (m2 at `-n 3` $\approx$ 10.9 GiB).
2. **Two different Counts.lean figures.** The 15 GB of CLAUDE.md is the clean-build peak of the 433-state `Counts.lean` (`reports/tests/028`); 8.3 GB is the peak of `Rishon/Counts.lean` (benchmarks 200, 303). They are different modules, so this is not a conflict.
3. **Pinned versions.** CLAUDE.md pins numpy 2.5.2 and `env/python-version.txt` says 3.12.14, but the `coding` environment now has numpy 2.5.4, scipy 1.18.1, and Python 3.12.16. Older result files record numpy 2.5.2. The paper quotes the newer set. The "never upgrade" rule is stated only for pygridsynth and qiskit, which are unchanged.
4. **Full-suite command.** The paper's recipe and CLAUDE.md run `tools/pytest-safe -n 8 tests/acceptance`. CLAUDE.md also warns that `m2` alone at `-n 3` nearly fills the 11 G per-job cap. Running the whole suite at `-n 8` in one capped job therefore risks killed workers. The milestone-by-milestone runs used in the tester reports are the safer reading.
5. **`tests/independent/`** is collected by a bare `pytest` (because `testpaths = tests`), and its collection did not finish in 120 s. Always name `tests/unit` or `tests/acceptance`.
6. **Branch state.** STATUS.md says master equals merge-desktop-tracks and both are pushed. Since 11-23, `merge-desktop-tracks` is 8 commits ahead of both `master` and `origin`.
7. **`scratch/`** is ignored but has 11 tracked files (`scratch/planner/*`). This is harmless but surprising.
8. **`acceptance-v14`** points at a STATUS commit ("STATUS: Digonto decisions 2026-11-10, omnicommander setup"), not at a lock commit like the other tags. STATUS explains it as the "merged tree" lock.
9. **Paper placeholder.** The repository URL / DOI in App. A is still "[repository URL to be added]".
10. **Dirty archive entries.** Some archive entries carry `git_dirty: true`, e.g. `compress/archive/twelve/entries/r01-F2-001.json`. This is allowed because archives are identified by evaluator hash, not commit (paper App. A), but it is worth knowing when you read provenance.

---

## Where to read more

- `CLAUDE.md` (project) and `~/.claude/CLAUDE.md` (global loop rules, roles, hard rules).
- `notes/STATUS.md`: plans in force per track, decisions with dates, known issues.
- `docs/METHODS.md` §6 (evaluator), §7 (metrics), §8 (provenance), §9 and §12 (loop, registry, hashes, replay, headline rule), §11 (Lean), §13 (cross-check). Track details are in `docs/METHODS-{spinnet,rishon,lsh,fuzzy}.md`.
- `prompts/002-m0-m2-foundation-twelve-qubit-compression.md` (the original architecture: §2.x per module), `prompts/006` (Lean), `prompts/008-merged-repo-consolidation.md` (registry and replay), `prompts/009` (M11).
- `docs/report-12-final-project-report.md` §5 (how to reproduce) and `docs/paper/sections/appendices-a.tex` (App. A, data and verification protocol, commit table).
- `compress/briefs/TEMPLATE.md`, `compress/specs/TEMPLATE.md`, and one ideation file such as `compress/ideation/twelve.md` to see the loop from the proposer's side.
- `should-be-deleted/README.md` before deleting anything.
- `graphify query "<question>"`, `graphify explain "<symbol>"`, and `graphify-out/GRAPH_REPORT.md` to navigate the code.

---

# Chapter 4 — How the project was run: workflow, timeline, plans, reports, decisions, problems

This chapter tells you *how* the su2qc-encoding results were produced, not *what* they are. It covers the
agent workflow (the "physics loop"), the dated history from the restart on 2026-11-04 to the paper on
2026-11-23, every plan file, the reports, your own decisions, the problems met, and what is still open.

Sources read for this chapter (all inside `/home/digimonk/Projects/su2qc-encoding` unless stated):
`notes/STATUS.md` (290 lines, last updated 2026-11-22), the three side status files
`notes/STATUS-{spinnet-m3-m4,rishon-m5-m6,fuzzy-m9-m10}.md`, `~/.claude/CLAUDE.md`, the project `CLAUDE.md`,
the agent definitions `~/.claude/agents/*.md`, the 28 files in `prompts/`, the 194 files in `reports/`,
`docs/report-12-final-project-report.md` (§2–§5), `docs/paper/`, and `git log` / `git tag` at HEAD `50323b6`
(branch `merge-desktop-tracks`). Where a statement comes from one place only, that place is named.

Words used throughout (defined once here):

- **Commit**: one saved snapshot of the repository in git, named by a short hash such as `50323b6`.
- **Tag**: a permanent name attached to one commit, e.g. `milestone-4`. An *annotated* tag also stores a date and a message.
- **Branch**: a named line of commits; `master` is the main one, `merge-desktop-tracks` is the branch the merged work lived on.
- **Bundle**: a single file that carries git commits from one machine to another (used here to move work between the laptop and the desktop).
- **Agent / session**: one running Claude Code instance with a fixed role and its own memory (context window).
- **Subagent**: an agent started by the main session (the coordinator) to do one job and report back.
- **Hook**: a small program that Claude Code runs automatically before or after a tool call; here it blocks forbidden writes.
- **Acceptance test**: a test that defines "correct" for a milestone. **Unit test**: a small test of one function, written by the builder.
- **Locked**: the acceptance-test files are pinned by SHA-256 hashes (a SHA-256 hash is a 64-hex-digit fingerprint of a file's bytes; any change to the file changes it) in `tests/acceptance/LOCK.json`, and a git tag `acceptance-vN` records each locked version.
- **Milestone (M0 … M11)**: a named block of work that ends with a gate (tests, review, benchmark) and a tag. "M2c", "M3x", "M5x", "M5d" are the project's own labels for extra milestones (consolidation, wait-time extensions, the determinant-term amendment).
- **Track**: the project's label for one encoding's line of work (twelve, spinnet, rishon, fuzzy, LSH), each with its own plan-number range.
- **Benchmark**: a timed run of fixed tasks, compared with the previous benchmark to catch slowdowns (threshold 10 %, project `CLAUDE.md`).
- **Provenance**: the record (commit, parameters, seed, machine) stored inside every result file so that a number can be traced back.

---

## 1. The physics loop: roles, rules, and why each rule exists

The "physics loop" is Digonto's own name for a fixed division of labour between Claude Code agents,
written in `~/.claude/CLAUDE.md` and active in any project that has `notes/STATUS.md`. The project
`CLAUDE.md` says: "Physics loop active (see `~/.claude/CLAUDE.md`)".

### 1.1 Roles

| Role | Who / model (agent file) | May | May not | Why the split |
|---|---|---|---|---|
| coordinator | the main session; Opus 5.5, high effort | pick the next step, brief agents with file paths, read verdicts, edit `notes/STATUS.md`, commit, tag, run `acceptance-lock`; evaluate proposer programs (run `round.py`) | write production code beyond one-line edits | keeps one place where state and decisions live; prevents the planner of the next step from being the author of the last |
| builder | `~/.claude/agents/builder.md`, `claude-sonnet-5-5`, high | write production code and unit tests, compile, run fast checks | commit; edit locked tests | the person who writes code is not the one who judges it |
| tester | `tester.md`, `claude-sonnet-5-5`, high | run tests, physics checks, benchmarks; write its report and its own check scripts | edit source code | independent verification, ideally with its own simulator |
| fixer | `fixer.md`, `claude-opus-5-5`, high | root-cause debugging, fix code, add a regression test | weaken a test | a stronger model for bugs the builder could not name |
| auditor | `auditor.md`, `claude-opus-5-5`, high | read the milestone diff and review physics and numerics (signs, factors, conventions, precision) | edit anything except its report | catches errors that pass tests because the test itself shares the error |
| planner | `planner.md`, `claude-fable-5-2`, high, with web search | literature research, write numbered plans, `docs/METHODS*.md`, and the locked acceptance tests | write production code | "correct" is defined before the code exists and by someone who will not write the code |
| proposer | `proposer.md`, `claude-opus-5-5`, high | read a brief, iterate against the evaluator, submit ONE candidate program under `compress/programs/` | touch `src/`, tests, prompts, reports | the compression loop's search must not be able to change its own judge |

Notes on the table. The roles table in `~/.claude/CLAUDE.md` lists the same models. The planner model changed
during the project: plans 003–006 and 100–302 say "Claude Fable 5.1"; from 2026-11-10 the restored config set
`claude-fable-5-2` (`notes/STATUS.md` log 2026-11-10 "omnicommander setup"), and plans 007 and 400 onward say
Fable 5.2. The proposer role was created by the coordinator on 2026-11-04 (plan `prompts/001` §8 item 1,
STATUS log 2026-11-04): `~/.claude/agents/proposer.md`, plus
`WRITE_ALLOW["proposer"] = ["compress/programs/", "compress/ideation/", "scratch/"]` in `~/.claude/hooks/guard.py`.

The guard hook (`~/.claude/hooks/guard.py`) enforces part of this table mechanically. Examples seen during the
project: only the main session may run `acceptance-lock` (the hook refused a read of that script from this
chapter's own session); subagents' writes to `docs/` report files were refused, so the coordinator saved
Reports 2, 4, 5-addendum, 6, 7 and 11 from text the agents returned (STATUS log 2026-11-06, 2026-11-16,
2026-11-19). STATUS (Known issues) states plainly that the proposer guard "stops ordinary/accidental file
writes but not deliberate in-process attacks … documented as not a sandbox" (reports/tests/029).

### 1.2 Shared files (the agents' only shared memory)

| File / folder | Content | Who writes |
|---|---|---|
| `notes/STATUS.md` | goal, plans in force, step, open failures with attempt counters, decisions, next action, dated log | coordinator only |
| `prompts/NNN-slug.md` | every plan; highest number in a range = plan in force | planner (000/001 from chat by the coordinator) |
| `reports/{tests,audits,benchmarks,fixes,research}/NNN-slug.md` | one numbered report per agent run | the agent of that kind |
| `docs/METHODS*.md` | every numerical method, equations, conventions, sources | planner (coordinator for small corrections) |
| `results/` | raw numbers as JSON with provenance | scripts run by builder/tester |
| `tests/acceptance/mN/` | locked definition of "correct" | planner only; locked by the coordinator |

Why: agents do not share memory between runs, so everything another agent needs must be on disk, and
the coordinator briefs with paths, not pasted text, so the source of truth is always the file.

### 1.3 Build loop

1. Coordinator reads `notes/STATUS.md` and the plan in force and picks ONE step with its "done-check" (the plan lists, per step, which acceptance test ids it must turn green).
2. Builder implements it (code + unit tests).
3. Tester, mode `step`, checks the step and the named test ids, and writes `reports/tests/NNN`.
4. PASS: coordinator commits with a message naming the plan and the tester report, e.g. `M0 step 0.2: geometry (prompts/002, reports/tests/002)` (commit `76fee39`), updates STATUS. FAIL: the report goes back to the builder and the attempt is counted in STATUS.

Why: one small step at a time keeps every failure local and every commit traceable to a test report.
The project `CLAUDE.md` adds the concrete commands: `tools/pytest-safe -n 8 tests/unit` after every edit,
step acceptance with `-m "not slow" tests/acceptance/mN`, the full suite only at milestone gates, and
`graphify update .` after code changes (graphify is a tool that builds a searchable graph of the code; agents
query it before reading files, to save time).

### 1.4 Escalation triggers (counted in STATUS)

Call the **fixer** when any of: the same check failed after 3 builder attempts; 2 tester rounds in a row without
fewer failing checks; the build still broken after 2 builder attempts; a physics check fails and the builder
cannot name the cause after 1 attempt. Call the **planner** when: the fixer returns NOT FIXED twice on the same
issue; NOT FIXED – METHOD (the method itself is wrong); or a step needs a method not in `docs/METHODS.md`.
**Stop and ask Digonto** when: a planner plan failed twice; any agent believes an acceptance test or tolerance
is wrong; a result contradicts established physics with no bug found; or the next action would delete data,
rewrite history, push, or spend cluster time.

Why: objective counters stop a loop from retrying forever, and the "ask Digonto" list keeps the human in charge
of the definition of correctness. In practice (STATUS "Open failures" table is empty at the end):
the fixer was called once (reports/fixes/001, 2026-11-17); no planner plan failed twice; the "test or tolerance
is wrong" trigger fired many times and each time led to a dated decision and a new acceptance tag (§3.3, §6).
On the two desktop tracks a local variant, the "stuck $\to$ planner rule", let the planner write errata to locked
tests and re-lock "by hand" with "FOR DIGONTO REVIEW" (side STATUS files, 2026-11-06); Digonto accepted those
errata afterwards on 2026-11-10 (STATUS Decisions).

### 1.5 Milestone gate (order is fixed)

1. tester mode `full`: acceptance tests of milestones 1..N, unit tests, `~/.claude/bin/acceptance-check` all PASS;
2. auditor review of the milestone diff: PASS or PASS WITH NOTES (FAIL sends the blocking issues to the fixer);
3. tester mode `benchmark`, compared with the previous benchmark;
4. commit, `git tag milestone-N`, update STATUS, short report to Digonto.

Why this order: "never benchmark wrong code" (`~/.claude/CLAUDE.md`), and an audit on a red test suite would
waste the most expensive reviewer. The one deliberate exception: `milestone-2` was tagged on 2026-11-06 at
`5111d69` after the tester's full PASS but BEFORE the audit and benchmark, because the desktop tracks were waiting
for the bundle (STATUS log 2026-11-06 "Digonto: desktop waiting"); the complete gate was then tagged
separately as `milestone-2-gate` (`a845afa`).

### 1.6 Numbering rule

Every new file in `prompts/` or `reports/<kind>/` is `NNN-short-slug.md`, with the number from
`~/.claude/bin/next-num <folder> <slug words>`. That script takes the largest existing number **in that
folder** and adds 1; numbers are never reused or moved. Every report starts with title, date, git commit,
plan in force, and links. Why: a report can be cited by number forever, and the order of numbers is the order
of events.

Project addition: the five tracks got number *ranges* (twelve and cross-track 000–099, spinnet 100–199,
rishon 200–299, fuzzy 300–399, LSH 400–499; STATUS Decisions 2026-11-10). This works for `prompts/` (the planner
picked free numbers in range) but not for `reports/`: after the merge, `next-num` simply continued above the
highest existing number, so every later tester report is 404–453, every later audit 302–311, every later
benchmark 301–307 and the paper's bibliography check is research 402, whatever the track (audit 302 notes "number
fell in the fuzzy range because next-num is per folder", STATUS 2026-11-11). Read report numbers as time order,
not as track labels, from 2026-11-10 on.

### 1.7 Locked acceptance tests and `acceptance-lock`

- The planner writes `tests/acceptance/mN/`; `python tools/lock.py mN` writes their hashes into `LOCK.json`;
  the coordinator runs `~/.claude/bin/acceptance-lock "<plan path>"`, which commits and creates tag `acceptance-vN`.
- `~/.claude/bin/acceptance-check` (run by the tester at every gate) compares `tests/acceptance/` with the
  newest `acceptance-v*` tag and prints `PASS` only if nothing changed or was added; `python tools/check_lock.py`
  compares the files with `LOCK.json`.
- A locked test may change only through a planner plan or erratum, with Digonto's approval when the change
  touches what "correct" means.

Why: an agent under pressure to make a test pass could otherwise edit the test; the hash and the tag make
any such edit visible. 23 lock versions were made (§3.3); final lock `acceptance-v23` (`b94a6f9`).

### 1.8 Hard correctness rules (from `~/.claude/CLAUDE.md`) and why

| Rule | Why it exists | Where it mattered here |
|---|---|---|
| Never weaken a test, loosen a tolerance, skip, xfail, or special-case an input; tolerances change only through the planner with a written reason | a passing test must mean the physics is right | rishon prune cap $10^{-12}\to10^{-11}$ (prompts/204), `eval_budget` in M6_S3 (prompts/205), M8-G2 (prompts/402): all went through the planner and Digonto; the paper lists all three (`docs/paper/sections/appendices-a.tex`, audit 310 N30) |
| Never hard-code expected numbers into source code | otherwise the code "passes" by construction | auditors checked result tables against the JSON, e.g. tester 450 checked 106 claims of Report 12 |
| Never silently catch exceptions in numerical code | a swallowed error can turn into a false "valid" | tester 032 flagged a bare `except` in `round._circuit_of` (STATUS log 2026-11-05) |
| Fixed random seeds, recorded in results | stochastic tests must be repeatable | seeds 20261104 (tests), 12345 (Qiskit Clifford+T pass), 20261107 (20 angle pairs of $\bar T$), 20261110 (re-verification pairs) (`docs/METHODS.md` §8, §12.4) |
| float64 / complex128 for references | lower precision cannot certify $10^{-10}$ | the Aer MPS engine (a compressed "matrix product state" simulator) is accurate only to about $10^{-11}$–$2\times10^{-10}$, so it may not certify $10^{-10}$ verdicts (reports/tests/008; prompts/003) |
| CPU and GPU paths must agree | — | no GPU path was used (CPU only, plan 001) |
| Every number that leaves the project is traceable to commit + command + parameters | reproducibility | every report quotes `file @ commit`; the paper carries `% src:` comments after each paragraph |

### 1.9 Project additions to the loop (and why)

- **Memory cap.** All heavy jobs run through `tools/pytest-safe` or `tools/run-capped`, inside the systemd
  "slice" `su2qc.slice` (a slice is a Linux control group with a shared memory limit), with no swap and
  `OOMPolicy=continue`, so a runaway job loses one worker, not the whole terminal. Reason: the OOM crashes of
  2026-11-09/10 (§7.1).
- **Core pinning.** Agents were told which CPU cores to use (`taskset`), e.g. "tester 117 (cores 0-5)"; from
  2026-11-16 this session used cores 0–8 and about 11 GB because a second Claude session (project su2qc-skqd)
  shared the machine (STATUS log 2026-11-16).
- **Usage guard.** From 2026-11-13, at $\ge95\,\%$ of the Claude plan usage limit the coordinator saves, pauses,
  and schedules a resume (`tools/statusline-usage.sh`, `tools/usage-guard.sh`; memory note `usage-limit-pause.md`).
- **Common agent rules** in `scratch/agent-common.md` (STATUS 2026-11-10), e.g. memory limits and core lists.
- **Hash freeze.** The evaluator code is fingerprinted (an "evaluator hash"); archived verdicts carry it, so any
  change of evaluator code makes old verdicts stale. Consolidation plan 008 therefore declared a "hash freeze"
  at `cf7077f` before replaying all archives (STATUS 2026-11-17).

---

## 2. The goal, the starter plan, and the five tracks

### 2.1 From the $2\times2$ lattice to one plaquette

The first commit `4108afa` (2026-11-02) was a kickoff for a $2\times2$ periodic lattice. On 2026-11-04 Digonto restarted
from his plaquette note: the old work was archived (commits `30acd44`, `92a5b67`, tag `archive-2x2-lattice`) and
removed (STATUS Decisions 2026-11-04; restart commit `3b16585`).

- `prompts/000-plaquette-starter-plan.md` (2026-11-04, 51 lines): defines the project from
  `refs/su2_plaquette_truncations_encodings.md` and the script `refs/su2_plaquette_encodings.py` (every number in
  the note reproduced in 0.7 s, STATUS log 2026-11-04); goals: verify the note, build the plaquette operator in
  the spin-network basis, then per-encoding circuits; flags a register-size inconsistency in note §5.
- `prompts/001-plaquette-five-encodings-plan.md` (2026-11-04, 221 lines, approved by Digonto that day): the plan
  for the whole project. One SU(2) plaquette (4 inner links, 8 outer links, $L=12$ links, 4 four-valent corners) at
  truncation $j_{\max}=\tfrac12$; Hamiltonian $H=\frac{g^2}{2}H_E+\frac1{g^2}H_B$ (Paulo Eq. 16); first-order step
  $U_1=U_B(\beta)U_E(\alpha)$ with $\alpha=g^2dt/2$, $\beta=dt/g^2$; nominal angles $(\alpha,\beta)=(0.37,0.61)$ and
  alternates $(0.91,0.23)$, $(1.70,1.00)$; cost order CNOT, then $T(10^{-6})$, then depth, then qubits; the T-count rule
  $T_{\rm total}(\varepsilon)=T_{\rm fixed}+\sum_rT_r(\varepsilon)$ with $T_r\approx3\log_2(1/\varepsilon)$ (Ross–Selinger),
  replacing a proposed "$+3\ln\varepsilon$" form that had the wrong sign, base and multiplicity.

The plan's structure: for each encoding, (a) a **general circuit** (a correct, unoptimised circuit of one Trotter
step), verified on every Gauss-law (physical) state, with CNOT and T counts, then a report; (b) a **compression
loop** in the style of Gu, Kemeny, Yelin and Lukin (arXiv:2610.22367): proposer agents write programs that
build circuits, a fixed evaluator scores them, the best are archived; then a second report.
Milestones (plan 001 §3): M0 foundation; M1/M2 twelve-qubit; M3/M4 spin network; M5/M6 rishon; M7/M8 LSH;
M9/M10 fuzzy. Each ends with the gate of §1.5. Loop budget default: at most 8 rounds (6 for twelve), at most
5 proposers per round, stop after 3 rounds without improvement (plan 001 §8 item 4); later plans set a
20-proposer-session cap per loop.

### 2.2 Tracks and the plan in force per track

"Plan in force" = the highest-numbered plan in a track's range, read together with the plans it amends.
Final state (STATUS table, completed with Report 12's correction that adds `-2c` and `-6`):

| Track (encoding) | Range | Plan in force (stack) | Locked test folders | Milestones |
|---|---|---|---|---|
| twelve (Paulo's 12-qubit) + cross-track | 000–099 | 006 on 005/004/003 on 002 (+007 m9 erratum, 008 consolidation, 009 final report M11, 010 fuzzy headline rule) | m0, m1, m2, m2c, m11 | milestone-0, -1, -2, -2-gate, -2c, -11 |
| spinnet (spin network) | 100–199 | 104 (§11 errata E1–E3), with 100–103 for M3/M3x | m3, m3x, m4 | milestone-3, -4 |
| rishon (SU(2) quantum link model) | 200–299 | 205 on 204 on 203 (with 200–202 for M5/M5x) | m5, m5x, m6 | milestone-5, -5x, -5d, -6 |
| fuzzy (fuzzy gauge theory) | 300–399 | 302 (with 300, 301 for M9) | m9, m10 | milestone-9, -10 |
| LSH (loop-string-hadron) | 400–499 | 402 on 401 (on 400) | m7, m8 | milestone-7, -8 |

Note: STATUS's own table omits `m2c` from the locked folders and `-2c`, `-6` from the milestones; Report 12's
header table corrects the milestones.

---

## 3. Timeline

### 3.1 The story in phases

Commit counts per day (`git log --date=short`, 545 commits in all): 11-02: 1, 11-04: 23, 11-05: 26, 11-06: 176,
11-07: 27, 11-08: 9, 11-09: 3, 11-10: 33, 11-11: 16, 11-12: 7, 11-13: 52, 11-14: 6, 11-15: 6, 11-16: 17, 11-17: 18,
11-18: 9, 11-19: 64, 11-20: 40, 11-22: 4, 11-23: 8.

1. **Laptop phase, 2026-11-04 to 11-06 (M0–M2).** One machine (a 12-core laptop, Linux 7.2.11-arch1, per result
   provenance quoted in `docs/paper/sections/appendices-a.tex`) built the foundation, the twelve-qubit general
   circuit, the compression machinery, the Lean 4 track (Lean 4 is a proof assistant; added by Digonto on
   2026-11-05, prompts/006) and five rounds of twelve-qubit compression.
2. **Three parallel tracks, 2026-11-05 to 11-08.** From a bundle of the laptop at `a2ec571`, a desktop session
   on "supremecommander" (20 cores) ran spinnet (branch `m3-spin-network`) and rishon (branch `m5-rishon`) in
   parallel; a separate session on a 48-core host ran fuzzy (branch `m9-fuzzy`, under a 6-hour hard limit,
   `notes/STATUS-fuzzy-m9-m10.md`). The laptop sent its `milestone-2` bundle by Taildrop on 2026-11-06 so the
   desktop could start M4 and M6. Hence 176 commits on 11-06.
3. **Merge and move, 2026-11-06 to 11-10.** Fuzzy was merged on 11-06 (`1468e37`); the desktop tracks paused for
   a machine shutdown on 11-08 and were merged on 11-09 (`97a54d5` spinnet, `ea80084` rishon). The desktop got a
   new 2 TB SSD with the Omarchy Linux system and was renamed **omnicommander**; from 2026-11-10 all work ran there
   (STATUS Decisions 2026-11-10). The merged tree was locked as `acceptance-v14`.
4. **Finishing the tracks on one machine, 2026-11-10 to 11-20.** Spinnet M4 loop finished, rishon got the
   determinant term (M5d) and its loop (M6), LSH was built from scratch (M7, M8), the consolidation milestone M2c
   (prompts/008) put all encodings on one registry and replayed all archives, and the cross-encoding milestone M11
   (prompts/009, 010) produced Report 11.
5. **Close-out, 2026-11-22 to 11-23.** Report 12 (final project report, 11-22), then the paper
   (`docs/paper/main.tex`, 31 pages, and `short.tex`, 5 pages) with two review rounds (11-23).

### 3.2 Milestone tags

Tag dates are commit dates of the tagged commit (`git log -1 <tag>`); gate reports are tester / audit / benchmark.

| Tag | Date | Commit | Delivered | Gate reports | Report written |
|---|---|---|---|---|---|
| archive-2x2-lattice | 11-04 | `92a5b67` | old $2\times2$ work archived | — | — |
| milestone-0 | 11-04 | `7743b18` | geometry, exact operators, 433 physical states, evaluator with certified pruning, metrics | tests 013/014, audits 001+002, bench 001 | none (foundation) |
| milestone-1 | 11-05 | `5906103` | twelve-qubit general circuit: step 294 CX, $T(10^{-6})=952$ | tests 021 (+022/023), audit 003, bench 002 | Report 1 (results @ `a9702e5`) |
| milestone-2 | 11-06 | `5111d69` | loop machinery, Lean track, twelve loop rounds 0–5 (best 111 CX / 912 T); tagged early | test 041 only | — |
| milestone-2-gate | 11-06 | `a845afa` | M2 gate completed | tests 041/042, audit 004, bench 003 | Report 2 |
| milestone-3 | 11-06 | `526503a` | spin-network general circuit (desktop) | test 106, audit 100, bench 100 | Report 3 |
| milestone-5 | 11-06 | `a8f051e` | rishon general circuit (desktop) | test 207, audit 200, bench 200 | Report 5 |
| milestone-5x | 11-06 | `b5bfee2` | rishon wait-time Lean / robustness work | test 212, audit 201, no benchmark | Report 5 §3.7 |
| milestone-9 | 11-06 | `430e314` | fuzzy general circuit (48-core host) | tests 300/301, audit 300, bench 300 | Report 9 |
| milestone-10 | 11-06 | `6b50bd2` | fuzzy compression, two units (later continued to round 13) | tests 302/303, audit 301, no benchmark | Report 10 (updated 11-19) |
| milestone-4 | 11-13 | `08f811d` | spinnet loop stopped after round 5, headline `r02-F1-002` 31 CX, Lean-certified | test 404, audit 302, bench 301 | Report 4 (11-16) |
| milestone-7 | 11-13 | `08f811d` (same commit) | LSH general circuit, step Lean-certified | test 407, audit 303, bench 302 | Report 7 (11-16) |
| milestone-5d | 11-13 | `a5f73cd` | rishon determinant term $\lambda_D$ as a third Trotter layer | test 411, audit 304, bench 303 | Report 5 addendum (11-16) |
| pre-consolidation-008 | 11-14 | `767699d` | marker before consolidation phase B (hashes recorded) | — | — |
| milestone-2c | 11-19 | `0290a01` | consolidation: registry, span leak, headline rule, all archives replayed | test 430, audit 305, bench 304 | none (summarised in Report 11/12) |
| milestone-6 | 11-19 | `e541b12` | rishon loop rounds 0–6, headline `r06-F3-006`, Lean three-angle checker | test 435, audit 307, bench 305 | Report 6 |
| milestone-8 | 11-20 | `5082162` | LSH loop rounds 0–6, headline `r05-F3-005` 68 CX | test 445 (FAIL, §7.6) then 446, audit 308, bench 306 | Report 8 |
| milestone-11 | 11-20 | `9b83d10` | cross-encoding tables and spectra cross-check | test 448, audit 309, bench 307 | Report 11 (final 11-20) |
| — | 11-22 | `98c7ff4` | final project report | test 450 (number check) | Report 12 |
| — | 11-23 | `50323b6` | paper, long and short versions | tests 452, 453; audits 310, 311; research 402 (short version: not covered by audit 311 or tests 453) | `docs/paper/` |

### 3.3 Acceptance-lock versions

Dates are tag dates (`git for-each-ref refs/tags`); messages from `git tag -n1`.

| Tag | Date | Locked commit | What changed | Plan |
|---|---|---|---|---|
| v1 | 11-04 | `003cc3a` | first lock: 84 tests for M0–M2 | 002 |
| v2 | 11-04 | `c48e549` | `LOCK.json` hashes added | 002 (tools/lock.py) |
| v3 | 11-04 | `05f0391` | Gauss tolerance of synthesised circuits $N_{\rm rot}\varepsilon+10^{-9}$; engine certification policy | 003 |
| v4 | 11-04 | `35bd2a6` | leak counted as amplitude, one combined error bound | 004 |
| v5 | 11-05 | `b6d5f50` | relative cap on the pruning bound | 005 |
| v6 | 11-05 | `aee6057` | Lean formal-verification tests for M2 | 006 |
| v7 | 11-05 | `244f52f` | fix no-op in-place tampering in two locked tests (Digonto approved); also tagged `laptop-acceptance-v7` | 006 §12 |
| v8 | 11-06 | `5100314` | M9 fuzzy tests (fuzzy branch) | 300 |
| v9 | 11-06 | `07445ac` | two approved fixes to M9 tests (O1 order 1, K1 seeded states) | 301 |
| v10 | 11-06 | `564c774` | `LOCK.json` whitespace only (fuzzy branch) | — |
| v11 | 11-06 | `aed3f34` | M10 fuzzy compression tests | 302 |
| v12 | 11-06 | `97f77d8` | rishon M6 erratum E2 (rishon branch) | 203 §13 |
| v13 | 11-07 | `fc1e927` | rishon M6 erratum E3, robust headline rule (rishon branch) | 203 §13 |
| v14 | 11-10 | `995dedc` | union lock of the merged tree | merge |
| v15 | 11-10 | `66ccdb3` | m9 `test_M9_S1_step_orders` applies the 4-link product factor by factor (OOM fix) | 007 |
| v16 | 11-10 | `9fc4d93` | M7 LSH tests (29) | 400 |
| v17 | 11-10 | `a300350` | rishon det term, prune cap 10 %, T1[step] marked slow | 204 |
| v18 | 11-11 | `d905746` | m2c consolidation tests (28) | 008 |
| v19 | 11-13 | `5245256` | M8 LSH compression tests (33) | 401 |
| v20 | 11-13 | `da121c7` | M6_S3 accepts `eval_budget` for the Qiskit L3 seed | 205 |
| v21 | 11-16 | `966e518` | 008 erratum E1 (m4 S2/S7 lines), approved by Digonto | 008 E1 |
| v22 | 11-16 | `55ed8da` | M11 tests (33) incl. fuzzy headline rule; no old test changed | 009, 010 |
| v23 | 11-20 | `b94a6f9` | M8-G2 amended for a headline that reads outer qubits | 402 |

Caveat on v7–v13: the three parallel branches each numbered their own locks from v7 upward, so the same tag
names were used on different machines for different things (spinnet locked m3 as v7 and m4 as v10–v12; rishon locked
m5 as v8 and m6 as v10–v11; side STATUS files and prompts/102, 202). In this repository only the fuzzy locks
(v8–v11) and the late rishon locks (v12, v13) exist as tags; spinnet's and the earlier rishon locks were not
imported as tags, and the merged tree was re-locked as v14 (STATUS log 2026-11-10 "Tag mess found").

### 3.4 Machines

| Name in notes | Hardware / OS (result provenance) | Used for | Dates |
|---|---|---|---|
| laptop | 12 cores, Linux 7.2.11-arch1 | M0–M2, twelve loop rounds 0–5 | 11-04 to 11-09 |
| 48-core host | AMD Threadripper 3960X, 48 threads, 251 GB (bench 300); Linux 5.15 | fuzzy M9/M10, fuzzy loop rounds 0–3 | 11-06 |
| supremecommander (desktop) | 20 cores, 31 GiB, Linux 7.0.0-38-generic | spinnet M3/M4 rounds 0–3, rishon M5/M6 rounds 0–4 | 11-05 to 11-08 |
| omnicommander (same desktop, new SSD, Omarchy) | 20 cores, 31 GiB RAM + 62 GiB swap, Linux 7.2.15-1-omarchy | everything from 11-10: merges, M4/M6 completion, LSH, M2c, M11, reports, paper | 11-10 to 11-23 |

Source: `docs/paper/sections/appendices-a.tex` (`% src` line listing `provenance.platform` of the result files),
memory notes `machine-omnicommander.md` and `oom-crash-acceptance-tests.md`.

---

## 4. Index of plans (`prompts/`, 28 files)

| File | Date | Track | One line |
|---|---|---|---|
| 000 plaquette-starter-plan | 11-04 | cross | Restart: define the project from Digonto's note; verify the note; spin-network operator; per-encoding circuits |
| 001 plaquette-five-encodings-plan | 11-04 | cross | The whole-project plan (approved): physics conventions, five encodings in order, M0–M10, loop protocol, defaults |
| 002 m0-m2-foundation-twelve-qubit-compression | 11-04 | twelve | Executable plan for M0–M2 by the planner: steps, interfaces, tolerances, 84 locked tests, `docs/METHODS.md` |
| 003 gauss-tolerance-synthesised-circuits | 11-04 | twelve | Gauss-law tolerance $N_{\rm rot}\varepsilon+10^{-9}$ for synthesised circuits; Aer MPS cannot certify below $10^{-9}$ |
| 004 leak-amplitude-combined-error-bound | 11-04 | twelve | Leak counted as amplitude: pass iff $\lVert A-e^{i\varphi}V\rVert_2+\sqrt{\lambda_{\max}(X^\dagger X)}\le$ tol |
| 005 relative-prune-cap | 11-05 | twelve | Pruning bound capped relative to the tolerance (was a fixed $10^{-12}$ that rejected correct order-2 steps) |
| 006 lean-formal-verification-m2-addendum | 11-05 | twelve | Lean 4 inside M2: kernel-checked theorems and counts, native-certified per-circuit certificates, Lean in the loop |
| 007 m9-s1-factorised-kron-erratum | 11-10 | cross | Fix the 69 GB fuzzy test (apply the 4-link product factor by factor; same math and tolerance) |
| 008 merged-repo-consolidation | 11-10 | cross | One registry instead of "shims", exact span leak, one headline rule, replay every archive (milestone M2c) |
| 009 final-cross-encoding-report-spectra-crosscheck | 11-16 | cross | Milestone M11: tables, spectra cross-check, Report 11 (Digonto's option (c)) |
| 010 fuzzy-headline-rule-clifford-offsets | 11-16 | fuzzy/cross | Keep $\rho$; classify rotation offsets that are multiples of $\pi/2$; fuzzy headline `r10-F1-010` |
| 100 spinnet-m3-plan | 11-06 | spinnet | M3: 16-qubit spin-network encoding, route-B target, general circuit, Lean counts |
| 101 spinnet-m3-erratum-beta-sign-gauge | 11-06 | spinnet | Corrects a physics statement: the sign of $\beta$ is a centre-symmetry gauge in every encoding (audit 100 N1) |
| 102 spinnet-m3-wait-lean-structure | 11-06 | spinnet | Wait-time work ("M3x"): kernel-checked 6j recoupling and $H_B$ eigenbasis in Lean |
| 103 spinnet-m3x-test-fixes | 11-06 | spinnet | Two defects in a locked m3x test (a guessed "$\ge$ 50" count; an interface name) |
| 104 spinnet-m4-plan | 11-06 | spinnet | M4: spinnet compression on the laptop's loop; §11 errata E1–E3 added later |
| 200 rishon-m5-plan | 11-06 | rishon | M5: QLM rishon encoding, 48-qubit Jordan–Wigner register, general circuit |
| 201 rishon-m5-codec-test-fix | 11-06 | rishon | Unsatisfiable "weight 3" input in a locked codec test (Digonto: "yes go ahead") |
| 202 rishon-m5x-wait-robustness | 11-06 | rishon | Wait-time "M5x": Lean scope gaps, certified outer electric row, suite hygiene |
| 203 rishon-m6-plan | 11-06 | rishon | M6: rishon compression loop; §13 errata E1–E3 |
| 204 rishon-det-term-amendment | 11-10 | rishon | Add the determinant term as a third Trotter layer; rishon prune cap 10 % of tol; replay rounds 0–4; §14 defaults |
| 205 rishon-s3-eval-budget-erratum | 11-13 | rishon | Locked M6_S3 may record the Qiskit L3 seed as `eval_budget`; how to run the replay (quiet core, pre-flight $\le$ 200 s) |
| 300 fuzzy-m9-plan | 11-06 | fuzzy | M9: fuzzy gauge theory, 4 qubits/link, 48 qubits; decisions $r=1$, $H_B^{\rm fz}=-2\square$ |
| 301 fuzzy-m9-test-amendment | 11-06 | fuzzy | Two approved fixes of locked M9 tests (O1 holds for order 1 only; K1 dense $65536^2$ check $\to$ seeded states) |
| 302 fuzzy-m10-plan | 11-06 | fuzzy | M10: compress two units ($U_B$ and one link) instead of the 48-qubit step; 5 h 15 min session stop |
| 400 lsh-m7-plan | 11-10 | LSH | M7: pure-gauge LSH (Raychowdhury–Stryker), 24 qubits, transcoder + spinnet walk; defaults D1–D8 |
| 401 lsh-m8-compression-plan | 11-13 | LSH | M8: LSH loop on the shared registry, audit 303 follow-ups; defaults D1–D13 |
| 402 lsh-m8-g2-erratum | 11-20 | LSH | Amend gate test M8-G2 for a headline that reads outer qubits as controls |

Where a plan says "default", it means a choice the planner or coordinator made without asking, written down
for Digonto to review later; §6 lists when each set was accepted.

---

## 5. Index of reports

### 5.1 Counts

| Folder | Files | Number blocks used |
|---|---|---|
| `reports/tests/` | 142 | 001–042 (laptop), 100–118 (spinnet), 200–222 (rishon), 300–303 (fuzzy), 400–453 (omnicommander, all tracks) |
| `reports/audits/` | 19 | 001–004, 100, 200–201, 300–311 |
| `reports/benchmarks/` | 13 | 001–003, 100, 200, 300–307 |
| `reports/fixes/` | 1 | 001 |
| `reports/research/` | 19 | 001–007, 100–102, 200–204, 300, 400–402 |
| total | 194 | |

Plus the human-facing reports `docs/report-1` … `report-12` (Report 5 has an addendum) and the paper.

### 5.2 Every audit verdict

"PASS WITH NOTES" = no blocking issue; notes are numbered N1, N2, … (or A1, R1 …) and sent to builder or report.

| Audit | Date | Subject | Verdict | Main finding(s) and what happened |
|---|---|---|---|---|
| 001 | 11-04 | M0 foundation | PASS WITH NOTES | N1: leak tolerance applied to probability ($10^{-12}$), i.e. $10^4\times$ looser in amplitude than the error tolerance $\to$ Digonto decided "leak as amplitude" $\to$ prompts/004 |
| 002 | 11-04 | M0 recheck | PASS WITH NOTES | combined bound correct; R1 span-leak bound per state; R2 Aer MPS certification threshold |
| 003 | 11-05 | M1 twelve general circuit | PASS WITH NOTES | conventions right; ours 662 T vs Paulo 1162 T at 294 CX like for like; N6 gates recognised by name only $\to$ fixed (tests 022 FAIL, 023 PASS) |
| 004 | 11-06 | M2 machinery, loop, Lean | PASS WITH NOTES | N1 Paulo's 1162 T in wrong report columns; N11 loop stopped by coordinator judgement, not a METHODS rule (later accepted by Digonto) |
| 100 | 11-06 | M3 spinnet | PASS WITH NOTES | N1 wrong physics statement about the sign of $\beta$ $\to$ prompts/101 |
| 200 | 11-06 | M5 rishon | PASS WITH NOTES | N1: without the determinant term the dynamics is U(2)-invariant $\to$ Digonto added the det term $\to$ prompts/204 |
| 201 | 11-06 | M5x rishon | PASS WITH NOTES | six documentation notes, N1/N2 before `milestone-5x` |
| 300 | 11-06 | M9 fuzzy | PASS WITH NOTES | NB-1: step verifier did not check that layer metadata covers the whole circuit (a wrong circuit passed in a probe) $\to$ fixed before M10 |
| 301 | 11-06 | M10 fuzzy compression | PASS WITH NOTES | A1 Gauss residual stored as 0.0 when "not checked"; A2 validity at 3 angle points (both still open, Report 12 §4) |
| 302 | 11-11 | M4 spinnet | PASS WITH NOTES | N1 bug in `m4_results` $\varepsilon$ key (paulo15 row lacked T) $\to$ test 408; N2–N6 to prompts/008 |
| 303 | 11-12 | M7 LSH | PASS WITH NOTES | N1 Lean list of LSH inner codes not tied to its validity predicate; N2 certificate made from an uncommitted exporter |
| 304 | 11-13 | M5d rishon det term | PASS WITH NOTES | N1 wording for $\varepsilon=10^{-4}$ rows; N2 count dropped images (fixed, test 412); N3 do not quote stale $2.3\times10^{-10}$ |
| 305 | 11-19 | M2c consolidation (+010, M11 code) | PASS WITH NOTES | N1 hashes miss four files; N2–N6 replay / cache / atomic-write hygiene $\to$ test 431 |
| 306 | 11-19 | Report 10 update (H.4) | PASS WITH NOTES | seven wording fixes R1–R7 (e.g. a depth difference not shown to come from the offsets) |
| 307 | 11-19 | M6 rishon | PASS WITH NOTES | own simulation confirms headline; N1–N3 METHODS wording fixed (`2b7c68d`); N6, N7, N9, N10 deferred |
| 308 | 11-20 | M8 LSH | PASS WITH NOTES | headline exact on all 433 states at 29 angle pairs; N2, N4, N5 hygiene left open |
| 309 | 11-20 | M11 | PASS WITH NOTES | O1 tie-label rule; N1–N12 applied to Report 11 except N10 (fixed 11-22, test 451) |
| 310 | 11-23 | paper draft | **FAIL** | the only failing audit: three blocking wording overclaims B1–B3 (physics sound; 32 notes) |
| 311 | 11-23 | revised paper | PASS WITH NOTES | B1–B3 fixed; 10 non-blocking edits R1–R11; N29(a) URL and N29(f) environment lock file still open |

The three blocking issues of audit 310 (all wording, no physics error):
B1 the abstract said every circuit was checked exactly on all physical states, while the composed fuzzy step is
checked on 40 seeded inputs and rishon Gauss law on 273 sampled states; B2 the abstract stated the fuzzy "2 of 16
flavour sectors" result without its condition $r=0$, and the rishon large-determinant limit without "in a
three-coupling family with negative electric coupling"; B3 "both models have exactly the KS $H_E$ and $H_B$" is false
for the models as simulated (at $r=1$ the fuzzy electric term includes $\mathcal K_2$; the rishon det term adds
$2\lambda_D(1-n_Q)$ per link).

### 5.3 Fix reports

| Fix | Date | Problem | Cause | Fix |
|---|---|---|---|---|
| 001 | 11-17 | 008 step C1: replay of twelve round 4 and fuzzy_ub round 5 failed "replayed candidates differ" | replay matched candidates by label, and labels repeat within a round (only those two rounds); no candidate actually differed (22/22, 42/42) | pair by (program path, label) in recorded order; refuse duplicate paths; regression test; confirmed by test 425 |

### 5.4 Tester reports that returned FAIL

| Test | Date | What failed | Outcome |
|---|---|---|---|
| 007 | 11-04 | sparse simulator: pruning without accounting can bias a $10^{-10}$ verdict; native `mcx` with $\ge$ 3 controls silently wrong | relative pruning with certified dropped-norm bound; `mcx≥3` rejected (test 008 PASS) |
| 009/010 | 11-04 | F1 non-default register order gave a silent false accept; F2 Gauss tolerance too strict for synthesised circuits | F1 fixed; F2 $\to$ Digonto decision $\to$ prompts/003 |
| 017 | 11-04 | decomposition-cache key collision; whole-circuit lowering made $U_B$ unsimulable | fixed (test 018) |
| 022 | 11-05 | audit-003 N6 fix incomplete (open-control CX, forged class names, `mcx` bypass) | fixed (test 023) |
| 027 | 11-05 | proposer file I/O not blocked; time-of-check race on file hash; corrupt cache trusted | fixed (test 029) |
| 030 | 11-05 | archive step 2.4 | fixed (test 033) |
| 038 | 11-06 | one locked gate test red because seeds carried an old evaluator hash | archive refresh before the gate |
| 108 | 11-06 | after desktop merge of laptop M2: two bookkeeping items | step 3.L3 and new lock |
| 415 | 11-15 | 008 B3: `KeyError 'gates_sha256'` on spinnet certificates; 12 unit tests deleted | fixed (test 416) |
| 445 | 11-20 | M8 gate: M8-G2 red because the LSH headline reads outer qubits | Digonto: planner amends $\to$ prompts/402, v23, test 446 PASS |
| 450 | 11-22 | Report 12: 96 of 106 claims matched, 10 text edits | edits applied |
| 452 | 11-23 | paper: 204 of 211 checks matched, 13 text edits (no table value) | edits applied |
| 453 | 11-23 | revised paper: all numbers match; one new sentence (machines) inaccurate | fixed in `50323b6` |

### 5.5 Research notes (planner)

| Research | Supports | Topic |
|---|---|---|
| 001 | 002 | kickoff: spin-network plaquette (6j), T-count rule, conventions |
| 002 | 003 | Gauss tolerance for synthesised circuits; engine certification |
| 003 | 004 | leak as amplitude, combined bound |
| 004 | 006 | Lean 4 proofs for the machinery, physics structure, loop |
| 005 | 008 | consolidation: robust-T key, exact span leak, hash inventory |
| 006 | 009 | cross-encoding comparison: which spectra can be compared |
| 007 | 010 | fuzzy headline rule, $\pi/2$ offsets |
| 100, 101, 102 | 100, 102, 104 | spinnet encoding and circuit; kernel-checked recoupling; M4 compression |
| 200–204 | 200, 202, 203, 204, 205 | rishon model; M5x; M6 loop; det term + prune cap; evaluator time budget |
| 300 | 300 | fuzzy model on the plaquette |
| 400, 401 | 400, 401 | LSH model; M8 compression |
| 402 | paper | bibliography built and checked (32 entries) |

### 5.6 Benchmarks

001 M0 baseline; 002 M1; 003 M2; 100 M3; 200 M5; 300 M9 (48-core host); 301 M4; 302 M7; 303 M5d; 304 M2c;
305 M6; 306 M8; 307 M11. Recurring flags, all judged "environment or expected": +16–31 % spinnet evaluate time
(control at an old commit gave 0.94–1.05, bench 301); the span-leak block of prompts/008 adding about
$+0.28$ s per twelve verdict ($\times1.38$) and $+0.03$ s for spinnet/LSH (bench 304, accepted, repeated in 306);
loaded-machine flags (bench 305). No milestone failed its benchmark.

---

## 6. Decisions taken by Digonto (dated)

From `notes/STATUS.md` "Decisions" (and side STATUS files where marked). "Default" = a choice the planner or
coordinator made and wrote down; "accepted" = Digonto confirmed it.

| Date | Decision | Effect |
|---|---|---|
| 11-04 | Restart from the plaquette note; archive the $2\times2$ work | tag `archive-2x2-lattice` |
| 11-04 | "12-qubit" = Paulo's definition, 3 qubits $(j,m,m')$ per inner link; circuit changes only the 12 inner qubits, may read outer links; correct on all 433 states | M1 target |
| 11-04 | Order of work per encoding: general $\to$ report $\to$ compress $\to$ report; twelve first | plan 001 |
| 11-04 | Proposers are Claude Code agents; coordinator creates the role and hook entry | `proposer.md`, guard |
| 11-04 | Gauss tolerance of synthesised circuits $=N_{\rm rot}\varepsilon+10^{-9}$ | prompts/003, v3 |
| 11-04 | Count leak as amplitude; one combined error bound | prompts/004, v4 |
| 11-05 | Relative prune cap | prompts/005, v5 |
| 11-05 | Add Lean 4 verification to M2; per-circuit certificates "native-certified"; angle-linearity of the final best preferred, not required | prompts/006, v6 |
| 11-05 | Approve fix of no-op tampering in two locked tests | v7 |
| 11-05 | Desktop session runs spinnet and rishon in parallel (numbers 100–199, 200–299); merge back at the end | branches |
| 11-06 | Fuzzy target = Bedaque's note incl. $\kappa_2\mathcal K_2$, 48 qubits; normalisation $g^2/4$ on $\mathcal K_1$ (side STATUS fuzzy) | prompts/300 |
| 11-06 | Approve two M9 locked-test fixes; approve rishon codec test fix ("yes go ahead") | prompts/301, 201 |
| 11-06 | "Desktop waiting": tag `milestone-2` before audit | early tag |
| 11-10 | This host is omnicommander; do all open items, then start LSH; keep number ranges | §3.1 |
| 11-10 | Approve m9 S1 factor-by-factor erratum; raise rishon prune cap to 10 % of tol ($10^{-12}\to10^{-11}$); add the det term as a third layer; accept desktop errata E1–E3, rishon T1[step] slow, the twelve loop stop after round 5, angle-linearity preferred not required | prompts/007, 204 |
| 11-10 ~16:00 | Full autonomy for 24 h: no permission requests; stuck $\to$ ask the planner, not Digonto; log "AUTONOMOUS DECISION" | coordinator accepted 204 defaults and LSH D1–D8 under it |
| 11-13 | Approve prompts/205 (M6_S3 `eval_budget`) | v20 |
| 11-13 | Usage rule: at $\ge$ 95 % usage save, pause, resume at reset | usage guard |
| 11-13 | Pause at 10:45, resume 11:21 | — |
| 11-14 | Close the fuzzy_ub loop after round 13 ("stop fuzzy since it did not move") | Report 10 |
| 11-16 | Approve 008 E1 $\to$ v21; save Report 5 addendum; retry Reports 4 and 7 only within machine limits; state defaults as defaults; final report = option (c) (tables + spectra cross-check); final report in `docs/` | prompts/009 |
| 11-16 | Split the machine with the other Claude session (cores 0–8 + ~11 GB here) | taskset |
| 11-16 | Shutdown "asap" (RESTART HERE notes written) | resume same day |
| 11-17 | Accept planner defaults of prompts/009 §13 (12 items) and 010 §8 (6 items) | Reports 10, 11 |
| 11-19 | "use multiple agents to finish working on this faster" | parallel gate/report work |
| 11-20 | M8-G2: "Planner amends M8-G2" (instead of reporting the 71-CX circuit or accepting a red test) | prompts/402, v23 |
| 11-20 | Report 11 states the four planner derivations as the project's own results; accept all 12 prompts/204 §14 defaults; fast-forward master and push master, branch and tags | Report 11 FINAL |
| 11-22 | Accept all remaining defaults: fuzzy $r=\kappa_2/\kappa_1=1$, $H_B^{\rm fz}=-2\square$, paper's Gauss orientation; LSH 400 D1–D8, 401 D1–D13; 008 §15; 104 §9. Fix drafting issues; write Report 12 | Report 12 |

Not covered by any acceptance: the planner additions of prompts/402 §11 (still "stated defaults", Report 12 §4).
The paper (11-23) was a separate request ("the user's paper request", tester 453 header); it is not in STATUS.

---

## 7. Problems met and how they were solved

### 7.1 The OOM crashes of 2026-11-09/10 (out-of-memory)

- **What happened.** On omnicommander (31 GiB RAM, 62 GiB swap) the Claude Code session died on 2026-11-09 23:50
  and 2026-11-10 12:17 (STATUS log 2026-11-10; the memory note says four times in all). `systemd-oomd` (the Linux
  service that kills processes when memory runs out) killed the whole terminal scope, including Claude Code.
- **Cause.** `pytest -n 16 -m "not slow" tests/acceptance` ran the fuzzy test `test_M9_S1_step_orders`, which built a
  dense $65536\times65536$ complex matrix (4 links $\times$ 4 qubits $=16$ qubits, $2^{16}=65536$) by a Kronecker product
  (a "kron", the matrix form of a tensor product): $65536^2\times16$ bytes $\approx6.9\times10^{10}$ bytes $\approx69$ GB,
  137 GB for order 2. The test was written on the 48-core, 251 GB host, where it fit; it was not marked slow.
- **Fix.** Immediate: `tools/pytest-safe` (capped systemd scope, no swap, `OOMPolicy=continue`; it deselected the test
  at first). Permanent: prompts/007, approved by Digonto, applies the same product factor by factor (same math,
  same $10^{-10}$ tolerance); locked as `acceptance-v15`; the test then peaked at 2.0 GB and ran in 237 s
  (STATUS log 2026-11-10). Rule added to `CLAUDE.md`: never run acceptance tests with bare `pytest -n auto`.
- **Later tuning.** The slice was lowered from 24G to 11G on 2026-11-16 when the machine was shared; the largest
  remaining tests peak at 7.4 GiB (Lean m3) and 5.2 GiB (M9_C1) (tester 448).

### 7.2 The GParted crash (2026-11-10 13:48)

The PC crashed with a kernel page fault 2 s after GParted (a disk partition editor) started as root and scanned
disks. STATUS records that the project's jobs were not the cause (its scopes peaked at 0.2–3.7 GB; the slice never
hit its cap). Rule in `CLAUDE.md`: do not run GParted while jobs run. Work resumed after reboot; prompts/007 was
committed and tagged then.

### 7.3 Laptop and desktops $\to$ one machine; the merge of the desktop tracks

- The three parallel tracks each had their own branch, number range, STATUS, and acceptance tags; file ownership
  rules (`START_HERE.md` §0 rules 4–6 of the desktop package) kept them from editing the laptop's shared code. Changes
  they needed in shared code were written as diffs into `notes/merge-notes-{spinnet,rishon,fuzzy}.md` instead.
- Merges: fuzzy 11-06 (`1468e37`), spinnet and rishon 11-09 (`97a54d5`, `ea80084`). `LOCK.json` became the union
  of all tracks with no hash disagreement; side STATUS files were kept as `notes/STATUS-*.md`.
- The desktop was reinstalled (new SSD, Omarchy) and renamed omnicommander, so toolchains were missing: Lean
  (reinstalled via elan 4.2.4, toolchain v4.35.0, `lake build` 195 s), the conda env (now `~/miniforge3` env `coding`),
  and the `~/.claude` physics-loop config (restored from the desktop package) (STATUS log 2026-11-10).
- The duplicated tag numbers v7–v13 (§3.3) were resolved by re-locking the merged tree as v14.
- Three different "shim" styles (track modules that patched the shared loop code at run time) were left by the
  merge; prompts/008 (milestone M2c) replaced them with one registry, one headline rule, and replays of all
  archives under one evaluator hash, with locked tests m2c (28) and phases A (cleanup), B0–B7 (code), C0–C5
  (hash freeze, replays, headline refresh, gate). It ran 11-11 to 11-19 (tests 406, 413–431).

### 7.4 Usage-limit pauses and interrupted sessions

| When | What | How resumed |
|---|---|---|
| 11-10 ~19:00 | 5-hour usage limit stopped 6 agents mid-work | resumed all after reset |
| 11-13 10:45 | paused at Digonto's request | resumed 11:21 as scheduled |
| 11-13 19:35 | usage rule introduced (status-line script + hook) | — |
| 11-16 | shutdown "asap"; untested B6 code saved as `notes/wip/008-b6-untested.patch` | resumed same day; patch verified with `git apply --reverse --check` |
| 11-17 | scheduled 02:27 resume did not fire | resumed manually 20:22 |
| 11-19 15:40 | usage guard at 97 %; all agents stopped (one proposer killed) | cron did not fire; resumed manually 11-20 00:30 |

Lesson recorded in the memory note: scheduled resumes live only inside an open session, so STATUS must always hold
the restart steps.

### 7.5 Loops that stopped early or ran to their cap

| Loop | Stop | Note |
|---|---|---|
| twelve | after round 5 by coordinator judgement (three families converged at 111 CX / 912 T) | not a METHODS rule (audit 004 N11); accepted by Digonto 11-10 |
| spinnet | stop rule: 3 rounds without robust gain, 18 of 20 sessions | paused at round 4 for the 11-08 shutdown, finished 11-10 |
| rishon | 20-session cap after round 6 | still improving in round 6 (Report 12 §4) |
| LSH | 20-session cap after round 6 (`stop.json` reason `max_sessions`) | one F1 proposer briefly ran on the other session's cores (STATUS 11-19) |
| fuzzy $U_B$ | closed by Digonto after round 13 (no CX/T change since round 9) | round-14 proposers stopped |
| fuzzy link | after round 2: no 11-CX circuit in an exhaustive search of the proposer's model | — |

### 7.6 Locked tests that turned out wrong or too strict

Each went through "stop and ask": twelve tampering probes (v7), M9 O1/K1 (v9), rishon codec (201), spinnet m3x
counts (103), desktop errata E1–E3 on m4 and m6 (v10–v13 on their branches), M9 S1 memory (v15), M6_S3 time budget
(v20), m4 S2/S7 mechanism lines (v21), M8-G2 outer qubits (v23). The error tolerance $10^{-10}$ itself was never
changed (paper App. A).

### 7.7 Smaller process slips (recorded honestly in STATUS)

- Locked tests that rewrite tracked result files (certificate provenance, summary files) when run; restored each
  time and named a "standing hazard" (STATUS 11-16, 11-20).
- A `--dry-run` evaluation still wrote the rishon archive; outputs moved aside and the round re-evaluated (11-19).
- A file deletion (`git rm` of the fuzzy sitehook) went into a STATUS commit by accident (`fc1cb05`, 11-15).
- A clean-worktree regeneration first deleted a certificate and was discarded (11-13).
- The rishon general-step synthesis at $\varepsilon=10^{-4}$ took 52 070 s (14.5 h) (STATUS 11-13).
- Reports 4 and 7 were first stopped (STATUS calls it "the earlier safeguards stop"; no detail is recorded) and
  re-drafted on 11-16.
- An unexplained one-line change to `results/spinnet/certs/spinnet-step-o1-b0a415d9322f.json` (only
  `provenance.git_commit`) was restored on 11-20.

### 7.8 The paper review rounds (2026-11-23; not in STATUS)

| Commit | Step |
|---|---|
| `a9795f6` | PRD-style draft `docs/paper/main.tex`; `refs.bib` built and checked (research 402, 32 entries) |
| `a711bd3` | tester 452: 204 of 211 checks match; 13 text edits, no table value changed |
| `c9b1112` | audit 310: FAIL on three wording overclaims B1–B3; physics sound; 32 notes |
| `622a152` | revision: B1–B3 fixed, 452 edits, audit notes, details appendix, symbol renames; 31 pages, clean compile |
| `40e6037` | 5-page short version `docs/paper/short.tex` |
| `7b39c40` | audit 311: PASS WITH NOTES, R1–R11 |
| `42aa315` | tester 453: every number matches; one machines-provenance sentence wrong |
| `50323b6` | final fixes (machines provenance, R1–R11) in both versions |

Tester 453 could not recompile the PDF: no TeX installation exists on omnicommander (it checked `main.log` and the PDF
text instead).

---

## 8. What remains open

| Item | Where | State |
|---|---|---|
| Author names and affiliations | `docs/paper/main.tex:22`, `short.tex:26`: "[Author names and affiliations to be filled in]" | placeholder |
| Public repository URL / archive DOI | `docs/paper/sections/appendices-a.tex:12-13`, `short.tex:430`: "[repository URL to be added]" | placeholder (audit 311 N29(a) open) |
| Citation of Paulo Bedaque's notes | `refs.bib` keys `BedaqueNotes` (unpublished notes, Univ. of Maryland, 2026) and `BedaqueFuzzy` (private communication) | not web-verifiable; year taken from the PDF creation date (research 402) — needs the author's preferred form |
| Push of the paper commits | `merge-desktop-tracks` is 8 commits ahead of `origin/master` (`git branch -vv`); local and remote `master` at `1086649` | pushing needs Digonto (stop-and-ask rule) |
| Environment lock file | audit 310 N29(f), open in 311 | `env/requirements-coding.txt` is a pip freeze of the laptop env at milestone-1 (Python 3.12.14, NumPy 2.5.2, SciPy 1.18.0), not the env that made the final results |
| Figure labels | `docs/paper/figures/tradeoff.pdf` axis reads `T_avg` and panels use code ids (audit 311 R11) | handled by a caption note; the figure itself was not regenerated |
| Second-order Trotter step | only first-order steps were compressed (Report 12 §4; paper outlook) | not done |
| T-first search | all headlines are CX-first; a search ranking T first may find lower T | not done |
| Larger lattices | everything is one plaquette | outlook only |
| Outer-row compression (KS, rishon) | not compressed | not done |
| Hygiene notes | audit 308 N2/N4/N5; audit 301 A1/A2; audit 307 N6/N7/N9/N10 | open, no result affected |
| Fuzzy Lean certificates | no exporter (`n_a`) | not done |
| Proposer cost | wall time and token cost were never recorded (Report 12 §4) | not measurable now |
| Worktrees | moved to `should-be-deleted/worktrees/` (STATUS 11-22) | waiting for Digonto to delete |
| AI-drafting disclosure | audit 310 N28: addressed in `main.tex:40` | done |

---

## 9. Inconsistencies found while writing this chapter

1. **STATUS is behind git.** STATUS was last updated 2026-11-22 and says "master = merge-desktop-tracks, pushed". Since
   then 8 paper commits (11-23) were made on `merge-desktop-tracks`; `master` and `origin/master` are still at
   `1086649`. The paper work, audits 310/311, tests 452/453 and research 402 are not in STATUS.
2. **STATUS plans table** omits the m2c locked folder and the tags `milestone-2c` and `milestone-6` (Report 12 notes the
   milestones).
3. **Imported tag names.** STATUS log 2026-11-09 says the desktop branches' locks were imported as
   `spinnet-acceptance-v7..v13` and `rishon-acceptance-v7..v13`; no such tags exist, as STATUS 2026-11-10 itself
   notes. The repo's v8–v11 are fuzzy locks and v12–v13 rishon locks (checked with `git branch -r --contains`).
4. **Memory cap.** `CLAUDE.md`, Report 12 §5 and the header comment of `tools/pytest-safe` say the slice is 24G (and a
   per-run default of 22G); the actual unit file `~/.config/systemd/user/su2qc.slice` has `MemoryMax=11G`, and the
   script's code default is 11G (lowered on 11-16, STATUS).
5. **Package versions.** `CLAUDE.md` lists NumPy 2.5.2 and SciPy 1.18; the final result files record Python 3.12.16,
   NumPy 2.5.4, SciPy 1.18.1 (paper App. A); `env/requirements-coding.txt` has 3.12.14 / 2.5.2 / 1.18.0.
6. **Report numbers vs track ranges.** From 11-10 on, report numbers 400+ (tests), 302+ (audits), 301+ (benchmarks) and
   research 402 do not belong to the tracks their range suggests (§1.6).
7. **Number of OOM crashes.** STATUS names two times; the memory note says four.
8. **Plan 001 default `pytest -n auto`** (plan §6 and §8) is now forbidden by `CLAUDE.md`.
9. **Report 12 §3.5** says "all audits returned PASS WITH NOTES"; true when written (11-22), but audit 310 (11-23)
   later returned FAIL on the paper.

---

## Where to read more

- Rules of the loop: `~/.claude/CLAUDE.md`, `~/.claude/agents/*.md`, `~/.claude/hooks/guard.py`, project `CLAUDE.md`.
- State and history: `notes/STATUS.md` (Decisions and Log), `notes/STATUS-spinnet-m3-m4.md`,
  `notes/STATUS-rishon-m5-m6.md`, `notes/STATUS-fuzzy-m9-m10.md`, `notes/merge-notes-*.md`.
- Plans: `prompts/001-plaquette-five-encodings-plan.md` (start here), then `002`, `008`, `009`, and each track's highest plan.
- Methods: `docs/METHODS.md` and `docs/METHODS-{spinnet,rishon,fuzzy,lsh}.md`.
- Gate evidence: the tester/audit/benchmark numbers in §3.2; the audit table in §5.2.
- Final summaries: `docs/report-11-cross-encoding-comparison.md`, `docs/report-12-final-project-report.md` (§4
  problems and limits, §5 how to reproduce), `docs/paper/main.tex` App. A (workflow as described to readers).
- Git: `git log --format='%h %ad %s' --date=short`, `git tag -n1`, and
  `git for-each-ref refs/tags --format='%(refname:short) %(taggerdate:short) %(objectname:short)'`.

---

# Glossary

Terms marked *(project)* are the project's own labels, not standard physics or computing terms.

**Physics**

| Term | Meaning |
|---|---|
| SU(2) | The group of $2\times2$ unitary matrices with determinant 1. It is the smallest non-Abelian group, meaning its elements do not commute. |
| Link, site, plaquette | A lattice has sites (points) joined by links (edges). A plaquette is the smallest closed loop of links, here a square. |
| Inner / outer links | The 4 links of the plaquette's square / the 8 extra links, two per corner, that make every corner four-valent (four links meet there). |
| $j$, $j_{\max}$ | The SU(2) representation (spin) carried by a link. The truncation keeps $j\le j_{\max}=\tfrac12$. |
| Casimir $j(j+1)$ | The electric energy of a link in representation $j$. |
| $H_E$, $H_B$ | Electric and magnetic parts of the Hamiltonian $H=\tfrac{g^2}{2}H_E+\tfrac1{g^2}H_B$. |
| Gauss's law, physical state | At every site, the total colour charge must vanish. States that satisfy this are physical, or gauge-invariant. |
| Closed sector | The physical states in which all outer links carry $j=0$. |
| Trotter step | A product-formula approximation of $e^{-iH\delta t}$. Here it is the first-order step $U_B(\beta)U_E(\alpha)$, with $\alpha=g^2\delta t/2$ and $\beta=\delta t/g^2$. |
| Intertwiner | The coupling of the links that meet at a vertex into a singlet (total spin 0). |
| Kogut–Susskind (KS) | The standard Hamiltonian lattice gauge theory (Phys. Rev. D 11, 395 (1975)). |
| Quantum link model, rishon | A model in which each link has a finite-dimensional algebra, built from fermion pairs called rishons. Here it is SU(2) with a determinant term $H_D$ added. |
| Fuzzy gauge theory | A model in which each link is a $4\times4$ complex matrix of fermions, with kinetic terms $\mathcal K_1$ and $\mathcal K_2$ (Alexandru *et al.*, arXiv:2308.05253). |
| LSH | Loop-string-hadron: a formulation that uses gauge-invariant loop numbers on split corners (Raychowdhury and Stryker). |
| Spin network | A basis that labels states by link spins and vertex intertwiners. |
| Schrieffer–Wolff | A perturbative method that gives the effective Hamiltonian of a low-energy band. |
| Bauer–Fike | A theorem bounding how far eigenvalues move under a perturbation. It is used here only in its one-sided form. |

**Quantum circuits and cost**

| Term | Meaning |
|---|---|
| Qubit register | The set of qubits that store the state. It splits into inner data, outer links (read-only), and ancillas (helper qubits). |
| CX (CNOT) | The two-qubit controlled-NOT gate. It is the costly gate on present hardware. |
| Clifford+T, $T$ gate | The gate set of fault-tolerant machines. $T$ gates are the costly ones there. |
| Ross–Selinger / gridsynth | An algorithm (`pygridsynth`) that approximates an arbitrary $z$-rotation by Clifford+T gates to accuracy $\varepsilon$. |
| $N_{\rm rot}$, $T_{\rm fixed}$, $T(10^{-6})$ | The number of arbitrary rotations; the $T$ gates that do not depend on the angles; the total $T$ count at the nominal angles with $\varepsilon=10^{-6}$. |
| $\bar T$ | The mean $T$ count over 20 pre-registered angle pairs (seed 20261107), $\pm$ the standard error. |
| Operator norm | The largest factor by which a matrix stretches a unit vector. A circuit's "error" is the operator norm of (circuit $-$ target) on the physical states. |
| Isometry | A map that preserves inner products. It is used to embed physical states into a register. |
| Transpile / lower | Rewrite a circuit into a fixed basic gate set. |
| Angle-linear ($\rho=0$) | Every rotation angle is a linear function of $(\alpha,\beta)$ with no constant term. |

**The search loop**

| Term | Meaning |
|---|---|
| Proposer | An LLM agent session (Claude Code) that writes one Python program building a candidate circuit. |
| Brief | The task description given to a proposer. |
| Family F1–F5 *(project)* | A design direction that the proposers are asked to explore. |
| Round | One pass in which each family gets a fresh proposer. |
| Entry id, e.g. `r05-F2-005` *(project)* | Round 5, family 2, proposal 5. |
| MAP-Elites archive | A grid over (CX, $T$) that keeps the best circuit in each cell (Mouret and Clune, arXiv:1504.04909). |
| Pareto front | The circuits that no other circuit beats on both CX and $T$. |
| Robust key *(project)* | The ranking tuple: CX first, then $\sum_i T_{10^{-6}}(\alpha_i,\beta_i)$ over the 20 pairs, then depth, then qubits. |
| Headline *(project)* | The valid entry with the smallest robust key; it is the circuit quoted in reports. |
| $T$-first pick *(project)* | The best entry when the order of CX and $T$ in the key is swapped. |
| Transcoder *(project)* | The LSH circuit block that changes basis so that the plaquette operator becomes simple. |
| Clifford offset *(project)* | A constant Clifford part in a fuzzy circuit; the fuzzy headline rule of `prompts/010` treats it specially. |

**Verification and process**

| Term | Meaning |
|---|---|
| Evaluator | The project's exact checker. It simulates the circuit on the physical inputs (all 433 for KS; the 1296 inner codes for rishon; per layer, plus 40 seeded inputs for the composed fuzzy step) and bounds the error. |
| Valid | The error is at most $10^{-10}$ and the Gauss residual is at most $10^{-10}$, at three angle pairs with the same gate skeleton. |
| Lean 4, certificate | A proof assistant; a machine-checked proof that a circuit equals its target. N = native certificate, C = by composition of two certificates. |
| Acceptance tests (locked) | The pre-registered definition of "correct" for each milestone (`tests/acceptance/mN`). Only the planner may change them, with your approval, and each change is tagged `acceptance-vN`. |
| Milestone gate | The fixed sequence: tester (full run), then auditor, then benchmark, then a `milestone-N` tag. |
| Provenance | The block in each result file that records the git commit, the dirty flag (uncommitted changes), the parameters, the seed and the machine. |
| Coordinator, builder, tester, auditor, planner, fixer, proposer | The agent roles of the physics loop (Chapter 4 §1). |
| `tools/pytest-safe`, `su2qc.slice` | A test wrapper and a systemd memory cap, which keep a runaway test from crashing the session (Chapter 3 §4.4, Chapter 4 §7.1). |

---

# Known inconsistencies between sources

These were found while writing this guide. None changes a physics result. In each case Reports 11/12 and the reviewed paper are the authority, and each chapter's own list gives the details.

**Numbers and labels in raw files** (Chapter 2, introduction and §5)
1. **Two qubit-count conventions.** The "general" rows of `results/crosscheck/gate-table.json` count only the step's own qubits (34, 15, 19, 26). Report 11 and the paper count the whole register the evaluator sees (50, 23, 31, 58). Both are correct; Report 12 §2.2 explains the difference.
2. **Fuzzy $T$-first composed step.** `gate-table.json` lists 137 CX and $\bar T=3035.2$, but the source file it names does not contain this step. The paper labels these numbers as a sum of unit values from an unverified, uncommitted prototype.
3. **Fuzzy $U_B$ tie-break.** Report 11 Table 1b and the paper describe how `r10-F1-010` was chosen differently. The paper's version is the one used.
4. **Rounding.** Some errors are quoted to different precision in different files: $1.35\times10^{-13}$ against $1.3\times10^{-13}$, $5.5\times10^{-15}$ against $5.6\times10^{-15}$, and $1.1\times10^{-14}$ against $1.2\times10^{-14}$. Also, the nominal $g^2=1.1014$ appears as 1.1015 in METHODS-fuzzy F7.

**Physics text** (Chapter 1, introduction)
5. **Fuzzy ground-level splitting.** It is $\le7\times10^{-15}$ in METHODS §13.4(b) but $\le5.1\times10^{-15}$ in Report 11 and the paper; this guide quotes $5.1\times10^{-15}$.
6. **Symbol names.** METHODS and Report 11 still use the old names ($a\mathcal K_1+b\mathcal K_2$, $\kappa_2$, $V$, $\mathcal T^A$). The paper uses $\xi_1\mathcal K_1+\xi_2\mathcal K_2$, $\alpha_2$, $\iota$ and $\mathcal J^A$.
7. **Citation for the 14-CX bound.** `docs/METHODS-fuzzy.md` F9 cites arXiv:1303.2042 for it; the paper cites arXiv:1306.3991.

**Repository and environment** (Chapter 3, final section)
8. **Memory cap.** The actual `~/.config/systemd/user/su2qc.slice` has `MemoryMax=11G`, but `CLAUDE.md`, `tools/run-capped` comments and Report 12 say 24G. The `pytest-safe` comment says 22G, while its code uses 11G.
9. **Two Lean memory figures.** The 15 GB in `CLAUDE.md` is the clean-build peak of the 433-state `Counts.lean` [`reports/tests/028`]; the 8.3–8.4 GB in [`reports/benchmarks/200`, `303`] is for the smaller `Rishon/Counts.lean`. Different modules, not a conflict.
10. **Package versions.** `CLAUDE.md` says numpy 2.5.2, scipy 1.18 and Python 3.12. Installed, and recorded in the final results, are numpy 2.5.4, scipy 1.18.1 and Python 3.12.16. No exact lock file of the final environment exists.
11. **Full test suite memory.** The documented full-suite command uses `-n 8` (eight parallel workers), but `m2` alone at `-n 3` reaches about 10.9 GiB against the 11G cap. Run `m2` on its own.
12. **Odd folders.** `tests/independent/` collection did not finish in 120 s. Also, 11 files under the ignored `scratch/planner/` folder are tracked by git.

**Process records** (Chapter 4 §9)
13. **`notes/STATUS.md` is behind git.** Its last update is 2026-11-22 and it says "pushed". The 8 paper commits of 2026-11-23 on `merge-desktop-tracks` are not on `origin/master`, and audits 310 and 311, tests 452 and 453, and research 402 are missing from STATUS.
14. **Imported tag names.** STATUS names imported tags `spinnet-acceptance-v7..v13` and `rishon-acceptance-v7..v13`, which do not exist. In this repository `acceptance-v8`–`v11` come from the fuzzy branch and `v12`–`v13` from the rishon branch.
15. **Report numbers after the merge.** From 2026-11-10 on, new report numbers no longer follow the track ranges, because numbers are given per folder.
16. **Report 12's audit summary.** Report 12 says "all audits returned PASS WITH NOTES". That was true on 2026-11-22, before audit 310 failed the paper draft; that draft was then fixed and passed in audit 311.

---

# Open items

These are collected from Chapter 4 §8 and the paper reviews.

1. **Paper placeholders.** Author names, affiliations, acknowledgments, and the repository URL ("[repository URL to be added]") still need to be filled in.
2. **Unpublished notes.** Decide whether the paper may cite Paulo Bedaque's two unpublished notes.
3. **Push.** Pushing the 8+ local paper commits on `merge-desktop-tracks` to GitHub needs your approval.
4. **Environment lock.** Record an exact lock file of the final environment.
5. **Trade-off figure.** Regenerate `figures/tradeoff.pdf` with the paper's encoding names, instead of code names, and with the label $\bar T$ instead of `T_avg`.
6. **Possible further physics:** compress the second-order step; run a search that ranks $T$ first; study lattices larger than one plaquette.
7. **Clean-up.** The `should-be-deleted/` folder (26 GB) holds 15 registered git worktrees. They must be removed with `git worktree remove` before the folder can be deleted, and deleting it needs your approval.
8. **Short paper.** `docs/paper/short.tex` needs its own physics review and number check before use (audit 311 §8; edits R1–R10 were propagated but not independently checked).
