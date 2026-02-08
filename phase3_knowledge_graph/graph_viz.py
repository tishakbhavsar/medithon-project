"""
Graph Visualization

Provides visualization capabilities for the knowledge graph using:
- NetworkX + Matplotlib for static visualizations
- Export to formats for external tools (Cytoscape, Gephi)

Visualization types:
- Drug-target network
- Pathway-centric view
- Subgraph exploration
- Similarity networks
"""

from typing import List, Optional, Set, Dict, Any, Tuple
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phase3_knowledge_graph.graph_database import (
    KnowledgeGraph, NodeType, EdgeType
)

try:
    import matplotlib.pyplot as plt
    import networkx as nx
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print("Warning: matplotlib not available. Install with: pip install matplotlib")


class GraphVisualizer:
    """
    Visualize knowledge graph using matplotlib and networkx.
    
    Usage:
        viz = GraphVisualizer(graph)
        viz.visualize_drug_targets("6918")
        viz.save_figure("drug_network.png")
    """
    
    def __init__(self, graph: KnowledgeGraph):
        self.graph = graph
        self.fig = None
        self.ax = None
        
        if not MATPLOTLIB_AVAILABLE:
            raise ImportError("matplotlib required for visualization. Install with: pip install matplotlib")
    
    # ==================== Color Schemes ====================
    
    NODE_COLORS = {
        NodeType.DRUG: '#FF6B6B',      # Red
        NodeType.TARGET: '#4ECDC4',    # Teal
        NodeType.PATHWAY: '#FFE66D',   # Yellow
        NodeType.MOA_FACT: '#95E1D3',  # Light green
    }
    
    EDGE_COLORS = {
        EdgeType.HAS_MOA: '#999999',
        EdgeType.TARGETS: '#E74C3C',
        EdgeType.AFFECTS_PATHWAY: '#F39C12',
    }
    
    # ==================== Main Visualization Methods ====================
    
    def visualize_drug_targets(self, drug_rxcui: str, 
                              show_moa_facts: bool = False,
                              figsize: Tuple[int, int] = (14, 10)):
        """
        Visualize a drug and its molecular targets.
        
        Args:
            drug_rxcui: RxCUI of the drug
            show_moa_facts: Whether to show intermediate MOAFact nodes
            figsize: Figure size (width, height)
        """
        drug_node_id = f"drug:{drug_rxcui}"
        
        if not self.graph.node_exists(drug_node_id):
            raise ValueError(f"Drug {drug_rxcui} not found in graph")
        
        # Build subgraph
        nodes_to_include = [drug_node_id]
        
        # Get MOA facts
        moa_facts = self.graph.get_neighbors(drug_node_id, EdgeType.HAS_MOA)
        
        if show_moa_facts:
            nodes_to_include.extend([moa.node_id for moa in moa_facts])
        
        # Get targets and pathways
        for moa in moa_facts:
            targets = self.graph.get_neighbors(moa.node_id, EdgeType.TARGETS)
            pathways = self.graph.get_neighbors(moa.node_id, EdgeType.AFFECTS_PATHWAY)
            
            if not show_moa_facts:
                nodes_to_include.extend([t.node_id for t in targets])
                nodes_to_include.extend([p.node_id for p in pathways])
            else:
                nodes_to_include.extend([t.node_id for t in targets])
                nodes_to_include.extend([p.node_id for p in pathways])
        
        # Create subgraph
        subgraph = self.graph.get_subgraph(nodes_to_include)
        
        # Visualize
        drug_node = self.graph.get_node(drug_node_id)
        title = f"Drug-Target Network: {drug_node.properties.get('name', drug_rxcui)}"
        self._visualize_subgraph(subgraph, title, figsize)
    
    def visualize_pathway_drugs(self, pathway_name: str, 
                               max_drugs: int = 10,
                               figsize: Tuple[int, int] = (14, 10)):
        """
        Visualize a pathway and drugs that affect it.
        
        Args:
            pathway_name: Name of the pathway
            max_drugs: Maximum number of drugs to show
            figsize: Figure size (width, height)
        """
        pathway_node_id = f"pathway:{pathway_name.lower().replace(' ', '_')}"
        
        if not self.graph.node_exists(pathway_node_id):
            raise ValueError(f"Pathway {pathway_name} not found in graph")
        
        # Build subgraph
        nodes_to_include = [pathway_node_id]
        
        # Get MOA facts affecting this pathway
        moa_facts = self.graph.get_predecessors(pathway_node_id, EdgeType.AFFECTS_PATHWAY)
        
        # Get drugs (limit to max_drugs)
        drug_count = 0
        for moa in moa_facts[:max_drugs * 2]:  # Get extra in case of duplicates
            drugs = self.graph.get_predecessors(moa.node_id, EdgeType.HAS_MOA)
            for drug in drugs:
                if drug.node_id not in nodes_to_include:
                    nodes_to_include.append(drug.node_id)
                    nodes_to_include.append(moa.node_id)
                    drug_count += 1
                    
                    if drug_count >= max_drugs:
                        break
            
            if drug_count >= max_drugs:
                break
        
        # Create subgraph
        subgraph = self.graph.get_subgraph(nodes_to_include)
        
        # Visualize
        title = f"Pathway-Drug Network: {pathway_name}"
        self._visualize_subgraph(subgraph, title, figsize)
    
    def visualize_target_drugs(self, target_name: str, 
                              max_drugs: int = 10,
                              figsize: Tuple[int, int] = (14, 10)):
        """
        Visualize a target and drugs that interact with it.
        
        Args:
            target_name: Name of the target
            max_drugs: Maximum number of drugs to show
            figsize: Figure size (width, height)
        """
        target_node_id = f"target:{target_name.lower().replace(' ', '_')}"
        
        if not self.graph.node_exists(target_node_id):
            raise ValueError(f"Target {target_name} not found in graph")
        
        # Build subgraph
        nodes_to_include = [target_node_id]
        
        # Get MOA facts targeting this
        moa_facts = self.graph.get_predecessors(target_node_id, EdgeType.TARGETS)
        
        # Get drugs (limit to max_drugs)
        drug_count = 0
        for moa in moa_facts[:max_drugs * 2]:
            drugs = self.graph.get_predecessors(moa.node_id, EdgeType.HAS_MOA)
            for drug in drugs:
                if drug.node_id not in nodes_to_include:
                    nodes_to_include.append(drug.node_id)
                    nodes_to_include.append(moa.node_id)
                    drug_count += 1
                    
                    if drug_count >= max_drugs:
                        break
            
            if drug_count >= max_drugs:
                break
        
        # Create subgraph
        subgraph = self.graph.get_subgraph(nodes_to_include)
        
        # Visualize
        title = f"Target-Drug Network: {target_name}"
        self._visualize_subgraph(subgraph, title, figsize)
    
    def visualize_drug_similarity(self, drug_rxcuis: List[str], 
                                  figsize: Tuple[int, int] = (16, 12)):
        """
        Visualize multiple drugs and their shared targets/pathways.
        
        Args:
            drug_rxcuis: List of drug RxCUIs to compare
            figsize: Figure size (width, height)
        """
        # Build subgraph with all drugs and their targets/pathways
        nodes_to_include = []
        
        for rxcui in drug_rxcuis:
            drug_node_id = f"drug:{rxcui}"
            if self.graph.node_exists(drug_node_id):
                nodes_to_include.append(drug_node_id)
                
                # Get MOA facts
                moa_facts = self.graph.get_neighbors(drug_node_id, EdgeType.HAS_MOA)
                nodes_to_include.extend([moa.node_id for moa in moa_facts])
                
                # Get targets and pathways
                for moa in moa_facts:
                    targets = self.graph.get_neighbors(moa.node_id, EdgeType.TARGETS)
                    pathways = self.graph.get_neighbors(moa.node_id, EdgeType.AFFECTS_PATHWAY)
                    nodes_to_include.extend([t.node_id for t in targets])
                    nodes_to_include.extend([p.node_id for p in pathways])
        
        # Create subgraph
        subgraph = self.graph.get_subgraph(nodes_to_include)
        
        # Visualize
        title = f"Drug Similarity Network ({len(drug_rxcuis)} drugs)"
        self._visualize_subgraph(subgraph, title, figsize)
    
    # ==================== Core Visualization Logic ====================
    
    def _visualize_subgraph(self, subgraph: KnowledgeGraph, 
                           title: str,
                           figsize: Tuple[int, int] = (14, 10)):
        """Internal method to visualize a subgraph"""
        
        # Create figure
        self.fig, self.ax = plt.subplots(figsize=figsize)
        
        # Export to NetworkX
        nx_graph = subgraph.export_networkx()
        
        if nx_graph.number_of_nodes() == 0:
            self.ax.text(0.5, 0.5, 'No data to visualize', 
                        ha='center', va='center', fontsize=16)
            self.ax.set_title(title, fontsize=18, fontweight='bold')
            return
        
        # Determine layout
        if nx_graph.number_of_nodes() < 20:
            pos = nx.spring_layout(nx_graph, k=2, iterations=50, seed=42)
        else:
            pos = nx.spring_layout(nx_graph, k=1, iterations=30, seed=42)
        
        # Prepare node colors and labels
        node_colors = []
        node_labels = {}
        
        for node_id in nx_graph.nodes():
            node = subgraph.get_node(node_id)
            if node:
                node_colors.append(self.NODE_COLORS.get(node.node_type, '#CCCCCC'))
                
                # Create label
                if node.node_type == NodeType.DRUG:
                    label = node.properties.get('name', node_id)
                elif node.node_type == NodeType.TARGET:
                    label = node.properties.get('name', node_id)
                elif node.node_type == NodeType.PATHWAY:
                    label = node.properties.get('name', node_id)
                elif node.node_type == NodeType.MOA_FACT:
                    label = "MOA"
                else:
                    label = node_id
                
                # Truncate long labels
                if len(label) > 25:
                    label = label[:22] + "..."
                
                node_labels[node_id] = label
            else:
                node_colors.append('#CCCCCC')
                node_labels[node_id] = node_id
        
        # Draw nodes
        nx.draw_networkx_nodes(nx_graph, pos, 
                              node_color=node_colors,
                              node_size=1500,
                              alpha=0.9,
                              ax=self.ax)
        
        # Draw edges
        nx.draw_networkx_edges(nx_graph, pos,
                              edge_color='#999999',
                              alpha=0.5,
                              arrows=True,
                              arrowsize=15,
                              arrowstyle='->',
                              ax=self.ax)
        
        # Draw labels
        nx.draw_networkx_labels(nx_graph, pos,
                               labels=node_labels,
                               font_size=9,
                               font_weight='bold',
                               ax=self.ax)
        
        # Add legend
        legend_elements = [
            plt.Line2D([0], [0], marker='o', color='w', 
                      markerfacecolor=self.NODE_COLORS[NodeType.DRUG], 
                      markersize=10, label='Drug'),
            plt.Line2D([0], [0], marker='o', color='w', 
                      markerfacecolor=self.NODE_COLORS[NodeType.TARGET], 
                      markersize=10, label='Target'),
            plt.Line2D([0], [0], marker='o', color='w', 
                      markerfacecolor=self.NODE_COLORS[NodeType.PATHWAY], 
                      markersize=10, label='Pathway'),
            plt.Line2D([0], [0], marker='o', color='w', 
                      markerfacecolor=self.NODE_COLORS[NodeType.MOA_FACT], 
                      markersize=10, label='MOA Fact'),
        ]
        self.ax.legend(handles=legend_elements, loc='upper right', fontsize=10)
        
        # Set title and remove axes
        self.ax.set_title(title, fontsize=18, fontweight='bold', pad=20)
        self.ax.axis('off')
        
        plt.tight_layout()
    
    # ==================== Export and Save ====================
    
    def save_figure(self, filename: str, dpi: int = 300):
        """
        Save the current figure to a file.
        
        Args:
            filename: Output filename (e.g., "graph.png")
            dpi: Resolution (dots per inch)
        """
        if self.fig is None:
            raise ValueError("No figure to save. Create a visualization first.")
        
        self.fig.savefig(filename, dpi=dpi, bbox_inches='tight', 
                        facecolor='white', edgecolor='none')
        print(f"Figure saved to {filename}")
    
    def show(self):
        """Display the current figure"""
        if self.fig is None:
            raise ValueError("No figure to show. Create a visualization first.")
        plt.show()
    
    def close(self):
        """Close the current figure"""
        if self.fig is not None:
            plt.close(self.fig)
            self.fig = None
            self.ax = None


# ==================== Export Functions ====================

def export_to_graphml(graph: KnowledgeGraph, filename: str):
    """
    Export graph to GraphML format for Cytoscape/Gephi.
    
    Args:
        graph: KnowledgeGraph to export
        filename: Output filename (e.g., "graph.graphml")
    """
    nx_graph = graph.export_networkx()
    nx.write_graphml(nx_graph, filename)
    print(f"Graph exported to {filename}")


def export_to_gexf(graph: KnowledgeGraph, filename: str):
    """
    Export graph to GEXF format for Gephi.
    
    Args:
        graph: KnowledgeGraph to export
        filename: Output filename (e.g., "graph.gexf")
    """
    nx_graph = graph.export_networkx()
    nx.write_gexf(nx_graph, filename)
    print(f"Graph exported to {filename}")


def export_to_json(graph: KnowledgeGraph, filename: str):
    """
    Export graph to JSON format.
    
    Args:
        graph: KnowledgeGraph to export
        filename: Output filename (e.g., "graph.json")
    """
    import json
    
    # Build JSON structure
    data = {
        'nodes': [],
        'edges': []
    }
    
    # Add nodes
    for node in graph._nodes.values():
        data['nodes'].append({
            'id': node.node_id,
            'type': node.node_type.value,
            'properties': node.properties,
            'created_at': node.created_at.isoformat()
        })
    
    # Add edges
    for edge in graph._edges:
        data['edges'].append({
            'source': edge.source_id,
            'target': edge.target_id,
            'type': edge.edge_type.value,
            'properties': edge.properties,
            'created_at': edge.created_at.isoformat()
        })
    
    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"Graph exported to {filename}")
