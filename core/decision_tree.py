"""Dallanan karar ağacı (NetworkX DiGraph). Düğümler asla silinmez."""
from __future__ import annotations

import networkx as nx

from config import MAX_INTERVENTIONS_PER_BRANCH
from core.state import SimulationNode


class TreeError(ValueError):
    pass


class DepthLimitError(TreeError):
    pass


class DecisionTree:
    def __init__(self, simulation_id: str):
        self.simulation_id = simulation_id
        self.graph = nx.DiGraph()
        self.nodes: dict[str, SimulationNode] = {}
        self.root_id: str | None = None

    # ---------------------------------------------------------- mutation
    def add_node(self, node: SimulationNode) -> None:
        if node.node_id in self.nodes:
            raise TreeError(f"Düğüm zaten var: {node.node_id}")
        if node.simulation_id != self.simulation_id:
            raise TreeError("Düğüm başka bir simülasyona ait.")
        if node.parent_id is None:
            if self.root_id is not None:
                raise TreeError("Ağacın zaten bir kökü var.")
            self.root_id = node.node_id
        else:
            if node.parent_id not in self.nodes:
                raise TreeError(f"Geçersiz ebeveyn düğüm: {node.parent_id}")
            if node.depth != self.nodes[node.parent_id].depth + 1:
                raise TreeError("Derinlik ebeveyn derinliği + 1 olmalı.")
        if node.depth > MAX_INTERVENTIONS_PER_BRANCH:
            raise DepthLimitError(f"Bir dalda en fazla {MAX_INTERVENTIONS_PER_BRANCH} müdahale yapılabilir.")
        self.nodes[node.node_id] = node
        self.graph.add_node(node.node_id, depth=node.depth, label=node.intervention or "Gerçek tarih")
        if node.parent_id:
            self.graph.add_edge(node.parent_id, node.node_id)

    def can_expand(self, node_id: str) -> bool:
        return self.get(node_id).depth < MAX_INTERVENTIONS_PER_BRANCH

    # ---------------------------------------------------------- queries
    def get(self, node_id: str) -> SimulationNode:
        if node_id not in self.nodes:
            raise TreeError(f"Düğüm bulunamadı: {node_id}")
        return self.nodes[node_id]

    def children(self, node_id: str) -> list[str]:
        # Oluşturulma sırasına göre deterministik
        kids = list(self.graph.successors(node_id))
        return sorted(kids, key=lambda k: (self.nodes[k].created_at, k))

    def parent(self, node_id: str) -> str | None:
        return self.get(node_id).parent_id

    def __len__(self) -> int:
        return len(self.nodes)

    @classmethod
    def from_nodes(cls, simulation_id: str, nodes: list[SimulationNode]) -> "DecisionTree":
        t = cls(simulation_id)
        for n in sorted(nodes, key=lambda n: (n.depth, n.created_at)):
            t.add_node(n)
        return t
