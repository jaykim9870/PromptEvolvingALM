"""Explicit native method call-boundary classification; no policy or parser here."""
PB_SYSTEMS={
'You are a helpful assistant. Generate a concise and effective instruction.':'pb_new',
'You are a creative and precise prompt modifier. Your task is to transform instructions as requested.':'pb_single',
'You are a prompt engineering assistant. Generate a concise and actionable prompt mutation instruction.':'pb_meta',
'You are a meta-prompt modifier. Your task is to creatively alter instructions that guide other prompts.':'pb_meta'}

def classify(engine,request):
 messages=request['messages'];user=[m['content'] for m in messages if m['role']=='user']
 if not user:raise ValueError('Missing native user request')
 if engine=='official_evoprompt_ga':
  probe='Generate a variation of the following instruction while keeping the semantic meaning.\nInput:Hi, I am a student.\nOutput:'
  return 'initial_probe' if user[-1]==probe else 'task_crossover'
 if engine=='official_opro':return 'task_history'
 if engine=='official_gepa':return 'reflection_rendered'
 if engine=='minimal_pb':
  system='\n'.join(m['content'] for m in messages if m['role']=='system')
  if system not in PB_SYSTEMS:raise ValueError('Unknown PB generation boundary')
  return {'pb_new':'task_initial_or_zeroth','pb_single':'task_mutation','pb_meta':'mutation_prompt'}[PB_SYSTEMS[system]]
 raise ValueError('Unsupported method')
