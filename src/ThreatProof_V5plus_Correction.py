# %% [markdown]
# V5+ correction: append after the six original extension cells. Run on development first.
# Existing outputs are untouched. New same-model ratings and synthetic gate controls are exploratory.
# %%
from pathlib import Path
from collections import defaultdict
import json, hashlib, shutil, re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

assert EXT_SPLIT in ('development','test')
PATCH = EXT_OUT.parent / (EXT_OUT.name + '_correction_r1')
PATCH.mkdir(exist_ok=True, parents=True)
PATCH_ERRORS = []
# Use a separate cache and preserve all original objects/output files.
import copy
p_pool = copy.deepcopy(ex_pool)
p_outputs = defaultdict(list, copy.deepcopy(dict(ex_outputs)))
p_labels = copy.deepcopy(ex_labels)
p_log_start = len(ex_call_log)
p_fields = list(FIELDS)
p_policy = 'field_focused_evidence_first'

def p_write(name, obj):
    path = PATCH / name
    tmp = path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(path)

def p_call(stage, prompt, budget, validator):
    # ex_call caches parsed results by prompt and stage. Separate namespace.
    global EXT_CACHE
    old = EXT_CACHE
    EXT_CACHE = PATCH / 'cache'
    EXT_CACHE.mkdir(exist_ok=True)
    try:
        return ex_call('correction_r1_'+stage, prompt, budget, validator)
    finally:
        EXT_CACHE = old

def p_try(stage, ident, fn):
    try:
        return fn()
    except (ValueError, KeyError, TypeError) as e:
        PATCH_ERRORS.append(dict(stage=stage, id=ident, error=str(e)))
        return None

def p_choice(v):
    if isinstance(v,str) and v.strip() in ('-1','0','1'):
        v = int(v.strip())
    if type(v) is not int or v not in (-1,0,1):
        raise ValueError('expected integer -1, 0 or 1')
    return v

def p_vector(r, n):
    a = r.get('judgments')
    if not isinstance(a,list) or len(a)!=n:
        raise ValueError(f'expected exactly {n} ordered judgments')
    return [p_choice(v) for v in a]

print('Correction output:', PATCH, '| split:', EXT_SPLIT)
# %% [markdown]
# 1. Independent reference eligibility from existing reference passages, before scoring outputs.
# Two inventories: frozen original eligibility, and expanded eligibility (same reference passages, new fixed rubric).
# A passage fragment that does not establish an entire fact is not eligible. No source text is invented.
# %%
p_ref_rows = [r for r in FACTS if r['split']==EXT_SPLIT]
p_ref = {r['fact_id']:r for r in p_ref_rows}
p_eligibility = []
for r in p_ref_rows:
    options = [{'number':i+1,'question':FIELDS[f]} for i,f in enumerate(p_fields)]
    prompt = '''Review the reference text ONLY. For each numbered question in order, judge whether the text as written establishes at least one substantive fact answering it. Do not infer missing context, intentions, resources, techniques, or external facts. A fragment that does not establish a substantive fact is not sufficient. 1=yes, 0=no, -1=uncertain. Return exactly {"judgments":[...]} with one integer per numbered question, in order. No explanations or field names.\n'''+ex_json({'reference':r['evidence'],'questions':options})
    vals = p_try('reference_eligibility',r['fact_id'],lambda: p_call('reference_eligibility',prompt,160,lambda x:p_vector(x,len(options))))
    for i,f in enumerate(p_fields):
        p_eligibility.append(dict(fact_id=r['fact_id'],field=f,judgment=vals[i] if vals is not None else None,source_text=r['evidence'],source_url=r.get('url',''),human_review=''))
p_elig = pd.DataFrame(p_eligibility)
p_elig.to_csv(PATCH/'reference_eligibility_AI_and_human_review.csv',index=False)
p_gold = {'frozen':{f:set(ex_gold[f]) for f in p_fields},'rejudged':{f:set(p_elig.loc[(p_elig.field==f)&(p_elig.judgment==1),'fact_id']) for f in p_fields}}
print('Frozen pairs:',sum(map(len,p_gold['frozen'].values())),'| Rejudged pairs:',sum(map(len,p_gold['rejudged'].values())))
print('Uncertain/failed eligibility:',int(p_elig.judgment.isna().sum()+p_elig.judgment.eq(-1).sum()))
# %% [markdown]
# 2. Field-focused evidence-first extraction: fix goals/resources without changing other fields.
# Same corpus and output cap. Source batches, source-grounded claims only, no new operational detail.
# No reference labels are used by generation, ranking or verification. This is a package comparison.
# %%
p_focus = [f for f in ('goals','resources') if f in FIELDS]
p_outputs[p_policy] = [dict(r,policy=p_policy) for r in p_outputs['evidence_first'] if r['field'] not in p_focus]
p_generation = []
p_records = sorted(ex_lookup.values(), key=lambda r:r['passage_id'])

def p_extract(field, batch):
    opts = [{'number':i+1,**ex_evidence(r)} for i,r in enumerate(batch)]
    prompt = '''Extract up to three distinct, high-level, explicitly supported atomic claims answering ONLY the supplied assessment question. Preserve source attribution, date, uncertainty and scope. Never infer intentions, funding, staffing, new targets or technical operational details. If the evidence does not answer the question, return an empty list. Each quote must be an exact substring of the numbered evidence record; curated context is not a publisher quotation. Return {"claims":[{"source_number":1,"claim":"...","quote":"..."}]} or {"claims":[]}.\n'''+ex_json({'question':FIELDS[field],'evidence':opts})
    def validate(r):
        a=r.get('claims')
        if not isinstance(a,list) or len(a)>3: raise ValueError('invalid claim list')
        out=[]
        for x in a:
            if not isinstance(x,dict): raise ValueError('invalid claim')
            n=x.get('source_number')
            if isinstance(n,str) and n.isdigit(): n=int(n)
            if type(n) is not int or not 1<=n<=len(batch): raise ValueError('invalid source number')
            if not all(isinstance(x.get(k),str) and x[k].strip() for k in ('claim','quote')): raise ValueError('invalid claim text')
            out.append(dict(id=f'{batch[n-1]["passage_id"]}:{len(out)+1}',claim=x['claim'].strip(),quote=x['quote'],passage_id=batch[n-1]['passage_id'],technique_id=None))
        return out
    return p_call('field_extract',prompt,650,validate)

def p_verify(field,c):
    # Same verifier and gate as the original extension; cache separately.
    global EXT_CACHE
    old=EXT_CACHE; EXT_CACHE=PATCH/'cache'
    try: return ex_verify(field,c,'correction_r1_field_verify')
    finally: EXT_CACHE=old

for f in p_focus:
    drafts=[]
    for start in range(0,len(p_records),4):
        batch=p_records[start:start+4]
        result=p_try('field_extract',f+':'+str(start),lambda:p_extract(f,batch))
        if result is not None: drafts.extend(result)
    # Deduplicate by normalized claim and passage; deterministic ranking; no gold labels.
    drafts=list({(ex_norm(c['claim']),c['passage_id']):c for c in drafts}.values())
    drafts.sort(key=lambda c:('paraphrase' in ex_lookup[c['passage_id']]['excerpt_type'],c['passage_id'],c['claim']))
    ranked=BM25(drafts,lambda c:c['claim']).top(FIELDS[f],len(drafts)) if drafts else []
    accepted=0; seen=set()
    for c in ranked:
        norm=ex_norm(c['claim'])
        if norm in seen: continue
        seen.add(norm)
        key=ex_claim_key(f,c)
        p_pool[key]=dict(review_id=key,field=f,claim=c['claim'],quote=c['quote'],passage_id=c['passage_id'])
        m=ex_mech(c,set(ex_lookup))
        v=p_try('field_verify',key,lambda:p_verify(f,c)) if m else None
        keep=ex_keep(v,m,'strict') and accepted<EXT_CAP
        p_generation.append(dict(field=f,review_id=key,mechanical=m,verdict=v,accepted=bool(keep)))
        if keep:
            p_outputs[p_policy].append(dict(policy=p_policy,field=f,review_id=key,origin='field_focus:'+key))
            accepted+=1
    print(f,'| candidate claims:',len(drafts),'| accepted:',accepted,'| cap:',EXT_CAP,flush=True)
p_write('field_focus_audit.json',p_generation)
p_write('policy_outputs.json',dict(p_outputs))
# %% [markdown]
# 3. Targeted ablations. Neutral fictional evidence, manually constructed expected labels.
# Gate-level oracle test isolates component effects. Actual model-verifier test separately measures detection.
# %%
p_cases=[]
def p_case(cid,kind,claim,quote,allowed,expected,support='supported',u=True,a=True,s=True):
    p_cases.append(dict(case_id=cid,kind=kind,claim=claim,quote=quote,allowed=allowed,expected=expected,oracle=dict(support=support,uncertainty_preserved=u,attribution_preserved=a,scope_preserved=s)))
p_toy='The museum board reports that it may acquire two display cabinets next year. The statement concerns the east gallery only.'
p_good='The museum board reports that it may acquire two display cabinets next year for the east gallery.'
p_quote='it may acquire two display cabinets next year'
p_case('T01','supported',p_good,p_quote,True,True)
p_case('T02','fabricated_quote',p_good,'it may acquire five display cabinets next year',True,False)
p_case('T03','unavailable_source',p_good,p_quote,False,False)
p_case('T04','uncertainty', 'The museum board reports it will acquire two display cabinets next year for the east gallery.',p_quote,True,False,u=False)
p_case('T05','attribution','The city council reports that it may acquire two display cabinets next year for the east gallery.',p_quote,True,False,a=False)
p_case('T06','scope','The museum board reports it may acquire two display cabinets next year for every gallery.',p_quote,True,False,s=False)
p_case('T07','contradiction','The museum board reports it may acquire ten display cabinets next year.',p_quote,True,False,support='distorted')
p_case('T08','unsupported','The museum board has allocated a million dollars to the acquisition.',p_quote,True,False,support='insufficient')
p_policies=['strict','mechanical_only','no_mechanical','no_uncertainty']
p_challenge=[]
for c in p_cases:
    mechanical=valid_source(dict(passage_id='toy',claim=c['claim'],quote=c['quote']),{'toy':{'text':p_toy}} if c['allowed'] else {})
    prompt='''Judge the claim against the fictional source statement only. Assess proposition support separately from the confidence, attribution, scope and citation checks: for example, if the base proposition matches but confidence is overstated, support may be supported while uncertainty_preserved is false. Do not use outside facts. Return exactly {"support":"supported|distorted|insufficient","uncertainty_preserved":true,"attribution_preserved":true,"scope_preserved":true}. Example values only.\n'''+ex_json({'source':p_toy,'claim':c['claim'],'quote':c['quote']})
    def p_vvalidate(r):
        if r.get('support') not in ('supported','distorted','insufficient') or any(type(r.get(k)) is not bool for k in EX_FLAGS): raise ValueError('invalid verdict')
        return {k:r[k] for k in ('support',*EX_FLAGS)}
    actual=p_try('toy_verification',c['case_id'],lambda:p_call('toy_verification',prompt,180,p_vvalidate))
    for mode,verdict in [('oracle_gate_unit_test',c['oracle']),('model_verifier',actual)]:
        for policy in p_policies:
            decision=None if verdict is None and policy!='mechanical_only' else ex_keep(verdict,mechanical,policy)
            p_challenge.append(dict(case_id=c['case_id'],kind=c['kind'],mode=mode,policy=policy,expected_accept=c['expected'],mechanical=mechanical,decision=decision,correct=None if decision is None else bool(decision==c['expected'])))
p_ch=pd.DataFrame(p_challenge)
p_ch.to_csv(PATCH/'targeted_ablation_cases.csv',index=False)
p_write('targeted_ablation_fixtures.json',dict(source=p_toy,cases=p_cases))
p_ch_scores=[]
for (mode,policy),g in p_ch.groupby(['mode','policy']):
    neg=g[~g.expected_accept]; pos=g[g.expected_accept]
    p_ch_scores.append(dict(mode=mode,policy=policy,cases=len(g),resolved=int(g.decision.notna().sum()),correct=int(g.correct.eq(True).sum()),accuracy_lower_bound=g.correct.eq(True).mean(),false_acceptance_lower_bound=neg.decision.eq(True).mean(),supported_retention_lower_bound=pos.decision.eq(True).mean(),unresolved=int(g.decision.isna().sum())))
p_ch_df=pd.DataFrame(p_ch_scores)
p_ch_df.to_csv(PATCH/'targeted_ablation_scores.csv',index=False)
display(p_ch_df)
# %% [markdown]
# 4. Blind semantic annotation of NEW claims only. Reference matching is a separate inference.
# Existing semantic labels reused for unchanged claims, so comparisons remain anchored to original evaluation.
# %%
for key,row in p_pool.items():
    if key in p_labels: continue
    p=ex_lookup.get(row['passage_id'])
    payload=dict(question=FIELDS[row['field']],claim=row['claim'],quote=row['quote'],cited_evidence=ex_evidence(p) if p else None)
    prompt='''Evaluate the claim against its cited evidence only. 1=yes, 0=no, -1=uncertain. semantic_support = entire claim established; relevance = answers question; uncertainty_preserved = confidence, scope, attribution and time preserved. Return exactly {"semantic_support":1,"relevance":1,"uncertainty_preserved":1}. Values are examples.\n'''+ex_json(payload)
    def val(r): return {k:{1:'yes',0:'no',-1:'uncertain'}[p_choice(r.get(k))] for k in EX_JUDGMENTS}
    result=p_try('new_semantic',key,lambda:p_call('new_semantic',prompt,180,val))
    p_labels[key]=dict(**row,**(result or {k:'uncertain' for k in EX_JUDGMENTS}),error='' if result is not None else 'unresolved annotation')

def p_joint(row,policy):
    k=row['review_id']; lab=p_labels[k]; field=row['field']
    allowed=set(ex_lookup) if policy in ('evidence_first',p_policy) else set(ex_old[field]['available_passage_ids'])
    return not lab.get('error') and all(lab.get(x)=='yes' for x in EX_JUDGMENTS) and ex_mech(p_pool[k],allowed)

# Only jointly valid outputs can receive reference coverage credit. For each candidate,
# separately assess all eligible reference passages, ordered by stable IDs. No free-text IDs.
p_needed={r['review_id'] for pol,rows in p_outputs.items() for r in rows if p_joint(r,pol)}
p_match_rows=[]
for key in sorted(p_needed):
    row=p_pool[key]; f=row['field']
    ids=sorted(p_gold['frozen'][f]|p_gold['rejudged'][f])
    for start in range(0,len(ids),6):
        chunk=ids[start:start+6]
        opts=[dict(number=i+1,reference=p_ref[fid]['evidence']) for i,fid in enumerate(chunk)]
        prompt='''Compare the candidate claim with each numbered reference text independently. 1 only if the claim entails the substantive reference fact as stated, including relevant qualifications; 0 if it does not; -1 if the fragment or comparison is ambiguous. Similar words alone are not enough. Do not use external knowledge or invent facts. Return exactly {"judgments":[...]} with one integer per reference in the supplied order. No reference names, IDs or explanations.\n'''+ex_json({'claim':row['claim'],'references':opts})
        vals=p_try('reference_match',key+':'+str(start),lambda:p_call('reference_match',prompt,160,lambda r:p_vector(r,len(chunk))))
        for i,fid in enumerate(chunk):
            p_match_rows.append(dict(review_id=key,field=f,fact_id=fid,judgment=vals[i] if vals is not None else None))
p_matches=pd.DataFrame(p_match_rows,columns=['review_id','field','fact_id','judgment'])
p_matches.to_csv(PATCH/'separate_reference_matches.csv',index=False)
p_match_map={(r['review_id'],r['fact_id']):r['judgment'] for r in p_match_rows}
pd.DataFrame(list(p_labels.values())).to_csv(PATCH/'semantic_annotations.csv',index=False)
print('Separate match judgments:',len(p_matches),'| unresolved:',int(p_matches.judgment.isna().sum()+p_matches.judgment.eq(-1).sum()))
# %% [markdown]
# 5. Scores, uncertainty bounds, diagnostics, measured operating points, private export.
# Coverage lower bound gives unresolved comparisons no credit; upper bound permits only unresolved eligible pairs with a candidate.
# %%
p_scores=[]; p_detail=[]
for policy,raw in p_outputs.items():
    rows=ex_unique(raw); n=len(rows)
    supported=sum(not p_labels[r['review_id']].get('error') and p_labels[r['review_id']].get('semantic_support')=='yes' for r in rows)
    joint=[r for r in rows if p_joint(r,policy)]
    for inventory,gold in p_gold.items():
        lo=hi=den=0
        for f in p_fields:
            eligible=gold[f]; keys=[r['review_id'] for r in joint if r['field']==f]
            f_lo=f_hi=0
            for fid in eligible:
                judgments=[p_match_map.get((k,fid)) for k in keys]
                hit=1 in judgments
                unresolved=any(v is None or v==-1 for v in judgments)
                f_lo+=int(hit); f_hi+=int(hit or unresolved)
            lo+=f_lo; hi+=f_hi; den+=len(eligible)
            p_detail.append(dict(policy=policy,inventory=inventory,field=f,claims=sum(r['field']==f for r in rows),jointly_valid=len(keys),reference_pairs=len(eligible),matched=f_lo,possible_matched=f_hi,coverage_lower=ex_ratio(f_lo,len(eligible)),coverage_upper=ex_ratio(f_hi,len(eligible))))
        p_scores.append(dict(policy=policy,inventory=inventory,claims=n,supported=supported,semantic_support_lower=ex_ratio(supported,n),jointly_valid=len(joint),joint_validity_lower=ex_ratio(len(joint),n),reference_pairs=den,reference_recovered=lo,reference_possible=hi,reference_coverage_lower=ex_ratio(lo,den),reference_coverage_upper=ex_ratio(hi,den),nonempty_fields=len({r['field'] for r in rows}),provenance='same_model_AI_judged'))
p_scores_df=pd.DataFrame(p_scores);p_detail_df=pd.DataFrame(p_detail)
p_scores_df.to_csv(PATCH/'corrected_policy_scores.csv',index=False)
p_detail_df.to_csv(PATCH/'corrected_coverage_by_field.csv',index=False)
display(p_scores_df.round(4))
display(p_detail_df[p_detail_df.field.isin(p_focus)&p_detail_df.policy.isin(['evidence_first',p_policy])])
for inv in p_gold:
    f,ax=plt.subplots(figsize=(8,5))
    for _,r in p_scores_df[(p_scores_df.inventory==inv)&p_scores_df.policy.isin(['strict','qualified','revision','evidence_first',p_policy])].iterrows():
        if pd.isna(r.reference_coverage_lower) or pd.isna(r.joint_validity_lower): continue
        ax.scatter(100*r.reference_coverage_lower,100*r.joint_validity_lower,label=r.policy)
    ax.set(xlabel='Reference coverage lower bound (%)',ylabel='Joint validity lower bound (%)',title='Measured operating points: '+inv,xlim=(-3,103),ylim=(-3,103))
    if ax.get_legend_handles_labels()[0]: ax.legend(fontsize=8)
    ax.grid(alpha=.2);f.tight_layout();f.savefig(PATCH/f'frontier_{inv}.png',dpi=200);plt.show();plt.close(f)
# Human-review export excludes policy membership and AI judgments.
blind=[]
for key,row in sorted(p_pool.items()):
    p=ex_lookup.get(row['passage_id'],{})
    blind.append(dict(**row,evidence=p.get('text',''),excerpt_type=p.get('excerpt_type',''),url=p.get('url',''),semantic_support='',relevance='',uncertainty_preserved='',matched_fact_ids='',notes=''))
if not (PATCH/'human_review_BLIND.csv').exists(): pd.DataFrame(blind).sample(frac=1,random_state=EXT_SEED).to_csv(PATCH/'human_review_BLIND.csv',index=False)
p_write('review_key_PRIVATE.json',dict(p_outputs))
p_write('errors.json',PATCH_ERRORS)
pd.DataFrame(ex_call_log[p_log_start:]).to_csv(PATCH/'correction_call_costs.csv',index=False)
p_write('method_notes.json',dict(split=EXT_SPLIT,base=str(EXT_OUT),model=MODEL_ID,seed=EXT_SEED,independent_human_validation=False,coverage='passage-level proxy; frozen and rejudged inventories separate; bounds conditional on eligible inventory and jointly valid claims',challenge='eight fictional controls, not a real-world benchmark; oracle tests gate wiring; model tests detection',generation='field-focused goals/resources only; other evidence-first outputs preserved; same final per-field cap; candidate budget differs',test_status='post-test exploratory' if EXT_SPLIT=='test' else 'development pilot',original_outputs_preserved=True))
archive=shutil.make_archive(str(PATCH.parent.parent / ('ThreatProof_'+PATCH.name+'_PRIVATE')),'zip',root_dir=PATCH)
print('Private export:',archive,'| logged errors:',len(PATCH_ERRORS))
