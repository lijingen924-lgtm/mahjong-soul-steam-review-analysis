"""Validate the fixed screen on v2 labels without exporting reviews."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd
from statsmodels.stats.proportion import proportion_confint

from annotate import flag, score

OUT = Path(__file__).resolve().parent / 'results'
RULE_SHA = '65fc080270686de614e5e55377a89e117a16014e822e17e12d881782dc5f957a'


def metrics(d):
    yes, hit = d.label.eq('yes'), d.hit
    tp, fp = int((yes & hit).sum()), int((~yes & hit).sum())
    fn, tn = int((yes & ~hit).sum()), int((~yes & ~hit).sum())
    def rate(n, total):
        return n/total if total else None
    return dict(n=len(d), tp=tp, fp=fp, fn=fn, tn=tn,
                precision=rate(tp,tp+fp), recall=rate(tp,tp+fn),
                specificity=rate(tn,tn+fp), npv=rate(tn,tn+fn),
                accuracy=rate(tp+tn,len(d)), f1=rate(2*tp,2*tp+fp+fn))


def validate(base):
    assert hashlib.sha256(Path(__file__).with_name('annotate.py').read_bytes()).hexdigest()==RULE_SHA
    backup=json.loads((base/'human_v2.json').read_text())
    db=sqlite3.connect((base/'analysis.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    d=pd.read_sql_query("""SELECT review_id, body, label, band FROM annotation
       JOIN segments USING(app_id,review_id,wave)
       WHERE app_id=1329410 AND wave='dec26' AND reviewer='human'
       AND rubric='v2' AND lang='schinese' AND created_utc>=1735689600
       AND created_utc<1767225600""",db)
    db.close()
    d=d.merge(pd.read_csv(base/'holdout_mapping.csv'),validate='one_to_one',on='review_id').sort_values('item')
    assert len(d)==len(backup)==100 and d.item.tolist()==list(range(101,201))
    assert set(d.label)<=set(['yes','no','uncertain'])
    for r in d.itertuples():
        assert hashlib.sha256(r.body.encode()).hexdigest()==r.body_hash
        assert backup[str(r.item)]==dict(digest=r.body_hash,label=r.label)
    d['hit']=d.body.map(flag)
    result={'counts':d.label.value_counts().to_dict(),'hits_by_label':d.groupby('label').hit.sum().to_dict()}
    clear=d[d.label!='uncertain']
    primary=metrics(clear)
    check=score(d.assign(flag=d.hit))
    assert all(primary[k]==check[k] for k in ['tp','fp','fn','tn','precision','recall'])
    primary['balanced_accuracy']=(primary['recall']+primary['specificity'])/2
    for k,n,m in [('precision',primary['tp'],int(clear.hit.sum())),('recall',primary['tp'],int(clear.label.eq('yes').sum())),('accuracy',primary['tp']+primary['tn'],len(clear))]:
        primary[k+'_95wilson']=list(proportion_confint(n,m,method='wilson'))
    result['clear']=primary
    for target in ['no','yes']:
        result['uncertain_as_'+target]=metrics(d.assign(label=d.label.replace('uncertain',target)))
    result['by_band']={k:metrics(g) for k,g in clear.groupby('band')}
    result['missed_items']=d.loc[d.label.eq('yes') & ~d.hit,'item'].tolist()
    result['uncertain_hits']=d.loc[d.label.eq('uncertain') & d.hit,'item'].tolist()
    (OUT/'human_v2_metrics.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)


if __name__=='__main__':
    validate(Path(sys.argv[1]))
