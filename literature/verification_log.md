# Verification Log (access date for all checks: 2026-12-07)

Method: metadata confirmed via Crossref REST API (`https://api.crossref.org/works/<DOI>`), arXiv abstract pages, official proceedings pages (NeurIPS, PMLR, JMLR), or publisher indexes. Content claims were checked against abstracts (Semantic Scholar API / proceedings pages) or full text where accessible. ScienceDirect, Springer, IEEE and some library pages returned 403/redirects; for those, Crossref/Semantic Scholar/RePEc were used.

## Included entries

| Key | URL(s) fetched | Confirmed |
|---|---|---|
| mao2016deeprm | https://api.crossref.org/works/10.1145/3005745.3005750 | Authors, title, HotNets-XV proceedings, pp. 50-56, 2016, ACM. Content (DeepRM, multi-resource packing, "adapts to different conditions") from MSR/HotNets search snippets. |
| mao2019decima | https://api.crossref.org/works/10.1145/3341302.3342080 ; https://arxiv.org/abs/1810.01963 | Authors, title, SIGCOMM 2019, pp. 270-288. Abstract: continuous stochastic arrivals, >=21% JCT improvement. |
| zhang2020l2d | https://proceedings.neurips.cc/paper/2020/hash/11958dfee29b6709f48a9ba0387a2431-Abstract.html ; https://arxiv.org/abs/2010.12367 | Authors, title, NeurIPS 33 (2020); pages not listed -> omitted. Abstract: GNN + DRL learns PDRs, generalizes to larger unseen instances. |
| kayhan2023review | https://ideas.repec.org/a/spr/joinma/v34y2023i3d10.1007_s10845-021-01847-3.html | JIM 34(3):905-929, 2023, DOI. Abstract: 80 papers 1995-2020; job shop, unrelated parallel, single machine most studied. |
| zhang2020rlscheduler | https://api.crossref.org/works?query.bibliographic=RLScheduler... ; https://arxiv.org/abs/1910.08925 | SC20, pp. 1-15, IEEE, DOI 10.1109/SC41405.2020.00035. Abstract: "perform stably even when applied to unseen workloads". RL algorithm not confirmed from abstract. |
| dai2022queueing | https://api.crossref.org/works/10.1287/stsy.2021.0081 | Stochastic Systems 12(1):30-67, 2022. Content (PPO for queueing networks, light-to-heavy loads) from search summary of arXiv 2008.01644 / INFORMS page. |
| kuhnle2021adaptive | https://api.crossref.org/works/10.1007/s10845-020-01612-y | JIM 32(3):855-876, 2021 (online 2020). |
| aydin2000dynamic | https://api.crossref.org/works/10.1016/S0921-8890(00)00087-7 | RAS 33(2-3):169-178, 2000. Rule-selection role from secondary summaries (UWE repository snippet); full text not read. |
| wang2004learning | https://api.crossref.org/works?query.bibliographic=Learning+policies+for+single+machine+job+dispatching ; https://scholarsjunction.msstate.edu/td/714 | RCIM 20(6):553-562, 2004, DOI. Dissertation abstract (Wang 2003, advisor Usher): single-machine agent, Q-learning, selects among **three** dispatching rules. Exact rule set NOT confirmed. |
| wang2005application | https://api.crossref.org/works?query.bibliographic=Application+of+reinforcement+learning... | EAAI 18(1):73-82, 2005, DOI. Abstract unavailable (publisher-elided); content attributed only at the level confirmed by the dissertation. |
| shahrabi2017reinforcement | https://api.crossref.org/works?query.bibliographic=A+reinforcement+learning+approach+to+parameter+estimation... | CAIE 110:75-82, 2017, DOI. Content (Q-learning tunes VNS parameters; random arrivals and breakdowns) from search summaries of abstract; NOT a rule-selection method. |
| shiue2018realtime | Crossref/dblp via search; https://api.semanticscholar.org/graph/v1/paper/DOI:10.1016/j.cie.2018.03.039 | CAIE 125:604-614, 2018, DOI. Abstract: Q-learning in MDR real-time scheduling; beats SDR/MDR baselines. |
| luo2020dynamic | https://api.crossref.org/works/10.1016/j.asoc.2020.106208 ; https://api.semanticscholar.org/graph/v1/paper/DOI:10.1016/j.asoc.2020.106208 | ASOC 91:106208, 2020. Abstract: DQN (double DQN, soft target update), 7 state features, 6 composite rules, total tardiness, beats rules and Q-learning. |
| heger2020dynamically | https://api.crossref.org/works/10.1109/WSC48552.2020.9383903 ; https://api.semanticscholar.org/graph/v1/paper/DOI:10.1109/WSC48552.2020.9383903 | WSC 2020, pp. 1608-1618, IEEE. Abstract: RL hyper-heuristic selecting sequencing rules; training over scenarios with varying inter-arrival times and product mix; robust in unknown scenario; ~3% over best static rule. |
| li2020online | https://api.crossref.org/works?query.bibliographic=Reinforcement+Learning+Algorithms+for+Online+Single-Machine+Scheduling... ; https://annals-csis.org/Volume_21/drp/100.html | FedCSIS 2020, ACSIS, pp. 277-283, DOI 10.15439/2020F100. Abstract: Q-learning, Sarsa, Watkins's Q(λ), Sarsa(λ); online single machine; total tardiness; Q(λ) best. Action design not confirmed. |
| tang2026flexible | https://arxiv.org/abs/2605.22773 ; https://arxiv.org/html/2605.22773v1 | arXiv 2605.22773 (21 May 2026). Full text: PPO, 10 rule pairs, event-based epochs, λ in {0.2,0.05,0.02}, test = same configs with resampled arrivals; makespan objective (abstract inconsistency noted). |
| zaki2021improper | https://arxiv.org/abs/2102.08201 ; https://arxiv.org/abs/2105.00210 | arXiv 2102.08201 (under review at the time). Abstract: gradient-based improper mixtures of base controllers; queueing experiment. Workshop version (RLNQ @ SIGMETRICS 2021) mentions nonstationary arrival rates. |
| smith1956various | https://api.crossref.org/works/10.1002/nav.3800030106 | NRLQ 3(1-2):59-66, 1956. |
| schrage1968proof | https://econpapers.repec.org/RePEc:inm:oropre:v:16:y:1968:i:3:p:687-690 | OR 16(3):687-690, 1968, DOI. |
| lenstra1977complexity | https://api.crossref.org/works?query.bibliographic=Complexity+of+machine+scheduling+problems... ; https://drops.dagstuhl.de/.../LIPIcs.MFCS.2025.44.html | Annals of Discrete Mathematics 1:343-362, 1977, DOI. NP-hardness claim for single machine, release dates, equal weights (1|r_j|ΣC_j) confirmed via Epstein & Levin (MFCS 2025) citing this paper; the 1977 PDF itself was not machine-readable. |
| pinedo2022scheduling | https://api.crossref.org/works/10.1007/978-3-031-05921-6 | Springer, Cham, 2022, DOI; 6th edition per Springer listing in search results. |
| harcholbalter2013performance | https://api.crossref.org/works/10.1017/CBO9781139226424 | Cambridge University Press, 2013. |
| conway1967theory | https://openlibrary.org/search.json?title=theory+of+scheduling&author=conway | Title/authors/1967 confirmed (Open Library); publisher Addison-Wesley, Reading MA from TAMU catalogue search snippet (page itself 403). No DOI. |
| little1961proof | https://api.crossref.org/works/10.1287/opre.9.3.383 | OR 9(3):383-387, 1961. |
| fischer1993mmpp | https://api.crossref.org/works?query.bibliographic=The+Markov-modulated+Poisson+process... | Performance Evaluation 18(2):149-171, 1993, DOI. |
| cobbe2019quantifying | https://proceedings.mlr.press/v97/cobbe19a.html ; https://arxiv.org/abs/1812.02341 | ICML 2019, PMLR 97:1282-1289. |
| kirk2023survey | https://arxiv.org/abs/2111.09794 | JAIR 76:201-264, 2023, DOI 10.1613/jair.1.14174 (as stated on arXiv v6). |
| tobin2017domain | https://api.crossref.org/works/10.1109/IROS.2017.8202133 ; https://arxiv.org/abs/1703.06907 | IROS 2017, pp. 23-30. |
| packer2018assessing | https://arxiv.org/abs/1810.12282 | arXiv 1810.12282; no journal-ref -> cited as arXiv. |
| mnih2015human | https://api.crossref.org/works/10.1038/nature14236 | Nature 518(7540):529-533, full author list. |
| schulman2017ppo | https://arxiv.org/abs/1707.06347 | arXiv 1707.06347, authors. |
| raffin2021sb3 | https://jmlr.org/papers/v22/20-1364.html | JMLR 22(268):1-8, 2021. |
| towers2024gymnasium | https://arxiv.org/abs/2407.17032 | arXiv 2407.17032, 16 authors; v4 comment "Accepted at NeurIPS Datasets and Benchmarks 2025" (final proceedings metadata not checked -> cited as arXiv). |
| sutton1999between | https://api.crossref.org/works/10.1016/S0004-3702(99)00052-1 | AIJ 112(1-2):181-211, 1999. |
| bradtke1994continuous | https://proceedings.neurips.cc/paper/1994/hash/07871915a8107172b3b5dc15a6574ad3-Abstract.html | NIPS 7 (1994); abstract: SMDP Q-learning/TD/RTDP, queueing demo. Pages (393-400 per secondary indexes) not shown on official page -> omitted. |
| henderson2018matters | https://api.crossref.org/works/10.1609/aaai.v32i1.11694 | AAAI 32(1), 2018; pages not in Crossref -> omitted. |
| agarwal2021precipice | https://proceedings.neurips.cc/paper/2021/hash/f514cec81cb148559cf475e7426eed5e-Abstract.html | NeurIPS 34 (2021), 5 authors incl. Castro; pages not listed -> omitted. |

## Candidates NOT included in references.bib

| Candidate | Reason |
|---|---|
| Jackson (1955), "Scheduling a production line to minimize maximum tardiness", Research Report 43, Management Science Research Project, UCLA | Only secondary citations found; no primary record/DOI fetchable. Use Pinedo (2022) for EDD/Lmax optimality instead. |
| Li et al. (2021), "Online Single-Machine Scheduling via Reinforcement Learning", Studies in Computational Intelligence, Springer, DOI 10.1007/978-3-030-82397-9_5 | Metadata confirmed via Crossref, but content not checked (PDF 403); extended version of li2020online. Can be added if the authors want it. |
| Huang & Lin (2024), "Deep Q-Networks for Minimizing Total Tardiness on a Single Machine", Mathematics 13(1):62 | Seen only in search snippets; static (non-dynamic) setting per snippet; not verified/fetched. |
| Woo, Cho, Nam & Nam (WSC 2021), block-assembly line RL rule selection (informs-sim.org/wsc21papers/029.pdf) | PDF not machine-readable here; title/authors only from search snippet. The claim that it describes Wang & Usher's rule set as SPT/EDD/round-robin is therefore unverified and not used. |
| Zeng et al. (2022), "Hybrid intelligence for dynamic job-shop scheduling with DRL and attention mechanism", arXiv 2201.00548 | Read (comparison table used for orientation only); not cited, not needed. |
| Min & Kim (2022, IEEE Access), DRL tuning of ATC rule for single machine | Search snippet only; not verified. |
| Heger & Voß (2023), IJPR 61(1):147-161, ATCS k-value adjustment with RL | RePEc snippet only; not fetched. |
| Park et al. (2021), GNN+RL job shop (arXiv 2106.01086) | Not fetched; not essential. |
| DRL single-machine speed/energy paper (DOI 10.3233/FAIA250520) | Snippet only; not verified. |
| Conway et al. publisher details | Included, but publisher/place verified only via a catalogue search snippet (see above). |
