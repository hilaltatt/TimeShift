"""Plotly görselleştirmeleri: zaman çizelgesi, karar ağacı, neden-sonuç grafiği."""
from __future__ import annotations

import textwrap

import networkx as nx
import plotly.graph_objects as go

from core.decision_tree import DecisionTree
from core.knowledge_graph import NODE_CLASS_LABELS, RELATION_LABELS
from core.search_algorithms import bfs_levels

GOLD, PURPLE, TEAL, BLUE, GRAY, PARCH, BG2 = "#D4AF37", "#8B5CF6", "#2DD4BF", "#3B82F6", "#6B7280", "#F1E9D2", "#151C30"
CLASS_COLORS = {"intervention": PURPLE, "historical": GOLD, "direct": TEAL, "indirect": BLUE, "uncertain": GRAY}
EDGE_COLORS = {"supported_historical": GOLD, "hypothetical_causal": "#A78BFA", "dependency": TEAL, "temporal": "#4B5563"}


def _wrap(s: str, w: int = 48) -> str:
    return "<br>".join(textwrap.wrap(s or "", w)[:6])


def _layout(fig: go.Figure, height: int = 360, title: str | None = None) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=50, b=10), title=title,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(21,28,48,0.35)",
        font=dict(color=PARCH, family="Inter, Segoe UI, sans-serif"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, bgcolor="rgba(0,0,0,0)"), hoverlabel=dict(bgcolor=BG2),
    )
    fig.update_xaxes(gridcolor="rgba(241,233,210,0.07)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(241,233,210,0.07)", zeroline=False)
    return fig


def timeline_figure(real_events, alt_events, intervention_years: list[int]) -> go.Figure:
    fig = go.Figure()
    lanes = [("Gerçek tarih", real_events, GOLD, 1), ("Alternatif zaman çizelgesi", alt_events, PURPLE, 0)]
    for name, evs, color, y in lanes:
        if not evs:
            continue
        colors = [TEAL if e.kind == "intervention" else (GOLD if e.kind == "historical" else color) for e in evs]
        symbols = ["diamond" if e.kind == "intervention" else "circle" for e in evs]
        fig.add_trace(go.Scatter(
            x=[e.year for e in evs], y=[y] * len(evs), mode="markers+lines", name=name,
            line=dict(color=color, width=2), marker=dict(size=13, color=colors, symbol=symbols, line=dict(color="#0B1020", width=1)),
            text=[f"<b>{e.year} · {e.title}</b><br>{_wrap(e.description)}" for e in evs],
            hovertemplate="%{text}<extra></extra>", customdata=[e.id for e in evs],
        ))
    for y in intervention_years:
        fig.add_vline(x=y, line=dict(color=TEAL, dash="dot", width=1.5))
    fig.update_yaxes(tickvals=[0, 1], ticktext=["Alternatif", "Gerçek"], range=[-0.6, 1.6])
    fig.update_xaxes(title="Yıl")
    return _layout(fig, 300)


def tree_figure(tree: DecisionTree, current: str | None = None) -> go.Figure:
    levels = bfs_levels(tree)
    pos = {}
    for d, lvl in enumerate(levels):
        for i, n in enumerate(lvl):
            pos[n] = (d, (i - (len(lvl) - 1) / 2))
    ex, ey = [], []
    for u, v in tree.graph.edges:
        ex += [pos[u][0], pos[v][0], None]
        ey += [pos[u][1], pos[v][1], None]
    fig = go.Figure(go.Scatter(x=ex, y=ey, mode="lines", line=dict(color="rgba(212,175,55,.45)", width=2), hoverinfo="skip"))
    ids = list(pos)
    col = []
    for n in ids:
        nd = tree.get(n)
        col.append(GOLD if nd.is_root else (TEAL if n == current else (PURPLE if nd.validation_status == "passed" else "#F59E0B")))
    labels = ["Gerçek tarih" if tree.get(n).is_root else f"{tree.get(n).intervention_year}" for n in ids]
    hover = ["<b>Kök – gerçek tarih</b>" if tree.get(n).is_root else
             f"<b>Müdahale {tree.get(n).depth}</b> ({tree.get(n).intervention_year})<br>{_wrap(tree.get(n).intervention or '')}"
             f"<br>Durum: {tree.get(n).validation_status}" for n in ids]
    fig.add_trace(go.Scatter(
        x=[pos[n][0] for n in ids], y=[pos[n][1] for n in ids], mode="markers+text", text=labels,
        textposition="top center", customdata=ids, hovertext=hover, hoverinfo="text",
        marker=dict(size=[24 if n == current else 18 for n in ids], color=col, line=dict(color=PARCH, width=1)),
    ))
    fig.update_xaxes(title="Derinlik (müdahale sayısı)", dtick=1)
    fig.update_yaxes(showticklabels=False)
    fig.update_layout(showlegend=False)
    return _layout(fig, 300)


def causal_figure(G: nx.DiGraph, classes: set[str] | None = None) -> go.Figure:
    classes = classes or set(CLASS_COLORS)
    nodes = [n for n in G.nodes if G.nodes[n]["node_class"] in classes]
    H = G.subgraph(nodes)
    # x = yıl (zamansal okunabilirlik), y = sınıf şeridi + sıra
    lane = {"historical": 2, "intervention": 1, "direct": 0, "indirect": -1, "uncertain": -2}
    seen: dict[tuple, int] = {}
    pos = {}
    for n in sorted(H.nodes, key=lambda n: (H.nodes[n]["year"], n)):
        d = H.nodes[n]
        key = (d["year"], d["node_class"])
        k = seen.get(key, 0)
        seen[key] = k + 1
        pos[n] = (d["year"], lane[d["node_class"]] + 0.32 * k)
    fig = go.Figure()
    for rel, color in EDGE_COLORS.items():
        ex, ey = [], []
        for u, v, d in H.edges(data=True):
            if d["relation"] == rel:
                ex += [pos[u][0], pos[v][0], None]
                ey += [pos[u][1], pos[v][1], None]
        if ex:
            fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", name=RELATION_LABELS[rel], hoverinfo="skip",
                                     line=dict(color=color, width=2 if rel != "temporal" else 1,
                                               dash="dot" if rel == "temporal" else ("dash" if rel == "hypothetical_causal" else "solid"))))
    for cls, color in CLASS_COLORS.items():
        ns = [n for n in H.nodes if H.nodes[n]["node_class"] == cls]
        if not ns:
            continue
        fig.add_trace(go.Scatter(
            x=[pos[n][0] for n in ns], y=[pos[n][1] for n in ns], mode="markers", name=NODE_CLASS_LABELS[cls],
            marker=dict(size=16, color=color, line=dict(color="#0B1020", width=1.5)), customdata=ns,
            hovertext=[f"<b>{H.nodes[n]['year']} · {H.nodes[n]['title']}</b><br>{_wrap(H.nodes[n]['rationale'])}" for n in ns],
            hoverinfo="text",
        ))
    fig.update_yaxes(tickvals=list(lane.values()), ticktext=[NODE_CLASS_LABELS[k] for k in lane], range=[-2.8, 3.2])
    fig.update_xaxes(title="Yıl")
    return _layout(fig, 520)
