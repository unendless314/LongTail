#!/usr/bin/env python3
"""
Shim test runner to align with repo guide.
Delegates to scripts/tests/test_analysis.py.
"""

import os
import runpy
import sys


def main():
    repo_root = os.path.dirname(os.path.abspath(__file__))
    candidate = os.path.join(repo_root, "scripts", "tests", "test_analysis.py")
    if not os.path.exists(candidate):
        print("❌ scripts/tests/test_analysis.py not found.")
        sys.exit(1)

    # Ensure repository root is on sys.path for imports in tests
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)

    # Execute the real test script in its own globals
    runpy.run_path(candidate, run_name="__main__")


if __name__ == "__main__":
    main()

