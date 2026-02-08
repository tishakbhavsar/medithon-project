"""
Graph Query Engine - Common Query Patterns

This module provides high-level query functions for the knowledge graph:
- Find drugs by target
- Find drugs by pathway
- Find all targets for a drug
- Find similar drugs (by shared targets/pathways)
- Path analysis between entities
- Subgraph extraction for focused analysis
"""

from typing import List, Optional, Set, Dict, Any, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phase3_knowledge_graph.graph_database import (
    KnowledgeGraph, GraphNode, NodeType, EdgeType
)


@dataclass
class DrugTargetResult:
    """Result of a drug-target query"""
    drug_rxcui: str
    drug_name: str
    targets: List[Tuple[str, str]]  # (target_name, interaction_type)
    moa_count: int
    confidence: float


@dataclass
class TargetDrugResult:
    """Result of a target-drugs query"""
    target_name: str
    target_type: str
    drugs: List[Tuple[str, str, str]]  # (rxcui, name, interaction_type)
    drug_count: int


@dataclass
class PathwayDrugResult:
    """Result of a pathway-drugs query"""
    pathway_name: str
    drugs: List[Tuple[str, str]]  # (rxcui, name)
    drug_count: int


@dataclass
class DrugSimilarity:
    """Similarity between two drugs"""
    drug1_rxcui: str
    drug1_name: str
    drug2_rxcui: str
    drug2_name: str
    shared_targets: List[str]
    shared_pathways: List[str]
    similarity_score: float  # 0.0 to 1.0


class GraphQueryEngine:
    """
    High-level query interface for the knowledge graph.
    
    Usage:
        query_engine = GraphQueryEngine(graph)
        results = query_engine.find_drugs_by_target("beta adrenergic receptor")
    """
    
    def __init__(self, graph: KnowledgeGraph):
        self.graph = graph
    
    # ==================== Drug-centric Queries ====================
    
    def get_drug_targets(self, drug_rxcui: str) -> Optional[DrugTargetResult]:
        """
        Get all targets for a specific drug.
        
        Args:
            drug_rxcui: RxCUI of the drug
            
        Returns:
            DrugTargetResult with all targets, or None if drug not found
        """
        drug_node_id = f"drug:{drug_rxcui}"
        drug_node = self.graph.get_node(drug_node_id)
        
        if not drug_node:
            return None
        
        # Get all MOA facts for this drug
        moa_facts = self.graph.get_neighbors(drug_node_id, EdgeType.HAS_MOA)
        
        # Collect all targets from MOA facts
        targets: List[Tuple[str, str]] = []
        total_confidence = 0.0
        
        for moa_fact in moa_facts:
            # Get targets from this MOA fact
            target_nodes = self.graph.get_neighbors(moa_fact.node_id, EdgeType.TARGETS)
            
            for target_node in target_nodes:
                # Get interaction type from edge properties
                edges = self.graph.get_edges(
                    source_id=moa_fact.node_id,
                    target_id=target_node.node_id,
                    edge_type=EdgeType.TARGETS
                )
                
                for edge in edges:
                    interaction_type = edge.properties.get('interaction_type', 'unknown')
                    targets.append((target_node.properties['name'], interaction_type))
                    total_confidence += edge.properties.get('confidence', 0.0)
        
        avg_confidence = total_confidence / len(targets) if targets else 0.0
        
        return DrugTargetResult(
            drug_rxcui=drug_rxcui,
            drug_name=drug_node.properties.get('name', 'unknown'),
            targets=targets,
            moa_count=len(moa_facts),
            confidence=avg_confidence
        )
    
    def get_drug_pathways(self, drug_rxcui: str) -> List[str]:
        """
        Get all pathways affected by a drug.
        
        Args:
            drug_rxcui: RxCUI of the drug
            
        Returns:
            List of pathway names
        """
        drug_node_id = f"drug:{drug_rxcui}"
        
        if not self.graph.node_exists(drug_node_id):
            return []
        
        # Get all MOA facts for this drug
        moa_facts = self.graph.get_neighbors(drug_node_id, EdgeType.HAS_MOA)
        
        # Collect all pathways
        pathways = set()
        for moa_fact in moa_facts:
            pathway_nodes = self.graph.get_neighbors(moa_fact.node_id, EdgeType.AFFECTS_PATHWAY)
            for pathway_node in pathway_nodes:
                pathways.add(pathway_node.properties['name'])
        
        return sorted(list(pathways))
    
    # ==================== Target-centric Queries ====================
    
    def find_drugs_by_target(self, target_name: str, 
                            interaction_type: Optional[str] = None) -> TargetDrugResult:
        """
        Find all drugs that target a specific molecular target.
        
        Args:
            target_name: Name of the target (e.g., "beta adrenergic receptor")
            interaction_type: Optional filter by interaction type (e.g., "antagonist")
            
        Returns:
            TargetDrugResult with all matching drugs
        """
        # Find the target node
        target_node_id = f"target:{target_name.lower().replace(' ', '_')}"
        target_node = self.graph.get_node(target_node_id)
        
        if not target_node:
            return TargetDrugResult(
                target_name=target_name,
                target_type='not_found',
                drugs=[],
                drug_count=0
            )
        
        # Get all MOA facts that target this
        moa_facts = self.graph.get_predecessors(target_node_id, EdgeType.TARGETS)
        
        # Find drugs for each MOA fact
        drugs: List[Tuple[str, str, str]] = []
        seen_drugs = set()
        
        for moa_fact in moa_facts:
            # Get the drug for this MOA fact
            drug_nodes = self.graph.get_predecessors(moa_fact.node_id, EdgeType.HAS_MOA)
            
            for drug_node in drug_nodes:
                drug_rxcui = drug_node.properties['rxcui']
                
                if drug_rxcui in seen_drugs:
                    continue
                
                # Get interaction type from edge
                edges = self.graph.get_edges(
                    source_id=moa_fact.node_id,
                    target_id=target_node_id,
                    edge_type=EdgeType.TARGETS
                )
                
                for edge in edges:
                    edge_interaction = edge.properties.get('interaction_type', 'unknown')
                    
                    # Filter by interaction type if specified
                    if interaction_type and edge_interaction != interaction_type:
                        continue
                    
                    drugs.append((
                        drug_rxcui,
                        drug_node.properties.get('name', 'unknown'),
                        edge_interaction
                    ))
                    seen_drugs.add(drug_rxcui)
        
        return TargetDrugResult(
            target_name=target_name,
            target_type=target_node.properties.get('target_type', 'unknown'),
            drugs=drugs,
            drug_count=len(drugs)
        )
    
    def get_all_targets(self) -> List[Tuple[str, str, int]]:
        """
        Get all targets in the graph with drug counts.
        
        Returns:
            List of (target_name, target_type, drug_count) tuples
        """
        target_nodes = self.graph.get_nodes_by_type(NodeType.TARGET)
        
        results = []
        for target_node in target_nodes:
            # Count drugs targeting this
            moa_facts = self.graph.get_predecessors(target_node.node_id, EdgeType.TARGETS)
            drug_count = len(set(
                drug.properties['rxcui']
                for moa in moa_facts
                for drug in self.graph.get_predecessors(moa.node_id, EdgeType.HAS_MOA)
            ))
            
            results.append((
                target_node.properties['name'],
                target_node.properties.get('target_type', 'unknown'),
                drug_count
            ))
        
        return sorted(results, key=lambda x: x[2], reverse=True)
    
    # ==================== Pathway-centric Queries ====================
    
    def find_drugs_by_pathway(self, pathway_name: str) -> PathwayDrugResult:
        """
        Find all drugs that affect a specific pathway.
        
        Args:
            pathway_name: Name of the pathway (e.g., "renin-angiotensin-aldosterone system")
            
        Returns:
            PathwayDrugResult with all matching drugs
        """
        pathway_node_id = f"pathway:{pathway_name.lower().replace(' ', '_')}"
        pathway_node = self.graph.get_node(pathway_node_id)
        
        if not pathway_node:
            return PathwayDrugResult(
                pathway_name=pathway_name,
                drugs=[],
                drug_count=0
            )
        
        # Get all MOA facts affecting this pathway
        moa_facts = self.graph.get_predecessors(pathway_node_id, EdgeType.AFFECTS_PATHWAY)
        
        # Find drugs for each MOA fact
        drugs: List[Tuple[str, str]] = []
        seen_drugs = set()
        
        for moa_fact in moa_facts:
            drug_nodes = self.graph.get_predecessors(moa_fact.node_id, EdgeType.HAS_MOA)
            
            for drug_node in drug_nodes:
                drug_rxcui = drug_node.properties['rxcui']
                
                if drug_rxcui not in seen_drugs:
                    drugs.append((
                        drug_rxcui,
                        drug_node.properties.get('name', 'unknown')
                    ))
                    seen_drugs.add(drug_rxcui)
        
        return PathwayDrugResult(
            pathway_name=pathway_name,
            drugs=drugs,
            drug_count=len(drugs)
        )
    
    def get_all_pathways(self) -> List[Tuple[str, int]]:
        """
        Get all pathways in the graph with drug counts.
        
        Returns:
            List of (pathway_name, drug_count) tuples
        """
        pathway_nodes = self.graph.get_nodes_by_type(NodeType.PATHWAY)
        
        results = []
        for pathway_node in pathway_nodes:
            # Count drugs affecting this pathway
            moa_facts = self.graph.get_predecessors(pathway_node.node_id, EdgeType.AFFECTS_PATHWAY)
            drug_count = len(set(
                drug.properties['rxcui']
                for moa in moa_facts
                for drug in self.graph.get_predecessors(moa.node_id, EdgeType.HAS_MOA)
            ))
            
            results.append((
                pathway_node.properties['name'],
                drug_count
            ))
        
        return sorted(results, key=lambda x: x[1], reverse=True)
    
    # ==================== Similarity & Comparison ====================
    
    def find_similar_drugs(self, drug_rxcui: str, top_n: int = 5) -> List[DrugSimilarity]:
        """
        Find drugs similar to a given drug based on shared targets and pathways.
        
        Args:
            drug_rxcui: RxCUI of the reference drug
            top_n: Number of similar drugs to return
            
        Returns:
            List of DrugSimilarity objects sorted by similarity score
        """
        drug_node_id = f"drug:{drug_rxcui}"
        drug_node = self.graph.get_node(drug_node_id)
        
        if not drug_node:
            return []
        
        # Get targets and pathways for reference drug
        ref_targets = set(t[0] for t in self.get_drug_targets(drug_rxcui).targets)
        ref_pathways = set(self.get_drug_pathways(drug_rxcui))
        
        # Compare with all other drugs
        similarities = []
        all_drugs = self.graph.get_nodes_by_type(NodeType.DRUG)
        
        for other_drug in all_drugs:
            other_rxcui = other_drug.properties['rxcui']
            
            if other_rxcui == drug_rxcui:
                continue
            
            # Get targets and pathways for other drug
            other_result = self.get_drug_targets(other_rxcui)
            if not other_result:
                continue
            
            other_targets = set(t[0] for t in other_result.targets)
            other_pathways = set(self.get_drug_pathways(other_rxcui))
            
            # Calculate shared entities
            shared_targets = ref_targets & other_targets
            shared_pathways = ref_pathways & other_pathways
            
            if not shared_targets and not shared_pathways:
                continue
            
            # Calculate similarity score (Jaccard-like)
            target_similarity = len(shared_targets) / len(ref_targets | other_targets) if ref_targets or other_targets else 0
            pathway_similarity = len(shared_pathways) / len(ref_pathways | other_pathways) if ref_pathways or other_pathways else 0
            
            # Weighted average (targets weighted more heavily)
            similarity_score = 0.7 * target_similarity + 0.3 * pathway_similarity
            
            similarities.append(DrugSimilarity(
                drug1_rxcui=drug_rxcui,
                drug1_name=drug_node.properties.get('name', 'unknown'),
                drug2_rxcui=other_rxcui,
                drug2_name=other_drug.properties.get('name', 'unknown'),
                shared_targets=list(shared_targets),
                shared_pathways=list(shared_pathways),
                similarity_score=similarity_score
            ))
        
        # Sort by similarity score and return top N
        similarities.sort(key=lambda x: x.similarity_score, reverse=True)
        return similarities[:top_n]
    
    # ==================== Path Analysis ====================
    
    def find_drug_to_target_paths(self, drug_rxcui: str, target_name: str) -> List[List[str]]:
        """
        Find all paths from a drug to a target.
        
        Args:
            drug_rxcui: RxCUI of the drug
            target_name: Name of the target
            
        Returns:
            List of paths (each path is a list of node IDs)
        """
        drug_node_id = f"drug:{drug_rxcui}"
        target_node_id = f"target:{target_name.lower().replace(' ', '_')}"
        
        if not (self.graph.node_exists(drug_node_id) and self.graph.node_exists(target_node_id)):
            return []
        
        # For now, return shortest path
        # Future: Could use all_simple_paths for multiple paths
        path = self.graph.find_path(drug_node_id, target_node_id)
        return [path] if path else []
    
    # ==================== Summary Statistics ====================
    
    def get_query_statistics(self) -> Dict[str, Any]:
        """Get summary statistics about the graph"""
        stats = self.graph.get_statistics()
        
        # Add query-specific statistics
        all_drugs = self.graph.get_nodes_by_type(NodeType.DRUG)
        
        # Drugs with targets
        drugs_with_targets = 0
        drugs_with_pathways = 0
        
        for drug in all_drugs:
            result = self.get_drug_targets(drug.properties['rxcui'])
            if result and result.targets:
                drugs_with_targets += 1
            
            pathways = self.get_drug_pathways(drug.properties['rxcui'])
            if pathways:
                drugs_with_pathways += 1
        
        stats['drugs_with_targets'] = drugs_with_targets
        stats['drugs_with_pathways'] = drugs_with_pathways
        stats['coverage_targets'] = f"{drugs_with_targets}/{len(all_drugs)}"
        stats['coverage_pathways'] = f"{drugs_with_pathways}/{len(all_drugs)}"
        
        return stats
