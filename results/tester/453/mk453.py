"""Tester 453: re-check of the revised paper (docs/paper at 622a152) against result JSON. Read-only.
Run: cd <repo>; python results/tester/453/mk453.py   (writes check_table.json next to this file)"""
import json, math, re, glob, os, statistics as st, subprocess
R = lambda p: json.load(open(p))
rows = []
def chk(cid, loc, claim, expected, got, tol=0.0, src='', note=''):
    if isinstance(expected, (int, float)) and isinstance(got, (int, float)):
        status = 'PASS' if abs(expected - got) <= tol else 'FAIL'
    else:
        status = 'PASS' if expected == got else 'FAIL'
    rows.append(dict(id=cid, location=loc, claim=claim, source_value=expected, paper_value=got, tolerance=tol, source=src, status=status, note=note))
S = 'docs/paper/sections/'
tex = {os.path.basename(f): open(f).read() for f in glob.glob(S + '*.tex')}
def lineof(fn, pat):
    for i, l in enumerate(tex[fn].split('\n'), 1):
        if re.search(pat, l): return i
    return None
rob = lambda enc: R(f'results/compress/{enc}/robust.json')['entries']
summ = lambda enc: R(f'results/compress/{enc}/summary.json')
encs = ['twelve', 'spinnet', 'lsh', 'rishon', 'fuzzy_ub', 'fuzzy_link']

# ---- edit 1: error margin ------------------------------------------------------------
errs = {'twelve step': R('results/twelve/step.json')['verification']['op_norm_error'],
        'spinnet step': R('results/spinnet/step.json')['verification']['op_norm_error'],
        'lsh step': R('results/lsh/step.json')['verification']['op_norm_error'],
        'rishon unit': R('results/rishon/step.json')['verification']['op_norm_error'],
        'rishon 3-layer': R('results/rishon/step3.json')['verification']['op_norm_error'],
        'rishon 3-layer order2': R('results/rishon/step3_order2.json')['verification']['op_norm_error'],
        'fuzzy step': R('results/fuzzy/step.json')['verification']['op_norm_error']}
mx = max(errs.values())
chk('e1-margin', 'results-a.tex:21', 'factor >= 200 between 1e-10 and the largest quoted error', True, 1e-10 / mx >= 200, 0, 'results/*/step.json verification.op_norm_error', note=f'max {mx:.4e} ({max(errs, key=errs.get)}); factor {1e-10/mx:.1f}')
# the other tabulated errors in the paper that could exceed 5e-13: scan the paper for X e-13 / e-12 numbers
big = []
for fn, t in tex.items():
    for m in re.finditer(r'(\d+(?:\.\d+)?)\\times10\^\{-1([0-2])\}', t):
        v = float(m.group(1)) * 10 ** (-int(m.group(2)) - 10)
        if v >= 5.0e-13: big.append((fn, m.group(0), t[max(0, m.start() - 60):m.start()].replace('\n', ' ')[-60:]))
rows.append(dict(id='e1-scan', location='all', claim='numbers >= 5e-13 in the paper (context check)', source_value='', paper_value=len(big), tolerance=0, source='scan', status='INFO', note='; '.join(f'{a}: {b} after "{c}"' for a, b, c in big)))

# ---- edit 3: fuzzy composed step -----------------------------------------------------
fs = R('results/fuzzy/step.json'); fh = R('results/fuzzy/compressed_step_headline.json')
def find_key(d, key, path=''):
    out = []
    if isinstance(d, dict):
        for k, v in d.items():
            if k == key: out.append((path + '/' + k, v))
            out += find_key(v, key, path + '/' + k)
    return out
chk('e3-fuzzy-general-method', 'abstract.tex:6', 'general fuzzy step verified by blocks + sampled composition', 'blocks_certified_composition_sampled', fs['verification'].get('method') or fs.get('extra', {}).get('method') or [v for p, v in find_key(fs, 'method')][0], 0, 'results/fuzzy/step.json')
chk('e3-fuzzy-headline-inputs', 'abstract.tex:6', '40 seeded inputs for compressed fuzzy step', 40, [v for p, v in find_key(fh, 'n_inputs')][0], 0, 'results/fuzzy/compressed_step_headline.json')
chk('e3-fuzzy-headline-mode', 'abstract.tex:6', 'layer-wise mode', 'layers', [v for p, v in find_key(fh, 'mode')][0], 0, 'results/fuzzy/compressed_step_headline.json')

# ---- edit 4: replay 19 candidates, 5 seeds + 14 programs -----------------------------
rp = R('results/compress/rishon/replay-204.json')
chk('e4-replay-entries', 'app-details.tex:404', 'replay of 19 candidates', 19, rp.get('entries') if isinstance(rp.get('entries'), int) else len(rp['entries']), 0, 'replay-204.json')
rr = [R(f'results/compress/rishon/round-00{i}.json') for i in range(7)]
cand = [len(r['candidates']) if isinstance(r['candidates'], list) else r['candidates'] for r in rr]
chk('e4-candidates-rounds0-4', 'app-details.tex:404', '5 seeds + 14 programs in rounds 0-4', 19, sum(cand[:5]), 0, 'round-000..004.json candidates', note=f'per round {cand}')
chk('e4-candidates-rounds0-6', 'app-details.tex:412', '19 programs + 5 seeds = 24 candidates', 24, sum(cand), 0, 'round-000..006.json', note=f'per round {cand}')
chk('e4-programs', 'app-details.tex:412', '19 programs in rounds 1-6', 19, sum(cand[1:]), 0, 'round files')
chk('e4-valid', 'app-details.tex:412', '23 valid of 24', 23, sum(r['n_valid'] for r in rr), 0, 'round files n_valid')

# ---- edit 5: fuzzy T-first ----------------------------------------------------------
ub = rob('fuzzy_ub'); a = ub['r13-F3-013']; b = ub['r10-F1-010']
chk('e5-nominalT-diff', 'compress-other.tex:216', 'net -124 T at nominal angles (638 -> 514)', -124, a['laptop_key'][1] - b['laptop_key'][1], 0, 'robust.json laptop_key', note=f"{b['laptop_key']} -> {a['laptop_key']}")
chk('e5-Tbar-diff', 'compress-other.tex:216', '-114.4 in Tbar', -114.4, round(a['t_mean'] - b['t_mean'], 1), 0.05, 'robust.json t_mean', note=f"{b['t_mean']} -> {a['t_mean']}")
chk('e5-extra-CX', 'compress-other.tex:215', '6 extra CX', 6, a['cx'] - b['cx'], 0, 'robust.json cx')
# rotations from the archive entry
for e in ('r13-F3-013', 'r10-F1-010'):
    f = f'compress/archive/fuzzy_ub/entries/{e}.json'
    if os.path.exists(f):
        d = R(f); rows.append(dict(id='e5-arch-' + e, location='', claim='archive entry', source_value='', paper_value='', tolerance=0, source=f, status='INFO', note=json.dumps({k: d.get(k) for k in ('n_rot', 'rotations', 'cx', 't_fixed') if k in d})[:200]))

# ---- edit 6: T_r per circuit ---------------------------------------------------------
tr = {}
def t_row(d):
    t = [x for x in d['metrics']['t_table'] if abs(x['eps'] - 1e-6) < 1e-9][0]
    return t['t_rot_pygridsynth'] / t['n_rot']
for name, f in [('twelve step', 'results/twelve/step.json'), ('spinnet step', 'results/spinnet/step.json'), ('lsh step', 'results/lsh/step.json'),
                ('rishon unit step', 'results/rishon/step.json'), ('rishon 3-layer', 'results/rishon/step3.json'), ('fuzzy step', 'results/fuzzy/step.json')] + \
               [('fuzzy ' + x, f'results/fuzzy/{x}.json') for x in ['UE', 'UK', 'UB']] + [('rishon ' + x, f'results/rishon/{x}.json') for x in ['UE', 'UB', 'UD']] + \
               [('twelve UE', 'results/twelve/UE.json'), ('spinnet UE', 'results/spinnet/UE.json'), ('lsh UE', 'results/lsh/UE.json')]:
    if os.path.exists(f):
        d = R(f)
        if 'metrics' in d and d['metrics'].get('t_table'): tr[name] = t_row(d)
# fuzzy outer row: totals
d = R('results/fuzzy/outer_row.json'); rows.append(dict(id='e6-outerrow', location='', claim='fuzzy outer row keys', source_value=str(d['totals'])[:200], paper_value='', tolerance=0, source='results/fuzzy/outer_row.json', status='INFO', note=''))
# compressed headlines (T nominal, T_fixed, N_rot) as printed in tab:headline (checked elsewhere against robust.json / summary.json)
for name, (T, Tf, n) in {'twelve headline': (912, 104, 13), 'spinnet headline': (1086, 16, 17), 'lsh headline': (1396, 24, 22), 'rishon headline': (832, 196, 10),
                          'fuzzy_ub headline': (638, 72, 9), 'fuzzy_link headline': (644, 0, 10), 'fuzzy_ub T-first (514, 80, 7)': (514, 80, 7)}.items():
    tr[name] = (T - Tf) / n
bad = {k: round(v, 2) for k, v in tr.items() if not (61.95 <= v <= 66.05)}
rows.append(dict(id='e6-Tr-range', location='intro-model-methods-part2.tex:150', claim='mean T_r per circuit between 62 and 66', source_value=f'{min(tr.values()):.2f}..{max(tr.values()):.2f}', paper_value='62..66', tolerance=0, source='results/*/step.json, results/{fuzzy,rishon,twelve,spinnet,lsh}/U*.json t_table (t_rot_pygridsynth/n_rot at 1e-6); headlines (T-Tfixed)/Nrot', status='FAIL' if bad else 'PASS', note='outside: ' + json.dumps(bad) + ' | all: ' + json.dumps({k: round(v, 2) for k, v in tr.items()})))

# ---- ranked counts -------------------------------------------------------------------
for enc, nr, nv in [('twelve', 21, 22), ('spinnet', 23, 23), ('lsh', 28, 29), ('rishon', 23, 23), ('fuzzy_ub', 41, 41), ('fuzzy_link', 4, 4)]:
    chk('rank-' + enc, 'results-b.tex:122, tab:tradeoff', f'ranked {nr} of valid {nv}', (nr, nv), (len(rob(enc)), summ(enc)['n_valid']), 0, f'robust.json entries; summary.json n_valid')
# pareto fronts
def pareto(enc):
    pts = {}
    for k, e in rob(enc).items():
        pts.setdefault((e['cx'], e['t_mean']), []).append(k)
    P = sorted(pts); front = []
    best = 1e99
    for cx, t in P:
        if t < best - 1e-9: front.append((cx, t)); best = t
    return front
paper_pf = {'spinnet': '(31, 1092.0), (32, 847.4), (34, 665.6), (42, 609.1), (44, 553.1), (46, 486.7)',
            'lsh': '(68, 1417.4), (70, 1354.3), (71, 1116.0), (72, 879.4), (74, 697.6), (82, 641.1), (84, 585.1)'}
for enc, s in paper_pf.items():
    got = pareto(enc); want = [(int(a), float(b)) for a, b in re.findall(r'\((\d+), ([\d.]+)\)', s)]
    chk('pareto-' + enc, 'results-b.tex tab:tradeoff', 'Pareto front', want, [(c, round(t, 1)) for c, t in got], 0, 'robust.json (CX, t_mean)')

# ---- fuzzy: 96 of 227, loops: rounds ----------------------------------------------------
chk('fz-96-of-227', 'results-b.tex Cost model', '96 of the 227 CX = 8 x 12', (96, 227), (8 * 12, 131 + 8 * 12), 0, 'Report 11 Table 1c; 131 + 96')
chk('fz-227', 'results-b.tex', '227 = compressed full step CX', 227, [v for p, v in find_key(fh, 'cx')][0] if [v for p, v in find_key(fh, 'cx')] else None, 0, 'compressed_step_headline.json')

# ---- tab:loops and tab:loops-rounds against the round files ---------------------------
al = tex['app-loopstats.tex']
rows_txt = re.findall(r'^(\d+(?:--\d+)?) & (.*?)\\\\\s*$', al, flags=re.M)
cols = ['twelve', 'spinnet', 'lsh', 'rishon', 'fuzzy_ub', 'fuzzy_link']
parsed = {}
for rd, body in rows_txt:
    cells = [c.strip() for c in body.split('&')]
    if len(cells) != 6: continue
    parsed[rd] = cells
def tup(c):
    m = re.search(r'\(([\d,]+)\)', c)
    return tuple(int(x) for x in m.group(1).split(',')) if m else None
last = {}
for rd, cells in parsed.items():
    rngs = rd.split('--'); r0, r1 = int(rngs[0]), int(rngs[-1])
    for r in range(r0, r1 + 1):
        for enc, c in zip(cols, cells):
            f = f'results/compress/{enc}/round-{r:03d}.json'
            if c.startswith('--') or not os.path.exists(f): continue
            bk = tuple(R(f)['best_key'])
            if c.startswith('='):
                want = last.get(enc); ok = (want is not None and bk[:2] == want[:2])
                chk(f'lr-{enc}-{r}', 'app-loopstats.tex tab:loops-rounds', '"=" : key unchanged from previous round', want[:2] if want else None, bk[:2], 0, f, note='')
            else:
                t = tup(c); n = len(t)
                chk(f'lr-{enc}-{r}', 'app-loopstats.tex tab:loops-rounds', f'best key {t}', t, bk[:n], 0, f)
                last[enc] = t
# tab:loops
loops = {'twelve': (17, 22, 22, 6), 'spinnet': (16, 23, 23, 6), 'rishon': (19, 24, 23, 7), 'lsh': (19, 29, 29, 7), 'fuzzy_ub': (None, 42, 41, 14), 'fuzzy_link': (None, 5, 4, 3)}
for enc, (p, c, v, nr) in loops.items():
    s = summ(enc)
    chk('loops-' + enc, 'app-loopstats.tex tab:loops', 'candidates/valid/rounds', (c, v, nr), (s['n_candidates'], s['n_valid'], s['n_rounds']), 0, f'results/compress/{enc}/summary.json')
for enc, rrange in [('twelve', 6), ('spinnet', 6), ('lsh', 7), ('rishon', 7), ('fuzzy_ub', 14), ('fuzzy_link', 3)]:
    n = len(glob.glob(f'results/compress/{enc}/round-0*.json'))
    chk('rounds-files-' + enc, 'app-loopstats.tex', 'number of round files = rounds incl. seed round', rrange, n, 0, f'results/compress/{enc}/round-0*.json')
# programs per round
prog = {}
for enc in ['twelve', 'spinnet', 'lsh', 'rishon']:
    cs = []
    for f in sorted(glob.glob(f'results/compress/{enc}/round-0*.json')):
        d = R(f); cs.append(len(d['candidates']) if isinstance(d['candidates'], list) else d['candidates'])
    prog[enc] = cs
for enc, p in [('twelve', 17), ('spinnet', 16), ('lsh', 19), ('rishon', 19)]:
    chk('prog-' + enc, 'app-loopstats.tex tab:loops', f'{p} programs = candidates - seeds', p, sum(prog[enc][1:]), 0, 'round files (round 0 = seeds)', note=str(prog[enc]))

# ---- software versions -------------------------------------------------------------------
gv = R('results/crosscheck/gate-table.json')['provenance']
vs = gv.get('versions', {})
chk('ver-python', 'appendices-a.tex:80', 'Python 3.12.16', '3.12.16', str(vs.get('python') or gv.get('python')), 0, 'gate-table.json provenance.versions')
for k, v in [('numpy', '2.5.4'), ('scipy', '1.18.1'), ('qiskit', '2.5.2'), ('qiskit-aer', '0.17.2'), ('pygridsynth', '1.2.0')]:
    got = vs.get(k) or vs.get(k.replace('-', '_'))
    chk('ver-' + k, 'appendices-a.tex:80', f'{k} {v}', v, str(got), 0, 'gate-table.json provenance.versions')
rows.append(dict(id='ver-all', location='', claim='versions dict', source_value=json.dumps(vs), paper_value='', tolerance=0, source='gate-table.json', status='INFO', note=''))

# ---- provenance of the compression loops (edit 7) -----------------------------------------
plat = {}
for f in sorted(glob.glob('results/compress/**/*.json', recursive=True)):
    try: d = R(f)
    except Exception: continue
    p = d.get('provenance') if isinstance(d, dict) else None
    if p: plat.setdefault((p.get('platform', '')[:22], p.get('cpu_count')), []).append(f.replace('results/compress/', ''))
nonw = {k: v for k, v in plat.items() if 'omarchy' not in k[0]}
rows.append(dict(id='e7-loop-platforms', location='appendices-a.tex:66', claim='"all compression loops ran on one workstation, 20 cores"', source_value=f'{len(nonw)} other (platform, cores) pairs in results/compress provenance', paper_value='one', tolerance=0, source='provenance of results/compress/**/*.json', status='FAIL' if nonw else 'PASS', note=json.dumps({str(k): v[:3] + ['...%d files' % len(v)] for k, v in nonw.items()})))

json.dump(rows, open('results/tester/453/check_table.json', 'w'), indent=1, default=str)
npass = sum(r['status'] == 'PASS' for r in rows); nfail = sum(r['status'] == 'FAIL' for r in rows)
print('rows', len(rows), 'PASS', npass, 'FAIL', nfail, 'INFO', len(rows) - npass - nfail)
for r in rows:
    if r['status'] in ('FAIL', 'INFO'): print(r['status'], r['id'], '|', r['claim'], '|', r['source_value'], '|', r['paper_value'], '|', r['note'][:260])
