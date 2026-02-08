"""
Check Neo4j Connection and Create In-Memory Graph Visualization
"""

import sys
import os
sys.path.append(os.path.dirname(__file__))

# Try Neo4j first
neo4j_available = False
try:
    from neo4j import GraphDatabase as Neo4jDB
    
    # Try to connect
    driver = Neo4jDB.driver("bolt://localhost:7687", auth=("neo4j", "password"))
    with driver.session() as session:
        result = session.run("RETURN 1 as test")
        neo4j_available = True
        print("[OK] Neo4j is running and connected")
    driver.close()
except Exception as e:
    print(f"[INFO] Neo4j not available: {str(e)}")
    print("[INFO] Will use in-memory graph instead")

print(f"\nNeo4j Available: {neo4j_available}")

if not neo4j_available:
    print("\nTo start Neo4j:")
    print("  1. Download Neo4j Desktop: https://neo4j.com/download/")
    print("  2. Create a database")
    print("  3. Start the database")
    print("  4. Update credentials in graph_database.py")
