"""Record only explicit user decisions. Keep legacy labels and holdout text intact."""
from pathlib import Path
import sqlite3, sys, json, hashlib
import pandas as pd
from annotate import flag, score
HERE = Path(__file__).resolve().parent
CODES = {'Y':'yes','N':'no','U':'uncertain'}

def record(base, start=None, codes=''):
    base=Path(base)
    with sqlite3.connect(base/'analysis.sqlite') as db:
        db.execute('PRAGMA foreign_keys=ON')
        def load(group):
            d=pd.read_csv(base/(group+'.csv')).merge(pd.read_csv(base/(group+'_mapping.csv')),on='item',validate='one_to_one')
            assert len(d)==100 and d.label.isna().all()
            d['body']=d.body.str[1:]
            assert (d.body.map(lambda t:hashlib.sha256(t.encode()).hexdigest())==d.body_hash).all()
            return d.set_index('item')
        p=load('pilot')
        h=load('holdout')
        assert set(h.index)==set(range(101,201)) and not set(h.review_id)&set(p.review_id)
        def put(reviewer,rid,label):
            existing=db.execute("SELECT label FROM annotation WHERE app_id=1329410 AND wave='dec26' AND review_id=? AND reviewer=? AND rubric='v2'",(int(rid),reviewer)).fetchone()
            if existing and existing[0]!=label:raise ValueError('Conflicting prior label')
            if not existing:db.execute("INSERT INTO annotation VALUES(1329410,?,'dec26',?,'v2',?)",(int(rid),reviewer,label))
        old=pd.read_csv(HERE/'pilot_labels.csv').set_index('item')
        assert (old.digest==p.body_hash).all()
        p['label']=old.label
        # Mere dealer insults or a run of bad draws are insufficient.
        p.loc[[21,55,57,61,78],'label']='no'
        # Item 56 criticizes the dealing mechanism beside a spending warning.
        # The alleged link is unclear. Preserve uncertain.
        p['flag']=p.body.map(flag)
        for r in p.itertuples():put('assistant',r.review_id,r.label)
        backup=base/'human_v2.json'
        if backup.exists():
            for i,val in json.loads(backup.read_text()).items():
                assert h.loc[int(i),'body_hash']==val['digest']
                put('human',h.loc[int(i),'review_id'],val['label'])
        if start is not None:
            if not codes or any(x not in CODES for x in codes):raise ValueError('Use Y/N/U')
            for i,x in enumerate(codes,start):put('human',h.loc[i,'review_id'],CODES[x])
        human=dict(db.execute("SELECT review_id,label FROM annotation WHERE app_id=1329410 AND wave='dec26' AND reviewer='human' AND rubric='v2'"))
        h['label']=h.review_id.map(human)
        if human:
            temp=backup.with_suffix('.tmp')
            temp.write_text(json.dumps({str(i):dict(digest=r.body_hash,label=r.label) for i,r in h.dropna(subset=['label']).iterrows()},indent=2))
            temp.replace(backup)
        print('Human labels:',h.label.count())
        if h.label.notna().all():
            h['flag']=h.body.map(flag)
            print('Human validation:',score(h))
        print('AI only:',score(p))
        if base.name=='private':
            (HERE/'results/assistant_screen_v2.json').write_text(json.dumps(score(p),indent=2))
if __name__=='__main__':record(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else None,sys.argv[3] if len(sys.argv)>3 else '')
