# Minimum vertex cover, exact, for make.fun's graph kernel bounty.
#
# A minimum vertex cover is the complement of a maximum independent set
# (MIS), and an MIS of a graph is a maximum clique of its complement.
# Each connected component is solved apart, after stripping leaves
# (a vertex of degree <= 1 is always in some MIS, with its neighbour out):
#   * leafy / sparse cores go to a memoised MIS branch and bound over
#     bitmasks (branch on a maximum-degree vertex: take it with its
#     neighbours removed, or drop it), where leaf reductions cascade;
#   * other cores go to a Tomita-style maximum-clique search on the
#     complement graph, bounded by a greedy colouring computed with
#     bitset operations (each colour class is a clique of the original
#     graph, so the colour number bounds any independent set).
# Isolated vertices are never in a cover. Standard library only.
import os
import sys

sys.setrecursionlimit(10000)
BIT = [1 << i for i in range(64)]


def mis_branch(adj, mask, memo):
    """Size of a maximum independent set inside mask (bitmask B&B)."""
    got = memo.get(mask)
    if got is not None:
        return got
    taken = 0
    m = mask
    while m:
        best_v = -1
        best_d = -1
        leaf = -1
        mm = m
        while mm:
            b = mm & -mm
            v = b.bit_length() - 1
            mm ^= b
            d = (adj[v] & m).bit_count()
            if d <= 1:
                leaf = v
                break
            if d > best_d:
                best_d = d
                best_v = v
        if leaf >= 0:
            taken += 1
            m &= ~(adj[leaf] | BIT[leaf])
            continue
        v = best_v
        a = 1 + mis_branch(adj, m & ~(adj[v] | BIT[v]), memo)
        b = mis_branch(adj, m & ~BIT[v], memo)
        ans = taken + (a if a > b else b)
        memo[mask] = ans
        return ans
    memo[mask] = taken
    return taken


def max_clique(cadj, pmask):
    """Maximum clique size in the graph with adjacency bitmasks cadj,
    restricted to pmask. Greedy-colouring bound (MCS), bitset colouring."""
    # Greedy clique incumbent: take the lowest vertex, keep its neighbours.
    best = 0
    r = pmask
    while r:
        b = r & -r
        best += 1
        r &= cadj[b.bit_length() - 1]

    def colour_sort(p):
        # Partition p into colour classes (independent sets here, i.e.
        # cliques of the original graph); vertices come out grouped by
        # ascending colour, with pref[i] = mask of the vertices before i.
        ordered = []
        colours = []
        pref = []
        acc = 0
        colour = 0
        while p:
            colour += 1
            avail = p
            while avail:
                b = avail & -avail
                v = b.bit_length() - 1
                ordered.append(v)
                colours.append(colour)
                pref.append(acc)
                acc |= b
                p &= ~b
                avail &= ~b
                avail &= ~cadj[v]
        return ordered, colours, pref

    def expand(depth, verts, colours, pref):
        nonlocal best
        for i in range(len(verts) - 1, -1, -1):
            if depth + colours[i] <= best:
                return
            v = verts[i]
            new_p = pref[i] & cadj[v]
            if new_p:
                nv, nc, npr = colour_sort(new_p)
                expand(depth + 1, nv, nc, npr)
            elif depth + 1 > best:
                best = depth + 1

    verts, colours, pref = colour_sort(pmask)
    expand(0, verts, colours, pref)
    return best


def component_mis(adj, comp, n):
    """MIS size of one connected component (mask comp)."""
    mask = comp
    taken = 0
    # Strip leaves: degree <= 1 vertices join the independent set.
    while mask:
        mm = mask
        leaf = -1
        while mm:
            b = mm & -mm
            v = b.bit_length() - 1
            mm ^= b
            if (adj[v] & mask).bit_count() <= 1:
                leaf = v
                break
        if leaf < 0:
            break
        taken += 1
        mask &= ~(adj[leaf] | BIT[leaf])
    if not mask:
        return taken
    verts = []
    low = 0
    mm = mask
    while mm:
        b = mm & -mm
        v = b.bit_length() - 1
        mm ^= b
        verts.append(v)
        if (adj[v] & mask).bit_count() <= 2:
            low += 1
    if low * 3 >= len(verts):
        return taken + mis_branch(adj, mask, {})
    cadj = [0] * n
    for v in verts:
        cadj[v] = mask & ~adj[v] & ~BIT[v]
    return taken + max_clique(cadj, mask)


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    i = 1
    out = []
    for _ in range(nums[0]):
        n = nums[i]
        m = nums[i + 1]
        i += 2
        adj = [0] * n
        for _ in range(m):
            u = nums[i]
            v = nums[i + 1]
            i += 2
            adj[u] |= BIT[v]
            adj[v] |= BIT[u]
        active = 0
        for v in range(n):
            if adj[v]:
                active |= BIT[v]
        cover = active.bit_count()
        rest = active
        while rest:
            lsb = rest & -rest
            comp = lsb
            frontier = lsb
            while frontier:
                nxt = 0
                f = frontier
                while f:
                    b = f & -f
                    nxt |= adj[b.bit_length() - 1]
                    f ^= b
                frontier = nxt & rest & ~comp
                comp |= frontier
            rest &= ~comp
            cover -= component_mis(adj, comp, n)
        out.append(str(cover))
    return "\n".join(out) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    stem = name[:-3] if name.endswith(".in") else name
    with open(os.path.join(out_dir, stem + ".out"), "w") as f:
        f.write(solve(data))


if __name__ == "__main__":
    main()
