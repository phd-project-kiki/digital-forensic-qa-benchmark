import json,sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from benchmark_io import load_bundle
from dual_score import evaluate,digest
from score import score
b,r=load_bundle('.'); a,s=load_bundle(sys.argv.pop(1) if len(sys.argv)>1 else '../../validation/regression/baseline'); p=json.load(open('reference_self_test.json')); ids={'DLC-'+i for i in ['001','002','004','014','073','075','078','091','094','115']}; h=json.load(open('scoring_rules.json'))['human_rubrics']; t=json.load(open('component_review_template.json'))
class Tests(unittest.TestCase):
 def test_question_delta(self): self.assertEqual({q['question_id'] for q,z in zip(b['questions'],a['questions']) if q!=z},ids)
 def test_rule_delta(self): self.assertEqual({i for i in r if r[i]!=s[i]},ids)
 def test_score_parity(self): self.assertEqual(evaluate(b,r,p,{}),evaluate(a,s,p,{}))
 def test_category_and_type(self): self.assertEqual([(q['question_id'],q['category'],q['answer_type']) for q in b['questions']],[(q['question_id'],q['category'],q['answer_type']) for q in a['questions']])
 def test_human_components(self): self.assertEqual({x['question_id']:x['semantic_components'] for x in h},{i:x['semantic_components'] for i,x in r.items() if x['tracks']['reference']=='human'})
 def test_human_hashes(self): self.assertEqual([x['question_id'] for x in h if x['rubric_sha256']!=digest(r[x['question_id']])],[])
 def test_template_hashes(self): self.assertEqual([i for i in t if t[i]['rubric_sha256']!=digest(r[i])],[])
 def test_template_components(self): self.assertEqual([i for i in t if set(t[i]['component_decisions'])!=set(r[i]['semantic_components'])],[])
 def test_timestamp_lists(self):
  for i in ['DLC-073','DLC-078']:
   rule=r[i]; ref=rule['reference']; self.assertEqual(score(ref,[v.replace('Z','+00:00') for v in ref],rule),1); self.assertAlmostEqual(score(ref,ref[:1],rule),2/3); self.assertEqual(score(ref,[],rule),0); self.assertRaises(ValueError,score,ref,[ref[0][:-1]],rule)
 def test_human_template_integration(self):
  for i in t:
   rev=copy.deepcopy(t[i]); rev.update(reviewer_id='synthetic',rationale='software test',prediction_sha256=digest(p[i]['answer'])); rev['component_decisions']=dict.fromkeys(rev['component_decisions'],'matched'); self.assertEqual(next(x for x in evaluate(b,r,p,{i:rev})['questions'] if x['question_id']==i)['reference']['score'],1)
if __name__=='__main__':unittest.main(verbosity=2)
