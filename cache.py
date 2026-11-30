"""Milestone 3 cache simulation."""

# AI use: Claude was used for the initial draft and for helping in reviews.
# We also used Claude to compare the results with the simulator (VMCacheSim_v1.0.exe), so the cache counts here match it.

import math
import random

from calc import COST_PER_KB, PAGE_SIZE, cache_values

HIT_CYCLES = 1
MEMORY_READ_CYCLES = 4  # cycles for one memory read
BYTES_PER_READ = 4  # 32-bit data bus
EXECUTE_CYCLES = 2  # per instruction
ADDRESS_CYCLES = 1  # effective address, per data access
PAGE_FAULT_CYCLES = 100


def new_cache(p):
    v = cache_values(p)
    random.seed(0)  # RND picks the same blocks every run, so a run can be repeated
    return {
        "block_size": p.block_size,
        "assoc": p.assoc,
        "policy": p.policy,
        "rows": v["rows"],
        "tags": [[None] * p.assoc for _ in range(v["rows"])],  # None = not valid
        "next": [0] * v["rows"],  # round robin position for each row
        "filled": bytearray(v["blocks"]),  # 1 once a block has been used
        "accesses": 0,
        "hits": 0,
        "compulsory": 0,
        "conflict": 0,
        "instructions": 0,
        "instruction_bytes": 0,
        "data": 0,  # data addresses
    }


def read(cache, address, length):
    # one access for every block (row) the bytes touch
    first = address // cache["block_size"]
    last = (address + length - 1) // cache["block_size"]
    for block in range(first, last + 1):
        read_block(cache, block)


def read_block(cache, block):
    row = block % cache["rows"]
    tag = block // cache["rows"]
    tags = cache["tags"][row]
    cache["accesses"] += 1

    if tag in tags:
        cache["hits"] += 1
        return

    if None in tags:
        # the row still has a block that isn't valid
        col = tags.index(None)
        cache["compulsory"] += 1
    else:
        col = replace(cache, row)
        cache["conflict"] += 1
    tags[col] = tag
    cache["filled"][row * cache["assoc"] + col] = 1


def replace(cache, row):
    if cache["policy"] == "RND":
        return random.randrange(cache["assoc"])
    col = cache["next"][row]
    cache["next"][row] = (col + 1) % cache["assoc"]
    return col


def invalidate_page(cache, page):
    # go through the physical page one block at a time
    first = page * PAGE_SIZE // cache["block_size"]
    for block in range(first, first + PAGE_SIZE // cache["block_size"]):
        tags = cache["tags"][block % cache["rows"]]
        tag = block // cache["rows"]
        if tag in tags:
            tags[tags.index(tag)] = None


def cache_results(p, cache, page_faults):
    v = cache_values(p)
    accesses = cache["accesses"]
    misses = cache["compulsory"] + cache["conflict"]
    instructions = cache["instructions"]

    # a miss reads the whole block from memory, 4 bytes at a time
    miss_cycles = MEMORY_READ_CYCLES * math.ceil(p.block_size / BYTES_PER_READ)
    cycles = (
        cache["hits"] * HIT_CYCLES
        + misses * miss_cycles
        + instructions * EXECUTE_CYCLES
        + cache["data"] * ADDRESS_CYCLES
        + page_faults * PAGE_FAULT_CYCLES
    )

    unused = v["blocks"] - sum(cache["filled"])
    # a block is its data plus its tag and valid bit
    unused_kb = unused * (p.block_size + (v["tag_bits"] + 1) / 8) / 1024

    return {
        "accesses": accesses,
        "addresses": instructions + cache["data"],
        "instruction_bytes": cache["instruction_bytes"],
        "data_bytes": cache["data"] * 4,
        "hits": cache["hits"],
        "misses": misses,
        "compulsory": cache["compulsory"],
        "conflict": cache["conflict"],
        "hit_rate": cache["hits"] * 100 / accesses if accesses else 0,
        "miss_rate": misses * 100 / accesses if accesses else 0,
        "cpi": cycles / instructions if instructions else 0,
        "instructions": instructions,
        "unused": unused,
        "blocks": v["blocks"],
        "unused_kb": unused_kb,
        "impl_kb": v["impl_kb"],
        "unused_percent": unused_kb * 100 / v["impl_kb"],
        "waste": unused_kb * COST_PER_KB,
    }
