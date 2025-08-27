#!/usr/bin/env python3
"""
Print content deduplication statistics.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from dedup_utils import print_deduplication_report


def main():
    print_deduplication_report()


if __name__ == "__main__":
    main()

