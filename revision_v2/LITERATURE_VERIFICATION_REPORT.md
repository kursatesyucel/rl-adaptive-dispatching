# Literature Verification Report (revision v2)

Date: 2026-12-09
Scope: all 37 entries in `literature/references.bib`, and every place they are cited in `paper/main.tex`. No file other than this report was changed.

## 1. Method

- **Keys.** I extracted all 37 bib keys and all keys used by `\cite*` commands in `paper/main.tex`. The two sets are identical: every entry is cited at least once, and there are no undefined keys. This differs from `citation_audit_v2.md`, which listed `fischer1993mmpp`, `henderson2018matters` and `agarwal2021precipice` as uncited. The paper now cites them at L198 and L295.
- **DOI entries (26).** Each DOI was resolved with the Crossref REST API (`https://api.crossref.org/works/<doi>`). I compared authors, title, container, volume, issue, pages and year field by field against the bib.
- **arXiv entries.** I used the arXiv export API (`export.arxiv.org/api/query?id_list=...`) for title, authors, first-version date, primary category, comments and journal-ref. This covered 2010.12367, 2605.22773, 2102.08201, 1810.12282, 1707.06347, 2407.17032 and 2108.13264, plus 1812.02341 (Cobbe) and 1709.06560 (Henderson) for abstracts.
- **Proceedings pages.** I read the `citation_*` meta tags on the official pages: NeurIPS (L2D 2020, Bradtke & Duff 1994, Agarwal 2021, Gymnasium 2025 D&B track), PMLR v97 (Cobbe), JMLR v22 (Raffin), ACSIS vol. 21 (Li et al.) and Springer (Pinedo, edition).
- **Books without DOI.** Conway et al. (1967) was checked against the Open Library search API.
- **Content.** Abstracts and TLDRs came from the Semantic Scholar batch API and OpenAlex (Little 1961 abstract). I also used three full texts:
  - Tang et al. 2026, arXiv HTML v1;
  - Li et al. 2020, ACSIS PDF;
  - Wang (2003), the dissertation abstract (MSU Scholars Junction, td/714).
  One web search covered secondary summaries of Aydin & Öztemel (2000).
- **Not accessible.** ScienceDirect and other paywalled full texts were not read, so Elsevier-published abstracts were not available through S2 or OpenAlex. This applies to Aydin 2000, Wang & Usher 2004/2005, Shahrabi 2017, Smith 1956, Schrage 1968, Lenstra 1977 and Little 1961 (abstract only). Where a verdict rests on a TLDR, a secondary summary or textbook consensus, the table says so.
- **Privacy.** Only titles, DOIs and arXiv IDs were sent to external services.

**Verdict scale.** Supported / Partially supported / Not supported / Could not check.

## 2. Summary table

"Line" refers to `paper/main.tex`. In the DOI column, "n/a" means the entry has no DOI.

| Key | Exists | Metadata issues | DOI ok | Context verdict | Note |
|---|---|---|---|---|---|
| mao2016deeprm | Yes | None (Crossref: HotNets-XV, ACM, pp. 50-56, 2016) | Yes | Supported | L71 "cluster resource management". TLDR: DeepRM packs multi-resource tasks. |
| mao2019decima | Yes | None (SIGCOMM 2019, pp. 270-288) | Yes | Supported | L71 "data-processing DAG scheduling". Abstract: dependency graphs, Spark. |
| zhang2020l2d | Yes | Minor: official NeurIPS page gives pp. 1621-1632, which the bib omits. The NeurIPS meta tag lists the last author as "Chi, Xu", while arXiv gives "Chi Xu". The bib follows arXiv, which is acceptable. | n/a (arXiv eprint given) | Supported | L72-73. Disjunctive graph + GNN for JSSP. |
| kayhan2023review | Yes | None (JIM 34(3):905-929; online 2021, issue 2023) | Yes | Supported | L74. Review of RL in machine scheduling (title and TLDR). |
| zhang2020rlscheduler | Yes | None (SC20, IEEE, pp. 1-15) | Yes | Supported | L72 "evaluation on unseen traces". Abstract: "perform stably even when applied to unseen workloads". |
| dai2022queueing | Yes | None (Stoch. Syst. 12(1):30-67, 2022) | Yes | Supported | L73. Abstract: PPO on a parallel-server system and multiclass queueing networks. |
| kuhnle2021adaptive | Yes | None (JIM 32(3):855-876; online 2020) | Yes | Supported | L89. Abstract: RL for "order dispatching in a complex job shop". |
| aydin2000dynamic | Yes | None (RAS 33(2-3):169-178, Nov 2000) | Yes | Supported for rule selection; "Q-learning variant" only secondary | L41, L78. TLDR: agent "selects the most appropriate priority rule according to the shop conditions in real time". Secondary sources name the algorithm Q-III, a Q-learning variant. No abstract or full text was readable. |
| wang2004learning | Yes | None (RCIM 20(6):553-562, Dec 2004) | Yes | Partially supported | L41, L79-82. Single-machine Q-learning rule selection is supported by the TLDR. "Three rules" is supported by the Wang (2003) dissertation abstract, not by the article itself. "Their objectives differ from ours" was not verified, because no source names the objective. The paper says "we could verify only the abstracts", but the journal abstracts were **not** accessible: only S2 TLDRs and the dissertation abstract were. |
| wang2005application | Yes | None (EAAI 18(1):73-82, Feb 2005) | Yes | Partially supported | Same sentence. The TLDR mentions agent-based production scheduling and "three example cases in which the best dispatching rules have been previously defined". Single machine and "three rules" are only inferred from the dissertation. |
| shahrabi2017reinforcement | Yes | None (CAIE 110:75-82, Aug 2017) | Yes | Supported (TLDR level) | L91-92 "tune a metaheuristic rather than select rules". The title ("parameter estimation") and TLDR (Q-factor RL enhances a DJSS scheduling method) support this. That the tuned method is a VNS metaheuristic rests on secondary summaries; the full text was not read. |
| shiue2018realtime | Yes | None (CAIE 125:604-614, Nov 2018) | Yes | Supported | L82-83. Abstract: Q-learning RL module within a multiple-dispatching-rules (MDR) mechanism. |
| luo2020dynamic | Yes | None (ASOC 91:106208, Jun 2020) | Yes | Supported | L41, L67, L83-84. Abstract: DQN trained with double DQN and soft target update, six composite rules, DFJSP with new job insertions. |
| heger2020dynamically | Yes | None (WSC 2020, IEEE, pp. 1608-1618) | Yes | Supported | L41, L67, L84-86. Abstract covers the RL hyper-heuristic selecting sequencing rules, training scenarios with varying inter-arrival times and product mix, and an unknown test scenario. "Randomised scenarios" is a mild paraphrase of "multiple training scenarios considering stochastic influences". |
| li2020online | Yes | None. The bib now has vol. 21 and publisher PTI. Crossref lists IEEE as the registrant; either is defensible. | Yes | Supported | L88-89 "tabular RL methods ... total tardiness". The PDF confirms a Q table. The action selects a job by queue position, with preemption allowed, so this is **not** rule selection. The sentence does not claim that it is, but it sits in the "Learned rule selection" paragraph. |
| tang2026flexible | Yes (arXiv 2605.22773v1, 21 May 2026, 5 authors, cs.AI) | None (preprint only) | n/a | Supported | L86-87. Full text: PPO; action space of 5 sequencing x 2 routing rules = 10 "rule pairs"; test: "dataset specifications remain identical to those used during training, while the job arrival realizations ... are resampled independently". The source is internally inconsistent: its abstract says total completion time, its body says makespan. Non-peer-reviewed preprint. |
| zaki2021improper | Yes (arXiv 2102.08201v3) | None. No peer-reviewed version found in a Crossref title search. | n/a | Supported | L90-91. Abstract: improper mixtures of M base controllers; experiments on an inverted pendulum and "a constrained queueing task". |
| smith1956various | Yes | None (NRLQ 3(1-2):59-66, 1956) | Yes | Supported (textbook consensus; primary not read) | L94-95, L505. Smith's ratio rule (WSPT) gives SPT for unit weights on a static single machine. |
| schrage1968proof | Yes | None. Crossref title has the prefix "Letter to the Editor—", which is conventionally dropped. | Yes | Supported (title + standard result; letter not read) | L95-96 "With arrivals, preemptive SRPT minimises mean flow time". This is the standard attribution. |
| lenstra1977complexity | Yes | Minor: Crossref types it as a book chapter in *Studies in Integer Programming* (Annals of Discrete Mathematics, vol. 1). The bib uses `@article` with no volume issue. | Yes | Supported (TLDR + standard attribution; 1977 text not read) | L96-97. The text says only "NP-hard" (not "strongly"), which is safe. |
| pinedo2022scheduling | Yes | None. Springer page confirms 6th edition, Cham, 2022. | Yes | Supported (standard textbook result; chapter not read) | L99-100. EDD and maximum lateness (Jackson's rule). |
| harcholbalter2013performance | Yes | None (CUP 2013, subtitle matches) | Yes | Supported | L101. Generic "standard reference". |
| conway1967theory | Yes | None (Open Library: Conway, Maxwell, Miller; Addison-Wesley; Reading, Mass.; 1967) | n/a | Supported | L101. Generic "standard reference for priority rules". |
| little1961proof | Yes | None (OR 9(3):383-387, Jun 1961) | Yes | Supported | L101-103. The current wording says Little's law "itself is a statement about long-run averages", which matches the abstract (strictly stationary means, L = λW). The earlier PARTIAL concern has been fixed in the text. |
| fischer1993mmpp | Yes | None (Perf. Eval. 18(2):149-171, Sep 1993) | Yes | Supported | L198. MMPP and bursty traffic; the cookbook collects MMPP results. |
| cobbe2019quantifying | Yes | None (PMLR 97:1282-1289) | n/a (no DOI; correct for PMLR) | Supported | L106. Abstract: "agents overfit to surprisingly large training sets". |
| kirk2023survey | Yes | None (JAIR 76:201-264, 2023) | Yes | Supported | L106-107. Abstract: "unifying formalism ... for discussing different ZSG problems". |
| tobin2017domain | Yes | None (IROS 2017, pp. 23-30) | Yes | Supported | L108. Domain randomisation. |
| packer2018assessing | Yes (arXiv 1810.12282v2) | None. No journal-ref, so citing arXiv is correct. | n/a | Supported | L106. Abstract: "agents often fail to generalize beyond the environment they were trained in". |
| mnih2015human | Yes | None (Nature 518(7540):529-533, 19 authors match) | Yes | Supported | L247. DQN. |
| schulman2017ppo | Yes | None (arXiv 1707.06347, 5 authors) | n/a | Supported | L247. PPO. |
| raffin2021sb3 | Yes | None (JMLR 22(268):1-8, 6 authors) | n/a | Supported | L248. |
| towers2024gymnasium | Yes | **Outdated.** The paper is now published: NeurIPS 2025 Datasets & Benchmarks Track, *Advances in NeurIPS* 38, pp. 163114-163129, DOI 10.52202/085713-4916 (Crossref; proceedings page dated 2026-04-23). The proceedings author order differs from arXiv: Terry is 11th, not 3rd. | n/a in bib (DOI available) | Supported | L248. Gymnasium API. |
| sutton1999between | Yes | None (AIJ 112(1-2):181-211) | Yes | Supported | L180. SMDP/options. |
| bradtke1994continuous | Yes | None (NIPS 7, 1994; no pages on the official page) | n/a | Supported | L180. Abstract: RL for semi-Markov decision problems. |
| henderson2018matters | Yes | Minor: no `number = {1}` (Crossref: AAAI 32(1)); no pages in Crossref. | Yes | Supported | L295. Abstract: variance intrinsic to the methods; significance and reporting. |
| agarwal2021precipice | Yes | Minor: official NeurIPS page gives pp. 29304-29320, which the bib omits. | n/a (arXiv eprint given) | Supported | L295. Abstract: few-run point estimates ignore statistical uncertainty. |

**Totals.**
- **Existence:** 37 of 37 entries exist. None looks fabricated. Every DOI (26) resolves to the work described, with matching authors, title, venue, volume, issue, pages and year.
- **Metadata:** 1 entry is outdated (towers2024gymnasium, now formally published). 4 have optional minor improvements (zhang2020l2d, agarwal2021precipice, henderson2018matters, lenstra1977complexity).
- **Context:** 35 Supported, 7 of which rest on secondary or textbook-level evidence because the primary text was not read: aydin2000dynamic, shahrabi2017reinforcement, smith1956various, schrage1968proof, lenstra1977complexity, pinedo2022scheduling, little1961proof (abstract only). 2 are Partially supported (wang2004learning, wang2005application). 0 Not supported.

## 3. Recommended corrections (not applied)

### 3.1 Bibliography

1. **towers2024gymnasium.** Replace the `@misc` arXiv entry with the published version:
   `@inproceedings{..., booktitle = {Advances in Neural Information Processing Systems (Datasets and Benchmarks Track)}, volume = {38}, pages = {163114--163129}, year = {2025}, doi = {10.52202/085713-4916}}`.
   Use the proceedings author order: Towers, Kwiatkowski, Balis, De Cola, Deleu, Goulão, Kallinteris, Krimmel, KG, Perez-Vicente, Terry, Pierré, Schulhoff, Tai, Tan, Younis. Crossref swaps Kallinteris's given and family names, so keep "Kallinteris, Andreas". If you prefer to keep the arXiv form, at least update the `note`.
2. **zhang2020l2d.** Optionally add `pages = {1621--1632}` (official NeurIPS page). Keep the "Xu, Chi" author form, which matches arXiv; the NeurIPS meta tag appears to swap the names.
3. **agarwal2021precipice.** Optionally add `pages = {29304--29320}` (official NeurIPS page).
4. **henderson2018matters.** Optionally add `number = {1}`. Crossref lists AAAI vol. 32, issue 1, with no pages.
5. **lenstra1977complexity.** Optionally change to `@incollection`:
   `booktitle = {Studies in Integer Programming}`, `series = {Annals of Discrete Mathematics}`, `volume = {1}`, `publisher = {Elsevier}`.
   This matches the Crossref type (book chapter). The current form is common and not wrong.
6. **tang2026flexible.** No change is required. Note that it is an unrefereed preprint, and that its abstract (total completion time) contradicts its body (makespan). Check for a published version before submission.
7. **zaki2021improper** and **packer2018assessing.** No published versions were found. Keep them as arXiv entries.

### 3.2 Text (paper/main.tex)

1. **L80-82 (Wang & Usher).** The hedge "we could verify only the abstracts" is inaccurate: the journal abstracts were not accessible. The evidence is an S2 TLDR plus the first author's 2003 dissertation abstract. The claim "their objectives differ from ours" is also not verifiable from any accessible source. Suggested wording:
   > Wang and Usher studied single-machine dispatching with Q-learning selecting among three rules \citep{wang2004learning,wang2005application}; this is the closest structural match to our setting, although we could access only summaries of these papers (and the first author's dissertation abstract), not their exact rule set, objectives or learning details.
2. **L78 (Aydin & Öztemel).** "a Q-learning variant" rests on secondary summaries (Q-III). Either keep it and accept the risk, or write "used an RL agent to select priority rules in a dynamic job shop", which the TLDR fully supports.
3. **L88-89 (Li et al. 2020).** Optional: add "(the agent selects jobs directly, with preemption allowed)". The citation sits in the "Learned rule selection" paragraph, and readers may otherwise take it as a rule-selection method.
4. **L91-92 (Shahrabi et al. 2017).** No change needed. "Metaheuristic" (VNS) is confirmed only by secondary summaries. "Tune the parameters of a scheduling method" would be fully supported by the title and TLDR.
5. **All other citation sentences** are supported as written. The Little (1961) and Zaki et al. (2021) wording issues raised in `citation_audit_v2.md` have already been fixed in the current text.
