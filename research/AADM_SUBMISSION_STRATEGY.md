# AADM submission strategy — working draft

**Status:** Internal planning note, not a submission or a claim of novelty. Work remains on `codex/temporal-network-uncertainty`; do not push to `main`.

**Updated after the xDF diagnostic:** The published xDF baseline's performance depends strongly on both its assumptions and the sample length. At n=1,000, phi=0.60, and 2,000 Gaussian windows, the all-lag MATLAB default with Bonferroni intervals covered all pairs in 94.05% of windows (MC SE 0.53%; approximate MC 95% interval 93.0%–95.1%). At n=250 it covered 92.45%. With standardized Student-t5 innovations, coverage stayed around 69%–73% from n=250 to n=1,000. A source comparison found and corrected an off-by-one error in the retained cross-correlation lags before rerunning the core cases. Thus, xDF is a useful baseline for its stationary-Gaussian setting, but it is not a general fix for the app's diverse financial data; the Python translation also still needs a numerical MATLAB parity check. Near-threshold edge recall remains low. Details and exact commands are in `AADM_RESEARCH_AUDIT.md` and `xdf_diagnostic.py`.

**Updated after the 1,000-window benchmark grid:** At n=250 with 12 assets and 66 pair intervals, the current fixed-block procedure covered all correlations in 63.9%–86.7% of windows across AR(1), Student-t5, GARCH-like, regime-shift, and iid Gaussian designs. Circular/stationary bootstraps with Politis–White selected lengths and a HAC/Bonferroni baseline also fell short in this grid; Fisher-z Bonferroni was near nominal only under iid Gaussian assumptions. For the fixed-block procedure at phi=0.60, coverage increased from 67.1% at n=100 to 86.1% at n=1,000, and fell from 77.7% with 15 pairs to 56.2% with 190 pairs. An additional 1,000-window sweep of HAC and Fisher baselines across n=100–1,000 and 15–190 pairs found Fisher intervals far below nominal under AR(1)/Student-t5, while HAC improved with n but remained below nominal in larger families. These results argue against keeping inferential edge labels in the paper. The focused results and explicit limitations are in `AADM_RESEARCH_AUDIT.md` and the CSVs under `research/`.

## Decision from the audit

MarketMesh does not currently have an original discrete-mathematics theorem, new graph algorithm, or validated statistical inference method to support an AADM original-research article. The simultaneous bootstrap has failed its nominal coverage checks under persistent Gaussian, heavy-tailed, and volatility-clustered synthetic returns; observed 95% all-pair coverage ranged from 44% to 89% across the documented settings, and fell to 44% with 190 pair intervals in a 20-asset stress case. The closest honest AADM article route is a narrow expository/survey-style teaching paper that uses MarketMesh as a reproducibility aid. AADM says it welcomes expository articles, but its author instructions list Research Article, Survey/Critical Survey, and Review rather than a separate Expository category. Confirm the article type with the editor before formatting a full submission.

This is not a workaround to claim research novelty. It is a different, lower-claim article type, and acceptance is still uncertain. If AADM requires an original result for the proposed article, the team must first do a new mathematical or statistical research project and obtain expert review.

## Proposed contribution and boundary

**Defensible expository contribution:** a coherent worked teaching sequence that starts with real, aligned equity closes, defines a thresholded correlation graph precisely, and demonstrates how standard graph concepts change as the cutoff changes. The app and downloadable exercises make the mathematics reproducible. The paper would not claim to invent graph theory, improve market prediction, measure causal links, establish learning gains, or provide valid edge-confidence intervals.

A stronger mathematical spine for this exposition is the graph consequence of correlation transitivity. Regard each centered, standardized return column as a unit vector, so its Pearson correlation with another column is their inner product. If \(\rho_{uv}\geq\tau\) and \(\rho_{vw}\geq\tau\), the spherical angle from \(u\) to \(v\) and from \(v\) to \(w\) is at most \(\arccos\tau\). The spherical triangle inequality gives

\[
\rho_{uw}\geq \cos(2\arccos\tau)=2\tau^2-1.
\]

Thus, for \(\tau\geq 1/\sqrt{2}\), every two-step path in the positive threshold graph \(G_\tau\) has endpoints joined in \(G_{2\tau^2-1}\). Equivalently, the neighbors of each vertex in \(G_\tau\) form a clique in the lower-threshold graph \(G_{2\tau^2-1}\). This is a useful teaching proposition, **not a new theorem claim**: the underlying correlation-transitivity bound is established in the literature (including Eq. (9) of Masuda et al., 2025). The article could explain its geometric proof, graph translation, and limits in the MarketMesh setting.

The useful mathematical teaching point is threshold sensitivity. On the included NSE sample, the four IT names TCS, INFY, WIPRO, and HCLTECH form a 4-clique at threshold 0.50; the other six stocks are isolated at that cutoff. At threshold 0.30 the ten-vertex graph has 11 edges and two components, with component sizes 6 and 4. At 0.80 it has no edges and ten components. This is a worked example of a graph being determined by the relation rule, not an inference about the whole market.

## Proposed title

**Correlation Transitivity in Thresholded Stock Graphs: A Reproducible Exposition**

## Draft abstract (157 words)

Correlation networks convert pairwise measurements into threshold graphs, but the edge rule can obscure constraints inherited from a valid correlation matrix. We give an expository graph-theoretic derivation of the established correlation-transitivity bound: if two correlations sharing a variable are at least \(\tau\), then the third is at least \(2\tau^2-1\). For \(\tau\geq1/\sqrt{2}\), this implies that every two-step path in the positive threshold graph \(G_\tau\) joins vertices connected at threshold \(2\tau^2-1\). We work the result through ten National Stock Exchange of India equities using 61 aligned daily returns from January 1 to March 28, 2024. At \(\tau=0.71\), INFY has three neighbors, and their pair correlations (0.610, 0.639, 0.705) exceed the implied lower bound 0.0082. We then show threshold sensitivity: edge count falls from 11 to 0 and components rise from 2 to 10 as \(\tau\) moves from 0.30 to 0.80. The companion application supports reproducible graph exercises. We claim no new theorem, calibrated inference, causal interpretation, or predictive value.

## Draft structure

1. **Introduction and scope.** State the educational question and explicit article type. Explain why one consistent dataset is used to connect definitions and algorithms.
2. **Data and relation rule.** Source, dates, symbols, handling of missing dates, returns formula, Pearson estimator, positive-only edge rule, and the fact that the root NSE files use unadjusted close prices. State that this is a short classroom sample, not a representative market study.
3. **Worked graph.** Give a small, legible correlation table for selected pairs and the exact adjacency matrix for the \(\tau=0.50\) graph. Verify the four-stock clique from the six pairwise coefficients.
4. **Threshold sweep.** Provide a table/figure for \(\tau\in\{0.30,0.40,0.50,0.65,0.80\}\), with edge count, component count, and component-size distribution. Explain why these are properties of this sample and cutoff.
5. **Correlation transitivity as a graph proposition.** State/prove the standard angular bound and derive \(G_\tau^2\subseteq G_{2\tau^2-1}\) when \(\tau\geq1/\sqrt2\). Verify it on the sample at \(\tau=0.71\): INFY links to TCS (0.739), WIPRO (0.727), and HCLTECH (0.711); the induced neighbor pairs have correlations 0.610, 0.639, and 0.705, all above \(2(0.71)^2-1=0.0082\). Clearly attribute the underlying correlation-transitivity inequality and do not claim it as an original theorem.
6. **Other graph concepts on one example.** Demonstrate degree and components; use a tiny explicit graph or the sample adjacency matrix to show \((A^n)_{ij}\) walk counts. Include Euler's degree criterion only if the chosen example cleanly demonstrates it. Do not pad the paper by listing every feature in the app.
7. **Reproducible teaching material.** Describe the app, provide a short run procedure, an exercise sequence, and answer key/repository archive. Do not claim student learning outcomes without an evaluation study.
8. **Limitations and conclusion.** Correlation is not causation; hard thresholds are sensitive; the sample is small, short, unadjusted, and survivorship-limited; this is an exposition and software artifact, not a finance finding.

## Remove from the current manuscript

- The current uncertainty method and any nominal 95% / `supported-edge` research claim until the method is corrected and independently validated.
- CRT cycle alignment and the recurrence laboratory: they do not advance this article's central graph-theory teaching sequence. Preserve them in the application, but not in this paper.
- Long lists of standard graph functions, algorithm names, test oracles, and implementation classes that do not answer the article's question.
- Claims that the app is "syllabus-faithful" or "classroom-defensible" as evidence of learning; no classroom evaluation is currently reported.
- The current draft's overlong abstract, 12 keywords, filler prose, inconsistent date range, and loosely supported claims about sectors or structural importance.

## Journal compliance and decision gates

- The current internal exposition draft now has an abstract under 250 words, five keywords, MSC 05C90/05C82, numbered citations, an alphabetized eight-item reference list, and four brief exercises with answers. The title is in title case. This is preliminary format compliance only; author identities are placeholders, data rights remain unchecked, and the draft is not a Survey/Critical Survey because it has no systematic search strategy or broad state-of-the-art synthesis.
- Ask the editor whether a focused expository teaching article should be submitted as a Survey/Critical Survey or another category; the aims page welcomes exposition, while the author page does not show a separate expository submission type.
- Reduce the abstract to at most 250 words; supply current MSC and 3–6 keywords; use numbered citations and alphabetize the references as AADM requests.
- Candidate MSC: **05C90** (Applications of graph theory), perhaps **05C82** (small-world graphs/complex networks) if the editor agrees it matches the exposition. Confirm codes against the current MSC and article emphasis.
- A 2025, 39-page Physics Reports review already surveys correlation-network construction and thresholding broadly. Recent AADM graph papers also define graph concepts and prove properties. AADM expository scope therefore does not itself make this article original; distinguish it through the graph-theory teaching sequence, worked calculations, exercises, and reproducible artifact, while citing the review rather than repeating it. Because its article-type list omits a standalone exposition and the current eight-reference draft is not yet a critical survey, ask the editor about category and fit before expanding it.
- Do not submit until all authors approve the new text, confirm authorship/affiliations and prior-submission status, check data redistribution terms, and a graph-theory instructor has reviewed the mathematics and exercises.

## Acceptance-oriented next steps

1. **Do not submit the current original-research manuscript.** Its claims are mainly implementation and syllabus coverage, while the uncertainty feature has failed calibration checks. Adding xDF does not solve the contribution gap: it is an established estimator, and our diagnostics do not establish it as calibrated across the financial-return settings the app may encounter.
2. **Use the prepared editor inquiry as a fit/category gate.** AADM's [scope](https://pphmjopenaccess.com/aadm/about) says it welcomes expository articles; its [author guide](https://pphmjopenaccess.com/aadm/for-authors) lists Research Article, Survey/Critical Survey Article, and Review without a distinct exposition type. Ask whether a tightly focused, worked teaching exposition belongs in one of those categories and whether a paper that claims no new theorem is within the journal's expectations. No inquiry has been sent.
3. **If the editor signals fit, prepare a real expository/critical-survey manuscript.** Expand related work with a reproducible search strategy and balanced citations; explain what this exposition adds pedagogically; provide actual exercises and worked solutions; document data provenance and redistribution rights; independently verify every numeric table and proof; and obtain an external graph-theory review. Keep the application as a reproducibility supplement, not as the claimed mathematical result.
4. **If the editor expects original research, change the research question before writing further.** A plausible direction is a rigorously benchmarked study of edge and graph-topology stability under realistic dependence and heavy tails, but current runs falsify the existing uncertainty method and no algorithmic or theorem novelty has been established. A new result would need a formal novelty search, a correct derivation, broad prespecified simulations, and an empirical study before it could support an AADM research article.
5. **Submission remains a team decision.** Confirm all authors, affiliations, corresponding author, and approval of the final manuscript before any submission. No editor contact or submission has been made.

## Verified data summary for the worked example

Computed from the ten root-level CSVs, joining on common dates and using percentage returns:

| Threshold \(\tau\) | Edges | Components | Component sizes (descending) |
|---:|---:|---:|---|
| 0.30 | 11 | 2 | 6, 4 |
| 0.40 | 8 | 5 | 4, 2, 2, 1, 1 |
| 0.50 | 6 | 7 | 4, 1, 1, 1, 1, 1, 1 |
| 0.65 | 4 | 7 | 4, 1, 1, 1, 1, 1, 1 |
| 0.80 | 0 | 10 | 1, 1, 1, 1, 1, 1, 1, 1, 1, 1 |

At \(\tau=0.50\), the six pair correlations among TCS, INFY, WIPRO, and HCLTECH range from 0.610 to 0.739, so those vertices form a clique. These figures were computed locally from the checked-in sample and should be reproduced in the final paper with exact data provenance and code. The checked-in date range is January 1–March 28, 2024 (62 common close rows), not March 29 as the old manuscript states.

## Sources checked

- AADM aims and scope: https://pphmjopenaccess.com/aadm/about
- AADM author guidelines: https://pphmjopenaccess.com/aadm/for-authors
- AMS MSC2020 05C90: https://mathscinet.ams.org/mathscinet/freetools/msc-search?text=05C90
- Masuda et al. (2025), *Introduction to correlation networks: Interdisciplinary approaches beyond thresholding*, Physics Reports 1136, 1–39, DOI: 10.1016/j.physrep.2025.06.002
- Cliff et al. (2021), dependence-aware inference for multivariate time-series measures, Physical Review Research 3, 013145, DOI: 10.1103/PhysRevResearch.3.013145
- Shu and Nan (2019), covariance/precision estimation under temporal dependence, Annals of Statistics 47(3), 1321–1350, DOI: 10.1214/18-AOS1716

## AADM fit refresh (14 December 2026)

The current AADM aims page expressly says it publishes original research, reviews, critical surveys, and comprehensive expository articles. It also says submissions should demonstrate a clear mathematical contribution, rigor, originality, and scope relevance. The current Author Guidelines formally list Research Article, Survey/Critical Survey Article, and Review; they describe a survey as a state-of-the-art account concluding with future directions, and a Review as authoritative/high-interest, at most 5,000 words, with at least two figures. This is a positive topical signal for an exposition, but it does not resolve which formal submission category applies. The prepared category/fit inquiry remains an unsent draft, per the team's decision.

The current idea is not yet strong enough to submit as a survey. A 2025 *Physics Reports* article already reviews correlation-network construction across thresholding, weighted networks, regularization, dynamic networks, and threshold-free alternatives, with open problems and recommendations. A 2024 finance/economics review covers financial correlation-network methodologies and applications. AADM also publishes mathematically centered graph papers, so simply pairing a familiar stock example with standard graph measures will not distinguish this manuscript. The only plausible differentiator is a carefully sourced discrete-mathematics exposition tracing exactly which graph properties follow from correlation-matrix positive semidefiniteness and the chosen signed/unsigned threshold rule, illustrated with sharp examples and exercises. Even that needs a broader technical synthesis and expert review; its acceptance prospect is uncertain and no quantitative acceptance estimate is available.

Before investing in a full rewrite, the key gate is the editor's answer on category and whether an expository paper without a new theorem can be considered under the formal categories. This inquiry is prepared but unsent. If the answer is positive, choose Survey/Critical Survey only if the manuscript actually includes a reproducible search/scope method, broad coverage, critical synthesis, and future directions; choose Review only if it meets the authority/interest, figure, and 5,000-word criteria. Do not relabel the current short teaching draft to satisfy a category name.

The current APC page says there is no submission fee and that an APC is invoiced only after acceptance. It lists USD 40 per page for international authors and INR 1,500 per page for Indian authors. The corresponding rate and final page count should be checked again before any submission; there is no fee implication for the unsent inquiry.

Updated official sources: AADM [Aims & Scope](https://pphmjopenaccess.com/aadm/about), [Author Guidelines](https://pphmjopenaccess.com/aadm/for-authors), and [APC](https://pphmjopenaccess.com/aadm/apc). Relevant existing reviews: Masuda et al. (2025), *Physics Reports* 1136, 1–39, DOI 10.1016/j.physrep.2025.06.002; the 2024 *Journal of Economic Surveys* review, DOI 10.1111/joes.12655.
