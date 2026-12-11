import argparse,json,re,unicodedata,ntpath,math,csv
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path

def norm(x):
    return ' '.join(unicodedata.normalize('NFC',str(x)).split())
def timestamp(x):
    s=str(x).strip().replace(' UTC','+00:00').replace('Z','+00:00')
    d=datetime.fromisoformat(s)
    if d.tzinfo is None: raise ValueError('timezone required')
    return d.astimezone(timezone.utc)
def score(ref,pred,r):
    m=r['method']
    if 'accepted_answers' in r:
        base={k:v for k,v in r.items() if k!='accepted_answers'}
        return max(score(a,pred,base) for a in r['accepted_answers'])
    if m=='normalized_exact': return float(isinstance(pred,str) and norm(ref)==norm(pred))
    if m in ('identifier_exact','hash_exact'): return float(isinstance(pred,str) and (str(ref).lower()==pred.strip().lower() if m=='hash_exact' else str(ref)==pred.strip()))
    if m=='path_exact':
        f=(lambda x:ntpath.normcase(x)) if r.get('platform')=='windows' else (lambda x:x)
        return float(isinstance(pred,str) and f(ref)==f(pred))
    if m=='timestamp_tolerance': return float(abs((timestamp(ref)-timestamp(pred)).total_seconds())<=r.get('tolerance_seconds',0))
    if m=='partition_size':
        if isinstance(pred,bool): return 0.
        if isinstance(pred,(int,float)): return float(pred==r['bytes'])
        if not isinstance(pred,str): return 0.
        if norm(pred).lower()==norm(ref).lower(): return 1.
        match=re.fullmatch(r'\s*([0-9]+(?:\.[0-9]+)?)\s*(bytes?|B|KB|MB|GB|KiB|MiB|GiB)\s*',pred,re.I)
        if not match:return 0.
        value,unit=match.groups(); factor={'byte':1,'bytes':1,'b':1,'kb':1000,'mb':1000**2,'gb':1000**3,'kib':1024,'mib':1024**2,'gib':1024**3}[unit.lower()]
        precision=10**(-len(value.split('.')[1])) if '.' in value else 1
        return float(abs(float(value)-r['bytes']/factor)<=precision/2+1e-10)
    if m=='numeric':
        if isinstance(pred,bool) or not isinstance(pred,(int,float)) or not math.isfinite(pred): return 0.
        return float(abs(ref-pred)<=r.get('tolerance',0))
    if m=='boolean': return float(type(pred) is bool and ref==pred)
    if m=='item_set':
        if not isinstance(pred,list): return 0.
        def item(v):
            if r.get('path_normalization')=='windows_root_relative':
                if not isinstance(v,str): raise ValueError('path must be string')
                v=ntpath.normcase(v.strip()); drive,tail=ntpath.splitdrive(v)
                if drive=='c:' and tail.startswith('\\'):v=tail
                return ntpath.normpath(v)
            if r.get("element_type")=="timestamp": return timestamp(v)
            return norm(v)
        a,b=({item(v) for v in x} for x in (ref,pred)); return 2*len(a&b)/(len(a)+len(b)) if a or b else 1.
    if m=='human_review':
        raise ValueError('human review requires separate adjudication')
    if m=='field_level':
        if not isinstance(pred,dict): return 0.
        fields=r['fields']; return sum(score(ref[k],pred[k],v) if k in pred else 0 for k,v in fields.items())/len(fields)
    raise ValueError('unsupported method')
def evaluate(data,predictions,rubrics,checks,reviews=None):
    reviews=reviews or {}
    rows=[]; ids={q['question_id'] for q in data['questions']}
    if len(ids)!=len(data['questions']): raise ValueError('duplicate dataset IDs')
    if set(predictions)-ids: raise ValueError('unknown prediction IDs')
    for q in data['questions']:
        i=q['question_id']; r=rubrics.get(i,{}); p=predictions.get(i); val=None; status='rubric_pending'
        if r.get('approved') is True and q.get('scorable',True):
            if p is None or p.get('answer') is None: val=0.;status='missing_prediction'
            elif r['method']=='human_review':
                review=reviews.get(i)
                if review is None: status='human_review_pending'
                else:
                    val=review_score(review); status='human_reviewed'
            else:
                try: val=score(r['reference'],p['answer'],r);status='scored'
                except (ValueError,TypeError,KeyError,OverflowError): val=0.;status='invalid_prediction_or_rule'
        elif not q.get('scorable',True): status='non_scorable'
        expected=set(r.get('approved_evidence_ids',[])); cited=set((p or {}).get('evidence_ids',[])); overlap=len(expected&cited)
        rows.append(dict(question_id=i,category=q.get('category'),status=status,score=val,ground_truth_check=checks.get(i),citation_precision=overlap/len(cited) if expected and cited else (0. if expected else None),citation_recall=overlap/len(expected) if expected else None))
    def summary(rs):
        vals=[x['score'] for x in rs if x['score'] is not None];return dict(total=len(rs),eligible=len(vals),mean_score=sum(vals)/len(vals) if vals else None,status_counts=dict(Counter(x['status'] for x in rs)))
    return dict(overall=summary(rows),by_category={c:summary([x for x in rows if x['category']==c]) for c in sorted({x['category'] for x in rows})},questions=rows)
def review_score(review):
    if not all(isinstance(review.get(k),str) and review[k].strip() for k in ('reviewer_id','rationale')): raise ValueError('reviewer and rationale required')
    a,b,c=(review[k] for k in ('matched','missing','incorrect'))
    if any(type(v) is not int or v<0 for v in (a,b,c)) or a+b==0: raise ValueError('invalid adjudication counts')
    return 2*a/(2*a+b+c)
def main():
    a=argparse.ArgumentParser();a.add_argument('--dataset',required=True);a.add_argument('--predictions',required=True);a.add_argument('--rubrics',required=True);a.add_argument('--checks');a.add_argument('--reviews');a.add_argument('--output',required=True);v=a.parse_args();load=lambda p:json.loads(Path(p).read_text(encoding='utf-8')); checks={}
    if v.checks:
        with open(v.checks,encoding='utf-8-sig') as f: checks={r['question_id']:r['result'] for r in csv.DictReader(f)}
    result=evaluate(load(v.dataset),load(v.predictions),load(v.rubrics),checks,load(v.reviews) if v.reviews else None);Path(v.output).write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result['overall'],indent=2))
if __name__=='__main__':main()


def component_review_score(review,rule):
    components=rule.get('semantic_components')
    if not components:return review_score(review)
    decisions=review.get('component_decisions'); extras=review.get('unsupported_claims',[])
    if not isinstance(decisions,dict) or set(decisions)!=set(components):raise ValueError('Every required component ID must be classified exactly once')
    if any(v not in ('matched','omitted','incorrect') for v in decisions.values()):raise ValueError('Invalid component decision')
    if not isinstance(extras,list) or any(not isinstance(v,str) or not v.strip() for v in extras):raise ValueError('Invalid unsupported claims')
    normalized=[norm(v).casefold() for v in extras]
    if len(set(normalized))!=len(normalized):raise ValueError('Duplicate unsupported claims')
    m=sum(v=='matched' for v in decisions.values()); o=len(components)-m; i=sum(v=='incorrect' for v in decisions.values())+len(extras)
    return review_score(dict(review,matched=m,missing=o,incorrect=i))
