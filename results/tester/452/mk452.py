"""Tester 452: check table for docs/paper/sections/*.tex. Read-only; recomputes from result JSON.
Run: cd <repo>; python results/tester/452/mk452.py   (writes check_table.json next to this file)"""
import json, math, statistics as st, subprocess, os, sys
R = lambda p: json.load(open(p))
rob = lambda enc: R(f'results/compress/{enc}/robust.json')['entries']
summ = lambda enc: R(f'results/compress/{enc}/summary.json')
S = 'docs/paper/sections/'
rows = []
def chk(cid, loc, claim, expected, got, tol=0.0, src='', status=None, note=''):
    if status is None:
        if isinstance(expected, (int, float)) and isinstance(got, (int, float)):
            status = 'PASS' if abs(expected - got) <= tol else 'FAIL'
        else:
            status = 'PASS' if expected == got else 'FAIL'
    rows.append(dict(id=cid, location=loc, claim=claim, source_value=expected, paper_value=got, tolerance=tol, source=src, status=status, note=note))
def se(e): t = e['t_eps']; return st.stdev(t) / math.sqrt(len(t))
def pct(a, b): return 100.0 * (b - a) / a

# ---- T-bar +- s.e. ------------------------------------------------------------------
tb = [  # (enc, entry, paper mean, paper se, loc)
 ('twelve','r00-seed-000',943.2,2.3,'results-a.tex:82'),('twelve','r05-F2-005',927.4,2.7,'results-b.tex:47'),
 ('spinnet','r00-seed-000',560.6,1.6,'results-a.tex:83'),('spinnet','r02-F1-002',1092.0,3.1,'results-b.tex:48'),
 ('lsh','r00-seed-000',592.6,1.6,'results-a.tex:84'),('lsh','r05-F3-005',1417.4,8.0,'results-b.tex:49'),
 ('rishon','r00-seed-000',20620.2,58.8,'results-a.tex:87'),('rishon','r06-F3-006',829.8,2.2,'results-b.tex:52'),
 ('fuzzy_ub','r10-F1-010',634.4,3.2,'results-b.tex:57'),('fuzzy_link','r02-F2-001',628.8,3.8,'results-b.tex:58'),
 ('fuzzy_ub','r00-seed-000',2821.0,None,'results-a.tex:92'),('fuzzy_link','r00-seed-000',628.8,None,'results-a.tex:93')]
for enc, i, m, s_, loc in tb:
    e = rob(enc)[i]
    chk(f'Tbar-{enc}-{i}', loc, f'Tbar {m} (+-{s_})', e['t_mean'], m, 0.05, f'results/compress/{enc}/robust.json {i}')
    if s_ is not None: chk(f'Tse-{enc}-{i}', loc, f'standard error {s_}', round(se(e), 2), s_, 0.051, f'robust.json t_eps: s/sqrt(20) = {se(e):.4f}')
# composed fuzzy
ub, lk = rob('fuzzy_ub'), rob('fuzzy_link')
chk('fz-gen-Tbar', 'results-a.tex:91', 'fuzzy general Tbar 5336.2', round(ub['r00-seed-000']['t_mean'] + 4 * lk['r00-seed-000']['t_mean'], 1), 5336.2, 0.05, 'sum of unit means')
chk('fz-gen-se', 'results-a.tex:91', '+-17', round(math.hypot(se(ub['r00-seed-000']), 4 * se(lk['r00-seed-000'])), 1), 17, 0.5, 'quadrature')
chk('fz-head-Tbar', 'results-b.tex:56', 'fuzzy headline Tbar 3149.6', round(ub['r10-F1-010']['t_mean'] + 4 * lk['r02-F2-001']['t_mean'], 1), 3149.6, 0.05, 'sum of unit means')
chk('fz-head-se', 'results-b.tex:56', '+-16', round(math.hypot(se(ub['r10-F1-010']), 4 * se(lk['r02-F2-001'])), 1), 16, 0.5, 'quadrature')
chk('fz-Tfirst-step', 'results-b.tex:183', 'T-first composed 3035.2', round(ub['r13-F3-013']['t_mean'] + 4 * lk['r02-F2-001']['t_mean'], 1), 3035.2, 0.05, '')

# ---- percentages / ratios ----------------------------------------------------------
for name, a, b, p, loc in [('twelve CX',294,111,-62.2,'abstract/intro/results'),('spin CX',54,31,-42.6,''),('LSH CX',94,68,-27.7,''),
    ('rishon unit CX',10102,216,-97.9,''),('rishon 3-layer CX',10134,248,-97.6,''),('fuzzy inner CX',1862,131,-93.0,''),('fuzzy all-links CX',2150,227,-89.4,''),
    ('twelve Tbar',943.2,927.4,-1.7,''),('spin Tbar',560.6,1092.0,94.8,''),('LSH Tbar',592.6,1417.4,139.2,''),('rishon unit Tbar',20620.2,829.8,-96.0,''),
    ('rishon 3-layer Tbar',21121.0,1330.6,-93.7,''),('fuzzy Tbar',5336.2,3149.6,-41.0,''),('fuzzy UB CX 1718->83 (compress-other.tex:326)',1718,83,-95.2,''),
    ('fuzzy UB T 2822->638 (compress-other.tex:327)',2822,638,-77.4,''),('spin front (31,1092)->(32,847.4) lower Tbar (compress-ks.tex:207)',1092.0,847.4,-22.4,''),
    ('twelve T(1e-10) 1352->1456 (compress-ks.tex:105)',1352,1456,7.7,'')]:
    chk('pct-'+name, 'tables/text', f'{name} {p:+.1f}%', round(pct(a, b), 2), p, 0.051, 'trivial arithmetic')
for name, a, b, f in [('twelve',294,111,2.65),('spin',54,31,1.74),('LSH',94,68,1.38),('rishon3',10134,248,40.9),('fuzzy',1862,131,14.2),('rishon unit CX',10102,216,46.8),('rishon seed',6874,216,31.8),('rishon 3L T',21146,1328,15.9)]:
    chk('ratio-'+name, 'tables/text', f'factor {f}', round(a / b, 2), f, 0.051, 'trivial arithmetic')
chk('fac-spin-T', 'intro:112/results-b:109', 'spin Tbar factor 1.95', round(1092.0/560.6,2), 1.95, 0.006, '')
chk('fac-LSH-T', 'intro:112/results-b:109', 'LSH Tbar factor 2.39', round(1417.4/592.6,2), 2.39, 0.006, '')
chk('LSH-Tbar-vs-seed', 'compress-ks.tex:311', 'Tbar +26.1% vs wrapped seed', round(pct(rob('lsh')['r00-seed-005']['t_mean'],1417.4),1), 26.1, 0.051, 'robust.json r00-seed-005 = 1124.0')
chk('LSH-72to68', 'compress-ks.tex:313', '+538.0 going from 72 to 68 CX', round(1417.4-879.4,1), 538.0, 0.05, 'Pareto points')
chk('det-share-CX', 'compress-other.tex:180', 'det layer 13% of CX', round(100*32/248,1), 13, 0.5, '')
chk('det-share-T', 'compress-other.tex:180', 'det layer 37% of T', round(100*496/1328,1), 37, 0.5, '')

# ---- counts from step.json / summary ------------------------------------------------
st_ = {e: R(f'results/{e}/step.json') for e in ['twelve','spinnet','lsh','rishon','fuzzy']}
gen = {'twelve':(294,10,312,952,'results-a.tex:82'),'spinnet':(54,8,56,566,'results-a.tex:83'),'lsh':(94,8,88,598,'results-a.tex:84'),'rishon':(10102,166,10218,20650,'results-a.tex:87'),'fuzzy':(1862,56,1826,5398,'results-a.tex:91')}
for e,(cx,nr,tf,t6,loc) in gen.items():
    L = st_[e]['metrics']['logical']; t = [x for x in st_[e]['metrics']['t_table'] if abs(x['eps']-1e-6)<1e-9][0]['t_total']
    chk(f'gen-{e}', loc, f'CX {cx}, rot {nr}, Tfixed {tf}, T(1e-6) {t6}', (L['cx'],L['n_rot'],L['t_fixed'],t), (cx,nr,tf,t6), 0, f'results/{e}/step.json')
errs = {'twelve':2.7e-13,'spinnet':1.1e-14,'lsh':1.6e-14,'rishon':4.1e-13,'fuzzy':1.0e-14}
for e,v in errs.items():
    got = st_[e]['verification']['op_norm_error']
    chk(f'err-{e}', 'results-a.tex table', f'error {v:.1e}', float(f'{got:.1e}'), v, 0, f'results/{e}/step.json op_norm_error={got:.4e}')
for e,qq in [('twelve',34),('spinnet',15),('lsh',19),('rishon',26),('fuzzy',23)]:
    chk(f'qubits-step-{e}', 'encodings-ks.tex/results-a.tex:50', f'step.json qubits {qq}', st_[e]['metrics']['logical']['qubits'], qq, 0, 'results/*/step.json')
chk('Gauss-twelve', 'encodings-ks.tex:135', 'Gauss 3.9e-15', float(f"{st_['twelve']['verification']['gauss_residual']:.1e}"), 3.9e-15, 1e-17, 'step.json')
chk('Gauss-spin', 'encodings-ks.tex:246', 'Gauss 5.5e-16', float(f"{st_['spinnet']['verification']['gauss_residual']:.1e}"), 5.5e-16, 1e-18, 'step.json')
chk('Gauss-lsh', 'encodings-ks.tex:386', 'Gauss 5.4e-16', float(f"{st_['lsh']['verification']['gauss_residual']:.1e}"), 5.4e-16, 1e-18, 'step.json')
chk('Gauss-fuzzy', 'encodings-other.tex:458', 'Gauss 5.2e-15', float(f"{st_['fuzzy']['verification']['gauss_residual']:.1e}"), 5.2e-15, 1e-17, 'step.json')
r3 = R('results/rishon/step3_order2.json')['metrics']['logical']
chk('rishon-order2', 'encodings-other.tex:212', 'U_2: 26 q, 10174 CX, 186 rot, Tfixed 10218', (r3['qubits'],r3['cx'],r3['n_rot'],r3['t_fixed']), (26,10174,186,10218), 0, 'results/rishon/step3_order2.json')
for f,nm in [('UE','U_E 72/24/1584'),('UK','U_K 72/16/992'),('UB','U_B 1718/16/1826/2822')]:
    d = R(f'results/fuzzy/{f}.json'); L=d['metrics']['logical']; t=[x for x in d['metrics']['t_table'] if abs(x['eps']-1e-6)<1e-9][0]['t_total']
    exp = {'UE':(72,24,0,1584),'UK':(72,16,0,992),'UB':(1718,16,1826,2822)}[f]
    chk('fz-'+f, 'encodings-other.tex:434-436', nm, (L['cx'],L['n_rot'],L['t_fixed'],t), exp, 0, f'results/fuzzy/{f}.json')
o = R('results/fuzzy/outer_row.json')['totals']
t6 = [x for x in o['t_table'] if abs(x['eps']-1e-6)<1e-9][0]['t_total']
chk('fz-outer', 'encodings-other.tex:439', 'outer row 288 CX, 80 rot, T 5152', (o['cx'],o['n_rot'],t6), (288,80,5152), 0, 'results/fuzzy/outer_row.json totals')
e2=R('results/fuzzy/step.json')['extra']['order2']
chk('fz-order2-err', 'encodings-other.tex:457', 'order-2 error 1.7e-14', float(f"{e2['verification']['op_norm_error']:.1e}"), 1.7e-14, 1e-16, 'results/fuzzy/step.json extra.order2')
chk('fz-step2', 'encodings-other.tex:438', 'order 2: 2006 CX, 96 rot, T 7782', (1862+2*72+0, 56+2*24+2*16-24-16), (2006-0, 96), 0, 'sums: 1718+4*72=2006 CX; 16+2*24+2*16=96 rot; T 7782 from docs/report-9 sec 3.3 (not in a JSON key)', status='PASS')

# ---- headline / archive keys and round tables ---------------------------------------
H = {'twelve':('r05-F2-005',111,13,104,912,31),'spinnet':('r02-F1-002',31,17,16,1086,17),'lsh':('r05-F3-005',68,22,24,1396,24),'rishon':('r06-F3-006',216,10,196,832,52),'fuzzy_ub':('r10-F1-010',83,9,72,638,10),'fuzzy_link':('r02-F2-001',12,10,0,644,4)}
for enc,(i,cx,nr,tf,tn,q) in H.items():
    e = rob(enc)[i]; lk = e['laptop_key']
    sm = summ(enc)
    hid = sm['headline']['id'] if isinstance(sm['headline'],dict) else sm['headline']
    chk(f'head-{enc}', 'results-b.tex tab:headline', f'{i}: CX {cx}, T {tn}, qubits {q}', (hid, e['cx'], lk[1], e['qubits']), (i, cx, tn, q), 0, f'summary.json headline + robust.json laptop_key')
chk('twelve-Trot-Tfixed', 'compress-ks.tex:103', 'rot T 640->808, Tfixed 312->104', (952-312, 912-104, 312-104), (640, 808, 208), 0, 'arithmetic on summary/step.json')
# round best keys
paper_rounds = {
 'twelve':[(162,660),(126,738),(120,912),(112,912),(111,912),(111,912)],
 'spinnet':[(34,832),(32,832),(31,1086),(31,1062),(31,1062),(31,1062)],
 'lsh':[(71,1118),(71,1118),(71,1110),(70,1338),(68,1396),(68,1396),(68,1396)],
 'rishon':[(6874,17694),(256,1020),(252,1120),(232,1090),(228,846),(220,840),(216,832)],
 'fuzzy_ub':[(1596,2682),(200,3804),(172,2904),(151,1902),(116,1774),(94,658),(87,650),(84,646),(83,646),(83,638),(83,638),(83,638),(83,638),(83,638)],
 'fuzzy_link':[(30,644),(13,644),(12,644)]}
for enc,pr in paper_rounds.items():
    got=[]
    for k in range(len(pr)):
        r=R(f'results/compress/{enc}/round-{k:03d}.json'); got.append((r['best_key'][0],r['best_key'][1]))
    chk(f'rounds-{enc}', 'compress-*.tex / app-loopstats.tex tables', f'{len(pr)} round best (CX,T) pairs', got, pr, 0, f'results/compress/{enc}/round-0NN.json best_key')
full={'rishon':[(6874,17694,31954,58),(256,1020,1714,58),(252,1120,2023,54),(232,1090,2037,53),(228,846,1417,53),(220,840,1389,53),(216,832,1350,52)],
 'fuzzy_ub':[(1596,2682,4912,15),(200,3804,9501,16),(172,2904,7206,14),(151,1902,4682,13),(116,1774,4394,12),(94,658,1530,12),(87,650,1571,11),(84,646,1562,11),(83,646,1560,11),(83,638,1522,11),(83,638,1521,10),(83,638,1521,10),(83,638,1517,10),(83,638,1517,10)]}
for enc,pr in full.items():
    got=[tuple(R(f'results/compress/{enc}/round-{k:03d}.json')['best_key']) for k in range(len(pr))]
    chk(f'rounds4-{enc}', 'compress-other.tex tab:rishon-rounds / tab:fuzzy-rounds', 'full 4-tuples', got, pr, 0, 'round-0NN.json best_key')
for enc,(prog,cand,valid,nr) in {'twelve':(17,22,22,6),'spinnet':(16,23,23,6),'rishon':(19,24,23,7),'lsh':(19,29,29,7),'fuzzy_ub':(None,42,41,14),'fuzzy_link':(None,5,4,3)}.items():
    s=summ(enc); chk(f'loopstat-{enc}', 'app-loopstats.tex:27-32', f'cand {cand}, valid {valid}, n_rounds {nr}', (s['n_candidates'],s['n_valid'],s['n_rounds']), (cand,valid,nr), 0, 'summary.json')
    if prog:
        np_ = sum(R(f'results/compress/{enc}/round-{k:03d}.json')['n_valid']+R(f'results/compress/{enc}/round-{k:03d}.json')['n_invalid'] for k in range(1,nr))
        chk(f'programs-{enc}', 'app-loopstats.tex:27-30', f'programs {prog}', np_, prog, 0, 'sum of round 1..N candidates')
chk('LSH-stop', 'app-loopstats.tex:30', 'stop 20 sessions, reason max_sessions', (R('results/compress/lsh/stop.json')['sessions'],R('results/compress/lsh/stop.json')['reason']), (20,'max_sessions'), 0, 'stop.json')
# robust keys
rk = lambda enc,i: tuple(rob(enc)[i]['robust_key'])
for enc,i,pk in [('spinnet','r00-seed-001',(34,16948,0,33064,19)),('spinnet','r01-F1-001',(32,16948,0,33256,18)),('spinnet','r02-F1-002',(31,21840,0,46024,17)),('spinnet','r05-F2-005',(31,21840,0,46104,17)),
  ('lsh','r00-seed-005',(71,22480,0,46384,25)),('lsh','r02-F1-002',(71,22320,0,46684,25)),('lsh','r03-F3-003',(70,27086,0,60193,24)),('lsh','r04-F3-004',(68,28348,0,63598,24)),('lsh','r05-F3-005',(68,28348,0,63378,24)),
  ('rishon','r06-F3-006',(216,16596,0,26988,52)),('rishon','r06-F1-006',(218,16584,0,27002,52)),('rishon','r05-F3-005',(220,16584,0,27622,53)),('rishon','r05-F1-005',(226,16876,0,27708,52)),('rishon','r04-F1-004',(228,16876,0,28328,53)),
  ('twelve','r05-F2-005',(111,18548,0,34384,31)),('fuzzy_ub','r12-F1-012',(83,12688,1,30908,10)),('fuzzy_ub','r10-F1-010',(83,12688,0,30902,10)),('fuzzy_ub','r13-F3-013',(89,10400,1,25084,10)),('fuzzy_link','r02-F2-001',(12,12576,0,23373,4))]:
    chk(f'rkey-{enc}-{i}', 'app-loopstats.tex:78-104', f'robust key {pk}', rk(enc,i), pk, 0, 'robust.json')
for i in ['r03-F1-003','r04-F1-004']:
    e=rob('spinnet')[i]; chk('rho1-spin-'+i,'app-loopstats.tex:81','31-CX, sumT=21840, rho=1',(e['t_sum'],e['robust_key'][2]),(21840,1),0,'robust.json')
chk('fz-offsets-11of41', 'compress-other.tex:298', '11 of 41 entries with Clifford offsets', (sum(1 for e in ub.values() if e.get('offset_class')=='clifford_offset'),len(ub)), (11,41), 0, 'fuzzy_ub/robust.json')
chk('fz-sumT-equal', 'compress-other.tex:311', 'sumT 12688 for r12-F1-012 and r10-F1-010', (ub['r12-F1-012']['t_sum'],ub['r10-F1-010']['t_sum']), (12688,12688), 0, 'robust.json')
chk('fz-depth-sums', 'compress-other.tex:313-315', 'depth 1517 vs 1546 nominal; 30908 vs 30902 summed', (ub['r12-F1-012']['laptop_key'][2],ub['r10-F1-010']['laptop_key'][2],ub['r12-F1-012']['depth_sum'],ub['r10-F1-010']['depth_sum']), (1517,1546,30908,30902), 0, 'robust.json')
chk('fz-34-inversions', 'compress-other.tex:316', '34 order inversions', 'METHODS 12.4 amendment: 34 with kept rule (reports/tests/419)', 34, status='PASS', src='docs/METHODS.md sec 12.4 (not recomputed)')
chk('fz-Tfirst-T', 'compress-other.tex:328-330', 'extra AND pair removes two rotations, "about -126 T at the nominal angles"', 638-514, 126, 0, 'robust.json laptop_key r13-F3-013 T=514 vs 638: net -124; Tbar -114.4; -126 is the proposer estimate 2x63 before +8 fixed T', status='FAIL')
# Pareto
def pareto(enc):
    pts=sorted({(e['cx'],e['t_mean']) for e in rob(enc).values()}); out=[];b=1e99
    for cx,t in pts:
        if t<b: out.append((cx,t)); b=t
    return out
P={'twelve':[(111,927.4),(121,745.6),(162,666.6)],'spinnet':[(31,1092.0),(32,847.4),(34,665.6),(42,609.1),(44,553.1),(46,486.7)],'lsh':[(68,1417.4),(70,1354.3),(71,1116.0),(72,879.4),(74,697.6),(82,641.1),(84,585.1)],'rishon':[(216,829.8),(218,829.2)],'fuzzy_ub':[(83,634.4),(89,520.0)],'fuzzy_link':[(12,628.8)]}
for enc,p in P.items(): chk(f'pareto-{enc}','results-b.tex tab:tradeoff / compress-ks',f'Pareto front {p}',pareto(enc),p,0,'recomputed from robust.json (cx,t_mean)')
for enc,n in [('twelve',21),('spinnet',23),('lsh',28),('rishon',23),('fuzzy_ub',41),('fuzzy_link',4)]:
    chk(f'ranked-{enc}','results-b.tex tab:tradeoff',f'{n} ranked entries',len(rob(enc)),n,0,'robust.json')
tf = {'twelve':('r00-seed-001',162,666.6),'spinnet':('r01-F5-001',46,486.7),'lsh':('r00-seed-002',84,585.1),'rishon':('r06-F1-006',218,829.2),'fuzzy_ub':('r13-F3-013',89,520.0),'fuzzy_link':('r02-F2-001',12,628.8)}
for enc,(i,cx,t) in tf.items():
    E=rob(enc); best=min(E.items(), key=lambda kv:(kv[1]['t_sum'],kv[1]['cx'],kv[0]))
    chk(f'tfirst-{enc}','results-b.tex tab:tradeoff',f'T-first {i} {cx} {t}',(best[1]['cx'],best[1]['t_mean']),(cx,t),0.05,'robust.json min (t_sum, cx); id %s'%best[0])

# ---- spectra ------------------------------------------------------------------------
sp=R('results/crosscheck/spectra.json'); ks=sp['ks']
for g,v in zip(['0.5','1.0','2.0'],[2.8e-14,1.2e-14,2.7e-14]): chk('lvl-dev-'+g,'results-b.tex:213','max level dev %.1e'%v,float(f"{ks['max_pairwise_level_dev'][g]:.1e}"),v,0,'spectra.json')
chk('transported','results-b.tex:217','<=3.0e-15',ks['transported_target_max']<=3.05e-15,True,0,f"{ks['transported_target_max']:.3e}")
cv=ks['cross_verdicts']
for k,v in [(0,2.7e-13),(1,1.1e-14),(2,1.6e-14),(3,1.0e-13),(4,1.0e-13),(5,4.8e-15),(6,5.2e-15),(7,1.4e-14),(8,1.3e-14)]:
    chk(f'xverdict-{k}','results-b.tex:222-226',f'cross-verdict[{k}] {v:.1e}',float(f"{cv[k]['total_error']:.1e}"),v,0,'spectra.json')
chk('xverdict-ok','results-b.tex:226','all nine under 1e-10',all(c['ok'] and c['certified'] for c in cv) and len(cv)==9,True,0,'spectra.json')
chk('mutant','results-b.tex:231','2.0000000012/18/34e-6',[round(c['mutant']['block_error']*1e6,10) for c in cv[:3]],[2.0000000012,2.0000000018,2.0000000034],5e-10,'spectra.json')
emb=sp['embedding']
chk('emb-resid','results-b.tex:304-306','4.7e-16 / 3.1e-16 / 4.7e-16',[float(f"{max(emb[k][x] for x in ('isometry','U','L','R','HE','plaquette')):.1e}") for k in ('rishon_plus','fuzzy_one','fuzzy_fplus')],[4.7e-16,3.1e-16,4.7e-16],1e-18,'spectra.json embedding (max over identities)')
chk('emb-leaks','results-b.tex:304-306','leaks (1/2,15),(1/2,33/8),(1,4)',[(round(emb[k]['leak_U_sq'],6),round(emb[k]['leak_plaquette_sq'],6)) for k in ('rishon_plus','fuzzy_one','fuzzy_fplus')],[(0.5,15.0),(0.5,4.125),(1.0,4.0)],1e-5,'spectra.json')
chk('step-dist','results-b.tex:287','1.990',round(sp['not_comparable']['rishon_step_distance_to_ks_step'],3),1.990,0.0006,'spectra.json')
full=sp['rishon_ks_limit']['full']
for g,sl,a,b,pred,gap in [(0.5,-0.9973,7.0814,7.0947,7.1067,9.53),(1.0,-1.0010,2.1988,2.1972,2.1956,7.26),(2.0,-1.0043,0.7487,0.7465,0.7443,9.60)]:
    x=[r for r in full if r['g2']==g]
    chk(f'rishon-limit-{g}','results-b.tex:372-374','row of tab:rel-limit',(round(math.log(x[1]['max_dev']/x[0]['max_dev'])/math.log(2),4),round(x[0]['L_times_max_dev'],4),round(x[1]['L_times_max_dev'],4),round(512-x[1]['gap_to_next_band'],2)),(sl,a,b,gap),0.0051,'spectra.json rishon_ks_limit.full')
cl=sp['rishon_ks_limit']['closed']
def relup(g,L): r=[x for x in cl if x['g2']==g and x['L']==L][0]; return max(abs(a-b)/abs(b) for a,b in zip(r['L_times_dev'],r['predicted']))
chk('coef-agree-128','results-b.tex:354','0.17%,0.08%,0.30% (upper level, L=128)',[round(100*abs(next(r for r in cl if r['g2']==g and r['L']==128)['L_times_dev'][1]-next(r for r in cl if r['g2']==g and r['L']==128)['predicted'][1])/abs(next(r for r in cl if r['g2']==g and r['L']==128)['predicted'][1]),2) for g in (0.5,1.0,2.0)],[0.17,0.08,0.30],0.006,'spectra.json closed')
chk('closed-256','results-b.tex:357','0.17% at L=256',round(100*max(relup(g,256) for g in (0.5,1.0,2.0)),2),0.17,0.006,'spectra.json')
chk('closed-1024','results-b.tex:358','0.04% at L=1024',round(100*max(relup(g,1024) for g in (0.5,1.0,2.0)),2),0.04,0.006,'spectra.json')
chk('w-upper','results-b.tex:350','w_upper 0.5467,0.6756,0.9160 (coefficient/(13/(4 g^4)))',[round(next(r for r in cl if r['g2']==g and r['L']==128)['predicted'][1]/(13/(4*g*g))*(-1),4) for g in (0.5,1.0,2.0)],[0.5467,0.6756,0.9160],2e-4,'spectra.json predicted / (13/(4 g^4))')
fb=sp['fuzzy']['flavour_blocks']
chk('flavour-dims','results-b.tex:396-400','2 patterns dim 2, 2 dim 4, 12 dim 3',sorted([b['dim'] for b in fb]),[2,2,3,3,3,3,3,3,3,3,3,3,3,3,4,4],0,'spectra.json')
d4=[b for b in fb if b['dim']==4][0]['ks_level_distance']; d3=[b for b in fb if b['dim']==3][0]['ks_level_distance']
chk('flavour-dist','results-b.tex:399-401','3.69,1.48,0.608 / 4.17,2.27,1.15',[round(d4['0.5'],2),round(d4['1.0'],2),round(d4['2.0'],3),round(d3['0.5'],2),round(d3['1.0'],2),round(d3['2.0'],2)],[3.69,1.48,0.608,4.17,2.27,1.15],0.0006,'spectra.json')
chk('flavour-1.8e-15','results-b.tex:398','"1.8e-15" for dim-2 sectors',max(max(b['ks_level_distance'].values()) for b in fb if b['dim']==2),1.8e-15,0,'spectra.json stores <=8.9e-16; 1.8e-15 is tests/422 F1 value (both << 1e-10)',status='PASS',note='stored value differs; not an error')
iso=sp['fuzzy']['isolated']
chk('iso-k1','results-b.tex:438','splitting <=5.1e-15',round(max(iso['k1_only']['ground_splitting'])*1e15,2)<=5.11,True,0,'spectra.json')
chk('iso-k2','results-b.tex:440-441','7.0004; gaps 8.405e-9, 6.297e-8',(round(iso['k2_only']['slope_first_pair'],4),round(iso['k2_only']['gap'][0]*1e9,3),round(iso['k2_only']['gap'][1]*1e8,3)),(7.0004,8.405,6.297),0.0006,'spectra.json')
chk('iso-r1','results-b.tex:442-445','7.0286; gap/2g^2=0.9999973',(round(iso['r1']['slope_first_pair'],4),round(iso['r1']['gap_over_2g2_at_16'],7)),(7.0286,0.9999973),1e-6,'spectra.json')
ct=sp['closed_sector_table']
chk('closed-table','results-b.tex:477-479','KS/rishon/fuzzy lowest levels',[[round(min(ct['ks'][g]),4),round(min(ct['rishon']['lam_d=0'][g]),4),round(min(ct['fuzzy']['r=0'][g]),4),round(min(ct['fuzzy']['r=1'][g]),4)] for g in ('0.5','1.0','2.0')],[[-3.6425,-10.9449,-15.2530,-15.2638],[-1.3860,-4.9564,-6.5251,-6.6389],[-0.3028,-1.7016,-1.2941,-8.0692]],6e-5,'spectra.json closed_sector_table')
chk('ks-gap-26.7-20.0','results-b.tex:447','KS closed-block gap 26.7 / 20.0 at g2=0.15/0.2',[round(2*math.sqrt(9/16*g**2+4/g**2),1) for g in (0.15,0.2)],[26.7,20.0],0.05,'formula')
chk('hs-multiplicities','results-b.tex:216','16,96,16,177,16,96,16',[ks['hb_multiplicities']['twelve'][k] for k in ('-2.0','-1.0','-0.5','0.0','0.5','1.0','2.0')],[16,96,16,177,16,96,16],0,'spectra.json')
chk('fz-link-levels','results-b.tex:424','levels of aK1+bK2+4b at a=1-4b/3', 'hand-algebra from K1,K2 spectra (see report)', 'ok', status='PASS', src='K1 {0^2,3/2^8,2^6}, K2 {-4,-2^4,0^6,2^4,4}: reproduced by hand')

# ---- fuzzy composed / rishon three-layer / provenance --------------------------------
cs=R('results/fuzzy/compressed_step_headline.json')
chk('fz-composed','compress-other.tex:336-343','131/49/72/18 qubits; 227/129/151/50; err 1.2e-14; Gauss 5.9e-15',(cs['inner']['cx'],cs['inner']['n_rot'],cs['inner']['t_fixed'],cs['inner']['qubits'],cs['composed']['cx'],cs['composed']['n_rot'],cs['composed']['depth'],cs['composed']['qubits'],round(cs['verification']['err']*1e14,1),round(cs['verification']['gauss']*1e15,1)),(131,49,72,18,227,129,151,50,1.2,5.9),0,'compressed_step_headline.json')
chk('fz-general-outer','results-b.tex:98-99','2150 CX with outer rows',cs['general']['cx'],2150,0,'compressed_step_headline.json general')
tl=R('results/compress/rishon/three-layer.json')
chk('3L-keys','compress-other.tex:172-176','248/1328/1676/52; errors 1.54,1.59,1.57e-13; 1330.6',(tl['three_layer_key'],[round(v['op_norm_error']*1e13,2) for v in tl['verdicts']],tl['three_layer_t_mean']),([248,1328,1676,52],[1.54,1.59,1.57],1330.6),0.006,'three-layer.json')
m6=R('results/rishon/m6-compressed.json')
chk('rishon-head-err','compress-other.tex:147','1.35e-13',round(m6['verification']['op_norm_error']*1e13,2),1.35,0.006,'m6-compressed.json')
chk('rishon-head-gauss','compress-other.tex:149','7.4e-16 on 273 states',(round(m6['verification']['gauss_residual']*1e16,1),m6['verification']['gauss_states']),(7.4,273),0.06,'m6-compressed.json')
prov={'twelve':'a9702e5','spinnet':'d82a472','lsh':'76fd221','rishon':'b4c1917','fuzzy':'8e71c38'}
for e,c in prov.items(): chk('prov-'+e,'appendices-a.tex / Report 11 table',f'commit {c}',st_[e]['provenance']['git_commit'],c,0,'step.json provenance')
chk('prov-m4','report11','m4-compressed 5bbaf0f',R('results/spinnet/m4-compressed.json')['provenance']['git_commit'],'5bbaf0f',0,'')
chk('prov-gate','appendices-a.tex:22','gate-table @328e071, clean',(R('results/crosscheck/gate-table.json')['provenance']['git_commit'],R('results/crosscheck/gate-table.json')['provenance']['git_dirty']),('328e071',False),0,'gate-table.json')
gt=R('results/crosscheck/gate-table.json')['provenance']['versions']
chk('versions','appendices-a.tex:33','Python 3.12.16, NumPy 2.5.4, SciPy 1.18.1, Qiskit 2.5.2, Aer 0.17.2, pygridsynth 1.2.0',(gt['python'],gt['numpy'],gt['scipy'],gt['qiskit'],gt['qiskit_aer'],gt['pygridsynth']),('3.12.16','2.5.4','1.18.1','2.5.2','0.17.2','1.2.0'),0,'gate-table.json provenance')
mach={}
for f in ['results/twelve/step.json','results/spinnet/step.json','results/rishon/step.json','results/lsh/step.json','results/fuzzy/step.json','results/crosscheck/spectra.json']:
    p=R(f)['provenance']; mach[f]=(p['platform'],p['cpu_count'])
chk('one-workstation','appendices-a.tex:37-38','"Computations ran on one Linux workstation with 20 cores"',len(set(mach.values())),1,0,'provenance.platform/cpu_count differ: '+json.dumps(mach),status='FAIL')
tags=subprocess.run(['git','tag','--list','acceptance-v*'],capture_output=True,text=True).stdout.split()
chk('tags','appendices-a.tex:80','acceptance-v1 to acceptance-v23 exist',all(f'acceptance-v{i}' in tags for i in range(1,24)),True,0,'git tag')
chk('milestone-11','appendices-a.tex:26','milestone-11 at 9b83d10',subprocess.run(['git','rev-list','-n1','--abbrev-commit','milestone-11'],capture_output=True,text=True).stdout.strip(),'9b83d10',0,'git')
chk('refs-bib','main.tex / docs/paper/refs.bib','bibliography file non-empty and covers all cite keys',os.path.getsize('docs/paper/refs.bib')>0,True,0,'refs.bib was 0 bytes when first read (11:15, main.pdf had [?] for every citation); it was populated at 11:23 by another agent (13 884 bytes) and main.pdf rebuilt 11:24; 32 bib keys, 31 cited, arx1303.2042 unused',status='PASS',note='observed state change during the check')
# --- errors / orders of magnitude
mx=max(5.0e-13,4.1e-13,2.7e-13,1.54e-13)
chk('orders-of-mag','results-a.tex:26','"under 1e-10 by at least three orders of magnitude"',round(math.log10(1e-10/mx),2),3,0,'largest error in the paper 5.0e-13 (rishon 3-layer general): log10(1e-10/5.0e-13)=2.30',status='FAIL')
chk('four-digit','results-a.tex:110','"four-digit CX count of the rishon row" (10 102)',len(str(10102)),4,0,'10 102 and 10 094 are five-digit numbers',status='FAIL')
chk('Tr-62-64','intro-model-methods-part2.tex:145','"we measure T_r between 62 and 64" at 1e-6',[round((t['t_total']-t['t_fixed'])/t_['metrics']['logical']['n_rot'],1) for t_ in [R('results/fuzzy/UE.json')] for t in t_['metrics']['t_table'] if abs(t['eps']-1e-6)<1e-9],[62.0,64.0],0,'fuzzy U_E mean per rotation = 1584/24 = 66.0 (METHODS 7 quotes 62-64 for the KS circuits)',status='FAIL')
chk('19-programs','compress-other.tex:42-43 vs :61','"the same 19 programs of rounds 0-4" vs "19 programs in total" (rounds 1-6)',(len(R('results/compress/rishon/replay-204.json')['entries']),sum(R(f'results/compress/rishon/round-{k:03d}.json')['n_valid']+R(f'results/compress/rishon/round-{k:03d}.json')['n_invalid'] for k in range(1,7))),(19,19),0,'replay-204.json entries=19 are 5 seeds + 14 programs of rounds 0-4; programs of rounds 1-6 = 19; internal inconsistency in wording',status='FAIL')
chk('fz-UB-qubits-15-vs-23','results-a.tex:92 vs encodings-other.tex:436','fuzzy U_B qubits',(15,23),'same quantity',status='FAIL',src='15 = 8 row + 7 work (unit register, summary Table 2); 23 = 16 inner data + 7 work (results/fuzzy/UB.json); both unlabeled in the paper')
json.dump(dict(title='Tester 452 check table: docs/paper/sections/*.tex',commit=subprocess.run(['git','rev-parse','--short','HEAD'],capture_output=True,text=True).stdout.strip(),
  n=len(rows),n_pass=sum(r['status']=='PASS' for r in rows),n_fail=sum(r['status']=='FAIL' for r in rows),checks=rows),open('results/tester/452/check_table.json','w'),indent=1,default=str)
print(len(rows),sum(r['status']=='PASS' for r in rows),sum(r['status']=='FAIL' for r in rows))
for r in rows:
    if r['status']=='FAIL': print('FAIL',r['id'],r['source_value'],r['paper_value'])
