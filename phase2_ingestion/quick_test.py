"""Quick test for openFDA by generic name."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from phase2_ingestion import get_openfda_client

client = get_openfda_client()
print('Testing with metoprolol generic name...')

labels = client.fetch_labels_by_generic_name('metoprolol')
print(f'Found {len(labels)} labels')

if labels:
    label = labels[0]
    print(f'\nFirst label:')
    print(f'  SET ID: {label.set_id}')
    print(f'  Has MOA: {label.has_moa()}')
    
    if label.has_moa():
        moa_text = label.get_moa_text()
        print(f'  MOA preview: {moa_text[:300]}...')
