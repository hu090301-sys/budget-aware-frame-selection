#!/usr/bin/env python3
"""Fix f-string syntax errors in v5_selector.py"""
import ast
import re

path = "/home/REMOTE_DATA_ROOT/REMOTE_USER/NewFrameSelector/scripts/v5_selector.py"

with open(path) as f:
    lines = f.readlines()

new_lines = []
for line in lines:
    # Fix any f-string with result["..."] inside (which has escaped quotes)
    if 'f"' in line and 'result[' in line and '\\"' in line:
        # Convert f-string to %-format
        line = line.replace(
            'print(f"  Variant: {variant}, Selected: {result[\\"n_selected\\"]}/{result[\\"n_train_pool\\"]}")',
            'print("  Variant: %s, Selected: %d/%d" % (variant, result["n_selected"], result["n_train_pool"]))'
        )
        line = line.replace(
            'print(f"  Params: w={result[\\"window\\"]}, theta={result[\\"threshold\\"]:.4f}, M={result[\\"max_swaps\\"]}")',
            'print("  Params: w=%d, theta=%.4f, M=%d" % (result["window"], result["threshold"], result["max_swaps"]))'
        )
        line = line.replace(
            'print(f"  Swaps: {result[\\"n_swaps\\"]}")',
            'print("  Swaps: %d" % result["n_swaps"])'
        )
    new_lines.append(line)

content = "".join(new_lines)

# Also do content-level replacement for the known problematic patterns
content = re.sub(
    r'print\(f"  Variant: \{variant\}, Selected: \{result\[\\"n_selected\\"\]\}/\{result\[\\"n_train_pool\\"\]\}"\)',
    'print("  Variant: %s, Selected: %d/%d" % (variant, result["n_selected"], result["n_train_pool"]))',
    content
)
content = re.sub(
    r'print\(f"  Params: w=\{result\[\\"window\\"\]\}, theta=\{result\[\\"threshold\\"\]:\.4f\}, M=\{result\[\\"max_swaps\\"\]\}"\)',
    'print("  Params: w=%d, theta=%.4f, M=%d" % (result["window"], result["threshold"], result["max_swaps"]))',
    content
)
content = re.sub(
    r'print\(f"  Swaps: \{result\[\\"n_swaps\\"\]\}"\)',
    'print("  Swaps: %d" % result["n_swaps"])',
    content
)

# Nuclear option: find any remaining f-string with backslash in expression
lines = content.split("\n")
fixed_lines = []
for line in lines:
    if 'f"' in line or "f'" in line:
        # Check if this f-string has escaped quotes in the expression part
        # Simple heuristic: if the line has f" and also has \" inside {}
        if re.search(r'f"[^"]*\{[^}]*\\"', line):
            # Replace f-string with % formatting - convert manually
            # This is a fallback - just change the quotes
            line = line.replace('\\"', '"')
    fixed_lines.append(line)
content = "\n".join(fixed_lines)

with open(path, "w") as f:
    f.write(content)

# Verify syntax
try:
    ast.parse(content)
    print("v5_selector.py is now syntactically valid")
except SyntaxError as e:
    print(f"STILL HAS SYNTAX ERROR: {e}")
    # Show the problematic lines
    for i, line in enumerate(content.split("\n"), 1):
        if e.lineno and abs(i - e.lineno) <= 2:
            print(f"  {i}: {line}")
