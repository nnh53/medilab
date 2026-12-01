"""Split the test classes of the given modules into shards that take about the same time.

Usage: python3 test_shards.py <module,module> <shard count> <output dir>
Writes <output dir>/<n>.txt for n from 1, each holding the Odoo --test-tags of that shard.
A class weighs the seconds test_shard_times.json measured for it; a class without a time weighs
its number of test methods times the average seconds of a measured method.
"""

import ast
import json
import sys
from pathlib import Path

ADDONS_DIR = Path("/mnt/extra-addons")
TIMES_FILE = Path(__file__).with_name("test_shard_times.json")


def test_classes(module):
    """Yield the test tag and the number of its own test methods for every class in the module's tests package."""
    for path in sorted((ADDONS_DIR / module / "tests").rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ClassDef):
                methods = sum(
                    isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test")
                    for item in node.body
                )
                yield f"/{module}:{node.name}", methods


def class_weights(methods, times):
    """Return the seconds each class is expected to take."""
    measured_methods = sum(count for tag, count in methods.items() if tag in times)
    measured_seconds = sum(times[tag] for tag in methods if tag in times)
    method_seconds = measured_seconds / measured_methods if measured_methods else 1
    return {tag: times.get(tag, count * method_seconds) for tag, count in methods.items()}


def split(weights, shard_count):
    """Give each class, heaviest first, to the shard with the least time so far."""
    shards = [[] for _ in range(shard_count)]
    loads = [0] * shard_count
    for tag in sorted(weights, key=lambda tag: (-weights[tag], tag)):
        lightest = loads.index(min(loads))
        shards[lightest].append(tag)
        loads[lightest] += weights[tag]
    return shards, loads


def main(modules, shard_count, output_dir):
    methods = {}
    for module in modules.split(","):
        for tag, count in test_classes(module):
            methods[tag] = max(methods.get(tag, 0), count)

    times = json.loads(TIMES_FILE.read_text(encoding="utf-8"))
    shards, loads = split(class_weights(methods, times), shard_count)

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    for number, tags in enumerate(shards, start=1):
        (output / f"{number}.txt").write_text(",".join(tags), encoding="utf-8")
        print(f"Shard {number}: {len(tags)} classes, about {round(loads[number - 1])} seconds.")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
