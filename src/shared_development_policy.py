"""Fixed original metadata split; selection is adaptive internal development."""
import copy,json,hashlib
from pathlib import Path
def canonical(row):
 x=copy.deepcopy(row);x.pop('partition',None)
 if isinstance(x.get('manifest'),dict):x['manifest'].pop('partition',None)
 return x
def values(rows,k):
 out=set()
 for x in rows:
  v=x.get(k,x.get('manifest',{}).get(k))
  if not v:raise ValueError('Missing identity '+k)
  out.update(v if isinstance(v,list) else [v])
 return out
def audit(cfg,panels,original=None):
 if cfg['bench']=='mmau':
  from mmau_closed import audit_roles
  return audit_roles(cfg,panels,original)
 p=cfg['development_policy'];path=Path(p['source_development_file'])
 if p['mode']!='mmar_disjoint_development_v1' or cfg['bench']!='mmar':raise ValueError('Wrong fixed role policy')
 if hashlib.sha256(path.read_bytes()).hexdigest()!=p['source_development_sha256']:raise ValueError('Changed source split')
 source=json.loads(path.read_text())
 if panels!=source or set(panels)!={'search','selection'}:raise ValueError('Changed development input')
 if set(p['counts'])!={'search','selection'} or any(type(p['counts'][k])!=int or p['counts'][k]<1 or len(panels[k])!=p['counts'][k] for k in panels):raise ValueError('Role sizes disagree with config')
 for k in ['id','group_id','group_keys','audio_hashes']:
  if values(panels['search'],k)&values(panels['selection'],k):raise ValueError('Role overlap '+k)
 for role,rows in panels.items():
  if len(values(rows,'id'))!=len(rows) or any(x['partition']!=role or x['manifest']['partition']!=role for x in rows):raise ValueError('Invalid role/ID')
  if original is not None:
   src={x['id']:x for x in original}
   for x in rows:
    ref=src[x['id']]
    if ref['partition']!=role or ref['group_id']!=x['group_id'] or ref['audio_hashes']!=x['audio_hashes']:raise ValueError('Original split identity mismatch')
 return dict(verified=True,search=len(panels['search']),selection=len(panels['selection']),union=sum(map(len,panels.values())),group_audio_overlap=0,internal_selection=True,independent_validation=False,final936_accessed=False)
