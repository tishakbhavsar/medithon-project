"""
Graph Builder - Population from Phase 1 and Phase 2 Data

This module converts DrugMolecule and MOAFact entities into knowledge graph
nodes and relationships.

Workflow:
1. Add Drug nodes from DrugMolecule (Phase 1)
2. Add MOAFact nodes from ingestion results (Phase 2)
3. Add Target nodes extracted from MOAFacts
4. Add Pathway nodes extracted from MOAFacts
5. Create relationships: Drug -> MOAFact -> Target/Pathway
"""

from typing import List, Optional, Set, Dict, Any
from dataclasses import dataclass, field
import sys
import os
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phase3_knowledge_graph.graph_database import (
    KnowledgeGraph, GraphNode, GraphEdge, NodeType, EdgeType
)

# Note: MOAFact can come from either ontology.entities (Phase 0) or 
# a simplified version for testing. The graph builder works with any 
# object that has the required attributes: drug_rxcui, moa_text, source,
# confidence, targets (list of tuples), pathway_id, extraction_date


# DrugMolecule dataclass for Phase 1 integration
@dataclass
class DrugMolecule:
    """Drug molecule from Phase 1 resolution"""
    rxcui: str
    name: str
    tty: str
    brands: List[str] = None
    generics: List[str] = None
    synonyms: List[str] = None


@dataclass
class BuildStatistics:
    """Statistics from graph building operation"""
    drugs_added: int = 0
    moa_facts_added: int = 0
    targets_added: int = 0
    pathways_added: int = 0
    has_moa_edges: int = 0
    targets_edges: int = 0
    pathway_edges: int = 0
    duplicates_skipped: int = 0
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []


class GraphBuilder:
    """
    Builds knowledge graph from Phase 1 and Phase 2 data.
    
    Usage:
        builder = GraphBuilder(graph)
        builder.add_drug_molecule(drug)
        builder.add_moa_facts(drug_rxcui, facts)
        stats = builder.get_statistics()
    """
    
    def __init__(self, graph: KnowledgeGraph):
        self.graph = graph
        self.stats = BuildStatistics()
        self._target_nodes: Set[str] = set()
        self._pathway_nodes: Set[str] = set()
    
    # ==================== Drug Node Creation ====================
    
    def add_drug_molecule(self, drug: DrugMolecule) -> bool:
        """
        Add a drug molecule from Phase 1 as a Drug node.
        
        Args:
            drug: DrugMolecule from Phase 1 resolution
            
        Returns:
            True if added successfully, False if already exists
        """
        node_id = f"drug:{drug.rxcui}"
        
        if self.graph.node_exists(node_id):
            self.stats.duplicates_skipped += 1
            return False
        
        node = GraphNode(
            node_id=node_id,
            node_type=NodeType.DRUG,
            properties={
                'rxcui': drug.rxcui,
                'name': drug.name,
                'tty': drug.tty,
                'brands': drug.brands or [],
                'generics': drug.generics or [],
                'synonyms': drug.synonyms or [],
                'molecule_type': 'unknown'  # Could be enhanced with drug classification
            }
        )
        
        self.graph.add_node(node)
        self.stats.drugs_added += 1
        return True
    
    # ==================== MOA Fact Node Creation ====================
    
    def add_moa_facts(self, drug_rxcui: str, facts: List[Any]) -> int:
        """
        Add MOA facts for a drug and create all related nodes/edges.
        
        This method:
        1. Creates MOAFact nodes
        2. Creates Target nodes (if not exists)
        3. Creates Pathway nodes (if not exists)
        4. Creates Drug -> MOAFact edges
        5. Creates MOAFact -> Target edges
        6. Creates MOAFact -> Pathway edges
        
        Args:
            drug_rxcui: RxCUI of the drug
            facts: List of MOAFacts from Phase 2 (any object with required attributes)
            
        Returns:
            Number of facts successfully added
        """
        drug_node_id = f"drug:{drug_rxcui}"
        
        if not self.graph.node_exists(drug_node_id):
            self.stats.errors.append(f"Drug node {drug_node_id} does not exist. Add drug first.")
            return 0
        
        added_count = 0
        
        for fact in facts:
            # Create unique MOA fact node
            moa_node_id = self._create_moa_node(fact)
            if not moa_node_id:
                continue
            
            added_count += 1
            
            # Create Drug -> MOAFact edge
            self._create_has_moa_edge(drug_node_id, moa_node_id, fact)
            
            # Create Target nodes and edges
            if fact.targets:
                for target_name, interaction_type in fact.targets:
                    target_node_id = self._ensure_target_node(target_name, interaction_type)
                    self._create_targets_edge(moa_node_id, target_node_id, interaction_type, fact)
            
            # Create Pathway node and edge
            if fact.pathway_id:
                pathway_node_id = self._ensure_pathway_node(fact.pathway_id)
                self._create_pathway_edge(moa_node_id, pathway_node_id, fact)
        
        return added_count
    
    def _create_moa_node(self, fact: Any) -> Optional[str]:
        """Create a MOAFact node"""
        # Use a hash of key attributes for unique ID
        moa_id = f"moa:{fact.drug_rxcui}:{hash(fact.moa_text[:100])}"
        
        if self.graph.node_exists(moa_id):
            self.stats.duplicates_skipped += 1
            return None
        
        node = GraphNode(
            node_id=moa_id,
            node_type=NodeType.MOA_FACT,
            properties={
                'drug_rxcui': fact.drug_rxcui,
                'moa_text': fact.moa_text,
                'source': fact.source,
                'confidence': fact.confidence,
                'extraction_date': fact.extraction_date.isoformat() if fact.extraction_date else None,
                'target_count': len(fact.targets) if fact.targets else 0,
                'has_pathway': fact.pathway_id is not None
            }
        )
        
        self.graph.add_node(node)
        self.stats.moa_facts_added += 1
        return moa_id
    
    # ==================== Target Node Creation ====================
    
    def _ensure_target_node(self, target_name: str, interaction_type: str) -> str:
        """Ensure a Target node exists, create if not"""
        target_node_id = f"target:{target_name.lower().replace(' ', '_')}"
        
        if target_node_id not in self._target_nodes:
            if not self.graph.node_exists(target_node_id):
                node = GraphNode(
                    node_id=target_node_id,
                    node_type=NodeType.TARGET,
                    properties={
                        'name': target_name,
                        'target_type': self._infer_target_type(target_name),
                        'uniprot_id': None,  # Future: map to UniProt
                        'interaction_types': [interaction_type]
                    }
                )
                self.graph.add_node(node)
                self.stats.targets_added += 1
            else:
                # Update interaction types if node exists
                node = self.graph.get_node(target_node_id)
                if node and 'interaction_types' in node.properties:
                    interaction_types = node.properties['interaction_types']
                    if interaction_type not in interaction_types:
                        interaction_types.append(interaction_type)
                        self.graph.update_node_properties(
                            target_node_id,
                            {'interaction_types': interaction_types}
                        )
            
            self._target_nodes.add(target_node_id)
        
        return target_node_id
    
    def _infer_target_type(self, target_name: str) -> str:
        """Infer target type from name"""
        name_lower = target_name.lower()
        
        if 'receptor' in name_lower:
            return 'receptor'
        elif 'enzyme' in name_lower or 'ase' in name_lower:
            return 'enzyme'
        elif 'channel' in name_lower:
            return 'ion_channel'
        elif 'transporter' in name_lower:
            return 'transporter'
        elif 'protein' in name_lower:
            return 'protein'
        else:
            return 'unknown'
    
    # ==================== Pathway Node Creation ====================
    
    def _ensure_pathway_node(self, pathway_name: str) -> str:
        """Ensure a Pathway node exists, create if not"""
        pathway_node_id = f"pathway:{pathway_name.lower().replace(' ', '_')}"
        
        if pathway_node_id not in self._pathway_nodes:
            if not self.graph.node_exists(pathway_node_id):
                node = GraphNode(
                    node_id=pathway_node_id,
                    node_type=NodeType.PATHWAY,
                    properties={
                        'name': pathway_name,
                        'pathway_id': pathway_name,
                        'reactome_id': None,  # Future: map to Reactome
                        'kegg_id': None,  # Future: map to KEGG
                    }
                )
                self.graph.add_node(node)
                self.stats.pathways_added += 1
            
            self._pathway_nodes.add(pathway_node_id)
        
        return pathway_node_id
    
    # ==================== Edge Creation ====================
    
    def _create_has_moa_edge(self, drug_node_id: str, moa_node_id: str, fact: Any):
        """Create Drug -> MOAFact edge"""
        edge = GraphEdge(
            source_id=drug_node_id,
            target_id=moa_node_id,
            edge_type=EdgeType.HAS_MOA,
            properties={
                'source': fact.source,
                'confidence': fact.confidence
            }
        )
        self.graph.add_edge(edge)
        self.stats.has_moa_edges += 1
    
    def _create_targets_edge(self, moa_node_id: str, target_node_id: str, 
                            interaction_type: str, fact: Any):
        """Create MOAFact -> Target edge"""
        edge = GraphEdge(
            source_id=moa_node_id,
            target_id=target_node_id,
            edge_type=EdgeType.TARGETS,
            properties={
                'interaction_type': interaction_type,
                'confidence': fact.confidence,
                'source': fact.source
            }
        )
        self.graph.add_edge(edge)
        self.stats.targets_edges += 1
    
    def _create_pathway_edge(self, moa_node_id: str, pathway_node_id: str, fact: Any):
        """Create MOAFact -> Pathway edge"""
        edge = GraphEdge(
            source_id=moa_node_id,
            target_id=pathway_node_id,
            edge_type=EdgeType.AFFECTS_PATHWAY,
            properties={
                'confidence': fact.confidence,
                'source': fact.source
            }
        )
        self.graph.add_edge(edge)
        self.stats.pathway_edges += 1
    
    # ==================== Batch Operations ====================
    
    def build_from_pipeline_results(self, 
                                    drug: DrugMolecule, 
                                    moa_facts: List[Any]) -> BuildStatistics:
        """
        Convenience method to build graph from complete pipeline results.
        
        Args:
            drug: DrugMolecule from Phase 1
            moa_facts: List of MOAFacts from Phase 2
            
        Returns:
            BuildStatistics with counts of nodes/edges added
        """
        # Add drug node
        self.add_drug_molecule(drug)
        
        # Add MOA facts and all related entities
        self.add_moa_facts(drug.rxcui, moa_facts)
        
        return self.get_statistics()
    
    # ==================== Statistics ====================
    
    def get_statistics(self) -> BuildStatistics:
        """Get current build statistics"""
        return self.stats
    
    def reset_statistics(self):
        """Reset statistics counters"""
        self.stats = BuildStatistics()


# ==================== Convenience Functions ====================

def build_graph_from_data(drugs: List[DrugMolecule], 
                         drug_moa_map: Dict[str, List[Any]]) -> KnowledgeGraph:
    """
    Build a complete knowledge graph from Phase 1-2 data.
    
    Args:
        drugs: List of DrugMolecule objects from Phase 1
        drug_moa_map: Dictionary mapping drug RxCUI to list of MOAFacts
        
    Returns:
        Populated KnowledgeGraph
    """
    graph = KnowledgeGraph()
    builder = GraphBuilder(graph)
    
    for drug in drugs:
        builder.add_drug_molecule(drug)
        
        if drug.rxcui in drug_moa_map:
            builder.add_moa_facts(drug.rxcui, drug_moa_map[drug.rxcui])
    
    return graph
