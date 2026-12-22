# Pattern for paired, weighted, and grouped reductions

**Confirm.** Identify the alignment rule, pairwise validity mask, reduced axes, group keys, and weighting and denominator rules. Check graph growth, shuffle, repeated alignment, and full-axis rechunking before changing the algorithm.

**Change.** Share alignment, masks, and intermediate reductions where their semantics match. Use built-in or tree reductions when partial states can combine correctly. For example, carry the weighted numerator and valid weight sum across chunks before dividing. Exact quantiles and other order-dependent operations need a method that preserves their contract. Keep approximations explicit.

**Verify.** Compare to a trusted reference over multiple chunk layouts with mismatched coordinates, one-sided missingness, uneven weights, zero denominators, empty groups, and time or lead boundaries where relevant. Check valid pair counts and group labels alongside scores and use tolerances appropriate to the change in reduction order.
