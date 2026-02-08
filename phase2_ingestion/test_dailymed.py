"""
DailyMed Client Debug & Test
=============================

Diagnose DailyMed API issues and test different query strategies.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import requests
import json


def print_header(text: str):
    """Print formatted header."""
    print("\n" + "=" * 80)
    print(f"  {text}")
    print("=" * 80)


def test_dailymed_api_directly():
    """Test DailyMed API directly to understand its behavior."""
    print_header("TEST 1: Direct DailyMed API Exploration")
    
    base_url = "https://dailymed.nlm.nih.gov/dailymed/services/v2"
    
    # Test 1: RxCUI lookup (what we're currently using)
    print("\n1. Testing RxCUI Lookup (ingredient level: metoprolol = 6918)")
    rxcui_url = f"{base_url}/rxcuis.json"
    
    try:
        response = requests.get(rxcui_url, params={"rxcuis": "6918"}, timeout=30)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   Response keys: {list(data.keys())}")
            
            if "data" in data and len(data["data"]) > 0:
                print(f"   Found {len(data['data'])} results")
                for item in data["data"][:3]:
                    print(f"     - SET ID: {item.get('setid', 'N/A')}")
                    print(f"       Name: {item.get('name', 'N/A')}")
            else:
                print(f"   ⚠️  No results in 'data' field")
                print(f"   Full response: {json.dumps(data, indent=2)[:500]}")
        else:
            print(f"   ❌ Request failed")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 2: Try a product-level RxCUI (metoprolol tartrate 50mg tablet)
    print("\n2. Testing with Product-Level RxCUI (metoprolol tartrate 50mg = 866435)")
    try:
        response = requests.get(rxcui_url, params={"rxcuis": "866435"}, timeout=30)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            if "data" in data and len(data["data"]) > 0:
                print(f"   ✓ Found {len(data['data'])} results")
                for item in data["data"][:2]:
                    print(f"     - SET ID: {item.get('setid')}")
                    print(f"       Name: {item.get('name')}")
            else:
                print(f"   ⚠️  No results")
        else:
            print(f"   ❌ Failed")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Test 3: Search by drug name
    print("\n3. Testing Name-Based Search")
    search_url = f"{base_url}/spls.json"
    
    try:
        # DailyMed search by drug name
        response = requests.get(search_url, params={"drug_name": "metoprolol"}, timeout=30)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   Response keys: {list(data.keys())}")
            
            if "data" in data and len(data["data"]) > 0:
                print(f"   ✓ Found {len(data['data'])} SPLs")
                
                # Show first few results
                for i, item in enumerate(data["data"][:3], 1):
                    print(f"\n   SPL {i}:")
                    print(f"     SET ID: {item.get('setid')}")
                    print(f"     Title: {item.get('title', 'N/A')[:80]}")
                    print(f"     Version: {item.get('version')}")
                
                return data["data"][0].get('setid')  # Return first SET ID for next test
            else:
                print(f"   ⚠️  No results")
        else:
            print(f"   ❌ Failed")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    return None


def test_spl_xml_fetch(set_id: str):
    """Test fetching and parsing SPL XML."""
    print_header(f"TEST 2: Fetch SPL XML for SET ID")
    
    if not set_id:
        print("⚠️  No SET ID provided, skipping XML test")
        return
    
    print(f"\nFetching XML for SET ID: {set_id}")
    
    xml_url = f"https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/{set_id}.xml"
    
    try:
        response = requests.get(xml_url, timeout=30)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            xml_content = response.text
            print(f"✓ XML fetched ({len(xml_content)} bytes)")
            
            # Try to find MOA section
            if "34090-1" in xml_content:  # LOINC code for MOA
                print("✓ MOA section found in XML (LOINC 34090-1)")
                
                # Try parsing with our client
                from phase2_ingestion import get_dailymed_client
                client = get_dailymed_client()
                moa_text = client.parse_moa_from_xml(xml_content)
                
                if moa_text:
                    print(f"✓ MOA extracted: {moa_text[:200]}...")
                else:
                    print("⚠️  MOA section exists but extraction failed")
            else:
                print("⚠️  No MOA section found (no LOINC 34090-1)")
                
                # Check what sections are present
                import re
                loinc_codes = re.findall(r'code="(\d+-\d)"', xml_content)
                print(f"Available LOINC sections: {list(set(loinc_codes))[:10]}")
        else:
            print(f"❌ XML fetch failed")
    except Exception as e:
        print(f"❌ Error: {e}")


def test_client_with_name_search():
    """Test if we can improve client to use name search."""
    print_header("TEST 3: Client Enhancement Strategy")
    
    print("\nCurrent issue:")
    print("  - DailyMed RxCUI endpoint expects product-level RxCUIs")
    print("  - Phase 1 provides ingredient-level RxCUIs")
    print("  - No direct mapping available")
    
    print("\nSolution: Add name-based search fallback")
    print("  1. Try RxCUI lookup first (may fail for ingredient RxCUIs)")
    print("  2. If no results, fallback to drug name search")
    print("  3. Filter results by matching generic name")
    
    print("\nTesting proposed solution...")
    
    from phase2_ingestion import get_dailymed_client
    
    client = get_dailymed_client()
    
    # This will fail with ingredient RxCUI
    print("\n1. Current method (RxCUI 6918):")
    spls = client.fetch_spl("6918")
    print(f"   Results: {len(spls)}")
    
    # Try with direct API call using name
    print("\n2. Name-based search (metoprolol):")
    try:
        response = requests.get(
            "https://dailymed.nlm.nih.gov/dailymed/services/v2/spls.json",
            params={"drug_name": "metoprolol"},
            timeout=30
        )
        if response.status_code == 200:
            data = response.json()
            results = data.get("data", [])
            print(f"   ✓ Found {len(results)} SPLs via name search")
            
            if results:
                print(f"\n   Sample results:")
                for item in results[:3]:
                    print(f"     - {item.get('title', 'N/A')[:80]}")
        else:
            print(f"   ❌ Failed: {response.status_code}")
    except Exception as e:
        print(f"   ❌ Error: {e}")


def main():
    """Run all DailyMed tests."""
    print("\n" + "═" * 80)
    print("  DAILYMED CLIENT DEBUGGING & TESTING")
    print("═" * 80)
    
    # Test 1: Explore API behavior
    set_id = test_dailymed_api_directly()
    
    # Test 2: Try fetching XML if we got a SET ID
    if set_id:
        test_spl_xml_fetch(set_id)
    
    # Test 3: Discuss solution
    test_client_with_name_search()
    
    print("\n" + "═" * 80)
    print("  RECOMMENDATIONS")
    print("═" * 80)
    print("\n1. Add name-based search fallback to DailyMedClient")
    print("2. Modify fetch_spl() to:")
    print("   a) Try RxCUI lookup first")
    print("   b) If empty, try drug_name parameter with INN")
    print("   c) Filter results to match expected drug")
    print("\n3. Update ingestion service to pass drug INN to DailyMed")
    print("\n" + "═" * 80)


if __name__ == "__main__":
    main()
