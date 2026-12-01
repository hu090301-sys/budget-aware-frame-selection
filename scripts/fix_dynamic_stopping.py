#!/usr/bin/env python3
"""Fix dynamic_select stopping criterion in v5_selector.py.

Bug: quality_threshold=0.05 is compared against combined gain (0.6*q + 0.4*cov),
which is typically 0.3-0.8. The threshold is never reached, so all frames are selected.

Fix: use a relative diminishing-returns criterion — stop when best_gain drops below
gain_ratio * mean(past_gains), i.e. when marginal gain has dropped significantly.
"""
import re

path = "/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/scripts/v5_selector.py"

with open(path) as f:
    content = f.read()

# Replace the stopping criterion
old_stop = """        # Stop if marginal gain too low (but only after min_K)
        if len(S_pos) >= min_K and best_gain < quality_threshold:
            break"""

new_stop = """        # Stop when marginal gain drops below ratio of average past gain (diminishing returns)
        if len(S_pos) >= min_K and len(scores_history) >= 3:
            avg_gain = sum(scores_history[-10:]) / min(len(scores_history), 10)
            if best_gain < quality_threshold * avg_gain:
                break"""

if old_stop in content:
    content = content.replace(old_stop, new_stop)
    print("OK: fixed dynamic stopping criterion")
else:
    print("WARN: could not find stopping criterion block")

# Also adjust the default quality_threshold for dynamic_select to be a ratio
old_sig = 'def dynamic_select(pool_positions, q_by_pos, initial_K, quality_threshold=0.05,'
new_sig = 'def dynamic_select(pool_positions, q_by_pos, initial_K, quality_threshold=0.5,'
if old_sig in content:
    content = content.replace(old_sig, new_sig)
    print("OK: changed quality_threshold to 0.5 (ratio of avg gain)")
else:
    print("WARN: could not find dynamic_select signature")

with open(path, "w") as f:
    f.write(content)

import ast
try:
    ast.parse(content)
    print("v5_selector.py is syntactically valid")
except SyntaxError as e:
    print("SYNTAX ERROR: %s" % e)
