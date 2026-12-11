"""Opt-in normal-boundary target control v1; never an exception-based successful stop."""
import copy
from pathlib import Path
from run_support import write
from call_journal import read_calls
ACTIVE=None
class BudgetIncomplete(BaseException):pass

def validate(cfg):
 p=cfg.get('boundary_budget')
 if p is None:return
 expected=dict(version='target-boundary-v1',additional_target=2048,thresholds=[0,512,1024,2048],zero_cost_boundaries=16,pb_alarm_seconds=190)
 if p!=expected:raise ValueError('Unsupported boundary budget policy')
 if cfg['connection_profile']['transport_timeout_seconds']!=180 or cfg['connection_profile']['socket_timeout_seconds']!=185:raise ValueError('Transport timeout mismatch')

def boundary(method,values,initial=False):
 if ACTIVE is None:return False
 return ACTIVE.boundary(method,values,initial)
def finish(prompt=None,score=None):
 if ACTIVE is not None:ACTIVE.finish(prompt,score)
def alarm_seconds():return 190 if ACTIVE is not None else 30

class Controller:
 def __init__(self,cfg,capture):
  validate(cfg);self.cfg=cfg;self.capture=capture;self.origin=None;self.previous=None;self.zero=0;self.reached=set();self.last=None;self.reason=None;self.iterations=0;self.final=False
 def calls(self):
  c=read_calls(self.capture.output,summary_only=True)
  if c.get('attempted')!=c.get('completed'):raise BudgetIncomplete('Uncertain calls at normal boundary')
  return c
 def persist(self):
  write(self.capture.output/'boundary_budget.json',dict(version='target-boundary-v1',initial_target=self.origin,additional_target=None if self.previous is None else self.previous-self.origin,thresholds=sorted(self.reached),iterations=self.iterations,reason=self.reason,complete=self.final,zero_cost_boundaries=self.zero,final_representative=self.last))
 def fail(self,reason):
  self.reason=reason;self.persist();raise BudgetIncomplete(reason)
 def boundary(self,method,v,initial=False):
  if method=='evo':
   obj=v['self']; ordered=[(p,obj.evaluated_prompts[p][-1]) for p in obj.population];state=dict(population=list(obj.population),evaluated_prompts=copy.deepcopy(obj.evaluated_prompts))
  elif method=='opro':ordered=[(p,s) for p,s,*_ in v['old_instructions_and_scores']];state={k:copy.deepcopy(v.get(k)) for k in ('old_instructions_and_scores','eval_results')}
  elif method=='minimal_pb':
   gen=v['all_generations_data'][-1];ordered=[(p['task_prompt'],p['fitness']) for p in gen['evaluated_population']];state=copy.deepcopy(gen);initial=len(v['all_generations_data'])==1
  else:
   st=v;best=max(range(len(st.program_full_scores_val_set)),key=lambda i:st.program_full_scores_val_set[i]);ordered=[(st.program_candidates[best]['strategy'],st.program_full_scores_val_set[best])];state={k:copy.deepcopy(getattr(st,k)) for k in ('program_candidates','program_full_scores_val_set','total_num_evals','full_program_trace')};state['best_idx']=best;initial=self.origin is None
  if method=='gepa':prompt,score=ordered[0];selection=dict(selected=prompt,reason='native_best_idx')
  else:prompt,score,selection=self.capture.representative_choice(ordered)
  state['observation_selection']=selection
  c=self.calls();total=c['completed']['target']
  if self.origin is None:
   if not initial:raise BudgetIncomplete('Missing initial boundary')
   self.origin=total;self.previous=total
  else:
   self.iterations+=1;self.zero=self.zero+1 if total==self.previous else 0;self.previous=total
  delta=total-self.origin
  directory=self.capture.output/'budget_boundaries';directory.mkdir(exist_ok=True)
  write(directory/('%06d.json'%self.iterations),dict(iteration=self.iterations,additional_target=delta,completed=c['completed'],prompt=prompt))
  self.last=dict(prompt=prompt,score=score,additional_target=delta)
  for threshold in self.cfg['boundary_budget']['thresholds']:
   if threshold not in self.reached and delta>=threshold:
    payload=copy.deepcopy(state);payload['budget_boundary']=dict(threshold=threshold,actual_additional_target=delta,initial_target=self.origin)
    self.capture.save('budget-%04d'%threshold,payload,prompt,score,'first normal >= target boundary; no observation feedback');self.reached.add(threshold)
  if delta>=2048:self.reason='normal_budget_reached';self.persist();return True
  if self.zero>=16:self.fail('incomplete_zero_cost_stagnation')
  reserve={'evo':4,'opro':2,'gepa':1,'minimal_pb':6}[method]
  if c['attempted']['proposal']+reserve>self.cfg['external_caps']['proposal']:self.fail('incomplete_proposal_limit')
  self.persist();return False
 def finish(self,prompt=None,score=None):
  if self.reason!='normal_budget_reached':self.fail('incomplete_loop_ceiling')
  c=self.calls();delta=c['completed']['target']-self.origin
  if prompt is None:prompt=self.last['prompt'];score=self.last['score']
  self.last=dict(prompt=prompt,score=score,additional_target=delta)
  self.capture.save('terminal',dict(budget_boundary=dict(threshold=None,actual_additional_target=delta,initial_target=self.origin),observation_selection=dict(selected=prompt,reason='native_terminal_or_existing_opro_observer')),prompt,score,'after native final selection; pure report/observation not charged')
  self.previous=c['completed']['target'];self.final=True;self.persist()
