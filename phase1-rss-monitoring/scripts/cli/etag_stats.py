#!/usr/bin/env python3
"""
Print ETag conditional fetch statistics.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from etag_utils import print_etag_statistics


def main():
    print_etag_statistics()


if __name__ == "__main__":
    main()

