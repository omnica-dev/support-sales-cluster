#!/usr/bin/env python3
"""Entry point: python3 run.py demo | ask "..." | serve | stats ..."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from support_sales.cli import main

if __name__ == "__main__":
    sys.exit(main())
