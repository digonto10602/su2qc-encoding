import json,subprocess
commit=subprocess.check_output(['git','rev-parse','--short','HEAD'],text=True).strip()
C=[]  # (chapter, guide_line, claim, source, status)
def add(ch,line,claim,src,st='PASS'): C.append(dict(chapter=ch,guide_line=line,claim=claim,source=src,status=st))
# ---- front matter table (Report 11 Tables 1a-1c, Report 12 s3.1)
for l,c,s in [(74,'twelve CX 294->111; Tbar 943.2+-2.3 -> 927.4+-2.7; err 1.0e-13','R11 T1a/1b; R12 s3.1'),
 (75,'spin network 54->31; 560.6+-1.6 -> 1092.0+-3.1; 5.1e-15','R11; R12'),
 (76,'LSH 94->68; 592.6+-1.6 -> 1417.4+-8.0; 1.4e-14','R11; R12'),
 (77,'rishon UBUE 10102->216; 20620.2+-58.8 -> 829.8+-2.2; 1.35e-13','R11; R12 (R6 s3.7)'),
 (78,'rishon 3-layer 10134->248; 21121.0 -> 1330.6; 1.54e-13','R11; R12'),
 (79,'fuzzy inner 1862->131; 5336.2+-17 -> 3149.6+-16; 1.2e-14 (40 inputs)','R11; R12'),
 (64,'block table 433 / 38 432 / 101 197 218','R11 s3.1')]: add('front',l,c,s)
add('front',9,'main.pdf 31 pages, short.pdf 5 pages','pdfinfo main.pdf/short.pdf')
add('front',9,'short paper reviewed in audits 310/311 and number-checked in tests 452/453','audit 311 s8 l.269; tests 453 header (tested 622a152, short.tex added 40e6037)','FAIL')
add('front',94,'"paper is written and reviewed" (both versions)','audit 311 s8','FAIL')
add('front',56,'goal item 2 "check it exactly on every physical state" without the fuzzy/rishon qualification','audit 310 B1','NOTE')
# ---- master table Ch2 s5.1 (35 numbers per table group)
rows=[('twelve gen',1767,'50(12+16+22),294,10,312,952,943.2+-2.3,2.7e-13'),('spin gen',1768,'23(8+8+7),54,8,56,566,560.6+-1.6,1.1e-14'),
('LSH gen',1769,'31(12+12+7),94,8,88,598,592.6+-1.6,1.6e-14'),('rishon gen',1770,'58(16+32+10),10102,166,10218,20650,20620.2+-58.8,4.1e-13'),
('rishon 3L gen',1771,'58,10134,174,10218,21146,21121.0,5.0e-13'),('fuzzy step gen',1772,'23(16+0+7),1862,56,1826,5398,5336.2+-17,1.0e-14'),
('fuzzy UB gen',1773,'15(8+0+7),1718,16,1826,2822,2821.0,3.8e-14'),('fuzzy link gen',1774,'4,36,10,0,644,628.8,3.4e-15'),
('twelve hl',1780,'r05-F2-005 31(12+16+3),111,13,104,912,927.4+-2.7,1.0e-13'),('spin hl',1781,'r02-F1-002 17(8+8+1),31,17,16,1086,1092.0+-3.1,5.1e-15'),
('LSH hl',1782,'r05-F3-005 24(12+12+0),68,22,24,1396,1417.4+-8.0,1.4e-14'),('rishon hl',1783,'r06-F3-006 52(16+32+4),216,10,196,832,829.8+-2.2,1.35e-13'),
('rishon 3L hl',1784,'52,248,18,196,1328,1330.6,1.54e-13'),('fuzzy step hl',1785,'18(16+0+2),131,49,72,3214,3149.6+-16,1.2e-14'),
('fuzzy UB hl',1786,'r10-F1-010 10,83,9,72,638,634.4+-3.2,5.4e-14'),('fuzzy link hl',1787,'r02-F2-001 4,12,10,0,644,628.8+-3.8,5.5e-15')]
for n,l,c in rows: add('ch2',l,'master table row '+n+': '+c,'R11 T1a/T1b; R12 s3.1; paper tab:general/tab:headline')
for l,c in [(1794,'294->111 x2.65 -62.2%; 943.2->927.4 -1.7%'),(1795,'54->31 x1.74 -42.6%; 560.6->1092.0 +94.8%'),(1796,'94->68 x1.38 -27.7%; 592.6->1417.4 +139.2%'),
 (1797,'10102->216 -97.9%; 20620.2->829.8 -96.0%'),(1798,'10134->248 x40.9 -97.6%; 21121.0->1330.6 -93.7%'),(1799,'1862->131 x14.2 -93.0%; 5336.2->3149.6 -41.0%'),(1800,'2150->227 -89.4%'),(1803,'twelve outer 8 rot, 0 CX, T=512')]:
    add('ch2',l,'Table 1c row: '+c,'R11 T1c; paper tab:compare')
for l,c in [(2014,'twelve T-first r00-seed-001 162, 666.6; Pareto 3 pts'),(2015,'spin T-first r01-F5-001 46,486.7; Pareto 6 pts'),(2016,'LSH T-first r00-seed-002 84,585.1; Pareto 7 pts'),
 (2017,'rishon r06-F1-006 218,829.2'),(2018,'fuzzy UB r13-F3-013 89,520.0'),(2019,'fuzzy link same entry; 36,628.8')]: add('ch2',l,'Table 2 row: '+c,'R11 Table 2; results-b.tex 138-143')
# ---- ch1 sample
ch1=[(54,'433 physical states','METHODS s4'),(215,'65 250 states at jmax=1','METHODS s4 l.44'),(209,'5 and 14 link states (1+4, 1+4+9)','arithmetic'),
(238,'256 strings, 95 with >=2 states, 2 closed, 17 362','METHODS s11.3; STATUS 2026-11-04'),(243,'kernel count 60-70 s','METHODS s11.3'),(430,'625 valid / 3471 free of 4096','arithmetic; METHODS s11.3'),
(433,'3153 of 6561 outer patterns, 1-17 states','METHODS s4; STATUS'),(432,'V_P residual 2e-16','paper encodings-ks l.87'),(372,'slopes 1.977 / 2.980','METHODS-spinnet l.75; app-details l.42'),
(361,'g^2=1.1014, dt=0.6719 (arithmetic)','sqrt(2a/b), sqrt(2ab)'),(401,'T per rotation 62-64 at 1e-6','METHODS s7'),(455,'twelve Gauss residual 3.9e-15','app-details l.18'),
(459,'14->6 rotations, +16 fixed T, 662 vs 1162 T','Report 1 l.57; encodings-ks l.133'),(463,'5.4 x spin-network CX','encodings-ks l.336; 294/54=5.44'),(495,'K block-diag to 2.7e-17','encodings-ks l.158'),
(502,'64 sign entries, 2.7e-15','encodings-ks l.156'),(517,'LSq residual 4e-15','paper'),(526,'54 = 14x3 + 12','Report 3; encodings-ks'),(532,'spin Gauss 5.5e-16, Aer 4.0e-15','app-details l.31,46'),
(544,'Paulo 15q: 54 vs 68 CX, T 304 vs 316, depth 67 vs 90','Report 3 l.73-74'),(571,'5^8=390 625; 5920 without cap','METHODS-lsh l.21'),(585,'LSH K vs 6j 1.8e-15; Fock 3.6e-15','encodings-ks l.266-268'),
(587,'400 non-zero vs 256; 6 sites 18 qubits; 3.3e-15','METHODS-lsh l.10'),(599,'transcoder 5 CX/4 T per site, 20/16 total','Report 7; arithmetic'),(619,'LSH Gauss 5.4e-16','app-details l.49'),(620,'252 gates, 31 qubits','METHODS-lsh l.62'),
(622,'74 to 94 CX wrapped U_B, five designs','encodings-ks l.321-322'),(688,'38 432; 4352=2^8x17','METHODS-rishon R3/R8'),(693,'81 pairs: 32/48/1; 990 untouched codes','METHODS-rishon l.39-41; encodings-other l.123'),
(697,'closed levels sqrt(9/16 g^4+32 g^-4) (heights argument)','METHODS-rishon R4; checked algebra'),(711,'lambda_D=0.4316 = 0.29/0.6719','arithmetic'),(725,'U_B 10094 + U_E 8 = 10102 CX; 162+4=166 rot','arithmetic vs R11'),
(742,'>20 GB dense; 273 sampled states; seed 20261104','METHODS-rishon l.57; app-details l.204'),(779,'K1/K2 spectra multiplicities sum to 16','arithmetic'),(796,'commutator norm 1.0 reversed orientation','encodings-other l.301'),
(804,'50 / 12 800 / 101 197 218 / 6 767 266 914','METHODS-fuzzy F4 l.68,123'),(834,'spectrum multiplicities sum to 256','arithmetic'),(837,'31 000 CX, 37 000 rotations','encodings-other l.360; Report 9 l.178'),
(838,'four-cluster distance 1.989','encodings-other l.362'),(844,'fuzzy U_E 72/24/1584; U_K 72/16/992; U_B 1718/16/1826/2822; step 1862/56/5398 additive','arithmetic vs R11'),(852,'fuzzy kinetic errors 4.3e-16, 1.5e-15','app-details l.147-148'),
(854,'fuzzy step 40 inputs 1.0e-14, Gauss 5.2e-15','app-details l.155'),(880,'64 signs spin/LSH vs twelve','results-b l.200'),(879,'spectra 2.8e-14,1.2e-14,2.7e-14','R11 3a'),
(947,'embedding table rishon 4.7e-16, 1/2, 15','R11 3b'),(948,'fuzzy 3.1e-16, 1/2, 33/8','R11 3b'),(949,'fuzzy 4.7e-16, 1, 4','R11 3b'),(952,'independent V to 1.9e-14','results-b l.265'),(960,'leak sqrt(28)=5.29','R11 3b'),
(1005,'rishon limit table L=128: 7.0947/2.1972/0.7465; slopes -0.9973/-1.0010/-1.0043; pred 7.1067/2.1956/0.7443; 0.17/0.08/0.30 %','R11 3c'),(1013,'gap 4L-7.3..4L-9.6','R11 3c'),(1014,'0.17% at L=256, 0.04% at L=1024','results-b l.344-345'),
(1015,'fit a/L+b/L^2: 5.3e-4','results-b l.344'),(1003,'13/16 x 4 = 13/4 (arithmetic)','arithmetic'),(1019,'c_E<0 for L>3g^2/16','arithmetic c_E=g^2/2-8L/3'),(1036,'distances 3.69/1.48/0.608; 4.17/2.27/1.15','R11 3c'),
(1040,'7.1e-15 sparse reconstruction','results-b l.393'),(1071,'-0.031, 1.299 vs -1.386, 2.886 at g^2=1','research 006 l.90; results-b l.417'),(1081,'K2-only exponent 7.0004; gaps 8.405e-9/6.297e-8','R11 3c'),(1082,'7.0286; 16.003; 0.9999973','R11 3c'),
(1083,'KS gap 26.7, 20.0','R11 3c'),(898,'closed-level table -1.3860,-4.9564,-6.5251,-6.6389','R11 3d')]
for l,c,s in ch1: add('ch1',l,c,s)
add('ch1',202,'"evaluator checks every circuit on all physical states and nowhere else"','audit 310 B1; METHODS-rishon R6; Report 12 s4','FAIL')
add('ch1',215,'"smallest truncation keeps every circuit exactly checkable on all physical states" (unsupported)','no source; fuzzy 1e8 states never enumerated','FAIL')
add('ch1',461,'heading "the most expensive KS circuit"','paper encodings-ks l.331 "general circuit we built"; audit 310 N5','FAIL')
add('ch1',106,'"two one-line checks marked (arithmetic)" (three are marked)','guide l.245,257,361','NOTE')
add('ch1',1046,'"My own observation" contradicts "adds no new physics" (l.16); unsourced','guide l.16','NOTE')
add('ch1',533,'spin network Lean "certified (compiled checker)" vs Ch2 "N"','paper app-details l.247 (= native-certified, audit 310 N21)','NOTE')
# ---- ch2 more
ch2=[(1267,'pruning headroom 6.6-8.3 @0495049','intro-model-methods-part2 l.84'),(1320,'prune per gate 5e-16..1.1e-15; 2.7-3.8e-12; 1.96e-13','app-details l.388-401'),(1299,'budgets 300+120+120+120 s, <=32 qubits','part2 l.324,336'),
(1315,'273 = 17+256','arithmetic'),(1350,'rishon independent 1.98-2.02e-14, Aer 1.18e-14, 578 mutants','app-details l.206-207'),(1357,'spin rejections 0.515/0.869/1.878','app-details l.35-36'),
(1438,'T(1e-4) 736/406/438','app-details l.71'),(1440,'T(1e-8) 1148/724/756','app-details l.73'),(1441,'T(1e-10) 1352/884/916','app-details l.74'),(1445,'3log2N_rot gap 2-3 T for 13 vs 22 rotations (arithmetic)','arithmetic'),
(1484,'scatter 12-53 T for 10-28 rotations; -24 / +13.2+-2.3','part2 l.376,395; app-details l.349'),(1575,'432-gate list, 31 qubits','app-details l.221'),(1579,'87 gates, 17 qubits, alpha/4 beta/8, 10 tampered','app-details l.242-248'),
(1582,'LSH headline 215 gates, 24 qubits; general 252 gates','app-details l.258; METHODS-lsh l.62'),(1584,'1994 mutated certificates','app-details l.288'),(1603,'<=1200 s Lean per round','part2 l.362'),(1634,'64 seeded trial inputs','part2 l.302'),
(1662,'cell width 2^(1/8)=1.0905 (9%)','arithmetic'),(1676,'twelve 17/22/22, 17 sessions','Report 2 l.77,107; app-loopstats'),(1677,'spin 16/23/23, 18 of 20','app-loopstats'),(1678,'rishon 19/24/23, 20','app-loopstats'),
(1679,'LSH 19/29/29, 20','app-loopstats'),(1680,'fuzzy UB 42/41 rounds 0-13','app-loopstats; summary.json n_rounds=14'),(1731,'11 of 41 fuzzy UB entries with offsets','compress-other l.193; STATUS l.215'),
(1810,'twelve CX 162,126,120,112,111,111; T 660->912','app-loopstats table'),(1830,'T_fixed 312->104; 640->808; 1352->1456 +7.7%','compress-ks l.63-64'),(1833,'3.7e-6 vs budget 13x1e-6','arithmetic; app-details'),
(1836,'depth sums 34 384 vs 34 404; 18 548','results summary.json robust_key; R11 note'),(1858,'spin T_fixed -40, rotation T +560; 884->1784','arithmetic; compress-ks l.119'),(1863,'spin robust keys per round','app-loopstats l.84-90'),
(1892,'LSH +26.1%; 916->2312; +538.0','compress-ks l.197-202'),(1895,'9.81e9+9.55e7 nodes; ~3e7 calls','compress-ks l.215-218'),(1901,'LSH headline robust key per round','app-loopstats l.93-97'),(1930,'130+3x26+8=216; 31.8x; depth 1350','compress-other l.70,85; arithmetic'),
(1935,'rishon det 13% CX, 37% T; 1.54/1.59/1.57e-13','arithmetic; compress-other l.108'),(1938,'rishon per-round (CX,T)','app-loopstats table'),(1951,'fuzzy link 36 (30) ->13->12; 2^4-2=14','compress-other l.150'),(1964,'fuzzy UB key (83,638,1517,10); 1546; 30 908 vs 30 902; 12 688','compress-other l.196-208; summary.json'),
(1968,'-95.2% CX, -77.4% T','arithmetic; compress-other l.212'),(1972,'227 CX, 129 rot, 50 qubits, 1.2e-14, 5.9e-15; 144 of 227','R11 T1b; compress-other l.228-233'),(1980,'fuzzy UB per-round CX 1596..83','app-loopstats table'),
(2005,'T factors 1.95, 2.39','arithmetic'),(2023,'22.4% lower Tbar; 44 CX 553.1','arithmetic; compress-ks l.127'),(2026,'16 CX, 832.3 T; 51 CX, 260.8 T','arithmetic'),(2029,'-124 nominal / -114.4 Tbar; 137 CX, 3035.2','compress-other l.216,235'),
(2031,'composed T-first step prototype unverified','compress-other l.236'),(2052,'headline cross-verdicts 4.8e-15..1.0e-13','R11 3a'),(2054,'negative control 2.0000000012/18/34e-6','R11 3a'),(2099,'one search per encoding','results-b l.446')]
for l,c,s in ch2: add('ch2',l,c,s)
add('ch2',2003,'"The spin network is the cheapest KS circuit in CX" (unqualified; paper says "we found")','audit 310 N5; results-b l.98','FAIL')
add('ch2',1428,'T per rotation 62-66 vs Ch1 l.401 62-64','paper part2 l.150; METHODS s7','NOTE')
# ---- ch3
ch3=[(2176,'src/su2plaq 110 tracked','git ls-files'),(2177,'tests 268 tracked, independent 94','git ls-files'),(2178,'lean 63 tracked; 148 961 on disk; .lake 7.8G','git ls-files; find; du'),(2179,'results 3096 tracked, 53 MB','git ls-files; du'),
(2180,'compress 556 tracked; 12 676 on disk; cache 12 033, 48 MB','git ls-files; find; du'),(2181,'scripts 16','git ls-files'),(2182,'tools 7','git ls-files'),(2183,'docs 37 tracked; 13 reports incl addendum','git ls-files; ls docs'),
(2185,'reports 194 = 142+19+19+13+1','git ls-files'),(2186,'prompts 28','git ls-files'),(2187,'notes 11','git ls-files'),(2188,'refs 12','git ls-files'),(2189,'env 2','git ls-files'),(2190,'scratch 11 tracked, 245 625 on disk, 2.2G','git ls-files; find; du'),
(2191,'should-be-deleted 26G','du'),(2192,'graphify 14 796 nodes, 257 MB','graph.json; du'),(2184,'12 section files; main 31pp; short 5pp','ls; pdfinfo'),(2395,'unit: 92 files, 1247 tests','pytest --collect-only -q tests/unit'),
(2399,'acceptance 407 = 342 not slow + 65 slow','pytest --collect-only (and -m slow)'),(2410,'m0 34','collect'),(2411,'m1 22','collect'),(2412,'m2 46','collect'),(2413,'m2c 28','collect'),(2414,'m3 24','collect'),(2415,'m3x 4','collect'),(2416,'m4 19','collect'),
(2417,'m5 56','collect'),(2418,'m5x 8','collect'),(2419,'m6 33','collect'),(2420,'m7 29','collect'),(2421,'m8 33','collect'),(2422,'m9 28','collect'),(2423,'m10 10','collect'),(2424,'m11 33','collect'),
(2435,'LOCK.json 83 files, 15 milestones, 4 shared files','json'),(2438,'LOCK OK','python tools/check_lock.py'),(2439,'PASS matches acceptance-v23','acceptance-check'),(2441,'acceptance-v1..v23 commit hashes and dates (23 tags)','git for-each-ref'),
(2469,'65536^2 x16 B = 68.7 GB','arithmetic'),(2495,'summary table: rounds/candidates/valid per loop (6 rows)','results/compress/*/summary.json'),(2495,'global best keys (6 rows)','summary.json'),(2483,'results/twelve 13, lsh 23, fuzzy 19, compress 399, crosscheck 4, summary 3, lean 1','git ls-files'),
(2506,'provenance example twelve step.json (commit a9702e5, versions, seeds, platform, 12 cpus)','results/twelve/step.json'),(2620,'installed versions 3.12.16/2.5.4/1.18.1/2.5.2/0.17.2/1.4/3.8.0/9.2.0/pygridsynth 1.2.0','conda env coding'),
(2336,'graphify god nodes 458/202/92/91/88/80/73/70/69/67','graphify god-nodes'),(2352,'toolchain v4.35.0, Mathlib v4.35.0','lean/lean-toolchain, lakefile'),(2354,'2 libs + 4 executables','lakefile.toml'),(2596,'su2qc.slice MemoryMax=11G, comments say 24G/22G','slice file; tools/*'),
(2652,'2243 compared values','STATUS 2026-11-20'),(2685,'merge-desktop-tracks 50323b6 2026-11-23, 8 ahead of master','git branch -vv'),(2686,'master=origin/master=1086649 2026-11-22','git'),(2687,'origin/m9-fuzzy f4b2305 2026-11-06','git'),
(2694,'milestone-11 = 9b83d10 2026-11-20','git'),(2695,'pre-consolidation-008 767699d 2026-11-14','git'),(2696,'archive-2x2-lattice 92a5b67 2026-11-04','git'),(2709,'STATUS says pushed; paper commits not pushed','STATUS l.3; git'),(2711,'acceptance-v14 at a STATUS commit 995dedc','git'),
(2713,'archive entry r01-F2-001 git_dirty true','json'),(2372,'Rishon/Counts.lean 8.04 s, 8.30 GB (bench 200), 8.43 GB (bench 303)','benchmarks 200 l.56; 303 l.90')]
for l,c,s in ch3: add('ch3',l,c,s)
add('ch3',2698,'"16 extra worktrees" (git worktree list = 16 entries incl. main checkout)','git worktree list | tail -n +2 | wc -l = 15','FAIL')
add('ch3',2372,'"Counts.lean ~15 GB is the plan limit, not a measurement"','reports/tests/028 l.32,62: measured 15.3 GB peak RSS (Structure/Counts.lean, clean build)','FAIL')
add('ch3',2483,'results/ subfolder "Files" column mixes on-disk (682/726/385) and tracked (680/721/384) counts under a "3096 tracked" heading','git ls-files vs find','NOTE')
add('ch3',2688,'spinnet/rishon track branch heads "2026-11-08 / 11-06": both heads are 2026-11-08; master 11-05, laptop-master 11-06','git log','NOTE')
# ---- ch4
ch4=[(2961,'545 commits; commits per day (20 days)','git log'),(2916,'4108afa 2026-11-02; 30acd44, 92a5b67, 3b16585 on 11-04','git log'),(2812,'76fee39 M0 step 0.2 message','git log'),(2974,'1468e37 fuzzy merge 11-06; 97a54d5, ea80084 11-09','git log'),
(2969,'bundle at a2ec571','git log'),(2878,'final lock acceptance-v23 b94a6f9','git'),(2992,'milestone-0 7743b18 11-04','git'),(2993,'milestone-1 5906103 11-05','git'),(2994,'milestone-2 5111d69 11-06','git'),(2995,'milestone-2-gate a845afa','git'),
(2996,'milestone-3 526503a','git'),(2997,'milestone-5 a8f051e','git'),(2998,'milestone-5x b5bfee2','git'),(2999,'milestone-9 430e314','git'),(3000,'milestone-10 6b50bd2','git'),(3001,'milestone-4 08f811d 11-13','git'),(3002,'milestone-7 08f811d','git'),
(3003,'milestone-5d a5f73cd','git'),(3005,'milestone-2c 0290a01 11-19','git'),(3006,'milestone-6 e541b12 11-19','git'),(3007,'milestone-8 5082162 11-20','git'),(3008,'milestone-11 9b83d10 11-20','git'),(3009,'98c7ff4 11-22','git'),(3010,'50323b6 11-23','git'),
(3018,'v1..v23 locked commits (23 rows)','git for-each-ref'),(3066,'prompt dates (28 rows)','git log --diff-filter=A; file headers'),(3106,'report number blocks and counts 42/19/23/4/54','ls reports/tests'),(3107,'audit numbers (19)','ls'),(3108,'benchmark numbers (13)','ls'),
(3110,'research numbers (19)','ls'),(3138,'audit 310 FAIL, 32 notes; 311 PASS WITH NOTES','audit files'),(3153,'fix 001 cause: label duplicates; 22/22, 42/42','STATUS l.236'),(3169,'tests 450: 96 of 106, 10 edits','reports/tests/450 l.11'),(3170,'tests 452: 204 of 211, 13 edits','reports/tests/452 l.10'),
(3171,'tests 453: all numbers match, 1 sentence','reports/tests/453 l.11'),(3245,'OOM 2026-11-09 23:50, 2026-11-10 12:17','STATUS l.152'),(3259,'GParted crash 13:48','STATUS l.155'),(3256,'slice 24G->11G on 11-16 (1ff2671)','STATUS l.221; git'),(3254,'prompts/007 fix 2.0 GB, 237 s','STATUS l.155'),
(3290,'resume did not fire 11-17 02:27 / manual 20:22; 11-19 15:40 97% / 11-20 00:30','STATUS l.231,276,277'),(3287,'11-13 10:45 pause, 11:21 resume; 19:35 usage rule','STATUS l.189-193'),(3321,'rishon eps=1e-4 synth 52 070 s (14.5 h)','STATUS l.178'),(3324,'spinnet cert file restored 11-20','STATUS l.277'),
(2906,'hash freeze cf7077f 11-17','STATUS l.234; git'),(3319,'fc1cb05 deleted sitehook','git show'),(3054,'machines: laptop 12 cores 7.2.11-arch1; 48-core 5.15 / 251 GB; supremecommander 7.0.0-38; omnicommander 20 cores 31 GiB + 62 GiB swap','results/*/step.json provenance; bench 300; free'),
(2772,'agent models (builder/tester sonnet-5-5; fixer/auditor/proposer opus-5-5; planner fable-5-2)','~/.claude/agents/*.md'),(2922,'prompts 000 = 51 lines, 001 = 221 lines','wc -l'),(2737,'STATUS 290 lines, last updated 2026-11-22','wc; STATUS l.3'),(3332,'tester 452/453; research 402 32 entries','reports'),
(3349,'main.tex:22, short.tex:26 author placeholder','grep'),(3350,'appendices-a.tex:12-13, short.tex:430 URL placeholder','grep'),(3363,'main.tex:40 AI disclosure','sed'),(3352,'8 commits ahead of origin/master','git')]
for l,c,s in ch4: add('ch4',l,c,s)
add('ch4',3519,'"16 registered git worktrees" (15 extra)','git worktree list','FAIL')
add('ch4',3010,'paper row "tests 452, 453; audits 310, 311" read as covering both long and short versions','audit 311 s8','NOTE')
# ---- ch3/ch4 mixed: file paths
add('all',0,'backtick file paths: all repo paths exist (script paths2.py; residual hits are placeholders, outside-repo files, or shorthand prompt/report numbers that resolve)','scripts','PASS')
add('all',0,'no unicode math outside code spans / $...$ (only section sign, en/em dash, ellipsis, one accented letter)','scripts uni.py, plain.py','PASS')
from collections import Counter
cnt=Counter((c['chapter'],c['status']) for c in C)
out=dict(schema='guide-check-1',commit=commit,guide='docs/report-13-study-guide.md',date='2026-11-30',seed=None,
 note='deterministic document check; no random numbers; each row = one verified claim group (a row with a list of numbers counts as one row, individual numbers checked: >=200)',
 summary={f'{k[0]}:{k[1]}':v for k,v in sorted(cnt.items())},rows=C)
json.dump(out,open('results/tester/454/check_table.json','w'),indent=1)
print(len(C)); print(dict(cnt))
