"""Load the separated benchmark without changing original scoring rules."""
import json
from pathlib import Path

def load_bundle(root):
    root=Path(root)
    def read(name): return json.loads((root/name).read_text(encoding='utf8'))
    data=read('questions.json'); cats=read('categories.json'); gt=read('ground_truth.json'); rules=read('scoring_rules.json'); disks=read('disk_images.json'); links=read('question_image_links.json')
    ids=[q['question_id'] for q in data['questions']]; g={q['question_id']:q for q in gt}; d={x['image_id'] for x in disks}
    if len(ids)!=len(set(ids)) or len(gt)!=len(g) or set(ids)!=set(g) or set(ids)!=set(rules['dual_rubrics']): raise ValueError('Question ID mismatch')
    if data['question_count']!=len(ids): raise ValueError('Question count mismatch')
    if any(x['question_id'] not in g or x['image_id'] not in d for x in links): raise ValueError('Invalid image link')
    if set(ids)!={x['question_id'] for x in links}: raise ValueError('Missing image links')
    data['questions']=[{**q,**g[q['question_id']]} for q in data['questions']]
    data.update(taxonomy=cats['categories'],taxonomy_version=cats['taxonomy_version'])
    return data,rules['dual_rubrics']
