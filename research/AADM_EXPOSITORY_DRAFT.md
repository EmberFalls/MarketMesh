# Correlation Transitivity In Thresholded Stock Graphs: A Reproducible Exposition

**Internal working draft for discussion — not ready for journal submission**

**Authors and affiliations:** To be confirmed by all authors.

**2020 Mathematics Subject Classification:** 05C90; 05C82.

**Keywords and phrases:** correlation networks; threshold graphs; Pearson correlation; graph transitivity; discrete mathematics education.

## Abstract

Correlation networks convert pairwise measurements into threshold graphs, but the edge rule can obscure constraints inherited from a valid correlation matrix. We give an expository graph-theoretic derivation of the established correlation-transitivity bound: if two correlations sharing a variable are at least \(\tau\), then the third is at least \(2\tau^2-1\). For \(\tau\geq1/\sqrt{2}\), this implies that every two-step path in the positive threshold graph \(G_\tau\) joins vertices connected at threshold \(2\tau^2-1\). We work the result through ten National Stock Exchange of India equities using 61 aligned daily returns from January 1 to March 28, 2024. At \(\tau=0.71\), INFY has three neighbors, and their pair correlations (0.610, 0.639, 0.705) exceed the implied lower bound 0.0082. We then show threshold sensitivity: edge count falls from 11 to 0 and components rise from 2 to 10 as \(\tau\) moves from 0.30 to 0.80. The companion application supports reproducible graph exercises. We claim no new theorem, calibrated inference, causal interpretation, or predictive value.

## 1. Introduction

A correlation matrix records pairwise linear association. A correlation network turns that matrix into a graph by retaining a pair as an edge when its correlation satisfies a selected rule. This construction can make clusters, isolated vertices, paths, and degrees easy to see, but it also makes the graph depend on the selected threshold. A different cutoff may produce a different edge set and different graph properties. Thresholded stock “market graphs,” including clique and independent-set analyses over correlation cutoffs, have been studied since at least Boginski, Butenko, and Pardalos [1]. Financial-network reviews now compare thresholding with hierarchical filters, spanning trees, and other methods [4, 6]. The correlation bound itself was studied by Langford, Schwertman, and Owens [5], and the admissibility interval has also been treated directly [3]. This article does not propose a new market-graph construction or compare those filters; it narrows its purpose to a worked teaching example.

This article is a focused exposition for readers learning graph theory through data. We use one short historical sample to connect (i) a precise edge rule, (ii) the geometry of correlations, and (iii) familiar graph properties. The main mathematical observation is a graph consequence of a known correlation-transitivity inequality: when two sufficiently strong positive correlations share a vertex, the correlation between the other two vertices cannot be arbitrarily small. We present the geometric argument and translate it into a statement about neighborhoods in graphs at two thresholds. The admissibility interval for three correlations is established in the statistics literature [3], and the positive-correlation transitivity bound is established [5, 6]; the underlying financial graph application is also established [1, 6]. Bootstrap reliability of correlation-network links has also been studied [8]. We make no claim to have discovered the inequality or to introduce a new financial-network method.

MarketMesh supplies a small, inspectable implementation for constructing the graphs and demonstrating standard algorithms. The paper is not a study of the predictive value of stock networks. It does not estimate causal relations, make trading recommendations, or claim that the short sample represents the Indian equity market.

## 2. Correlations as angles

Let \(x_1,\ldots,x_p\) be nonconstant return series observed on the same \(n\) dates. Let \(z_i\in\mathbb{R}^n\) be the centered and unit-normalized vector for series \(i\). With the usual sample Pearson correlation, \(\rho_{ij}=z_i^\mathsf{T}z_j\). Thus \(\rho_{ij}\) is the cosine of the angle between two unit vectors:

\[
\rho_{ij}=\cos\theta_{ij},\qquad \theta_{ij}=\arccos(\rho_{ij})\in[0,\pi].
\]

For a threshold \(\tau\in[0,1]\), define the positive correlation graph \(G_\tau=(V,E_\tau)\), where \(V=\{1,\ldots,p\}\) and

\[
\{i,j\}\in E_\tau \quad\Longleftrightarrow\quad \rho_{ij}\geq\tau.
\]

This is an undirected simple graph. Vertices are kept even if they have degree zero. The threshold is part of the graph definition; it is not a universal boundary between meaningful and meaningless relationships.

_Proposition 1 (admissible interval and threshold bound)._

Let \(u,v,w\) be unit vectors in an inner-product space of dimension at least two, with \(a=\rho_{uv}\) and \(b=\rho_{vw}\). Their third inner product satisfies

\[
ab-\sqrt{(1-a^2)(1-b^2)}\leq\rho_{uw}\leq ab+\sqrt{(1-a^2)(1-b^2)}.
\]

Consequently, if \(a\geq\tau\) and \(b\geq\tau\), where \(\tau\geq0\), then

\[
\rho_{uw}\geq 2\tau^2-1.
\]

**Proof.** Decompose \(u=av+u_\perp\) and \(w=bv+w_\perp\), where both perpendicular components are orthogonal to \(v\). Since \(u,v,w\) are unit vectors, \(\lVert u_\perp\rVert=\sqrt{1-a^2}\) and \(\lVert w_\perp\rVert=\sqrt{1-b^2}\). Thus \(\rho_{uw}=u^\mathsf{T}w=ab+u_\perp^\mathsf{T}w_\perp\), and Cauchy–Schwarz gives the stated interval. For the lower bound, write \(a=\cos\alpha\) and \(b=\cos\beta\), with \(\alpha,\beta\in[0,\pi]\). Because \(a,b\geq\tau\geq0\), we have \(\alpha,\beta\leq\arccos\tau\), and \(\alpha+\beta\leq\pi\). The interval's lower endpoint is \(\cos(\alpha+\beta)\), which is at least \(\cos(2\arccos\tau)=2\tau^2-1\), since cosine decreases on \([0,\pi]\). Equality is attainable when the two adjacent angles are both \(\arccos\tau\) and the perpendicular components point in opposite directions. The displayed interval is a necessary bound in every ambient dimension at least two. If the ambient dimension is at least three, every value in the interval is attainable; in dimension two, only the endpoint configurations are generally attainable. For the sample correlation vectors used below, the centered observation space has dimension 60, so the full interval is the relevant admissible range. The correlation bound and three-correlation admissibility result are established results [3, 5, 6]; the graph consequence below is presented as an application, not a new theorem. \(\square\)

_Corollary 2 (two-step paths across thresholds)._

If \(\tau\geq1/\sqrt{2}\), then every two-step path \(u-v-w\) in \(G_\tau\) has \(\rho_{uw}\geq2\tau^2-1\geq0\). Hence its endpoints are adjacent in \(G_{2\tau^2-1}\). Equivalently, the neighbors of every vertex in \(G_\tau\) form a clique in \(G_{2\tau^2-1}\).

**Proof.** Apply Proposition 1 to the two edges of the path. When \(\tau\geq1/\sqrt{2}\), the lower-bound threshold is nonnegative and is a valid positive-edge threshold. Every pair of distinct neighbors shares the central vertex, so every such pair is an edge at that lower threshold. \(\square\)

This is a deterministic statement about the sample correlation matrix, not a statement that the population correlations are known or that sample edges are statistically significant. With finite data, the correlation matrix remains positive semidefinite, so its vectors admit the geometric representation above; sampling uncertainty is a separate problem.

The bound is sharp. Let three unit vectors lie in a plane with successive angles \(\arccos\tau\). Their correlation matrix is

\[
R_\tau=\begin{pmatrix}1&\tau&2\tau^2-1\\\tau&1&\tau\\2\tau^2-1&\tau&1\end{pmatrix},
\]

which is positive semidefinite and has determinant zero. At \(\tau=0.71\), the two consecutive edges meet the high threshold, while the endpoint correlation is exactly 0.0082. Thus a universal lower bound larger than \(2\tau^2-1\) cannot hold without extra assumptions. This equality case makes the graph consequence concrete; it is not a new result.

## 3. Data and graph construction

The checked-in demonstration sample contains daily close prices for ten NSE-listed equities: AXISBANK, HCLTECH, HDFCBANK, ICICIBANK, INFY, M&M, RELIANCE, TATAMOTORS, TCS, and WIPRO. The dates common to all ten files run from January 1 through March 28, 2024, yielding 62 common close-price rows. One-day percentage returns are computed as \(r_{i,t}=P_{i,t}/P_{i,t-1}-1\), leaving 61 aligned return observations after the first date is removed.

The root-level CSVs use the NSE archive's unadjusted close-price field [7]. All pairwise Pearson correlations are computed on the same complete-case dates. For a chosen \(\tau\), the unweighted graph contains the edge \(\{i,j\}\) exactly when the sample correlation is at least \(\tau\). The demonstration excludes negative-correlation edges. Because prices are unadjusted, the sample is short, and the ten names are not a point-in-time universe, all numerical results below are illustrations of graph construction and sensitivity—not market-wide evidence.

## 4. Threshold sensitivity in the example

For a fixed vertex set, increasing a positive threshold can only remove edges. It can therefore increase or preserve the number of connected components, but it cannot merge previously disconnected components. The sample shows this directly:

| Threshold \(\tau\) | Edges | Components | Component sizes, descending |
|---:|---:|---:|---|
| 0.30 | 11 | 2 | 6, 4 |
| 0.40 | 8 | 5 | 4, 2, 2, 1, 1 |
| 0.50 | 6 | 7 | 4, 1, 1, 1, 1, 1, 1 |
| 0.65 | 4 | 7 | 4, 1, 1, 1, 1, 1, 1 |
| 0.80 | 0 | 10 | 1, 1, 1, 1, 1, 1, 1, 1, 1, 1 |

At \(\tau=0.50\), the six pairwise correlations among TCS, INFY, WIPRO, and HCLTECH all exceed the threshold; these four vertices induce a complete graph \(K_4\). The other six vertices are isolated at this cutoff. The degrees of the four vertices in the clique are 3, and the remaining degrees are 0. At \(\tau=0.65\), four edges remain inside that same four-vertex component; the component remains connected even though two of its six possible edges have disappeared. At \(\tau=0.80\), none of the ten vertices has an edge.

These are graph facts conditional on a data window, a return convention, and a threshold. They do not show that sectors cause co-movement, or that any one name controls other names.

## 5. Worked transitivity example

Set \(\tau=0.71\). In the sample graph, INFY is adjacent to TCS, WIPRO, and HCLTECH. The correlations among those three neighbors are

\[
\rho_{\mathrm{TCS,WIPRO}}=0.6101,\quad
\rho_{\mathrm{TCS,HCLTECH}}=0.6391,\quad
\rho_{\mathrm{WIPRO,HCLTECH}}=0.7047.
\]

The bound in Proposition 1 is

\[
2(0.71)^2-1=0.0082.
\]

All three neighbor-pair correlations exceed this lower bound, as Corollary 2 requires. In the graph at threshold 0.0082, the neighborhood of INFY is a clique. The lower bound is intentionally conservative; in this sample, all three values are much larger. The proposition explains a necessary relationship imposed by geometry, but does not claim that every observed multi-edge pattern is caused by direct market mechanisms.

Using the two observed correlations on each two-edge path gives the sharper, pair-specific admissible intervals:

| Endpoint pair | Correlation through INFY | Admissible interval from Proposition 1 | Observed endpoint correlation |
|---|---:|---:|---:|
| TCS, WIPRO | 0.7390, 0.7272 | [0.0750, 0.9999] | 0.6101 |
| TCS, HCLTECH | 0.7390, 0.7112 | [0.0520, 0.9992] | 0.6391 |
| WIPRO, HCLTECH | 0.7272, 0.7112 | [0.0347, 0.9997] | 0.7047 |

These are algebraic admissibility bounds for correlations among the observed vectors, not confidence intervals for population correlations. Each observed endpoint value lies within its corresponding interval.

## 6. Standard graph calculations on the \(K_4\) component

The \(K_4\) component at threshold 0.50 gives a compact matrix example. In an ordering of its four vertices, its adjacency matrix is \(A=J_4-I_4\), where \(J_4\) is the all-ones matrix. Each vertex has degree 3. Since \(J_4^2=4J_4\),

\[
A^2=(J_4-I_4)^2=2J_4+I_4.
\]

Thus there are 3 walks of length 2 from a vertex back to itself and 2 walks of length 2 between any two distinct vertices of the clique. This is an instance of the standard identity that \((A^k)_{ij}\) counts length-\(k\) walks from \(i\) to \(j\) in a finite undirected graph [2, 9].

The component also illustrates the distinction between Euler and Hamiltonian properties. All four degrees in \(K_4\) are odd, so it has neither an Euler circuit nor an Euler trail. It does have a Hamiltonian cycle: any ordering of the four vertices around a 4-cycle gives one. These statements concern the induced \(K_4\) component only; the ten-vertex graph at threshold 0.50 has isolated vertices and is disconnected.

## 7. Reproducibility and teaching use

MarketMesh loads the CSV series, aligns them on common dates, computes percentage returns, applies the Pearson threshold rule, and displays graph properties. The same small example can be used to ask students to (i) calculate one return, (ii) verify an edge from a supplied correlation, (iii) build the four-vertex adjacency matrix, (iv) count length-two walks, (v) compare components at two thresholds, and (vi) apply Euler's degree criterion. A code release and data provenance note should accompany any submitted version; the specific repository commit and data redistribution permissions must be checked before submission.

The project contains additional modules for recurrences, generating functions, and modular arithmetic. They are outside the scope of this article because they do not develop the threshold-graph argument. We do not report a classroom trial, learning assessment, or usability evaluation, so no claim about improved student learning is made.

### Suggested exercises with brief answers

1. **Compute a return.** If a stock closes at 100 and then 102, what one-day percentage return enters the correlation calculation? **Answer:** \(102/100-1=0.02\), or 2%.
2. **Apply the threshold rule.** At \(\tau=0.71\), is the INFY–TCS pair an edge, and what is the lower bound on the correlation of two neighbors of INFY? **Answer:** The observed correlation is 0.7390, so it is an edge; the neighbor-pair lower bound is \(2(0.71)^2-1=0.0082\).
3. **Count walks in \(K_4\).** How many length-two walks go from one vertex to itself, and how many go between two distinct vertices? **Answer:** Three return walks and two walks between distinct vertices, as follows from \(A^2=2J_4+I_4\).
4. **Explain threshold sensitivity.** Why can increasing \(\tau\) not merge components? **Answer:** An edge present at a higher threshold must also be present at every lower threshold, so increasing the threshold only deletes edges; deleting edges can split a component but cannot join two components.

## 8. Limitations and conclusion

The graph depends on a hard threshold; results changed substantially across the five values shown. The dataset covers only 61 one-day returns for ten selected securities and uses unadjusted close prices. The sample does not support general conclusions about NSE equities, sectors, crises, or future relationships. Pairwise correlation measures linear co-movement in the chosen sample and does not establish causation.

The central mathematical inequality is established, and the result here is its expository translation into a two-threshold graph statement, demonstrated with a reproducible equity example. MarketMesh can help students connect correlation calculations to familiar graph objects, provided the sample and threshold limitations are kept visible. The exploratory moving-block bootstrap in the wider project is omitted from this article because its simultaneous coverage has not passed validation.

## References

[1] V. Boginski, S. Butenko, and P. M. Pardalos, “Mining market data: A network approach,” *Computers & Operations Research*, 33 (2006), no. 11, 3171–3184. DOI: 10.1016/j.cor.2005.01.027.

[2] J. A. Bondy and U. S. R. Murty, *Graph Theory with Applications*, Macmillan, London, 1976.

[3] L. Canal and R. Micciolo, “Admissibility intervals for linear correlation coefficients,” *Statistical Papers*, 48 (2007), no. 2, 305–311. DOI: 10.1007/s00362-006-0333-8.

[4] H. Esmalifalak and A. Moradi-Motlagh, “Correlation networks in economics and finance: A review of methodologies and bibliometric analysis,” *Journal of Economic Surveys*, 39 (2025), no. 3, 1252–1286. DOI: 10.1111/joes.12655.

[5] E. Langford, N. Schwertman, and M. Owens, “Is the property of being positively correlated transitive?,” *The American Statistician*, 55 (2001), no. 4, 322–325. DOI: 10.1198/000313001753272286.

[6] N. Masuda, Z. M. Boyd, D. Garlaschelli, and P. J. Mucha, “Introduction to correlation networks: Interdisciplinary approaches beyond thresholding,” *Physics Reports*, 1136 (2025), 1–39. DOI: 10.1016/j.physrep.2025.06.002.

[7] National Stock Exchange of India, “Security-wise Archives,” https://www.nseindia.com/report-detail/eq_security (accessed 3 October 2026; verify access date and redistribution terms for the final manuscript).

[8] M. Tumminello, C. Coronnello, F. Lillo, S. Miccichè, and R. N. Mantegna, “Spanning trees and bootstrap reliability estimation in correlation-based networks,” *International Journal of Bifurcation and Chaos*, 17 (2007), no. 7, 2319–2329. DOI: 10.1142/S0218127407018415.

[9] D. B. West, *Introduction to Graph Theory*, 2nd ed., Prentice Hall, Upper Saddle River, NJ, 2001.
