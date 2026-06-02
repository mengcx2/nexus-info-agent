import networkx as nx
from collections import defaultdict
from typing import List, Dict, Set
from datetime import datetime


class HeterogeneousGraph:
    def __init__(self):
        self.graph = nx.Graph()

    def add_article(self, article_id: int, title: str, source: str, keywords: List[str] = None):
        self.graph.add_node(f"article_{article_id}", type="article", title=title, source=source)
        if keywords:
            for kw in keywords:
                self.graph.add_node(f"keyword_{kw}", type="keyword", text=kw)
                self.graph.add_edge(f"article_{article_id}", f"keyword_{kw}", relation="contains")

    def add_source(self, article_id: int, source: str):
        self.graph.add_node(f"source_{source}", type="source", name=source)
        self.graph.add_edge(f"article_{article_id}", f"source_{source}", relation="from")

    def add_time_slot(self, article_id: int, published_at: datetime):
        if published_at:
            slot = published_at.strftime("%Y-%m-%d-%H")
            self.graph.add_node(f"time_{slot}", type="time_slot", value=slot)
            self.graph.add_edge(f"article_{article_id}", f"time_{slot}", relation="published_at")

    def get_related_articles(self, article_id: int, max_depth: int = 2) -> List[int]:
        node = f"article_{article_id}"
        if node not in self.graph:
            return []
        related = set()
        for depth in range(1, max_depth + 1):
            neighbors = set()
            for n in [node] + list(related):
                for neighbor in self.graph.neighbors(n):
                    if neighbor.startswith("article_") and neighbor != node:
                        neighbors.add(neighbor)
            related.update(neighbors)
        return [int(n.replace("article_", "")) for n in related]

    def get_hot_keywords(self, top_n: int = 20) -> List[str]:
        keyword_nodes = [n for n, d in self.graph.nodes(data=True) if d.get("type") == "keyword"]
        degrees = [(n, self.graph.degree(n)) for n in keyword_nodes]
        degrees.sort(key=lambda x: x[1], reverse=True)
        return [n.replace("keyword_", "") for n, _ in degrees[:top_n]]

    def get_graph_stats(self) -> Dict:
        return {
            "nodes": self.graph.number_of_nodes(),
            "edges": self.graph.number_of_edges(),
            "article_nodes": len([n for n, d in self.graph.nodes(data=True) if d.get("type") == "article"]),
            "keyword_nodes": len([n for n, d in self.graph.nodes(data=True) if d.get("type") == "keyword"])
        }


heterogeneous_graph = HeterogeneousGraph()
