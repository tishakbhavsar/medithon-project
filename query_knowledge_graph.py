"""
Knowledge Graph Query Interface
Interactive queries for clinical decision support
"""

import json
import networkx as nx

# Load the knowledge graph
print("\n" + "="*80)
print("KNOWLEDGE GRAPH QUERY INTERFACE")
print("="*80)

print("\n>> Loading knowledge graph...")

# Load nodes
with open('data/knowledge_graph_nodes.json', 'r') as f:
    nodes_data = json.load(f)

# Load edges
with open('data/knowledge_graph_edges.json', 'r') as f:
    edges_data = json.load(f)

# Rebuild graph
G = nx.MultiDiGraph()

for node in nodes_data:
    node_id = node.pop('id')
    G.add_node(node_id, **node)

for edge in edges_data:
    source = edge.pop('source')
    target = edge.pop('target')
    G.add_edge(source, target, **edge)

print(f"  [OK] Loaded {G.number_of_nodes()} nodes and {G.number_of_edges()} edges")

# ============================================================================
# CLINICAL DECISION SUPPORT QUERIES
# ============================================================================
print("\n" + "="*80)
print("CLINICAL DECISION SUPPORT QUERIES")
print("="*80)

# Query 1: Find drug by condition
print("\n>> Query 1: Best drugs for Type 2 Diabetes")
print("  Criteria: Evidence + Cost + Insurance Coverage")

diabetes_drugs = []
for node, data in G.nodes(data=True):
    if data.get('node_type') == 'Drug' and 'Antidiabetic' in data.get('therapeutic_class', ''):
        # Calculate evidence score
        trials = len([v for u, v, d in G.out_edges(node, data=True) 
                     if d.get('relationship') == 'TESTED_IN'])
        guidelines = len([u for u, v, d in G.in_edges(node, data=True) 
                         if d.get('relationship') == 'RECOMMENDS'])
        evidence_score = trials + (guidelines * 2)
        
        # Get cost
        cost = data.get('jan_aushadhi_price', data.get('mrp_inr', 999))
        
        # Get coverage
        coverage = len([u for u, v, d in G.in_edges(node, data=True) 
                       if d.get('relationship') == 'COVERS'])
        
        # Combined score (higher is better)
        # More evidence, lower cost, more coverage
        combined_score = (evidence_score * 10) - (cost * 0.1) + (coverage * 5)
        
        diabetes_drugs.append({
            'name': node,
            'evidence': evidence_score,
            'cost': cost,
            'coverage': coverage,
            'score': combined_score
        })

for i, drug in enumerate(sorted(diabetes_drugs, key=lambda x: x['score'], reverse=True)[:5], 1):
    print(f"\n  {i}. {drug['name']}")
    print(f"     Evidence Score: {drug['evidence']} | Cost: Rs.{drug['cost']}")
    print(f"     Insurance Coverage: {drug['coverage']} plans | Overall Score: {drug['score']:.1f}")

# Query 2: Drug interactions
print("\n>> Query 2: Drugs targeting same pathway (potential interactions)")
pathway_drugs = {}
for u, v, d in G.edges(data=True):
    if d.get('relationship') == 'AFFECTS_PATHWAY':
        if v not in pathway_drugs:
            pathway_drugs[v] = []
        pathway_drugs[v].append(u)

for pathway, drugs in pathway_drugs.items():
    if len(drugs) > 1:
        print(f"\n  {pathway}:")
        print(f"    Drugs: {', '.join(drugs)}")
        print(f"    Warning: Monitor for additive effects")

# Query 3: Cost-effective alternatives
print("\n>> Query 3: Cost-effective alternatives within same class")

drug_classes = {}
for node, data in G.nodes(data=True):
    if data.get('node_type') == 'Drug':
        drug_class = data.get('therapeutic_class', 'Unknown')
        if drug_class not in drug_classes:
            drug_classes[drug_class] = []
        
        drug_classes[drug_class].append({
            'name': node,
            'mrp': data.get('mrp_inr', 0),
            'ja': data.get('jan_aushadhi_price', 0),
            'coverage': len([u for u, v, d in G.in_edges(node, data=True) 
                           if d.get('relationship') == 'COVERS'])
        })

for drug_class, drugs in drug_classes.items():
    if len(drugs) > 1 and drug_class != 'Unknown':
        drugs_with_price = [d for d in drugs if d['ja'] > 0 or d['mrp'] > 0]
        if drugs_with_price:
            print(f"\n  {drug_class}:")
            sorted_drugs = sorted(drugs_with_price, key=lambda x: x['ja'] if x['ja'] > 0 else x['mrp'])
            for drug in sorted_drugs[:3]:
                price = drug['ja'] if drug['ja'] > 0 else drug['mrp']
                source = 'JA' if drug['ja'] > 0 else 'MRP'
                print(f"    {drug['name']}: Rs.{price} ({source}) - {drug['coverage']} plans")

# Query 4: Insurance coverage lookup
print("\n>> Query 4: Which insurance plans cover specific drugs?")

test_drugs = ['Metformin', 'Atorvastatin', 'Amlodipine']

for drug in test_drugs:
    if drug in G:
        plans = []
        for u, v, d in G.in_edges(drug, data=True):
            if d.get('relationship') == 'COVERS':
                plan_data = G.nodes[u]
                plans.append({
                    'name': plan_data.get('plan_name', u),
                    'insurer': plan_data.get('insurer', ''),
                    'limit': plan_data.get('annual_limit_inr', 0),
                    'tier': d.get('tier'),
                    'pa': d.get('prior_auth', False)
                })
        
        print(f"\n  {drug}:")
        if plans:
            for plan in plans:
                pa_text = 'PA Required' if plan['pa'] else 'No PA'
                tier_text = f"Tier {plan['tier']}" if plan['tier'] else 'Tier N/A'
                print(f"    {plan['insurer']}: {tier_text}, {pa_text}, Rs.{plan['limit']:,} limit")
        else:
            print(f"    No insurance coverage found")

# Query 5: Evidence-based recommendations
print("\n>> Query 5: Guidelines and trials for cardiovascular drugs")

cv_drugs = [n for n, d in G.nodes(data=True) 
            if d.get('node_type') == 'Drug' and 
            any(x in d.get('therapeutic_class', '') for x in ['Statin', 'Antihypertensive', 'Beta Blocker', 'ACE'])]

for drug in cv_drugs[:5]:
    # Get guidelines
    guidelines = [u for u, v, d in G.in_edges(drug, data=True) 
                 if d.get('relationship') == 'RECOMMENDS']
    
    # Get trials
    trials = []
    for u, v, d in G.out_edges(drug, data=True):
        if d.get('relationship') == 'TESTED_IN':
            trial_data = G.nodes[v]
            trials.append({
                'nct_id': v,
                'title': trial_data.get('title', ''),
                'phase': trial_data.get('phase', '')
            })
    
    if guidelines or trials:
        print(f"\n  {drug}:")
        if guidelines:
            for g in guidelines:
                guideline_data = G.nodes[g]
                print(f"    Guideline: {guideline_data.get('source', '')} - {g}")
        if trials:
            for t in trials:
                print(f"    Trial: {t['nct_id']} ({t['phase']}) - {t['title'][:50]}...")

# Query 6: NLEM drugs with insurance coverage
print("\n>> Query 6: NLEM Essential Drugs with insurance coverage")

nlem_drugs = []
for node, data in G.nodes(data=True):
    if data.get('node_type') == 'Drug' and data.get('nlem_listed'):
        coverage = len([u for u, v, d in G.in_edges(node, data=True) 
                       if d.get('relationship') == 'COVERS'])
        nlem_drugs.append({
            'name': node,
            'class': data.get('therapeutic_class', 'Unknown'),
            'price': data.get('jan_aushadhi_price', data.get('mrp_inr', 0)),
            'coverage': coverage
        })

print(f"\n  Total NLEM drugs in graph: {len(nlem_drugs)}")
for drug in sorted(nlem_drugs, key=lambda x: x['coverage'], reverse=True):
    print(f"    {drug['name']} ({drug['class']}): Rs.{drug['price']}, {drug['coverage']} plans")

# ============================================================================
# ADVANCED ANALYTICS
# ============================================================================
print("\n" + "="*80)
print("ADVANCED ANALYTICS")
print("="*80)

# Most connected drugs (hub analysis)
print("\n>> Most Connected Drugs (Knowledge Hubs):")
drug_connections = []
for node, data in G.nodes(data=True):
    if data.get('node_type') == 'Drug':
        total_degree = G.in_degree(node) + G.out_degree(node)
        drug_connections.append((node, total_degree))

for drug, degree in sorted(drug_connections, key=lambda x: x[1], reverse=True)[:5]:
    print(f"  {drug}: {degree} connections")

# Target coverage
print("\n>> Target Coverage:")
target_drugs = {}
for u, v, d in G.edges(data=True):
    if d.get('relationship') == 'TARGETS':
        if v not in target_drugs:
            target_drugs[v] = []
        target_drugs[v].append(u)

for target, drugs in sorted(target_drugs.items(), key=lambda x: len(x[1]), reverse=True):
    target_data = G.nodes[target]
    print(f"  {target} ({target_data.get('gene', 'N/A')}): {len(drugs)} drugs")

# Affordability analysis
print("\n>> Affordability Analysis (Jan Aushadhi Savings):")
total_savings = 0
drug_count = 0

for node, data in G.nodes(data=True):
    if data.get('node_type') == 'Drug':
        mrp = data.get('mrp_inr', 0)
        ja = data.get('jan_aushadhi_price', 0)
        if mrp > 0 and ja > 0:
            savings = mrp - ja
            total_savings += savings
            drug_count += 1

if drug_count > 0:
    avg_savings = total_savings / drug_count
    print(f"  Average savings per drug: Rs.{avg_savings:.2f}")
    print(f"  Total potential savings (7 drugs): Rs.{total_savings:.2f}")
    print(f"  Average discount: {(total_savings / (drug_count * (total_savings/drug_count + avg_savings)) * 100):.1f}%")

# Coverage gaps
print("\n>> Insurance Coverage Gaps:")
uncovered_drugs = []
for node, data in G.nodes(data=True):
    if data.get('node_type') == 'Drug':
        coverage = len([u for u, v, d in G.in_edges(node, data=True) 
                       if d.get('relationship') == 'COVERS'])
        if coverage == 0:
            uncovered_drugs.append({
                'name': node,
                'class': data.get('therapeutic_class', 'Unknown')
            })

if uncovered_drugs:
    print(f"  {len(uncovered_drugs)} drugs without insurance coverage:")
    for drug in uncovered_drugs[:10]:
        print(f"    {drug['name']} ({drug['class']})")
else:
    print(f"  All drugs in database have some insurance coverage")

print("\n" + "="*80)
print("QUERY INTERFACE COMPLETE")
print("="*80)

print(f"\n>> Available Data:")
print(f"  {len([n for n, d in G.nodes(data=True) if d.get('node_type') == 'Drug'])} Drugs")
print(f"  {len([n for n, d in G.nodes(data=True) if d.get('node_type') == 'Target'])} Molecular Targets")
print(f"  {len([n for n, d in G.nodes(data=True) if d.get('node_type') == 'Pathway'])} Biological Pathways")
print(f"  {len([n for n, d in G.nodes(data=True) if d.get('node_type') == 'ClinicalTrial'])} Clinical Trials")
print(f"  {len([n for n, d in G.nodes(data=True) if d.get('node_type') == 'ClinicalGuideline'])} Guidelines")
print(f"  {len([n for n, d in G.nodes(data=True) if d.get('node_type') == 'InsurancePlan'])} Insurance Plans")

print(f"\n>> Query Capabilities:")
print(f"  [OK] Find best drugs for conditions")
print(f"  [OK] Identify potential drug interactions")
print(f"  [OK] Compare cost-effective alternatives")
print(f"  [OK] Check insurance coverage")
print(f"  [OK] Review evidence (trials + guidelines)")
print(f"  [OK] Analyze affordability (NLEM/Jan Aushadhi)")
print(f"  [OK] Identify coverage gaps")

print("\n" + "="*80)
print("")
