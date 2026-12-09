"""Conflict-free alternatives: four successive weighted matchings.
All eligible edges are considered; no fixed participant limit.
An edge occurs in at most one column, and is displayed in both players' rows.
"""
from weighted_matching import Graph, max_weight_matching


def plan_columns(suggestions, count=4, *, last_opponents=None):
    """Prioritize number of pairs, then avoid immediate rematches, then quality.

    last_opponents maps each Ready player to their last completed opponent.
    Each side for whom a pairing is an immediate repeat contributes one penalty.
    """
    last_opponents = last_opponents or {}
    ids=list(suggestions)
    order={p:i for i,p in enumerate(ids)}
    ranked={p:{c.id:(i,c) for i,c in enumerate(cs)} for p,cs in suggestions.items()}
    graph=Graph(); graph.add_nodes_from(ids)
    n=len(ids)
    # With equal cardinality, minimize immediate-repeat sides first,
    # then prefer ordinary pairs, mutual rank and earlier waiting players.
    # Each scale dominates all lower-tier weights in an entire matching.
    tie_scale=max(1,n*n+n+1)
    ordinary_scale=(2*n*tie_scale+2*n+1)*max(1,n)
    immediate_scale=(ordinary_scale+2*n*tie_scale+2*n+1)*max(1,n)
    for a in ids:
        for b,(i,c) in ranked[a].items():
            if order[a]>=order.get(b,-1) or a not in ranked.get(b,{}): continue
            j,d=ranked[b][a]
            quality=(0 if c.fallback or d.fallback else ordinary_scale) - (i+j)*tie_scale - order[a]-order[b]
            repeats=int(last_opponents.get(a)==b)+int(last_opponents.get(b)==a)
            graph.add_edge(a,b,weight=quality-repeats*immediate_scale)
    out=[]
    for _ in range(count):
        matching=max_weight_matching(graph,maxcardinality=True,weight='weight')
        pairs=tuple(sorted((tuple(sorted((a,b),key=order.__getitem__)) for a,b in matching),key=lambda p:(order[p[0]],order[p[1]])))
        out.append(pairs)
        graph.remove_edges_from(pairs)
    return tuple(out)
