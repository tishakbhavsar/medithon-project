"""Debug XML structure."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from phase2_ingestion import get_dailymed_client
import xml.etree.ElementTree as ET

client = get_dailymed_client()
xml = client.fetch_spl_xml('5b423eba-0a35-41b0-9338-fa4c6f5c6c7f')
root = ET.fromstring(xml)

for section in root.iter('{urn:hl7-org:v3}section'):
    code = section.find('{urn:hl7-org:v3}code')
    if code is not None and code.get('code') == '34090-1':
        print('✓ Found MOA section (LOINC 34090-1)')
        
        # Check direct children
        print(f'\nDirect children:')
        for child in section:
            tag_name = child.tag.replace('{urn:hl7-org:v3}', '')
            print(f'  - {tag_name}')
            if tag_name == 'text':
                print(f'    Text preview: {str(child.text)[:100]}')
        
        # Check for subsections
        subsections = section.findall('{urn:hl7-org:v3}component/{urn:hl7-org:v3}section')
        print(f'\nSubsections: {len(subsections)}')
        
        for subsect in subsections[:3]:
            subcode = subsect.find('{urn:hl7-org:v3}code')
            if subcode is not None:
                print(f'  - Subsection code: {subcode.get("code")}')
                title = subsect.find('{urn:hl7-org:v3}title')
                if title is not None:
                    print(f'    Title: {title.text}')
                text = subsect.find('{urn:hl7-org:v3}text')
                if text is not None:
                    print(f'    Has text: ✓')
        
        break
