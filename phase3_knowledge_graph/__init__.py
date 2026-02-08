"""
Phase 3: Knowledge Graph Construction

This module builds a queryable knowledge graph from Phase 1 (drug resolution)
and Phase 2 (MOA ingestion) data.

Components:
- graph_database: Core graph data structure and operations
- graph_builder: Population from DrugMolecule and MOAFact entities
- graph_queries: Common query patterns and graph analytics
- graph_viz: Visualization of drug-target-pathway networks

Graph Schema:
Nodes:
- Drug (rxcui, name, molecule_type)
- Target (name, target_type, uniprot_id)
- Pathway (name, pathway_id, reactome_id)
- MOAFact (moa_id, text, source, confidence)

Edges:
- Drug -[HAS_MOA]-> MOAFact
- MOAFact -[TARGETS]-> Target
- MOAFact -[AFFECTS_PATHWAY]-> Pathway
- Drug -[TREATS]-> Condition (future)
"""

from .graph_database import (
    KnowledgeGraph, GraphNode, GraphEdge, GraphBackend, 
    NodeType, EdgeType
)
from .graph_builder import GraphBuilder
from .graph_queries import GraphQueryEngine

__all__ = [
    'KnowledgeGraph',
    'GraphNode',
    'GraphEdge',
    'GraphBackend',
    'NodeType',
    'EdgeType',
    'GraphBuilder',
    'GraphQueryEngine',
]
