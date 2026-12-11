"""Proposal request only; no output transformation or acceptance rule."""
import copy,hashlib,json
VERSION='ae100_minimal_edit_v1'
SENTENCE='Return only that option exactly as written.'
COMMON="Write the entire task instruction in English using no more than 40 words, including the output sentence. Do not include or memorize clip-specific names, numbers, facts, or lists of answers. Preserve this exact sentence in the instruction: Return only that option exactly as written. Keep the original response format required by this request."
CONTEXT={
'evo':'Retain the original crossover and mutation steps. Preserve the compatible core listening strategies of the two parent instructions; limit the final task instruction to one small change to one general listening principle.',
'opro':'Use a high-scoring instruction in the supplied history as a reference. Preserve its core listening strategy and make only one small change to one general listening principle. No single algorithmic parent is imposed.',
'pb_single':'Preserve the parent instruction core listening strategy and make only one small change to one general listening principle.',
'pb_new':'There is no single parent instruction for this generation. Use the supplied task description to generate one concise general listening strategy; do not invent an example-specific answer.'}
ORIGINAL = 'Read all the assistant responses and the corresponding feedback. Identify all niche and domain specific factual information about the task and include it in the instruction, as a lot of it may not be available to the assistant in the future. The assistant may have utilized a generalizable strategy to solve the task, if so, include that in the instruction as well.'
REPLACEMENT = "Read all the assistant responses and the corresponding feedback. Write the entire instruction in English using no more than 40 words, including the output sentence. Preserve the parent instruction's core strategy and make only one small change to one general listening principle at a time. Do not include or memorize clip-specific names, numbers, facts, or lists of answers. Preserve this exact sentence in the instruction: Return only that option exactly as written."
OUTPUT_SENTENCE = 'Return only that option exactly as written.'
SUFFIX = ORIGINAL + '\n\nProvide the new instructions within ``` blocks.'

POLICIES={'original','ae100_minimal_edit_v1'}
KINDS={
'official_evoprompt_ga':{'initial_probe':'evo_native_initial_client_check','task_crossover':'evo'},
'official_opro':{'task_history':'opro'},
'official_gepa':{'reflection_rendered':'gepa_already_replaced_at_reflection_boundary'},
'minimal_pb':{'task_initial_or_zeroth':'pb_new','task_mutation':'pb_single','mutation_prompt':'pb_meta'}}
def validate_config(cfg):
 p=cfg['connection_profile'];mode=p['proposal_request_policy']
 if mode not in POLICIES or cfg['engine'] not in KINDS:raise ValueError('Unsupported proposal policy/method')
 if any(type(p[k]) not in (int,float) or p[k]<=0 for k in ['transport_timeout_seconds','socket_timeout_seconds']) or p['socket_timeout_seconds']<=p['transport_timeout_seconds']:raise ValueError('Invalid transport timeouts')
 if cfg['engine']=='official_gepa':
  expected='general_small40' if mode=='ae100_minimal_edit_v1' else 'original'
  if cfg['proposal_request_policy']!=expected:raise ValueError('GEPA policy must be applied exactly once at reflection boundary')
 return mode

def apply_task(request,engine,kind,policy):
 if policy not in POLICIES or kind not in KINDS.get(engine,{}):raise ValueError('Unsupported policy/request kind')
 out=copy.deepcopy(request);mode=KINDS[engine][kind];messages=out['messages'];users=[i for i,m in enumerate(messages) if m['role']=='user']
 if not users or not all(isinstance(m['content'],str) for m in messages):raise ValueError('Unsupported native request')
 if policy=='original' or kind in ('initial_probe','mutation_prompt','reflection_rendered'):return out,mode
 messages[users[-1]]['content']+='\n\nTask-instruction proposal policy:\n'+CONTEXT[mode]+' '+COMMON
 return out,mode

def transform(request,engine,policy='ae100_minimal_edit_v1'):
 # Compatibility/audit reconstruction uses the same explicit method-kind dispatcher.
 from request_kinds import classify
 return apply_task(request,engine,classify(engine,request),policy)

def validate_gepa(mode):
 if mode not in ('original','general_small40'):raise ValueError('Unknown GEPA proposal_request_policy')
 return mode

def apply_gepa(prompt,mode):
 validate_gepa(mode)
 if not prompt.endswith(SUFFIX):raise ValueError('Unexpected native template suffix or double policy application')
 return prompt if mode=='original' else prompt[:-len(SUFFIX)]+REPLACEMENT+'\n\nProvide the new instructions within ``` blocks.'

def gepa_diagnostics(raw,mode):
 from gepa.strategies.instruction_proposal import InstructionProposalSignature
 text=InstructionProposalSignature.output_extractor(raw)['new_instruction']
 d=diagnostics(text)
 return dict(d,policy=mode,parsed_text=text,whitespace_word_count=d['whitespace_words'],within_40_words=d['primary_limit_40'],primary_word_count=d['whitespace_words'],primary_word_count_rule='whitespace split of parser-extracted text',exact_output_sentence_present=d['output_sentence_present'],raw_response_unchanged=True)

def diagnostics(text):
 import re
 return dict(whitespace_words=len(text.split()),primary_limit_40=len(text.split())<=40,auxiliary_english_numeric_tokens=len(re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*|[0-9]+(?:[.,][0-9]+)*",text)),output_sentence_present=SENTENCE in text,enforced=False)
class PolicyTransport:
 def __init__(self,inner,cfg,folder,kind_for):
  validate_config(cfg);self.inner=inner;self.cfg=cfg;self.folder=folder;self.n=0;self.kind_for=kind_for
 def __call__(self,request):
  from run_support import write
  validate_config(self.cfg)
  kind=self.kind_for(request);modified,mode=apply_task(request,self.cfg['engine'],kind,self.cfg['connection_profile']['proposal_request_policy']);self.n+=1
  proof=dict(version=VERSION,mode=mode,request_kind=kind,native_request=request,actual_request=modified,response_transformation=False)
  path=self.folder/('task-policy-%04d.json'%self.n);write(path,dict(proof,status='pending'))
  try:result=self.inner(modified)
  except BaseException as e:
   write(path,dict(proof,status='failed_or_uncertain',error=repr(e)));raise
  write(path,dict(proof,status='complete',raw_response=result['text'],raw_response_sha256=hashlib.sha256(result['text'].encode()).hexdigest()))
  return result
