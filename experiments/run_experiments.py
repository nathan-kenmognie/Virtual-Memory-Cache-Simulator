"""Runs the Milestone 3 experiments and writes the results as CSV files.

Usage:
    python run_experiments.py <folder with the __Traces4Analysis trace files>

cache_results.csv: each trace on its own with every cache size, block size,
associativity and replacement policy from the project's experiment guidelines.
memory_results.csv: three traces together with less and less memory left for
the user, different time slices, and different physical memory sizes.
"""

# AI use: Claude was used for the initial draft and for helping in reviews.

import csv
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from cache import cache_results
from calc import cache_values
from params import parse_args
from vm import simulate

TRACES = [
    "A-10_new_1.5_a.pdf.trc",
    "A-9_new_1.5.pdf.trc",
    "A-9_new_trunk1.trc",
    "A-9_new_trunk2.trc",
    "Corruption2.trc",
]
CACHE_SIZES = [8, 64, 256, 1024]
BLOCK_SIZES = [4, 16, 64]
ASSOCIATIVITIES = [1, 2, 4, 8, 16]
POLICIES = ["RR", "RND"]

# the memory runs use the three largest traces as three processes
MEMORY_TRACES = ["A-10_new_1.5_a.pdf.trc", "A-9_new_1.5.pdf.trc", "Corruption2.trc"]
OS_PERCENTS = [75, 90, 95, 96, 97, 98, 99, 99.5, 99.9]
TIME_SLICES = [10, 100, 1000, 10000, -1]
MEMORY_SIZES = [256, 512, 1024]

COLUMNS = [
    "traces",
    "cache_kb",
    "block_bytes",
    "associativity",
    "policy",
    "physical_mb",
    "os_percent",
    "time_slice",
    "instructions",
    "addresses",
    "cache_accesses",
    "hits",
    "misses",
    "compulsory_misses",
    "conflict_misses",
    "hit_rate",
    "miss_rate",
    "cpi",
    "cost",
    "unused_blocks",
    "total_blocks",
    "unused_kb",
    "unused_percent",
    "waste",
    "user_pages",
    "pages_from_free",
    "page_faults",
]


def run(job):
    folder, traces, s, b, a, r, p_mb, u, n = job
    argv = ["-s", s, "-b", b, "-a", a, "-r", r, "-p", p_mb, "-u", u, "-n", n]
    for name in traces:
        argv += ["-f", os.path.join(folder, name)]
    p = parse_args([str(x) for x in argv])

    vm, cache = simulate(p)
    c = cache_results(p, cache, vm["faults"])
    return {
        "traces": " + ".join(traces),
        "cache_kb": s,
        "block_bytes": b,
        "associativity": a,
        "policy": r,
        "physical_mb": p_mb,
        "os_percent": u,
        "time_slice": "max" if n == -1 else n,
        "instructions": c["instructions"],
        "addresses": c["addresses"],
        "cache_accesses": c["accesses"],
        "hits": c["hits"],
        "misses": c["misses"],
        "compulsory_misses": c["compulsory"],
        "conflict_misses": c["conflict"],
        "hit_rate": f"{c['hit_rate']:.4f}",
        "miss_rate": f"{c['miss_rate']:.4f}",
        "cpi": f"{c['cpi']:.2f}",
        "cost": f"{cache_values(p)['cost']:.2f}",
        "unused_blocks": c["unused"],
        "total_blocks": c["blocks"],
        "unused_kb": f"{c['unused_kb']:.2f}",
        "unused_percent": f"{c['unused_percent']:.2f}",
        "waste": f"{c['waste']:.2f}",
        "user_pages": vm["user_pages"],
        "pages_from_free": vm["from_free"],
        "page_faults": vm["faults"],
    }


def write(name, rows):
    with open(os.path.join(HERE, name), "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{name}: {len(rows)} runs")


def main():
    folder = sys.argv[1]

    # every cache setting, one trace at a time, with plenty of memory
    cache_jobs = [
        (folder, [trace], s, b, a, r, 1024, 75, 100)
        for trace in TRACES
        for s in CACHE_SIZES
        for b in BLOCK_SIZES
        for a in ASSOCIATIVITIES
        for r in POLICIES
    ]

    # one cache (the project's example), with less memory and other time slices
    memory_jobs = [
        (folder, MEMORY_TRACES, 512, 16, 4, "RR", 128, u, n)
        for u in OS_PERCENTS
        for n in TIME_SLICES
    ]
    memory_jobs += [
        (folder, MEMORY_TRACES, 512, 16, 4, "RR", p_mb, 99, 100) for p_mb in MEMORY_SIZES
    ]

    with Pool() as pool:
        write("cache_results.csv", pool.map(run, cache_jobs))
        write("memory_results.csv", pool.map(run, memory_jobs))


if __name__ == "__main__":
    main()
