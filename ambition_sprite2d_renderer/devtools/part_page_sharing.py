"""Measure a shared atlas for two published part tables at one quality tier."""

import argparse
import json
from pathlib import Path

from ..authoring.part_page_sharing import measure, write_layout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path, help="First published *_parts.ron table")
    parser.add_argument("second", type=Path, help="Second published *_parts.ron table")
    parser.add_argument("--out", type=Path, help="Write the repacked tables and pages to a new directory")
    args = parser.parse_args()
    if args.out:
        write_layout(args.first, args.second, args.out)
    else:
        print(json.dumps(measure(args.first, args.second), indent=2))


if __name__ == "__main__":
    main()
