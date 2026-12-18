"""Durum uzayı arama algoritmaları (kütüphane traversal fonksiyonları KULLANILMADAN).

- bfs_levels   : düğümleri seviyelerine göre dolaşır (karar ağacı genel görünümü, alternatif dalların listesi)
- dfs_preorder : bir alt ağacı derinlik öncelikli dolaşır (bir dalın tüm devamları)
- path_to_root : bir dalın geçmişi (kökten düğüme karar zinciri)
- list_branches: kökten her yaprağa uzanan alternatif dallar (BFS ile bulunan yapraklar)
- bfs_find     : koşulu sağlayan en sığ düğüm (ör. ilk doğrulama uyarılı düğüm)
"""
from __future__ import annotations

from collections import deque
from typing import Callable

from core.decision_tree import DecisionTree


def bfs_levels(tree: DecisionTree, start: str | None = None) -> list[list[str]]:
    start = start or tree.root_id
    if start is None:
        return []
    levels: list[list[str]] = []
    queue: deque[tuple[str, int]] = deque([(start, 0)])
    visited = {start}
    while queue:
        node, lvl = queue.popleft()
        if len(levels) <= lvl:
            levels.append([])
        levels[lvl].append(node)
        for ch in tree.children(node):
            if ch not in visited:
                visited.add(ch)
                queue.append((ch, lvl + 1))
    return levels


def bfs_order(tree: DecisionTree, start: str | None = None) -> list[str]:
    return [n for lvl in bfs_levels(tree, start) for n in lvl]


def bfs_find(tree: DecisionTree, predicate: Callable[[str], bool], start: str | None = None) -> str | None:
    for n in bfs_order(tree, start):
        if predicate(n):
            return n
    return None


def dfs_preorder(tree: DecisionTree, start: str | None = None) -> list[str]:
    start = start or tree.root_id
    if start is None:
        return []
    order, stack, visited = [], [start], set()
    while stack:
        node = stack.pop()
        if node in visited:
            continue
        visited.add(node)
        order.append(node)
        # ilk çocuk önce ziyaret edilsin diye ters sırada yığına ekle
        for ch in reversed(tree.children(node)):
            stack.append(ch)
    return order


def path_to_root(tree: DecisionTree, node_id: str) -> list[str]:
    """Kökten verilen düğüme kadar olan yol (dalın karar geçmişi)."""
    path = []
    cur: str | None = node_id
    guard = 0
    while cur is not None:
        path.append(cur)
        cur = tree.get(cur).parent_id
        guard += 1
        if guard > len(tree) + 1:
            raise ValueError("Ağaçta döngü tespit edildi.")
    return list(reversed(path))


def leaves(tree: DecisionTree, start: str | None = None) -> list[str]:
    return [n for n in bfs_order(tree, start) if not tree.children(n)]


def list_branches(tree: DecisionTree) -> list[list[str]]:
    return [path_to_root(tree, leaf) for leaf in leaves(tree)]


def subtree_size(tree: DecisionTree, node_id: str) -> int:
    return len(dfs_preorder(tree, node_id))
