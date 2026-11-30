"""Virtual memory simulation. Every address is also read through the cache (Milestone 3)."""

# AI use: Claude was used for the initial draft and for helping in reviews.
# We also used Claude to analyze the simulator (VMCacheSim_v1.0.exe) and its results, so the page fault handling here matches it.

from collections import deque

from cache import invalidate_page, new_cache, read
from calc import PAGE_SIZE, PT_ENTRIES, memory_values
from tracefile import read_trace


def simulate(p):
    mem = memory_values(p)
    free = deque(range(mem["system_pages"], mem["phys_pages"]))
    tables = [{} for _ in p.traces]  # virtual page -> physical page, oldest first
    used = [set() for _ in p.traces]
    stats = {"mapped": 0, "hits": 0, "from_free": 0, "faults": 0, "victim": 0}
    cache = new_cache(p)

    traces = [list(read_trace(name)) for name in p.traces]
    pos = [0] * len(traces)
    running = list(range(len(traces)))

    # round robin
    while running:
        for pid in list(running):
            trace = traces[pid]
            start = pos[pid]
            if p.time_slice == -1 or start + p.time_slice > len(trace):
                # not enough trace left for a full slice, so the process finishes
                end = len(trace)
                done = True
            else:
                end = start + p.time_slice
                done = False

            for address, length, data in trace[start:end]:
                cache["instructions"] += 1
                cache["instruction_bytes"] += length
                cache["data"] += len(data)
                # look up the instruction and its data (always 4 bytes) in the page table first,
                # then read them through the cache
                reads = []
                for a, size in [(address, length)] + [(d, 4) for d in data]:
                    page = access(pid, a, tables, used, free, stats, cache)
                    if page is not None:
                        reads.append((page * PAGE_SIZE + a % PAGE_SIZE, size))
                for physical, size in reads:
                    read(cache, physical, size)
            pos[pid] = end

            if done:
                end_process(pid, tables, free, cache)
                running.remove(pid)

    stats["system_pages"] = mem["system_pages"]
    stats["user_pages"] = mem["phys_pages"] - mem["system_pages"]
    stats["processes"] = [
        {
            "used": len(u),
            "percent": len(u) * 100 / PT_ENTRIES,
            "wasted": (PT_ENTRIES - len(u)) * mem["pte_bits"] // 8,
        }
        for u in used
    ]
    return stats, cache


def access(pid, address, tables, used, free, stats, cache):
    """Look up the address and return its physical page (None if no page could be mapped)."""
    stats["mapped"] += 1
    vpn = (address & 0x7FFFFFFF) // PAGE_SIZE
    table = tables[pid]
    if vpn in table:
        stats["hits"] += 1
        return table[vpn]

    if free:
        stats["from_free"] += 1
        ppn = free.popleft()
    else:
        stats["faults"] += 1
        victim = pick_victim(pid, tables, stats)
        if victim is None:
            return None
        # take that process's oldest page
        old_vpn = list(tables[victim])[0]
        ppn = tables[victim].pop(old_vpn)
        # whatever the cache holds from that page is no longer good
        invalidate_page(cache, ppn)

    table[vpn] = ppn
    used[pid].add(vpn)
    return ppn


def pick_victim(pid, tables, stats):
    # start with the process that gave up the last page (the next one if that is us),
    # and skip processes that have no pages
    count = len(tables)
    victim = stats["victim"]
    if victim == pid:
        victim = (victim + 1) % count
    for i in range(count):
        if len(tables[victim]) > 0:
            stats["victim"] = victim
            return victim
        victim = (victim + 1) % count
    return None


def end_process(pid, tables, free, cache):
    for ppn in tables[pid].values():
        invalidate_page(cache, ppn)
    free.extend(tables[pid].values())
    tables[pid].clear()
