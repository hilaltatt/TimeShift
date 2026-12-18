"""Yönlü neden-sonuç grafiği (NetworkX).

Düğüm sınıfları: intervention | historical | direct | indirect | uncertain
Kenar türleri  : supported_historical | hypothetical_causal | dependency | temporal

Kaynakla desteklenen gerçek ilişkiler ile modelin ürettiği varsayımsal ilişkiler
kenar özniteliği 'relation' ve 'origin' (source | model | system) ile ayrılır.
Nedensellik yalnızca kronolojik yakınlıktan kurulmaz: varsayımsal kenarlar yalnızca
ajanın açıkça belirttiği caused_by / causal_links ilişkilerinden gelir; 'temporal'
kenarlar yalnızca sıralama bilgisidir ve nedensellik iddia etmez.
"""
from __future__ import annotations

import networkx as nx

from core.state import SimulationNode

NODE_CLASS_LABELS = {
    "intervention": "Kullanıcı müdahalesi",
    "historical": "Gerçek tarih",
    "direct": "Doğrudan etki",
    "indirect": "Dolaylı etki",
    "uncertain": "Belirsiz sonuç",
}
RELATION_LABELS = {
    "supported_historical": "Kaynakla desteklenen tarihsel ilişki",
    "hypothetical_causal": "Varsayımsal neden-sonuç",
    "dependency": "Bağımlılık",
    "temporal": "Zamansal sıra",
}


def classify(event, intervention_ids: set[str]) -> str:
    if event.kind == "intervention":
        return "intervention"
    if event.kind == "historical":
        return "historical"
    if event.certainty == "low":
        return "uncertain"
    if any(c in intervention_ids for c in event.caused_by):
        return "direct"
    return "indirect"


def build_causal_graph(node: SimulationNode) -> nx.DiGraph:
    G = nx.DiGraph()
    iv_ids = {e.id for e in node.timeline if e.kind == "intervention"}
    for e in node.timeline:
        G.add_node(e.id, title=e.title, year=e.year, description=e.description, rationale=e.rationale,
                   kind=e.kind, node_class=classify(e, iv_ids), horizon=e.horizon, certainty=e.certainty,
                   source_ids=list(e.source_ids))
    # varsayımsal ilişkiler (model)
    for link in node.causal_links:
        if link.cause_id in G and link.effect_id in G:
            G.add_edge(link.cause_id, link.effect_id, relation=link.relation, explanation=link.explanation,
                       origin="model")
    for e in node.timeline:
        for c in e.caused_by:
            if c in G and not G.has_edge(c, e.id):
                G.add_edge(c, e.id, relation="hypothetical_causal", explanation=e.rationale, origin="model")
    # gerçek tarih: ardışık kaynaklı kayıtlar arasında yalnızca zamansal sıra
    hist = sorted((e for e in node.timeline if e.kind == "historical"), key=lambda e: e.year)
    for a, b in zip(hist, hist[1:]):
        if not G.has_edge(a.id, b.id):
            G.add_edge(a.id, b.id, relation="temporal", explanation="Kronolojik sıra (nedensellik iddiası değil).",
                       origin="system")
    # Tarih uzmanının kaynaklı nedenleri → müdahale noktası (supported_historical)
    hist_out = (node.agent_outputs or {}).get("historian") or {}
    cause_sources = {s for cl in hist_out.get("causes", []) for s in cl.get("source_ids", [])}
    for e in hist:
        if set(e.source_ids) & cause_sources:
            for iv in iv_ids:
                if G.nodes[iv]["year"] >= e.year:
                    G.add_edge(e.id, iv, relation="supported_historical",
                               explanation="Tarih uzmanı bu kaynağı müdahale noktasının nedeni olarak gösterdi.",
                               origin="source")
    return G


def check_graph(G: nx.DiGraph, declared_links: list | None = None) -> dict:
    """Geçersiz bağlantı, eksik düğüm, döngü ve zamansal ters bağlantı kontrolü."""
    missing = []
    for link in declared_links or []:
        for end in (link.cause_id, link.effect_id):
            if end not in G:
                missing.append(end)
    cycles = list(nx.simple_cycles(G))
    inverted = [(u, v) for u, v in G.edges if G.nodes[u].get("year", 0) > G.nodes[v].get("year", 0)]
    isolated_hyp = [n for n in G.nodes if G.degree(n) == 0 and G.nodes[n].get("kind") == "hypothetical"]
    return {
        "is_dag": nx.is_directed_acyclic_graph(G),
        "cycles": cycles[:10],
        "missing_nodes": sorted(set(missing)),
        "temporal_inversions": inverted,
        "isolated_hypothetical": isolated_hyp,
        "n_nodes": G.number_of_nodes(),
        "n_edges": G.number_of_edges(),
        "note": "Nedensel döngüler zamansal olarak ayrıştırılmış düğümlerle (her olay ayrı yıl/kimlik) önlenir; "
                "aynı yıl içindeki karşılıklı etkiler modellenmez.",
    }
