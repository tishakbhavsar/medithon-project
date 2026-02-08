"""
Knowledge Graph Database Layer

Provides a unified interface for graph operations supporting multiple backends:
- NetworkX: In-memory graph for development and small datasets
- Neo4j: Production-ready graph database (future)

Design: Backend-agnostic API with strategy pattern for implementation.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Any, Tuple
from enum import Enum
import networkx as nx
from datetime import datetime


class GraphBackend(Enum):
    """Supported graph database backends"""
    NETWORKX = "networkx"
    NEO4J = "neo4j"


class NodeType(Enum):
    """Types of nodes in the knowledge graph"""
    DRUG = "Drug"
    TARGET = "Target"
    PATHWAY = "Pathway"
    MOA_FACT = "MOAFact"
    CONDITION = "Condition"  # Future use


class EdgeType(Enum):
    """Types of relationships in the knowledge graph"""
    HAS_MOA = "HAS_MOA"
    TARGETS = "TARGETS"
    AFFECTS_PATHWAY = "AFFECTS_PATHWAY"
    TREATS = "TREATS"  # Future use
    SIMILAR_TO = "SIMILAR_TO"  # Drug similarity


@dataclass
class GraphNode:
    """Represents a node in the knowledge graph"""
    node_id: str
    node_type: NodeType
    properties: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    
    def __hash__(self):
        return hash(self.node_id)


@dataclass
class GraphEdge:
    """Represents an edge in the knowledge graph"""
    source_id: str
    target_id: str
    edge_type: EdgeType
    properties: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


class KnowledgeGraph:
    """
    Unified interface for knowledge graph operations.
    
    Supports multiple backends (NetworkX, Neo4j) with consistent API.
    Default: NetworkX for in-memory graph operations.
    """
    
    def __init__(self, backend: GraphBackend = GraphBackend.NETWORKX):
        self.backend = backend
        self._graph = None
        self._nodes: Dict[str, GraphNode] = {}
        self._edges: List[GraphEdge] = []
        
        if backend == GraphBackend.NETWORKX:
            self._graph = nx.MultiDiGraph()
        elif backend == GraphBackend.NEO4J:
            raise NotImplementedError("Neo4j backend coming in Phase 3 Part 2")
        
        self.stats = {
            'nodes_created': 0,
            'edges_created': 0,
            'last_updated': datetime.now()
        }
    
    # ==================== Node Operations ====================
    
    def add_node(self, node: GraphNode) -> bool:
        """
        Add a node to the graph.
        
        Args:
            node: GraphNode to add
            
        Returns:
            True if node was added, False if already exists
        """
        if node.node_id in self._nodes:
            return False
        
        self._nodes[node.node_id] = node
        
        if self.backend == GraphBackend.NETWORKX:
            self._graph.add_node(
                node.node_id,
                node_type=node.node_type.value,
                **node.properties
            )
        
        self.stats['nodes_created'] += 1
        self.stats['last_updated'] = datetime.now()
        return True
    
    def get_node(self, node_id: str) -> Optional[GraphNode]:
        """Retrieve a node by ID"""
        return self._nodes.get(node_id)
    
    def get_nodes_by_type(self, node_type: NodeType) -> List[GraphNode]:
        """Get all nodes of a specific type"""
        return [
            node for node in self._nodes.values()
            if node.node_type == node_type
        ]
    
    def node_exists(self, node_id: str) -> bool:
        """Check if a node exists"""
        return node_id in self._nodes
    
    def update_node_properties(self, node_id: str, properties: Dict[str, Any]) -> bool:
        """Update properties of an existing node"""
        if node_id not in self._nodes:
            return False
        
        node = self._nodes[node_id]
        node.properties.update(properties)
        
        if self.backend == GraphBackend.NETWORKX:
            self._graph.nodes[node_id].update(properties)
        
        self.stats['last_updated'] = datetime.now()
        return True
    
    # ==================== Edge Operations ====================
    
    def add_edge(self, edge: GraphEdge) -> bool:
        """
        Add an edge to the graph.
        
        Args:
            edge: GraphEdge to add
            
        Returns:
            True if edge was added, False if source/target doesn't exist
        """
        if not self.node_exists(edge.source_id):
            raise ValueError(f"Source node {edge.source_id} does not exist")
        if not self.node_exists(edge.target_id):
            raise ValueError(f"Target node {edge.target_id} does not exist")
        
        self._edges.append(edge)
        
        if self.backend == GraphBackend.NETWORKX:
            self._graph.add_edge(
                edge.source_id,
                edge.target_id,
                key=edge.edge_type.value,
                edge_type=edge.edge_type.value,
                **edge.properties
            )
        
        self.stats['edges_created'] += 1
        self.stats['last_updated'] = datetime.now()
        return True
    
    def get_edges(self, source_id: Optional[str] = None, 
                  target_id: Optional[str] = None,
                  edge_type: Optional[EdgeType] = None) -> List[GraphEdge]:
        """
        Get edges matching criteria.
        
        Args:
            source_id: Filter by source node
            target_id: Filter by target node
            edge_type: Filter by edge type
            
        Returns:
            List of matching edges
        """
        results = self._edges
        
        if source_id:
            results = [e for e in results if e.source_id == source_id]
        if target_id:
            results = [e for e in results if e.target_id == target_id]
        if edge_type:
            results = [e for e in results if e.edge_type == edge_type]
        
        return results
    
    # ==================== Query Operations ====================
    
    def get_neighbors(self, node_id: str, edge_type: Optional[EdgeType] = None) -> List[GraphNode]:
        """
        Get all neighbor nodes.
        
        Args:
            node_id: Node to find neighbors for
            edge_type: Filter by specific edge type
            
        Returns:
            List of neighboring nodes
        """
        if not self.node_exists(node_id):
            return []
        
        if self.backend == GraphBackend.NETWORKX:
            neighbors = []
            for _, target, key, data in self._graph.out_edges(node_id, keys=True, data=True):
                if edge_type is None or data.get('edge_type') == edge_type.value:
                    neighbors.append(self._nodes[target])
            return neighbors
        
        return []
    
    def get_predecessors(self, node_id: str, edge_type: Optional[EdgeType] = None) -> List[GraphNode]:
        """Get all nodes that have edges pointing to this node"""
        if not self.node_exists(node_id):
            return []
        
        if self.backend == GraphBackend.NETWORKX:
            predecessors = []
            for source, _, key, data in self._graph.in_edges(node_id, keys=True, data=True):
                if edge_type is None or data.get('edge_type') == edge_type.value:
                    predecessors.append(self._nodes[source])
            return predecessors
        
        return []
    
    def find_path(self, source_id: str, target_id: str) -> Optional[List[str]]:
        """
        Find shortest path between two nodes.
        
        Args:
            source_id: Starting node
            target_id: Ending node
            
        Returns:
            List of node IDs forming the path, or None if no path exists
        """
        if not (self.node_exists(source_id) and self.node_exists(target_id)):
            return None
        
        if self.backend == GraphBackend.NETWORKX:
            try:
                return nx.shortest_path(self._graph, source_id, target_id)
            except nx.NetworkXNoPath:
                return None
        
        return None
    
    def get_subgraph(self, node_ids: List[str]) -> 'KnowledgeGraph':
        """
        Extract a subgraph containing specified nodes and their relationships.
        
        Args:
            node_ids: List of node IDs to include
            
        Returns:
            New KnowledgeGraph containing the subgraph
        """
        subgraph = KnowledgeGraph(backend=self.backend)
        
        # Add nodes
        for node_id in node_ids:
            if node_id in self._nodes:
                subgraph.add_node(self._nodes[node_id])
        
        # Add edges between included nodes
        for edge in self._edges:
            if edge.source_id in node_ids and edge.target_id in node_ids:
                subgraph.add_edge(edge)
        
        return subgraph
    
    # ==================== Statistics & Utilities ====================
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get graph statistics"""
        stats = self.stats.copy()
        
        if self.backend == GraphBackend.NETWORKX:
            stats['total_nodes'] = self._graph.number_of_nodes()
            stats['total_edges'] = self._graph.number_of_edges()
            
            # Count by node type
            stats['nodes_by_type'] = {}
            for node_type in NodeType:
                count = len(self.get_nodes_by_type(node_type))
                if count > 0:
                    stats['nodes_by_type'][node_type.value] = count
            
            # Count by edge type
            stats['edges_by_type'] = {}
            for edge_type in EdgeType:
                count = len([e for e in self._edges if e.edge_type == edge_type])
                if count > 0:
                    stats['edges_by_type'][edge_type.value] = count
        
        return stats
    
    def export_networkx(self) -> nx.MultiDiGraph:
        """Export the NetworkX graph for advanced analysis"""
        if self.backend != GraphBackend.NETWORKX:
            raise ValueError("Can only export NetworkX graphs")
        return self._graph
    
    def clear(self):
        """Clear all nodes and edges"""
        self._nodes.clear()
        self._edges.clear()
        
        if self.backend == GraphBackend.NETWORKX:
            self._graph.clear()
        
        self.stats = {
            'nodes_created': 0,
            'edges_created': 0,
            'last_updated': datetime.now()
        }
    
    def __repr__(self):
        stats = self.get_statistics()
        return (f"KnowledgeGraph(backend={self.backend.value}, "
                f"nodes={stats.get('total_nodes', 0)}, "
                f"edges={stats.get('total_edges', 0)})")
