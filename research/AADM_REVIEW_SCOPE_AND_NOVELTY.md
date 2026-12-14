# AADM Review Route: Scope and Novelty Audit

**Status:** Internal working paper for the MarketMesh team. No journal contact or submission has occurred. The editor inquiry remains a draft at the team's request. This is a preliminary positioning analysis, not a completed systematic review or a claim of novelty.

## Decision

The current nine-reference teaching exposition should not be submitted as a Research Article. Its threshold correlation graph, three-correlation bound, and common graph measures are established. The project's honest existing contribution is a reproducible teaching sequence, which may fit an education venue better than a discrete-mathematics research journal.

A more plausible AADM route is a **Survey/Critical Survey** only after a substantial pivot: synthesize the mathematical meanings and constraints of graphs built from correlation data, explain where superficially similar graph constructions differ, and close with technically grounded open questions. This is a candidate scope, not a verified gap or acceptance prediction. AADM's author page requires a survey to cover the topic's evolution through its current state and end with future directions; an editor still needs to advise whether this narrower synthesis fits the journal's intended category.

## Proposed question

> What mathematical object does an edge represent when a graph is constructed from correlation data, and which structural or inferential conclusions follow from that choice?

This is narrower than another general survey of correlation-network construction. It would center the distinctions among thresholded association graphs, sparse covariance/support graphs, and conditional-dependence/precision graphs, then trace what positive semidefiniteness does—and does not—imply for each.

## Literature map and overlap check

| Literature stream | Graph edge means | Established result or method | Implication for MarketMesh and the review |
|---|---|---|---|
| Thresholded association networks | Observed Pearson, rank, or other association clears a chosen cutoff; sometimes edge weight is retained | Correlation-network reviews cover thresholding, filtering, weighted/dynamic networks, null models, and open problems. They note that “thresholding” is used for both binarizing and retaining weighted edges. | General construction, threshold sweeps, and market-graph demos are not a research contribution. A review must work at the mathematical-semantics level and explicitly build on—not repeat—the broad 2025 review. |
| Geometry of the correlation matrix | Correlation is a Gram inner product of centered, normalized observations; threshold edges encode a spherical dot-product relation | Correlation transitivity/admissibility bounds are established (Langford et al.; Canal and Micciolo). Dot-product and sphere graph recognition/representation are established graph theory, with NP-hard recognition in fixed dimensions above one (Kang and Müller). | The current angular proof and two-threshold corollary are established-result exposition. A useful synthesis can explain the *unit-vector, fixed-threshold* special case and its limitations, but cannot claim the dot-product model itself is new. |
| Factor-structure threshold graphs | A thresholded absolute-correlation edge is used as a proxy for shared latent-factor structure | Kim and Zhou's CT algorithm uses independent maximal-clique search under thresholdability and unique-child conditions; the 2025 follow-up studies assumption sensitivity and compares methods. | Clique interpretations are model-dependent. A stock graph clique cannot by itself be called a latent factor or sector without a separate model and evidence. |
| Covariance/correlation support graphs | An edge indicates a nonzero covariance/correlation parameter; a nonedge encodes an exact zero, often with PSD completion constraints | Recent 2025/2026 work formulates graph-constrained correlation matrices as projection/convex feasibility over the elliptope and derives graph-dependent bounds. | This is not the same object as MarketMesh's hard threshold adjacency: a nonedge in MarketMesh means “below cutoff,” not “zero.” The distinction is central and should be taught with counterexamples. |
| Precision / Gaussian graphical models | An edge indicates nonzero precision (partial-correlation) entry; a nonedge encodes conditional independence under Gaussian assumptions | Graphical-model theory and estimation use inverse covariance/precision sparsity; zero-order correlation graphs can be dense through indirect association. | Do not interpret MarketMesh's Pearson edges as conditional dependence, direct causal links, or conditional independence. Separate these semantics before comparing graph properties. |
| PSD-preserving threshold transforms | A scalar entrywise function is applied to the correlation matrix while aiming to retain PSD | A 2026 preprint studies positive-definite functions with prescribed zero sets and signal-faithfulness limits. Ordinary hard thresholding may destroy PSD. | The adjacency/binary graph can be useful, but the thresholded matrix itself generally is not a valid correlation matrix. Distinguish graph extraction from matrix regularization. |
| Reliability and inference | Edges are judged by resampling stability or statistical uncertainty | Bootstrap reliability of financial correlation-network links dates to Tumminello et al.; xDF and dependent-time-series methods address different assumptions. MarketMesh's tested simultaneous intervals under-cover in multiple benchmark settings. | The UI's “supported edge” inference claim must stay withdrawn until there is a valid, independently reviewed procedure. A review can state this boundary; the failed method is not a positive contribution. |

## Preliminary source anchors

1. N. Masuda, Z. M. Boyd, D. Garlaschelli, and P. J. Mucha (2025), “Introduction to correlation networks: Interdisciplinary approaches beyond thresholding,” *Physics Reports* 1136, 1–39. Broad review and primary comparator: https://doi.org/10.1016/j.physrep.2025.06.002.
2. H. Esmalifalak and A. Moradi-Motlagh (2025), “Correlation networks in economics and finance: A review of methodologies and bibliometric analysis,” *Journal of Economic Surveys* 39(3), 1252–1286. Finance-focused review: https://doi.org/10.1111/joes.12655.
3. E. Langford, N. Schwertman, and M. Owens (2001), “Is the property of being positively correlated transitive?,” *The American Statistician* 55(4), 322–325. Primary source for the three-correlation inequality: https://doi.org/10.1198/000313001753272286.
4. L. Canal and R. Micciolo (2007), “Admissibility intervals for linear correlation coefficients,” *Statistical Papers* 48(2), 305–311. https://doi.org/10.1007/s00362-006-0333-8.
5. R. J. Kang and T. Müller (2012), “Sphere and Dot Product Representations of Graphs,” *Discrete & Computational Geometry* 47, 548–568. https://doi.org/10.1007/s00454-012-9394-8.
6. D. S. Kim and Q. Zhou (2023), “Structure Learning of Latent Factors via Clique Search on Correlation Thresholded Graphs,” *Proceedings of AISTATS*, PMLR 202, 1629–1648. https://proceedings.mlr.press/v202/kim23aa.html.
7. D. S. Kim, A. Lu, and Q. Zhou (2025), “The Correlation Thresholding Algorithm for Exploratory Factor Analysis,” *Structural Equation Modeling* 32(6), 966–979. https://doi.org/10.1080/10705511.2025.2512350.
8. A. Fakhar, K. Polisano, I. Gannaz, and S. Achard (2026), “Graph-Based Correlation Matrix Generation: A Convex Optimization Approach,” arXiv:2607.22436. This is a preprint, not a peer-reviewed publication at this audit: https://arxiv.org/abs/2607.22436.
9. S. S. Damase and J. E. Pascoe (2026), “On positive definite thresholding of correlation matrices,” arXiv:2603.11040. This is a preprint, not a peer-reviewed publication at this audit: https://arxiv.org/abs/2603.11040.
10. M. Tumminello, C. Coronnello, F. Lillo, S. Miccichè, and R. N. Mantegna (2007), “Spanning trees and bootstrap reliability estimation in correlation-based networks,” *International Journal of Bifurcation and Chaos* 17(7), 2319–2329. https://doi.org/10.1142/S0218127407018415.
11. S. L. Lauritzen (1996), *Graphical Models*, Oxford Statistical Science Series 17, Clarendon Press. The multivariate-normal chapter relates conditional independence to zeros in the inverse covariance matrix: https://doi.org/10.1093/oso/9780198522195.003.0005.
12. S. L. Lauritzen and K. Sadeghi (2018), “Unifying Markov properties for graphical models,” *The Annals of Statistics* 46(5), 2251–2278. https://doi.org/10.1214/17-AOS1618.
13. D. B. West (2001), *Introduction to Graph Theory*, 2nd ed. Standard graph-theory foundations used in the classroom draft.

These anchors establish the direction and known overlap. They are not the final survey bibliography; an author-by-author search and primary-source verification are still needed.

## What could count as the review's contribution

A defensible contribution would be a **critical mathematical taxonomy**, not newness by adjective. It should:

- define each graph object from its matrix and edge rule;
- state what a missing edge means in each model;
- distinguish correlation-matrix PSD from graph-adjacency PSD and from precision-matrix sparsity;
- collect valid implications with assumptions, including the three-variable angular bound;
- give small explicit counterexamples for invalid transfers of interpretation (for example, association edge versus conditional-dependence edge);
- compare how graph algorithms, filtering, latent-factor recovery, and uncertainty procedures depend on the edge semantics;
- identify open questions specifically at the interface of graph realizability, threshold choice, finite-sample uncertainty, and reproducible teaching.

The MarketMesh NSE example would be a short running example or supplementary notebook, not evidence of a new market finding. Exercises may support the exposition but are not evidence of learning gains without a study.

## What remains unproven / acceptance risks

- No systematic search has been run, so the claim that no existing survey already performs this exact synthesis is unverified.
- The two existing 2025 reviews are close enough that the proposed distinction may be too narrow or insufficiently novel for AADM.
- The review requires subject expertise and broad, balanced coverage; a student project team should obtain an external graph-theory/statistics review before calling it authoritative.
- AADM's article-type ambiguity remains unresolved because the user chose not to send the inquiry. No acceptance rate or manuscript-specific acceptance probability is available.
- Current dataset redistribution permissions, full numeric recomputation, and external proof review remain unresolved.
- The simultaneous-inference method is not acceptable as a valid result on the tested operating domain; reporting its under-coverage can be a limitation or reproducibility finding, not a successful method claim.

## Work gates before any submission

1. Agree on the review question and author team; verify that all authors contributed and approve.
2. Run a reproducible literature search across at least mathematical, statistics, and interdisciplinary indexing sources; log dates, exact queries, inclusion/exclusion criteria, and screening counts. Do not report counts until recorded from the actual search.
3. Read and cite primary sources, especially the 2025 reviews, dot-product graph literature, sparse correlation-matrix feasibility, factor-threshold graph work, and inference literature.
4. Draft the taxonomy and counterexamples; ask an independent graph theorist/statistician to check every mathematical implication.
5. Ask AADM about the category only if the author team later authorizes sending the prepared draft. Until then, do not contact the journal.
6. Match the selected category exactly: Survey/Critical Survey needs present-state synthesis and future directions; Review needs an authoritative high-interest treatment, at least two illustrations, and no more than 5,000 words under the current guide.
7. Recheck journal instructions, APC, data rights, and the target article's editorial fit immediately before any submission.
