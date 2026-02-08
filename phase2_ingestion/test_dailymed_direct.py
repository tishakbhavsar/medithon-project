"""Test DailyMed client with new features."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from phase2_ingestion import get_dailymed_client

client = get_dailymed_client()

print("Testing DailyMed client with name fallback...")
print("\n1. Fetch SPL with RxCUI + name fallback:")
spls = client.fetch_spl("6918", drug_name="metoprolol")
print(f"   Found {len(spls)} SPLs")

if spls:
    spl = spls[0]
    print(f"\n   First SPL:")
    print(f"     SET ID: {spl.set_id}")
    print(f"     Title: {spl.title[:80] if spl.title else 'N/A'}")
    
    print(f"\n2. Fetch XML and parse MOA:")
    xml_content = client.fetch_spl_xml(spl.set_id)
    if xml_content:
        print(f"   ✓ XML fetched ({len(xml_content)} bytes)")
        
        moa_text = client.parse_moa_from_xml(xml_content)
        if moa_text:
            print(f"   ✓ MOA extracted ({len(moa_text)} chars)")
            print(f"   Preview: {moa_text[:300]}...")
        else:
            print(f"   ❌ MOA extraction returned None")
            print(f"   Checking for MOA section manually...")
            if "34090-1" in xml_content:
                print(f"   ✓ LOINC 34090-1 found in XML")
                # Show snippet around it
                idx = xml_content.find("34090-1")
                snippet = xml_content[max(0, idx-100):idx+200]
                print(f"   Context: ...{snippet}...")
            else:
                print(f"   ❌ No LOINC 34090-1 in XML")
    else:
        print(f"   ❌ XML fetch failed")
