#!/usr/bin/env python3
"""Rewrite dynamic_select in v5_selector.py with coverage-saturation stopping.

Root cause: gain = 0.6*q_gain + 0.4*cov_gain where q_gain ≈ 0.5 always.
Total gain stays ~0.3+, never drops below threshold → selects all frames.

Fix: gain = q * cov_gap (quality-weighted temporal coverage gap).
Stop when best_gain < quality_threshold (absolute, default 0.03).
This naturally decreases as gaps shrink.
"""
import re

path = "/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/scripts/v5_selector.py"

with open(path) as f:
    content = f.read()

# Find and replace the entire dynamic_select function
# Match from "def dynamic_select" to the next "def " at same indent level
old_func_start = "def dynamic_select("
idx = content.find(old_func_start)
if idx == -1:
    print("ERROR: dynamic_select not found")
    exit(1)

# Find the next top-level function after dynamic_select
next_def = content.find("\ndef ", idx + 1)
if next_def == -1:
    print("ERROR: could not find next function after dynamic_select")
    exit(1)

old_func = content[idx:next_def]

new_func = '''def dynamic_select(pool_positions, q_by_pos, initial_K, quality_threshold=0.03,
                   min_K=None, max_K=None, w=2, theta=0.05):
    """
    Dynamic budget selection: greedily add frames based on quality-weighted
    temporal coverage gap. Stop when best remaining gain < quality_threshold.

    Gain = q(idx) * (distance_to_nearest_selected / total_pool_size).
    As coverage fills in, gaps shrink → gain drops → automatic stopping.
    """
    if min_K is None:
        min_K = max(4, len(pool_positions) // 20)  # at least 5%
    if max_K is None:
        max_K = len(pool_positions)

    # Start with uniform min_K
    S = set(uniform_init(len(pool_positions), min_K))
    S_pos = set(pool_positions[i] for i in S if i < len(pool_positions))

    n_added = 0

    while len(S_pos) < max_K:
        best_gain = -float("inf")
        best_frame = None

        for idx in pool_positions:
            if idx in S_pos:
                continue
            # Coverage gap: distance to nearest selected frame, normalized
            min_dist = min(abs(idx - s) for s in S_pos)
            cov_gap = min_dist / max(len(pool_positions), 1)
            # Quality-weighted coverage gain
            q = q_by_pos.get(idx, 0.5)
            gain = q * cov_gap
            if gain > best_gain:
                best_gain = gain
                best_frame = idx

        if best_frame is None:
            break

        # Stop when marginal gain is too low (coverage is sufficient)
        if len(S_pos) >= min_K and best_gain < quality_threshold:
            break

        S_pos.add(best_frame)
        n_added += 1

    return sorted(S_pos), n_added


'''

content = content[:idx] + new_func + content[next_def+1:]

with open(path, "w") as f:
    f.write(content)

import ast
try:
    ast.parse(content)
    print("OK: dynamic_select rewritten, syntax valid")
except SyntaxError as e:
    print("SYNTAX ERROR: %s" % e)
