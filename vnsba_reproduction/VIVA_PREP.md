# Viva preparation (30 questions with short answers)

## The paper
1. *What problem?* Grid-map global planning: A* explores too much, turns too often, paths are jagged.
2. *Contributions?* 8-11-13 neighbourhood; bidirectional with opposite-current target; new heuristic with obstacle density; turn pruning; local spline smoothing.
3. *Why was this paper eligible?* No public code/data; checked data statement + web search; two other folder papers had code.
4. *Dataset?* None external; maps are figures. We digitised them. Validation: our A* lengths equal the published ones on 3 of 4 maps.

## Algorithm
5. *A* in one sentence?* Expand node with minimum f = g + h; g real cost, h estimate to goal; parents give the path.
6. *Admissible heuristic?* Never overestimates. Manhattan on 8-connected grids and the e^rho factor are not admissible -> VNS-BA* is not optimal by design.
7. *8-11-13?* 8 neighbours always; if all 8 are free, add 3 cells along an axis toward the target (11) or 5 cells toward the target's quadrant (13). If any neighbour is an obstacle/off-map, use only the 8.
8. *Which 5 cells?* Paper silent; we used outer-ring cells of the 5x5 block facing the quadrant (assumption A2).
9. *Why bidirectional?* Two small search discs instead of one big one; but fronts may miss each other. The paper's heuristic pulls them together.
10. *Explain h(n).* e^rho * (w*d(n, opp_current) + eta*d(n, opp_start)). First term attracts the fronts, second keeps the global direction, e^rho penalises obstacle-dense regions.
11. *rho?* Obstacle fraction in the rectangle between n and the opposite current node; computed in O(1) with an integral image.
12. *Why switch Euclid/Manhattan?* If the straight line is blocked a robot must detour, Manhattan estimates that better.
13. *Pruning?* From an anchor go along the path while the straight line anchor->node is free; keep the last reachable node, restart. Removes redundant turns.
14. *Bresenham?* Lists grid cells on a straight line; used for line-of-sight.
15. *Spline?* Cubic spline through P1..P4 on the two legs around a turn (turn vertex excluded so the curve stays inside free space); rejected if it hits an obstacle.
16. *When do the fronts stop?* When a node generated/popped by one front is already known to the other; path = chain(F) + reversed chain(B).

## Implementation
17. *How did you avoid copying code?* Written from equations/text; no repo exists; only standard libraries (NumPy/SciPy/Matplotlib).
18. *What is the heap for?* Fast min-f retrieval; stale entries are skipped (lazy deletion). Same engine for all planners -> fair comparison.
19. *Your baselines?* [28] -> weighted A* (w = 1.5); [29] -> alternating BA* with e^rho heuristic. Stand-ins; documented (A3, A4).
20. *How are turns/angles measured?* Heading changes after dropping collinear points; sum of absolute degrees; VNS-BA* on pruned polyline (before spline).
21. *Expanded vs generated nodes?* Closed-list size vs all distinct nodes put in open lists. Paper does not define; generated is closer to its numbers.

## Results
22. *Headline?* VNS-BA* turns 3/5/4/12 (paper 4/4/4/14); shortest path on all four maps; 6-18x fewer expanded nodes than A*.
23. *Statistics?* 240 random maps, paired Wilcoxon: fewer turns and nodes, p < 0.001; length equal to A*/BA* (p >= 0.099).
24. *Which claims failed?* Wall-clock speed-up (total time slower than the improved baselines and than A* on small maps); omega = eta = 0.5 not generally optimal.
25. *Why is time worse?* Heavier per-node work (13 neighbours, 2 line-of-sight scans + density per heuristic), spline fit per turn (~2/3 of total time on random maps), Python heap vs paper's MATLAB; paper's seconds imply an unoptimised implementation. Search-only time beats A* on all maps and beats BA* at 80x80.
26. *Ablation takeaways?* Pruning gives the turn reduction; 8-11-13 gives the node reduction; e^rho small effect; re-keying is 3-75x slower.
27. *Verdict A/B/C?* (A) comparable for path quality; (C) lower for planning time.
28. *Biggest uncertainty?* Baseline internals, node-count definition, digitised maps (small errors possible).
29. *Anything wrong in the paper?* 6 of 80 Table 6 entries do not follow from Tables 2-5 (e.g. Improved A*, D, nodes: +3.20 printed, -3.20 computed). Also published A* length on D (103.297) looks slightly suboptimal (102.125 is attainable).
30. *What would you do next?* Obtain the authors' maps/baselines, test on robot kinematics, add dynamic obstacles (the paper's own future work).
