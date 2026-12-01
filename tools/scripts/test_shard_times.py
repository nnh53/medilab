"""Measure how long each Odoo test class ran, from the output of the test:core shards.

Usage: gh run view <run> --log | python tools/scripts/test_shard_times.py <output file>
Writes the seconds per test tag as JSON; test_shards.py splits the classes by these times.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

SHARD_LINE = re.compile(r"\[shard (\d+)\] (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),(\d{3}) ")
TEST_START = re.compile(r" odoo\.addons\.(\w+)\.tests\.\S+: Starting (\w+)\.test")
SHARD_END = re.compile(r" odoo\.service\.server: \d+ post-tests in ")


def class_times(lines):
    """Return the seconds per test tag: a class runs from its first test until the next class or the shard's end."""
    times = {}
    running = {}
    for line in lines:
        shard_line = SHARD_LINE.search(line)
        if not shard_line:
            continue
        test_start = TEST_START.search(line)
        if not test_start and not SHARD_END.search(line):
            continue
        shard = shard_line.group(1)
        now = datetime.strptime(shard_line.group(2), "%Y-%m-%d %H:%M:%S").timestamp() + int(shard_line.group(3)) / 1000
        if shard in running:
            started, tag = running.pop(shard)
            times[tag] = times.get(tag, 0) + now - started
        if test_start:
            running[shard] = now, f"/{test_start.group(1)}:{test_start.group(2)}"
    return times


def main(output_file):
    times = class_times(sys.stdin)
    if not times:
        print("No shard output with test classes on standard input.")
        return 1
    rounded = {tag: round(seconds, 1) for tag, seconds in sorted(times.items())}
    Path(output_file).write_text(json.dumps(rounded, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote the times of {len(rounded)} classes, {round(sum(rounded.values()))} seconds, to {output_file}.")
    return 0


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1]))
