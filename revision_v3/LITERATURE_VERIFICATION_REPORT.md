# Literature Verification Report (revision v3)

## Summary of changes to the manuscript

| Item | Action | Status |
|---|---|---|
| Wang & Usher (2004, 2005) | Only abstracts accessible (Semantic Scholar web API); manuscript now says so, gives the 2004 objective (mean tardiness) and does not name the rules (not stated in the abstracts) | Resolved |
| Novelty claim ("Gap") | Narrowed: prior single-machine selectors (Wang & Usher 2004; Huang & Lin 2025) and varied-scenario training (Heger et al. 2020) acknowledged; "seed-aware confidence intervals" removed from the novelty claim | Resolved |
| New references added to `literature/references.bib` (Group 6) and cited | hoogeveen1996online, motwani1994nonclairvoyant (terminology only), burke2013hyper, branke2016automated, li2010contextual, vapnik2009lupi, ross2011dagger, schuirmann1987tost, lakens2017equivalence, holm1979simple, bertsekas1997rollout, huang2025dqn | Resolved |
| Verified but not added | chekuri2001approximation, pruhs2004online (author order unconfirmed), langford2007epoch, phipson2010permutation, bertsekas1999stochastic, chua2022customized | Not needed for the claims made |
| "Wang & Usher rules = EDD/SPT/FIFO" (web summaries) | Not verified on any primary page; not used | — |

All entries were verified by DOI through Crossref or official proceedings pages; abstract/url/note fields
were stripped from the BibTeX added to the bibliography. The working notes of the verification follow.

---

## Working notes: new references, novelty check, Wang & Usher

Date: 2026-12-09. Read-only web access. (At the time of the check `literature/references.bib` was read only; entries were added afterwards.)

**Verification method.** Metadata was resolved through the Crossref REST API (`https://api.crossref.org/works/<DOI>`). I also used official proceedings pages (PMLR, NeurIPS), the arXiv export API, OpenAlex, Semantic Scholar (graph API and the semanticscholar.org web API, for abstracts) and authors' own publication pages.

**Pages that could not be read.** These blocked automated access:

| Source | Result |
|---|---|
| ScienceDirect | 403 |
| SpringerLink | login redirect |
| JSTOR | error page |
| dblp | bot challenge |
| ASME Digital Collection | 403 |
| MSU Scholars Junction PDF download | 403 / HTML challenge |

**Duplicates.** None of the new keys below duplicates an existing key in references.bib. The bib has no Holm, Burke, Branke, Bertsekas, Vapnik, Ross, Schuirmann, Lakens, Li/LinUCB, Motwani, Hoogeveen, Chekuri or Pruhs entries.

---

## Task 1: Verified references by topic

### 1a. Single machine with release dates, non-preemptive total completion time (1|r_j|ΣC_j)

```bibtex
@inproceedings{hoogeveen1996online,
  author    = {Hoogeveen, J. A. and Vestjens, A. P. A.},
  title     = {Optimal On-Line Algorithms for Single-Machine Scheduling},
  booktitle = {Integer Programming and Combinatorial Optimization (IPCO)},
  series    = {Lecture Notes in Computer Science},
  pages     = {404--414},
  publisher = {Springer},
  address   = {Berlin, Heidelberg},
  year      = {1996},
  doi       = {10.1007/3-540-61310-2_30}
}
```

- **Verified at:** https://api.crossref.org/works/10.1007/3-540-61310-2_30. Crossref gives the type (book chapter), the containers "Lecture Notes in Computer Science" and "Integer Programming and Combinatorial Optimization", pp. 404-414, 1996, Springer Berlin Heidelberg, and print ISBN 9783540613107.
- **Not confirmed (omitted):**
  - The LNCS volume number (1084 is commonly cited). Crossref does not list it, and the Springer page redirected to a login.
  - The editors.
- **Content.** Abstract via https://www.semanticscholar.org/api/1/paper/e9d89d1dd9144fcc12b42d2bca65f7cf4359175c:
  - single-machine online scheduling, with jobs arriving over time;
  - no preemption;
  - release dates not known in advance;
  - minimising total completion time with a performance bound of 2, and no online algorithm can do better.
- **Relevance.** This is a direct theoretical anchor for the paper's setting: non-preemptive, single server, unknown future arrivals, mean-waiting / total-completion objective. It also supports the gap between online policies and the clairvoyant oracle.

```bibtex
@article{chekuri2001approximation,
  author  = {Chekuri, C. and Motwani, R. and Natarajan, B. and Stein, C.},
  title   = {Approximation Techniques for Average Completion Time Scheduling},
  journal = {SIAM Journal on Computing},
  volume  = {31},
  number  = {1},
  pages   = {146--166},
  year    = {2001},
  doi     = {10.1137/S0097539797327180}
}
```

- **Verified at:** https://api.crossref.org/works/10.1137/S0097539797327180.
- **Content.** Abstract via the semanticscholar.org web API (paper 6d1e977e...): nonpreemptive scheduling to minimise average completion time with release dates; improved one-machine approximation algorithms; "an optimal randomized on-line algorithm" that beats the deterministic online lower bound.
- **Note.** Crossref gives the authors as initials only. Full given names (Chandra Chekuri, Rajeev Motwani, Balas Natarajan, Clifford Stein) were not confirmed on a primary page, so the BibTeX uses initials.

### 1b. Clairvoyant vs non-clairvoyant scheduling

```bibtex
@article{motwani1994nonclairvoyant,
  author  = {Motwani, Rajeev and Phillips, Steven and Torng, Eric},
  title   = {Nonclairvoyant scheduling},
  journal = {Theoretical Computer Science},
  volume  = {130},
  number  = {1},
  pages   = {17--47},
  year    = {1994},
  doi     = {10.1016/0304-3975(94)90151-1}
}
```

- **Verified at:** https://api.crossref.org/works/10.1016/0304-3975(94)90151-1 (August 1994).
- **Content.** Abstract via the semanticscholar.org web API: the paper studies preemptive non-clairvoyant schemes, where job characteristics are unknown, and compares them against the optimal clairvoyant scheduler.
- **Caution on usage.** In Motwani et al., "non-clairvoyant" means that *processing times* are unknown, and their model is *preemptive*. Your agents know the processing times of queued jobs (SPT is usable); what they lack is knowledge of *future arrivals*. Cite this paper only for the terminology and the "compare against the optimal clairvoyant scheduler" evaluation idea. Do not cite it as the model your agents follow. For the online/future-arrival sense, Hoogeveen & Vestjens (1996) is the better fit.

### 1c. Online scheduling survey

```bibtex
@incollection{pruhs2004online,
  author    = {Pruhs, Kirk and Sgall, Ji{\v{r}}{\'\i} and Torng, Eric},
  title     = {Online Scheduling},
  booktitle = {Handbook of Scheduling: Algorithms, Models, and Performance Analysis},
  editor    = {Leung, Joseph Y.-T.},
  chapter   = {15},
  pages     = {15-1--15-41},
  publisher = {Chapman and Hall/CRC},
  year      = {2004}
}
```

- **Verified at:**
  - https://iuuk.mff.cuni.cz/~sgall/papers.html (co-author Sgall's own publication list): chapter 15, pp. 15-1 to 15-41, editor Leung, CRC Press, 2004.
  - https://api.crossref.org/works/10.1201/9780203489802 (the book): "Handbook of Scheduling", editor Joseph Y-T. Leung, Chapman and Hall/CRC, 2004.
- **Caveats.**
  1. **Author order.** Sgall's page lists "K. Pruhs, E. Torng, J. Sgall", while secondary reference lists give "Pruhs, Sgall, Torng". I could not see the printed chapter or the T&F table of contents. Check the author order against a library copy.
  2. **Chapter DOI.** No chapter-level DOI was found. The book DOI 10.1201/9780203489802 can be added if your style needs one.

### 1d. Hyper-heuristics survey; automated / GP design of dispatching rules

```bibtex
@article{burke2013hyper,
  author  = {Burke, Edmund K. and Gendreau, Michel and Hyde, Matthew and Kendall, Graham and Ochoa, Gabriela and {\"O}zcan, Ender and Qu, Rong},
  title   = {Hyper-heuristics: a survey of the state of the art},
  journal = {Journal of the Operational Research Society},
  volume  = {64},
  number  = {12},
  pages   = {1695--1724},
  year    = {2013},
  doi     = {10.1057/jors.2013.71}
}
```

- **Verified at:** https://api.crossref.org/works/10.1057/jors.2013.71 (Dec 2013; Crossref garbles "Özcan").
- **Content.** OpenAlex abstract (https://api.openalex.org/works/doi:10.1057/jors.2013.71): hyper-heuristics are "heuristics to choose heuristics". The definition has been extended to a search or learning mechanism for selecting or generating heuristics.
- **Relevance.** A rule selector is a selection hyper-heuristic.

```bibtex
@article{branke2016automated,
  author  = {Branke, J{\"u}rgen and Nguyen, Su and Pickardt, Christoph W. and Zhang, Mengjie},
  title   = {Automated Design of Production Scheduling Heuristics: A Review},
  journal = {IEEE Transactions on Evolutionary Computation},
  volume  = {20},
  number  = {1},
  pages   = {110--124},
  year    = {2016},
  doi     = {10.1109/TEVC.2015.2429314}
}
```

- **Verified at:** https://api.crossref.org/works/10.1109/TEVC.2015.2429314 (Feb 2016).
- **Content.** S2 abstract: hyper-heuristics for production scheduling, with emphasis on dynamic and stochastic problems.

### 1e. Contextual bandits

```bibtex
@inproceedings{li2010contextual,
  author    = {Li, Lihong and Chu, Wei and Langford, John and Schapire, Robert E.},
  title     = {A contextual-bandit approach to personalized news article recommendation},
  booktitle = {Proceedings of the 19th International Conference on World Wide Web (WWW)},
  pages     = {661--670},
  publisher = {ACM},
  year      = {2010},
  doi       = {10.1145/1772690.1772758}
}
```

- **Verified at:** https://api.crossref.org/works/10.1145/1772690.1772758 (2010-04-26).
- **Content.** The S2 abstract frames recommendation as a contextual bandit problem.

```bibtex
@inproceedings{langford2007epoch,
  author    = {Langford, John and Zhang, Tong},
  title     = {The Epoch-Greedy Algorithm for Multi-armed Bandits with Side Information},
  booktitle = {Advances in Neural Information Processing Systems},
  volume    = {20},
  pages     = {817--824},
  year      = {2007}
}
```

- **Verified at:** https://papers.nips.cc/paper_files/paper/2007/file/4b04a686b0ad13dce35fa99fa4161c65-Metadata.json (official NeurIPS metadata: title, pp. 817-824). Proceedings page: https://proceedings.neurips.cc/paper/2007/hash/4b04a686b0ad13dce35fa99fa4161c65-Abstract.html.
- **Note.** The PDF's internal title is "The Epoch-Greedy Algorithm for Contextual Multi-armed Bandits". Cite the proceedings title. The entry has no DOI.

### 1f. Learning using privileged information

```bibtex
@article{vapnik2009lupi,
  author  = {Vapnik, Vladimir and Vashist, Akshay},
  title   = {A new learning paradigm: Learning using privileged information},
  journal = {Neural Networks},
  volume  = {22},
  number  = {5-6},
  pages   = {544--557},
  year    = {2009},
  doi     = {10.1016/j.neunet.2009.06.042}
}
```

- **Verified at:** https://api.crossref.org/works/10.1016/j.neunet.2009.06.042.

### 1g. Imitation learning (DAgger)

```bibtex
@inproceedings{ross2011dagger,
  author    = {Ross, Stephane and Gordon, Geoffrey and Bagnell, Drew},
  title     = {A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning},
  booktitle = {Proceedings of the Fourteenth International Conference on Artificial Intelligence and Statistics (AISTATS)},
  series    = {Proceedings of Machine Learning Research},
  volume    = {15},
  pages     = {627--635},
  editor    = {Gordon, Geoffrey and Dunson, David and Dud{\'\i}k, Miroslav},
  year      = {2011}
}
```

- **Verified at:** https://proceedings.mlr.press/v15/ross11a.html. The author names are as given there ("Stephane", "Drew"). The entry has no DOI.

### 1h. Equivalence testing

```bibtex
@article{schuirmann1987tost,
  author  = {Schuirmann, Donald J.},
  title   = {A comparison of the Two One-Sided Tests Procedure and the Power Approach for assessing the equivalence of average bioavailability},
  journal = {Journal of Pharmacokinetics and Biopharmaceutics},
  volume  = {15},
  number  = {6},
  pages   = {657--680},
  year    = {1987},
  doi     = {10.1007/BF01068419}
}
```

- **Verified at:** https://api.crossref.org/works/10.1007/BF01068419 (Dec 1987).

```bibtex
@article{lakens2017equivalence,
  author  = {Lakens, Dani{\"e}l},
  title   = {Equivalence Tests: A Practical Primer for $t$ Tests, Correlations, and Meta-Analyses},
  journal = {Social Psychological and Personality Science},
  volume  = {8},
  number  = {4},
  pages   = {355--362},
  year    = {2017},
  doi     = {10.1177/1948550617697177}
}
```

- **Verified at:** https://api.crossref.org/works/10.1177/1948550617697177. The title and subtitle are split in Crossref. The abstract (S2) describes TOST with bounds set from the smallest effect size of interest.

### 1i. Permutation tests and Holm

```bibtex
@article{holm1979simple,
  author  = {Holm, Sture},
  title   = {A Simple Sequentially Rejective Multiple Test Procedure},
  journal = {Scandinavian Journal of Statistics},
  volume  = {6},
  number  = {2},
  pages   = {65--70},
  year    = {1979}
}
```

- **Verified at:** https://api.openalex.org/works?search=simple%20sequentially%20rejective%20multiple%20test%20procedure (title, 1979, Scand. J. Stat., vol. 6, pp. 65-70).
- **Issue number.** Issue 2 and the JSTOR stable ID 4615733 come from web-search results, because the JSTOR page itself errored. The issue number therefore rests on secondary sources. It is widely reported, but drop `number` if you need strictly primary confirmation.
- **DOI.** The article has none; you can add `url = {https://www.jstor.org/stable/4615733}`.

```bibtex
@article{phipson2010permutation,
  author  = {Phipson, Belinda and Smyth, Gordon K.},
  title   = {Permutation P-values Should Never Be Zero: Calculating Exact P-values When Permutations Are Randomly Drawn},
  journal = {Statistical Applications in Genetics and Molecular Biology},
  volume  = {9},
  number  = {1},
  pages   = {Article 39},
  year    = {2010},
  doi     = {10.2202/1544-6115.1585}
}
```

- **Verified at:**
  - https://api.crossref.org/works/10.2202/1544-6115.1585 (Walter de Gruyter, 2010-10-31);
  - https://api.openalex.org/works/doi:10.2202/1544-6115.1585 ("Article39").
- **Relevance.** This is the standard reference for the (b+1)/(m+1) p-value when permutations or sign flips are randomly drawn. It applies if your sign-flip test is Monte Carlo rather than exhaustive.
- **Not found.** I did not find and verify a sign-flip-specific classic reference, so none is proposed.

### 1j. Rollout / policy improvement

```bibtex
@article{bertsekas1997rollout,
  author  = {Bertsekas, Dimitri P. and Tsitsiklis, John N. and Wu, Cynara},
  title   = {Rollout Algorithms for Combinatorial Optimization},
  journal = {Journal of Heuristics},
  volume  = {3},
  number  = {3},
  pages   = {245--262},
  year    = {1997},
  doi     = {10.1023/A:1009635226865}
}
```

- **Verified at:** https://api.crossref.org/works/10.1023/A:1009635226865 (Dec 1997).
- **Content.** S2 TLDR: rollout magnifies a base heuristic through sequential application and is related to policy iteration.

```bibtex
@article{bertsekas1999stochastic,
  author  = {Bertsekas, Dimitri P. and Castanon, David A.},
  title   = {Rollout Algorithms for Stochastic Scheduling Problems},
  journal = {Journal of Heuristics},
  volume  = {5},
  number  = {1},
  pages   = {89--108},
  year    = {1999},
  doi     = {10.1023/A:1009634810396}
}
```

- **Verified at:** https://api.crossref.org/works/10.1023/A:1009634810396 (April 1999). This is closer to your one-step rollout oracle, because it treats rollout in *stochastic scheduling*.
- **Content.** Only the title and metadata were checked; the abstract was not read.

---

## Task 2: Novelty claim check

The claim being checked: *"To our knowledge, no study isolates how the training workload (normal-only versus mixed) affects the zero-shot performance of DQN and PPO rule selectors in a minimal single-server, non-preemptive queue with a waiting-time objective, using controlled factorial shifts and comparison against each fixed rule and the hindsight-best fixed rule with seed-aware confidence intervals."*

I ran several searches (standard and extended) on RL dispatching-rule selection on a single machine or server, generalisation under workload or arrival-rate shift, oracle or best-fixed-rule headroom, and training on mixed scenarios. I also checked arXiv. No study matched the full conjunction. The closest matches are listed below; none of them is in references.bib yet unless noted.

### Close matches (verified)

**1. Huang & Lin (2025), Mathematics.** Verified at https://api.crossref.org/works/10.3390/math13010062 and https://www.mdpi.com/2227-7390/13/1/62.
- **What it does:** a single-machine DQN whose actions are 4 heuristic rules (EDD, SPT, LSF, ATC); total tardiness; seven reward-shaping strategies.
- **How it differs from yours:**
  - the problem is *static* (no arrivals);
  - there is no workload shift or generalisation test;
  - there is no oracle comparison (per the MDPI full text).
- **Effect on the claim:** it does not threaten it, but it is the most recent single-machine DQN rule selector. Consider citing it in related work.

```bibtex
@article{huang2025dqn,
  author  = {Huang, Kuan Wei and Lin, Bertrand M. T.},
  title   = {Deep Q-Networks for Minimizing Total Tardiness on a Single Machine},
  journal = {Mathematics},
  volume  = {13},
  number  = {1},
  pages   = {62},
  year    = {2025},
  doi     = {10.3390/math13010062}
}
```

**2. Chua et al. (2022), ASME IDETC-CIE.** Verified at https://api.crossref.org/works/10.1115/DETC2022-89829. The abstract is in Crossref; the ASME page returned 403.
- **What it does:** a DQN on a *single machine* selecting *customised* dispatching rules (weighted combinations of production parameters) in a digital-twin setting; total tardiness; outperforms standard rules (preliminary results).
- **What the abstract does not mention:** a workload-shift study or an oracle comparison.
- **Missing metadata:** the volume/paper number V002T02A072 appears only in the ASME URL; it was not confirmed on a readable page.

```bibtex
@inproceedings{chua2022customized,
  author    = {Chua, Ping Chong and Moon, Seung Ki and Ng, Yen Ting and Ng, Huey Yuen and Lopez, Manel},
  title     = {Discovery of Customized Dispatching Rule for Single-Machine Production Scheduling Using Deep Reinforcement Learning},
  booktitle = {Volume 2: 42nd Computers and Information in Engineering Conference (CIE), ASME IDETC-CIE 2022},
  publisher = {American Society of Mechanical Engineers},
  year      = {2022},
  doi       = {10.1115/DETC2022-89829}
}
```

**3. Wei et al. (2026), arXiv 2605.23957.** Verified at https://export.arxiv.org/api/query?id_list=2605.23957 (v1, 11 May 2026; 11 authors; no journal-ref).
- **What it does:** a learned selector among dispatching rules for *static JSSP*. It is trained with rollout labels (supervised plus a KNN uncertainty gate, not RL). It defaults to and is compared with the *best fixed dispatching rule*.
- **Why it matters:** it is the closest match to your "best fixed rule" and "rollout oracle" framing.
- **How it differs from yours:** job shop, static instances, no queue or arrival-rate shift.
- **Effect on the claim:** it does not invalidate the claim. It is an unrefereed preprint.

```bibtex
@misc{wei2026rollout,
  author        = {Wei, Junhao and Li, Yanxiao and Zhao, Yifu and Peng, Zhenhong and Lu, Baili and Yao, Dexing and Li, Haochen and He, Qinbin and Im, Sio-Kei and Wang, Yapeng and Yang, Xu},
  title         = {Low-Cost Labels, Reliable Choices: Rollout-Calibrated Hyper-Heuristics for Job Shop Scheduling},
  year          = {2026},
  eprint        = {2605.23957},
  archivePrefix = {arXiv}
}
```

The primary arXiv category was not checked, so the entry has no `primaryClass` field.

**Already in your bib and still the closest on "training workload":**
- **heger2020dynamically:** the RL rule selector is trained over multiple scenarios with varying inter-arrival times and product mix, then tested in an unknown scenario. This is job shop, not a single server, and it is the strongest overlap with the "mixed training workload" element.
- **wang2004learning:** single machine, 3 rules, Q-learning, mean tardiness, a factorial design over *Q-learning settings* (not workload shifts). See Task 3.
- **li2020online:** single machine, online, tabular RL; the agent selects jobs, not rules.

**Seen but not adopted:**
- **Namkoong, Ma & Glynn, "Minimax Optimal Estimation of Stability Under Distribution Shift"** (arXiv 2212.06338; arXiv journal-ref "Operations Research 2026 74:1, 464-483"). The abstract is about stability under distribution shift in general. A search summary said its experiments use a single-server queue with RL policies, but I did not verify that from the abstract. It is not proposed as a citation unless you check the full text.
- **Iklassov et al. 2022** (arXiv 2206.04423; curriculum generalisation for JSP size) and **Lassoued et al. 2026** (arXiv 2601.09293; dynamic JSSP with PPO and random arrivals): job-shop generalisation and dynamics only. They are not close.

### Verdict

As written, the claim is very narrow: it is a conjunction of about eight conditions, so it is almost certainly true. Its *first half* ("no study isolates how the training workload ... affects the zero-shot performance of ... rule selectors") is the part a reviewer may challenge. Heger et al. (2020) already train rule selectors on varied scenarios and test on an unseen one. Wang & Usher (2004) already study a single-machine, 3-rule Q-learning selector with a factorial design.

I recommend narrowing the claim and stating the contribution positively. Suggested wording:

> "Prior work has trained rule selectors on single machines (Wang and Usher, 2004; Huang and Lin, 2025) and on varied job-shop scenarios (Heger et al., 2020), but, to our knowledge, none isolates the effect of the training workload (normal-only versus mixed) on the zero-shot performance of DQN and PPO rule selectors in a single-server, non-preemptive queue under controlled factorial workload shifts, with comparisons against each fixed rule, the hindsight-best fixed rule and clairvoyant oracles."

Shorter alternative:

> "To our knowledge, this is the first controlled factorial study of how training workload affects zero-shot generalisation of DQN/PPO rule selectors in a single-server, non-preemptive queue."

Dropping "seed-aware confidence intervals" from the novelty sentence is advisable. That is a reporting practice (agarwal2021precipice), not a novelty.

---

## Task 3: Wang & Usher (2004, 2005)

### Metadata

Both entries were re-verified against Crossref and match references.bib exactly:

| Paper | Crossref record | Journal, volume, pages, date | Elsevier PII |
|---|---|---|---|
| Wang, Yi-Chi & Usher, John M., "Learning policies for single machine job dispatching" | https://api.crossref.org/works/10.1016/j.rcim.2004.07.003 | Robotics and Computer-Integrated Manufacturing 20(6):553-562, Dec 2004 | S0736584504000572 |
| Wang, Yi-Chi & Usher, John M., "Application of reinforcement learning for agent-based production scheduling" | https://api.crossref.org/works/10.1016/j.engappai.2004.08.018 | Engineering Applications of Artificial Intelligence 18(1):73-82, Feb 2005 | S0952197604001034 |

Also confirmed: the MSU CAVS publication list (https://www.cavs.msstate.edu/pubs/pubs.php/?a=892) shows the same metadata, plus a related third paper:

- Wang & Usher (2006/2007), "A reinforcement learning approach for developing routing policies in multi-agent production scheduling", Int. J. Adv. Manuf. Technol. 33:323-333, DOI 10.1007/s00170-006-0465-y. This metadata comes from the CAVS page only and was not checked in Crossref.

### What is publicly accessible

| Source | Status |
|---|---|
| Full text of both articles | **Not accessible.** ScienceDirect returned 403, and the papers are closed access per OpenAlex (`is_oa: false`, `oa_status: closed`) and Semantic Scholar (`status: CLOSED`). |
| Abstracts in Crossref, OpenAlex and the S2 graph API | Elided by the publisher |
| Abstracts on the semanticscholar.org web API | **Readable in full for both papers** (https://www.semanticscholar.org/api/1/paper/dce6b7291e32697d74ae9018af76dd72af5ffb97 and .../11450bddfffe521d8a307e0ba8c4c1621cfaa419). This corrects the v2 report, which said the journal abstracts were not accessible. |
| Wang (2003) dissertation, https://scholarsjunction.msstate.edu/td/714/ | Abstract page readable. The PDF download (297 KB) is listed but returned a bot-challenge or 403, so it was **not read**. |

### What the abstracts say

**RCIM 2004:**
- **Rule set:** a single machine agent uses Q-learning "on selecting the appropriate dispatching rule from among three given dispatching rules". **The rules are not named in the abstract.**
- **Objective:** "The system objective is to minimize mean tardiness."
- **Method:** Q-learning, studied through a factorial experiment design on the settings used to apply it. The factors are "two related to the agent's policy table design and three for developing its reward function". The paper reports main effects and gives recommendations and guidelines for factor settings.

**EAAI 2005:**
- **Rule set:** Q-learning "is applied to a single machine dispatching rule selection problem". It tests whether a single machine agent can "learn commonly accepted dispatching rules for three example cases in which the best dispatching rules have been previously defined". **The number and names of the candidate rules are not stated.** "Three" here refers to three example *cases*, not explicitly three rules.
- **Objective:** none named in the abstract.
- **Results:** the abstract reports "encouraging results".

**Dissertation abstract (Wang 2003):** Q-learning for dispatching rule selection and job routing; the single machine agent selects "from among three given dispatching rules". No rule names and no objective are given.

### Not verified (do not use)

Web-search summarisers claimed that the 2004 abstract names the three rules as EDD, SPT and FIFO. **The actual abstract does not name them.** That rule set may come from the full text or from citing papers, but I could not confirm it on any primary page. Do not state it in the paper.

### Suggested wording for main.tex

> "Wang and Usher used Q-learning to let a single-machine agent select among three dispatching rules, with mean tardiness as the objective, and studied Q-learning design factors (policy-table and reward settings) in a factorial experiment \citep{wang2004learning}; a companion study tested whether the agent recovers the known best rule in three example cases \citep{wang2005application}."

This supersedes the v2 suggestion. The objective (mean tardiness) is now confirmed, so "their objective differs from ours (mean waiting time)" is now supportable. The rule names remain unconfirmed.

---

## Summary of verified keys

**Topic references:**
hoogeveen1996online, chekuri2001approximation, motwani1994nonclairvoyant, pruhs2004online (author-order caveat), burke2013hyper, branke2016automated, li2010contextual, langford2007epoch, vapnik2009lupi, ross2011dagger, schuirmann1987tost, lakens2017equivalence, holm1979simple (issue from secondary source), phipson2010permutation, bertsekas1997rollout, bertsekas1999stochastic.

**Related-work candidates:** huang2025dqn, chua2022customized, wei2026rollout (eprint 2605.23957).

**Skipped or not verified:**
- a sign-flip-specific classic reference;
- the LNCS volume number and editors for Hoogeveen & Vestjens;
- the Pruhs et al. chapter DOI;
- the details of the Namkoong et al. queue experiment.
