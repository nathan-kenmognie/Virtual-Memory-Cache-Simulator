"""Virtual Memory & Cache Simulator
CS 3853 Computer Architecture - Team 15

Usage:
    python VMCacheSim.py -s 512 -b 16 -a 4 -r rr -p 1024 -n 100 -u 75 -f Trace1.trc [-f ...]
"""

# AI use: Claude was used for the initial draft and for helping in reviews.

from params import parse_args
from cache import cache_results
from calc import cache_values, memory_values
from output import (
    print_header,
    print_inputs,
    print_cache_values,
    print_memory_values,
    print_vm_results,
    print_cache_results,
)
from vm import simulate


def main(argv=None):
    p = parse_args(argv)

    # Milestone 1: input parameters and calculated values
    print_header(p)
    print_inputs(p)
    print_cache_values(cache_values(p))
    print_memory_values(memory_values(p))

    # Milestones 2 and 3: every address goes through the page table, then the cache
    vm, cache = simulate(p)
    print_vm_results(p, vm)
    print_cache_results(cache_results(p, cache, vm["faults"]))


if __name__ == "__main__":
    main()
