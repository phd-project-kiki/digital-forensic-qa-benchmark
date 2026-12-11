import argparse,json
from pathlib import Path
from benchmark_io import load_bundle
from dual_score import evaluate
p=argparse.ArgumentParser();p.add_argument('--benchmark-dir',default=str(Path(__file__).resolve().parent));p.add_argument('--predictions',required=True);p.add_argument('--reviews');p.add_argument('--output',default='evaluation_results.json');a=p.parse_args()
read=lambda f:json.loads(Path(f).read_text(encoding='utf8'))
d,r=load_bundle(a.benchmark_dir); result=evaluate(d,r,read(a.predictions),read(a.reviews) if a.reviews else {});Path(a.output).write_text(json.dumps(result,indent=2));print(json.dumps({k:v['overall'] for k,v in result['tracks'].items()},indent=2))
