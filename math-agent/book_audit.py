#!/usr/bin/env python3
"""Read-only input inventory and strict declared-coverage gate; not an OCR or proof grader."""
from __future__ import annotations
import argparse, hashlib, json, stat, sys
from pathlib import Path
from providers import strict_json
VERSION='3.1.0'
MAX_PAGES=500
MAX_BYTES=100_000_000
MAX_PIXELS=8_000_000
MAX_TOTAL_PIXELS=200_000_000
STATUS={'PASS','PARTIAL','NOT_RUN','BLOCKED'}
VERDICTS={'CORRECT','INCORRECT','UNRESOLVED'}
KEYS={'MATCH','MISMATCH','UNAVAILABLE','NOT_CHECKED'}
def regular(p,maximum=MAX_BYTES):
    if p.is_symlink() or not stat.S_ISREG(p.stat().st_mode) or not 0<p.stat().st_size<=maximum:raise ValueError('bounded nonempty regular file required')
    return p
def sha(p):
    regular(p)
    h=hashlib.sha256()
    with p.open('rb') as f:
        for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
    return h.hexdigest()
def json_read(p):
    regular(p,16_000_000);return strict_json(p.read_text(encoding='utf-8'),16_000_000)
def write_new(p,obj):
    with p.open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def inventory(pdf,tex,out):
    import fitz
    source_pdf=sha(pdf); source_tex=sha(tex)
    # No TeX execution or external includes; the supplied entry file alone is hashed.
    with fitz.open(pdf) as doc:
        if not doc.is_pdf or doc.needs_pass or not 1<=len(doc)<=MAX_PAGES:raise ValueError('PDF page/encryption limit')
        total=0
        for p in doc:
            w,h=int(p.rect.width*1.5+2),int(p.rect.height*1.5+2)
            if w<=0 or h<=0 or w*h>MAX_PIXELS:raise ValueError('page pixel limit')
            total+=w*h
        if total>MAX_TOTAL_PIXELS:raise ValueError('total pixel limit; split into explicit separate review volumes')
        out.mkdir(mode=0o700)
        pages=[]
        for i,p in enumerate(doc,1):
            img=out/f'page-{i:04d}.png';txt=out/f'page-{i:04d}.txt'
            p.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(img)
            extracted=p.get_text()
            txt.write_text(extracted,encoding='utf-8')
            pages.append({'page':i,'image':img.name,'image_sha256':sha(img),'text':txt.name,'text_sha256':hashlib.sha256(txt.read_bytes()).hexdigest(),'text_chars':len(extracted),'review':'NOT_RUN'})
    if sha(pdf)!=source_pdf or sha(tex)!=source_tex:raise ValueError('input changed during inventory')
    manifest={'version':VERSION,'pdf_sha256':source_pdf,'tex_sha256':source_tex,'page_count':len(pages),'pages':pages,'status':'INVENTORIED_NOT_REVIEWED','scope':'All supplied PDF pages rendered; extracted text may be empty or inaccurate. TeX entry file only; no include resolution, OCR, mathematical or visual review.'}
    write_new(out/'manifest.json',manifest)
    # Blank tracker, no synthesized question counts or mathematical claims.
    stub={'version':VERSION,'pdf_sha256':source_pdf,'tex_sha256':source_tex,'review_mode':'SEQUENTIAL_SELF_REVIEW','pages':[{'page':i,'visual':'NOT_RUN','math':'NOT_RUN','question_inventory':'NOT_RUN','question_ids':[],'claim_ids':[],'note':''} for i in range(1,len(pages)+1)],'question_option_index':{},'questions':[],'claims':[]}
    write_new(out/'review-template.json',stub)
    return {'status':manifest['status'],'pages':len(pages),'manifest':str(out/'manifest.json')}
def bounded_text(x):return isinstance(x,str) and 1<=len(x.strip())<=100_000
def check_manifest(m,folder,pdf,tex):
    if not isinstance(m,dict) or m.get('version')!=VERSION or m.get('status')!='INVENTORIED_NOT_REVIEWED' or m.get('pdf_sha256')!=sha(pdf) or m.get('tex_sha256')!=sha(tex):raise ValueError('input or manifest identity mismatch')
    import fitz
    with fitz.open(pdf) as doc:
        if not doc.is_pdf or doc.needs_pass or len(doc)!=m.get('page_count'):raise ValueError('PDF page count mismatch')
    rows=m.get('pages')
    if not isinstance(rows,list) or len(rows)!=m['page_count'] or not 1<=len(rows)<=MAX_PAGES:raise ValueError('incomplete manifest')
    for n,r in enumerate(rows,1):
        if not isinstance(r,dict) or r.get('page')!=n or r.get('image')!=f'page-{n:04d}.png' or r.get('text')!=f'page-{n:04d}.txt':raise ValueError('manifest page order or safe file name mismatch')
        img=folder/r['image'];txt=folder/r['text']
        if sha(img)!=r.get('image_sha256') or txt.is_symlink() or not stat.S_ISREG(txt.stat().st_mode) or txt.stat().st_size>MAX_BYTES or hashlib.sha256(txt.read_bytes()).hexdigest()!=r.get('text_sha256'):raise ValueError('render or extracted text changed')
def validate_coverage(pdf,tex,manifest_path,review_path):
    m=json_read(manifest_path);r=json_read(review_path);check_manifest(m,manifest_path.parent,pdf,tex)
    if not isinstance(r,dict) or set(r)!={'version','pdf_sha256','tex_sha256','review_mode','pages','question_option_index','questions','claims'} or r.get('version')!=VERSION or r.get('review_mode') not in ('SEQUENTIAL_SELF_REVIEW','SEPARATE_AGENT','EXTERNAL_REVIEWER') or any(r.get(k)!=m[k] for k in ('pdf_sha256','tex_sha256')):raise ValueError('review identity/shape mismatch')
    errors=[];notes=[];page_ids={};page_claims={};q_ids={};claim_ids={};verified_claims=0;verified_pages=0;verified_questions=0;option_count=0;reviewed_options=0
    pages=r['pages'];questions=r['questions']
    if not isinstance(pages,list) or len(pages)>MAX_PAGES or not isinstance(questions,list) or len(questions)>10000:raise ValueError('invalid review bounds')
    for p in pages:
        if not isinstance(p,dict) or set(p)!={'page','visual','math','question_inventory','question_ids','claim_ids','note'} or type(p['page']) is not int or p['page'] in page_ids or not 1<=p['page']<=m['page_count']:raise ValueError('invalid/duplicate review page')
        ids=p['question_ids']
        if not isinstance(ids,list) or len(ids)>10000 or any(not bounded_text(i) or len(i)>128 for i in ids) or len(ids)!=len(set(ids)):raise ValueError('invalid page question index')
        if any(p[k] not in STATUS for k in ('visual','math','question_inventory')):raise ValueError('invalid page status')
        claim_list=p['claim_ids']
        if not isinstance(claim_list,list) or len(claim_list)>10000 or any(not bounded_text(i) or len(i)>128 for i in claim_list) or len(claim_list)!=len(set(claim_list)):raise ValueError('invalid page claim index')
        page_claims[p['page']]=set(claim_list)
        page_ids[p['page']]=set(ids)
        if not ids and not claim_list and not (isinstance(p['note'],str) and p['note'].startswith('NO_MATH_CONTENT:') and len(p['note'].split(':',1)[1].strip())>=12):
            errors.append(f"page {p['page']}: empty inventory requires explicit NO_MATH_CONTENT rationale")
        elif all(p[k]=='PASS' for k in ('visual','math','question_inventory')) and bounded_text(p['note']):verified_pages+=1
        else:errors.append(f"page {p['page']}: review or evidence incomplete")
    if set(page_ids)!=set(range(1,m['page_count']+1)):errors.append('missing review pages')
    index=r['question_option_index']
    if not isinstance(index,dict) or len(index)>10000:raise ValueError('invalid independently declared option inventory')
    for k,v in index.items():
        if not bounded_text(k) or not isinstance(v,list) or not 1<=len(v)<=20 or any(not bounded_text(i) for i in v) or len(v)!=len(set(v)):raise ValueError('invalid option inventory')
    for q in questions:
        if not isinstance(q,dict) or set(q)!={'id','pages','statement','solution','options','official_key','defect','disposition'} or not bounded_text(q['id']) or len(q['id'])>128 or q['id'] in q_ids:raise ValueError('invalid/duplicate question identity')
        pp=q['pages']
        if not isinstance(pp,list) or not pp or any(type(i) is not int or not 1<=i<=m['page_count'] for i in pp) or len(pp)!=len(set(pp)):raise ValueError('invalid question page mapping')
        q_ids[q['id']]=set(pp);ok=True
        if not bounded_text(q['statement']) or not bounded_text(q['solution']):ok=False
        opts=q['options']
        if not isinstance(opts,list) or len(opts)>20:raise ValueError('option limit')
        seen=set();correct=[];unresolved=False
        if not opts:ok=False # this is a multiple-choice coverage gate
        for o in opts:
            if not isinstance(o,dict) or set(o)!={'id','text','verdict','reason'} or not bounded_text(o['id']) or o['id'] in seen or o['verdict'] not in VERDICTS:raise ValueError('invalid option record')
            seen.add(o['id']);option_count+=1
            if o['verdict']=='CORRECT':correct.append(o['id'])
            if o['verdict']=='UNRESOLVED' or not bounded_text(o['text']) or not bounded_text(o['reason']):ok=False;unresolved=True
            else:reviewed_options+=1
        if q['id'] not in index or seen!=set(index[q['id']]):ok=False
        key=q['official_key']
        if not isinstance(key,dict) or set(key)!={'status','options','locator'} or key['status'] not in KEYS or not isinstance(key['options'],list) or any(not isinstance(i,str) or i not in seen for i in key['options']) or len(set(key['options']))!=len(key['options']):raise ValueError('invalid official key record')
        if key['status'] in ('MATCH','MISMATCH'):
            if not bounded_text(key['locator']) or (set(key['options'])==set(correct)) != (key['status']=='MATCH'):ok=False
        else:
            if key['options']:ok=False
            if key['status']=='NOT_CHECKED' or not bounded_text(key['locator']):ok=False
            else:notes.append(f"question {q['id']}: official key unavailable, not authenticated")
        defect=q['defect'];disp=q['disposition']
        if defect not in ('NONE','TYPO','MISSING_ASSUMPTION','AMBIGUOUS','MULTIPLE_CORRECT','NO_CORRECT','SOURCE_CONFLICT') or not bounded_text(disp):ok=False
        if not unresolved and ((len(correct)!=1 and defect=='NONE') or (defect=='MULTIPLE_CORRECT' and len(correct)<2) or (defect=='NO_CORRECT' and correct)):ok=False
        if ok:verified_questions+=1
        else:errors.append(f"question {q['id']}: solution, options, key or defect evidence incomplete")
    expected={i:{p for p,ids in page_ids.items() if i in ids} for i in set().union(*page_ids.values())} if page_ids else {}
    if q_ids!=expected or set(index)!=set(q_ids):errors.append('declared page question index, option index and question records disagree')
    claims=r['claims']
    if not isinstance(claims,list) or len(claims)>10000:raise ValueError('invalid claim list')
    for c in claims:
        if not isinstance(c,dict) or set(c)!={'id','pages','kind','statement','status','evidence'} or not bounded_text(c['id']) or len(c['id'])>128 or c['id'] in claim_ids:raise ValueError('invalid claim identity')
        pp=c['pages']
        if not isinstance(pp,list) or not pp or any(type(i) is not int or not 1<=i<=m['page_count'] for i in pp) or len(set(pp))!=len(pp):raise ValueError('invalid claim page mapping')
        claim_ids[c['id']]=set(pp)
        if c['kind'] not in ('definition','theorem','lemma','proof','formula','example','other') or c['status']!='PASS' or not bounded_text(c['statement']) or not bounded_text(c['evidence']):errors.append(f"claim {c['id']}: evidence incomplete")
        else:verified_claims+=1
    expected_claims={i:{p for p,ids in page_claims.items() if i in ids} for i in set().union(*page_claims.values())} if page_claims else {}
    if claim_ids!=expected_claims:errors.append('declared page claim index and claim records disagree')
    return {'status':'DECLARED_COVERAGE_COMPLETE' if not errors else 'INCOMPLETE','page_count':m['page_count'],'pages_with_declared_review':verified_pages,'declared_questions':len(questions),'questions_with_complete_declared_records':verified_questions,'declared_claims':len(claims),'claims_with_declared_evidence':verified_claims,'declared_options':option_count,'options_with_declared_reason':reviewed_options,'blockers':errors,'limitations':notes,'scope':'Structural consistency only. Human coverage declarations, actual math, source authenticity, semantic question/claim counts and final corrected PDF are not verified by this command.'}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='operation',required=True)
    for name in ('inventory','review'):
        q=sub.add_parser(name);q.add_argument('--pdf',type=Path,required=True);q.add_argument('--tex',type=Path,required=True)
        if name=='inventory':q.add_argument('--output-dir',type=Path,required=True)
        else:q.add_argument('--manifest',type=Path,required=True);q.add_argument('--records',type=Path,required=True);q.add_argument('--output',type=Path)
    a=p.parse_args(argv)
    try:
        if a.operation=='inventory':r=inventory(a.pdf,a.tex,a.output_dir)
        else:
            r=validate_coverage(a.pdf,a.tex,a.manifest,a.records)
            if a.output:write_new(a.output,r)
        print(json.dumps(r,ensure_ascii=False,indent=2));return 3 if r['status']=='INCOMPLETE' else 0
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,RecursionError) as e:print(json.dumps({'status':'NOT_COMPLETED','reason':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
