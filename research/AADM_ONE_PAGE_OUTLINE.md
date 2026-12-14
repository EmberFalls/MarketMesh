# Proposed AADM Expository Article — One-Page Outline

**Working title:** Correlation Transitivity In Thresholded Stock Graphs: A Reproducible Exposition  
**Status:** Internal fit-query attachment; not a submission.  
**Proposed category:** To be advised by the editor. AADM's scope welcomes exposition, while the author guide lists Research Article, Survey/Critical Survey, and Review.

## Purpose

The article teaches how the positive Pearson-correlation threshold rule creates a graph, and how a geometric constraint on a valid correlation matrix restricts the graph's neighborhoods across two thresholds. It is written as a self-contained worked exposition for readers learning graph theory through a small real-data example. It makes no claim of a new theorem, new graph algorithm, calibrated statistical inference, market prediction, causal explanation, or measured learning gain.

## Mathematical spine

For three unit vectors with correlations \(a=\rho_{uv}\) and \(b=\rho_{vw}\), the established admissibility interval for \(\rho_{uw}\) is

\[
ab-\sqrt{(1-a^2)(1-b^2)}\leq \rho_{uw}\leq ab+\sqrt{(1-a^2)(1-b^2)}.
\]

If \(a,b\geq\tau\geq0\), then \(\rho_{uw}\geq2\tau^2-1\). Therefore, when \(\tau\geq1/\sqrt2\), the neighbors of any vertex in the positive threshold graph \(G_\tau\) form a clique in \(G_{2\tau^2-1}\). The article gives a geometric proof, an explicit sharpness example, and a graph interpretation. The three-correlation admissibility interval is established in Canal and Micciolo (2007), and the positive-correlation transitivity bound was previously studied by Langford, Schwertman, and Owens (2001); the manuscript presents their teaching connection, not a new result.

## Worked example and reproducibility

The manuscript uses ten selected NSE equities, 62 common unadjusted close-price observations from January 1 to March 28, 2024, and 61 aligned one-day returns. It reports positive-only Pearson threshold graphs and a threshold sweep: edge counts decrease from 11 to 0, while component counts increase from 2 to 10 as \(\tau\) rises from 0.30 to 0.80. It then calculates a four-vertex clique, degrees, length-two walk counts, Euler/Hamiltonian properties, and the two-threshold consequence for INFY at \(\tau=0.71\). Four short exercises and brief answers accompany the examples. MarketMesh is a reproducibility aid; no classroom evaluation is reported.

The sample is deliberately limited and is not used for market-wide conclusions: it has only 61 returns, uses unadjusted close prices, and is not a point-in-time universe. All numeric results are conditional on the selected dates, return convention, and edge threshold. Correlation is not causation.

## Relationship to prior work and boundary of claims

Prior work already includes correlation-based financial market graphs and their graph analyses, the admissibility interval for three correlations, the positive-correlation transitivity bound, bootstrap reliability of correlation-network links, and broad reviews of correlation-network construction and thresholding. The manuscript cites these sources and does not present thresholded stock graphs, the inequality, or resampling links as novel. Its proposed value is a coherent proof-to-graph-to-data teaching sequence, accompanied by reproducible calculations and exercises. Whether that is sufficient for AADM, and under which article type, is the specific question for the editor.

## Proposed article structure

1. Correlations as angles and the positive threshold-graph definition.
2. The established admissibility interval, its sharpness, and the two-threshold graph consequence.
3. Data provenance, aligned-return construction, and limitations.
4. Threshold sensitivity and a worked graph example.
5. Walk counts and Euler/Hamiltonian concepts on a small component.
6. Reproducibility, exercises, answers, and limitations.

**Readiness caveats:** Authors and affiliations are unconfirmed; redistribution rights for the NSE data must be checked; the arithmetic and manuscript still need an independent graph-theory review. The exposition is not a critical survey because it has no systematic literature-search protocol or broad state-of-the-art synthesis.
