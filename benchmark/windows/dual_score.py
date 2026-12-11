import argparse, json, csv, hashlib
from pathlib import Path
from collections import Counter
from score import score, component_review_score

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def evaluate(data,rules,predictions,reviews):
    ids=[q['question_id'] for q in data['questions']]
    if len(set(ids))!=len(ids) or set(ids)!=set(rules): raise ValueError('Dataset/rubric ID mismatch')
    if set(predictions)-set(ids) or set(reviews)-set(ids): raise ValueError('Unknown question ID')
    rows=[]
    for q in data['questions']:
        i=q['question_id']; r=rules[i]; p=predictions.get(i,{}); ans=p.get('answer'); row={'question_id':i,'category':q['category'],'confidence':r['final_confidence']}
        for track in ('reference','evidence'):
            mode=r['tracks'][track]; val=None; status=mode
            if mode in ('automatic','human'):
                if ans is None: val=0.;status='missing_prediction'
                elif mode=='automatic':
                    try: val=score(r['reference'],ans,r);status='scored'
                    except (ValueError,TypeError,KeyError,OverflowError): val=0.;status='invalid_prediction'
                else:
                    rev=reviews.get(i)
                    if rev is None: status='human_review_pending'
                    else:
                        if rev.get('prediction_sha256')!=digest(ans) or rev.get('rubric_sha256')!=digest(r): raise ValueError('Stale review: '+i)
                        val=component_review_score(rev,r);status='human_reviewed'
            row[track]={'mode':mode,'status':status,'score':val}
        rows.append(row)
    def summarize(rs,t):
        a=[x[t] for x in rs]; eligible=sum(x['mode'] in ('automatic','human') for x in a); vals=[x['score'] for x in a if x['score'] is not None]
        return {'total':len(a),'eligible':eligible,'evaluated':len(vals),'pending':eligible-len(vals),'mean_score':sum(vals)/len(vals) if vals else None,'complete_mean':sum(vals)/eligible if eligible and len(vals)==eligible else None,'status_counts':dict(Counter(x['status'] for x in a))}
    return {'tracks':{t:{'overall':summarize(rows,t),'by_category':{c:summarize([x for x in rows if x['category']==c],t) for c in sorted({x['category'] for x in rows})}} for t in ('reference','evidence')},'questions':rows}
def main():
    p=argparse.ArgumentParser();p.add_argument('--dataset',default='benchmark.json');p.add_argument('--rubrics',default='dual_rubrics.json');p.add_argument('--predictions',required=True);p.add_argument('--reviews');p.add_argument('--output',default='dual_results.json');a=p.parse_args();load=lambda f:json.loads(Path(f).read_text()); result=evaluate(load(a.dataset),load(a.rubrics),load(a.predictions),load(a.reviews) if a.reviews else {});Path(a.output).write_text(json.dumps(result,indent=2));print(json.dumps({k:v['overall'] for k,v in result['tracks'].items()},indent=2))
if __name__=='__main__':main()
