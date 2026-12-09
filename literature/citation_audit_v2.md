# Citation Audit v2 — `paper/main.tex` vs `literature/references.bib`

Access date: 2026-12-07. Scope: all 34 keys cited in `main.tex`. No changes were made to the paper or the .bib.

**Sources used.** Crossref REST API (`api.crossref.org/works/<DOI>`), used for every DOI-bearing entry. arXiv export API (metadata, abstracts, primary category). Full-text arXiv HTML for tang2026flexible. Official proceedings pages: PMLR (cobbe), JMLR (raffin), NeurIPS 1994 (bradtke, abstract included). The ACSIS page and full PDF for li2020online. The Semantic Scholar batch API for abstracts and TLDRs. OpenAlex (abstract of little1961proof). The CWI technical-report version of lenstra1977complexity (ir.cwi.nl/pub/9725, report BW 43/75, 32 pp.). The MSU dissertation landing page for Wang (2003). Open Library (conway1967theory).

**What could not be reached.** ScienceDirect, the Bohrium and CORE mirrors, and the MSU dissertation PDF all returned 403 or a bot wall. Wang & Usher (2004, 2005), Aydin & Öztemel (2000) and Shahrabi et al. (2017) were therefore checked only through abstracts, TLDRs and secondary summaries. Their full texts were not read.

Status legend. Bib: **OK** = all fields match the authoritative record; **MINOR** = acceptable, optional improvement; **FIX** = field missing or wrong. Claim: SUPPORTED / PARTIAL / NOT SUPPORTED / UNVERIFIABLE.

## 1. Summary table

| Key | Bib status | Claim status | Notes |
|---|---|---|---|
| aydin2000dynamic | OK (Crossref: RAS 33(2-3):169-178, Nov 2000) | SUPPORTED | L41, L77. "Q-learning variant to select priority rules in a dynamic job shop". The S2 TLDR says the agent "selects the most appropriate priority rule according to the shop conditions". Secondary summaries name the algorithm "Q-III", a Q-learning variant. Full text not read. |
| wang2004learning | OK (Crossref: RCIM 20(6):553-562, Dec 2004) | PARTIAL | L41, L78-81. Confirmed: single machine, Q-learning, selects among **three** rules (MSU dissertation abstract and S2 TLDR, which describes a "single machine dispatching rule selection problem" with a factorial study of Q-learning settings). **"Tabular" not confirmed** by any accessible text. "Tardiness-oriented" rests only on one secondary listing ("minimizing mean tardiness") seen in a search snippet; the dissertation abstract itself mentions no objective. Rule set unverified, which the paper already admits. |
| wang2005application | OK (Crossref: EAAI 18(1):73-82, Feb 2005) | PARTIAL | Same sentence. The S2 TLDR and a secondary summary say a machine agent selects among three rules, and that "three example cases in which the best dispatching rules have been previously defined" were used, one per system objective. Single machine and three rules: supported. Tabular and tardiness-oriented: not confirmed. |
| luo2020dynamic | OK (Crossref: ASOC 91:106208, 2020) | SUPPORTED | L41, L66, L82. Abstract: DQN with double DQN and soft target update, **six composite rules**, DFJSP with new job insertions, total tardiness, tested on many production configurations. |
| heger2020dynamically | OK (Crossref: WSC 2020, IEEE, pp. 1608-1618) | SUPPORTED | L41, L66, L83-85. Abstract: an RL hyper-heuristic selects a sequencing rule from the system status. It is trained on "multiple training scenarios considering stochastic influences, such as varying inter arrival time or customers changing the product mix". "Using the trained policy in an unknown scenario ... providing robust performance". All three parts of the claim are covered. |
| tang2026flexible | OK (arXiv 2605.22773v1, 21 May 2026, 5 authors, primary cs.AI) | SUPPORTED | L85-86. Full text: PPO with MLPs. The action is one of **10 dispatching rules**, each a sequencing+routing pair such as "FIFO + MINC" or "LPT + MIN", so "rule pairs" is accurate. Test protocol, quoted: "For each configuration, the dataset specifications remain identical to those used during training, while the job arrival realizations ... are resampled independently." This supports "evaluated on the same arrival configurations used in training". The paper's body uses makespan as the objective, while its abstract says "total completion time". This inconsistency is in the source and does not affect our sentence. |
| li2020online | **FIX** (volume missing) | SUPPORTED | L87-88. ACSIS page and PDF: Q-learning, Sarsa, Watkins's Q(λ) and Sarsa(λ) for online single-machine scheduling under total tardiness. The PDF states Q-values "are stored in a look-up table called Q table", which confirms "tabular". Note that their action selects a queue position (a job), not a rule, and that preemption is allowed. The sentence does not claim otherwise, but it sits in the "Learned rule selection" paragraph. |
| zaki2021improper | OK (arXiv 2102.08201v3; no published version found via Crossref) | SUPPORTED (minor wording) | L89. Abstract: a learner "given M base controllers ... combine[s] them" via "improper mixtures". The experiments are an inverted pendulum and **one** "constrained queueing task". "Queueing tasks" (plural) slightly overstates; "a queueing task" is exact. |
| shahrabi2017reinforcement | OK (Crossref: CAIE 110:75-82, Aug 2017) | SUPPORTED | L90. S2 TLDR and the Peeref/Bohrium abstract summaries: a Q-factor RL method tunes the parameters of a variable neighborhood search scheduler, for a dynamic job shop with random arrivals and breakdowns. "Tune a metaheuristic rather than select rules" is accurate. Full text not read. |
| shiue2018realtime | OK (Crossref: CAIE 125:604-614, Nov 2018) | SUPPORTED | L81. Abstract: Q-learning-based RL module within a multiple-dispatching-rules (MDRs) RTS mechanism. |
| kuhnle2021adaptive | OK (Crossref: JIM 32(3):855-876, online 2020, issue Mar 2021) | SUPPORTED | L88. Abstract: RL design for an adaptive production control system, "order dispatching in a complex job shop". |
| mao2016deeprm | OK (Crossref: HotNets-XV, ACM, pp. 50-56, 2016) | SUPPORTED | L70. DeepRM: multi-resource cluster packing (S2 TLDR). |
| mao2019decima | OK (Crossref: SIGCOMM 2019, pp. 270-288) | SUPPORTED | L70. Abstract: Decima, scheduling of dependency-graph data-processing jobs (Spark). |
| zhang2020rlscheduler | OK (Crossref: SC20, IEEE, pp. 1-15) | SUPPORTED | L70-71. Abstract: "the learned models perform stably even when applied to unseen workloads". The paper says "unseen traces", which is acceptable. |
| zhang2020l2d | OK (NeurIPS 33; arXiv 2010.12367; pages omitted) | SUPPORTED | L71-72. Abstract: disjunctive-graph representation with a GNN, learning PDRs for JSSP. |
| dai2022queueing | OK (Crossref: Stoch. Syst. 12(1):30-67, Mar 2022) | SUPPORTED | L72. Abstract: PPO for a parallel-server system and multiclass queueing networks. |
| kayhan2023review | OK (Crossref: JIM 34(3):905-929; online Oct 2021, issue Mar 2023) | SUPPORTED | L73. Review of RL in machine scheduling (title and S2 TLDR). |
| smith1956various | OK (Crossref: NRLQ 3(1-2):59-66, 1956) | SUPPORTED | L92-93, L370. Smith's ratio rule; with unit weights it reduces to SPT for a static job set. This is the standard attribution. Abstract and full text were not available, so the check rests on the title and textbook consensus. |
| schrage1968proof | OK (Crossref: OR 16(3):687-690, Jun 1968; Crossref title carries the prefix "Letter to the Editor—") | SUPPORTED | L93-94. Title: "A Proof of the Optimality of the SRPT Discipline". Secondary sources (e.g. SRPT diffusion-limit and multiserver-SRPT papers) say Schrage showed SRPT minimises the number in system at every time, hence mean response/flow time, for a single server with arbitrary arrivals. Original letter not read. |
| lenstra1977complexity | OK (Crossref: Annals of Discrete Mathematics 1:343-362, 1977; Crossref types it as a book chapter in *Studies in Integer Programming*) | SUPPORTED (with caveat) | L94-95. The CWI 1975 report version shows NP-completeness of the single-machine problem with release dates, unit weights and ΣC_j (Table III: "KNAPSACK ∝ n\|1\|r_j≥0, w_j=1\|Σw_jC_j"). KNAPSACK gives only ordinary NP-hardness. The **strong** NP-hardness is credited to Lenstra et al. (1977) by secondary sources, which I found for the weighted case. The 1977 journal text itself was not readable. Attribution is standard; keep it. |
| pinedo2022scheduling | OK (Crossref: Springer, Cham, 2022, subtitle "Theory, Algorithms, and Systems"; edition number not in Crossref) | SUPPORTED | L96-97. EDD optimality for Lmax (Jackson's rule) is a standard textbook result. Chapter not read. |
| conway1967theory | OK (Open Library: Conway, Maxwell, Miller, *Theory of Scheduling*, Addison-Wesley, 1967; no DOI) | SUPPORTED | L98. Standard reference for priority rules. |
| harcholbalter2013performance | OK (Crossref: CUP, 2013, subtitle "Queueing Theory in Action") | SUPPORTED | L98. Standard M/G/1 scheduling text. |
| little1961proof | OK (Crossref: OR 9(3):383-387, Jun 1961) | PARTIAL | L98-99. "Little's law relates the time-integral of queue length to total waiting time." Little (1961) proves the **stationary-means** result L = λW under strict stationarity and metric transitivity (OpenAlex abstract). The identity actually used in the paper, ∫Q dt = Σ(s_i − a_i) on a finite sample path, is the elementary sample-path counterpart, not what Little 1961 proves. See the suggested rewording. |
| cobbe2019quantifying | OK (PMLR 97:1282-1289, ICML 2019, 5 authors) | SUPPORTED | L102. Abstract: "agents overfit to surprisingly large training sets" (CoinRun). |
| packer2018assessing | OK (arXiv 1810.12282v2, 6 authors, no journal-ref) | SUPPORTED | L102. Abstract: "agents often fail to generalize beyond the environment they were trained in". |
| kirk2023survey | OK (arXiv v6 journal-ref and Crossref: JAIR 76:201-264, 2023, DOI 10.1613/jair.1.14174) | SUPPORTED | L102-103. Abstract: "a unifying formalism and terminology for discussing different ZSG problems". The survey formalises generalisation over training and testing context sets. |
| tobin2017domain | OK (Crossref: IROS 2017, IEEE, pp. 23-30) | SUPPORTED | L103-104. Abstract: training by "randomizing rendering in the simulator" for sim-to-real transfer. "Standard way to seek robustness" is a fair characterisation. |
| bradtke1994continuous | OK (NeurIPS official page: NIPS 7, 1994, Bradtke & Duff; no pages shown) | SUPPORTED | L150-151. Abstract: Q-learning, TD and RTDP adapted to semi-Markov decision problems, with a queueing demo. |
| sutton1999between | OK (Crossref: AIJ 112(1-2):181-211, Aug 1999) | SUPPORTED | L150-151. The options framework is built on SMDP theory with variable-duration actions. |
| mnih2015human | OK (Crossref: Nature 518(7540):529-533, 19 authors match) | SUPPORTED | L210. DQN. |
| schulman2017ppo | OK (arXiv 1707.06347, 5 authors) | SUPPORTED | L210. PPO. |
| raffin2021sb3 | OK (JMLR 22(268):1-8, 2021, 6 authors) | SUPPORTED | L211. Stable-Baselines3. |
| towers2024gymnasium | MINOR (arXiv 2407.17032v4, 16 authors match; v4 comment "Accepted at NeurIPS Datasets and Benchmarks 2025") | SUPPORTED | L211. Gymnasium API. The final proceedings metadata was not checked, so citing the arXiv version is acceptable. |

**Totals: 34 keys cited.** Bibliographic data: 32 OK, 1 FIX (li2020online), 1 MINOR (towers2024gymnasium). No fabricated or unresolvable entries. Claims: 30 SUPPORTED, 3 PARTIAL (wang2004learning, wang2005application, little1961proof), 1 SUPPORTED with a wording nit (zaki2021improper), 0 NOT SUPPORTED.

## 2. `.bib` entries NOT cited in `main.tex`

- fischer1993mmpp
- henderson2018matters
- agarwal2021precipice

## 3. Corrections needed

### 3.1 Bibliographic field fixes

1. **li2020online.** Add `volume = {21}`. The ACSIS page reads "ACSIS, Vol. 21, pages 277–283", and Crossref also lists volume 21. Optionally replace `publisher = {IEEE}` with `publisher = {Polish Information Processing Society (PTI)}`, since the ACSIS page names PTI as the series publisher. Crossref lists IEEE as the registering member, so either value is defensible. Optional: `editor = {Ganzha, M. and Maciaszek, L. and Paprzycki, M.}`.
2. Optional, no error:
   - **towers2024gymnasium:** switch to the NeurIPS 2025 Datasets & Benchmarks proceedings entry once its metadata is confirmed.
   - **lenstra1977complexity:** could be typed `@incollection` (booktitle *Studies in Integer Programming*, series Annals of Discrete Mathematics, vol. 1, Elsevier) to match Crossref. The current `@article` form is common and acceptable.
   - **schrage1968proof:** the official title carries the prefix "Letter to the Editor—". Keeping it out is conventional.

### 3.2 Claim-sentence fixes

1. **wang2004learning / wang2005application** (main.tex L77-81). "Tabular" is not confirmed by any accessible source, and "tardiness-oriented" rests on one secondary snippet. Suggested rewording:
   > Wang and Usher studied single-machine dispatching in which a Q-learning agent selects among three dispatching rules \citep{wang2004learning,wang2005application}; this is the closest structural match to our setting, although their performance objectives differ from our waiting-time objective and we could not verify their exact rule set.

   If you want to keep "tardiness", soften it to "their objectives included tardiness measures" only after checking the full text.
2. **little1961proof** (L98-99). Suggested rewording:
   > Little's law $L=\lambda W$ \citep{little1961proof} links mean queue length and mean waiting time; we use its elementary sample-path form, in which the time-integral of queue length equals total waiting time.

   Alternatively, drop the citation from the identity in the Method section, since the identity is proved directly there.
3. **zaki2021improper** (L89). Change "in queueing tasks" to "including a constrained queueing task". Its experiments are one inverted pendulum and one queueing task.
4. **lenstra1977complexity** (L94-95). No change required. If a reviewer asks for direct evidence of *strong* NP-hardness, add Garey & Johnson (1979), problem SS4, which a secondary source cites for this. That entry would need verifying first.
5. **li2020online** (L87-88). No change required. If you want precision, add "(selecting jobs by queue position, with preemption)", so readers do not take it as a rule-selection method.

### 3.3 Differences from the earlier `verification_log.md`

- The log's metadata was reproduced for all entries. The only omission found is the missing volume 21 in li2020online.
- The log's note on tang2026flexible ("10 rule pairs; test = same configs with resampled arrivals") was confirmed from the full text.
- New: Little (1961) proves the stationary-means form, not the sample-path identity, so that claim is PARTIAL.
- New: the CWI report version of Lenstra et al. proves NP-completeness via KNAPSACK, which is ordinary, not strong, hardness. The "strongly" qualifier relies on the 1977 journal version and secondary attribution.
- New: li2020online is confirmed tabular (Q table) from the PDF.
