"""Small deterministic composite router; procedures are loaded only from fixed local files."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import re, unicodedata

ROOT=Path(__file__).resolve().parent
REFERENCES=ROOT.parent/'project-aware-agent'/'references'
DOMAINS={
 'linear':('matrix','matrices','basis','bases','linear algebra','linear system','eigenvalue','eigenvalues','eigenvectors','vector space','rank','determinant','مقادیر ویژه','ماتریس','پایه','جبر خطی','دستگاه','فضای برداری','مقدار ویژه','رتبه','دترمینان'),
 'analysis':('integral','integrals','limit','limits','derivative','rational equation','equation','extremum','convergence','series','انتگرال','حد','مشتق','معادله','همگرایی','سری','اکسترمم'),
 'geometry':('manifold','manifolds','curvature','surface','metric','tangent','curve','geometry','منیفلد','خمینه','انحنا','متریک','مماس','سطح','هندسه','منحنی'),
 'proof':('prove','proof','counterexample','theorem','lemma','refute','formalize','lean','اثبات','برهان','نقض','قضیه','لم','مثال نقض','first order logic','propositional logic','quantifier','quantifiers','mathematical logic','logic judge','داور منطق ریاضی','منطق مرتبه اول','منطق مرتبهٔ اول','منطق گزاره','سور','سورها','منطق ریاضی','داوری منطقی'),
 'teaching':('teach','explain','student','tutor','lesson','beginner','توضیح','آموزش','دانشجو','درس','یادگیری','مبتدی'),
 'exam':('konkur','entrance exam','multiple choice','exam question','test question','کنکور','آزمون','تستی','گزینه','پاسخ نامه','پاسخنامه'),
 'book':('book audit','audit book','review book','page by page','صفحه به صفحه','ممیزی کتاب','بررسی کتاب','باگ گیری کتاب')}
BOOK_ARTIFACTS=('pdf','tex','latex','book','handout','کتاب','جزوه','پی دی اف','لاتک','لتکس')
FORMAT_INTENT=('return','format','write','output','بده','بنویس','خروجی','قالب')
NO_TEACH=('without explanation','no explanation','answer only','just the answer','بدون توضیح','فقط جواب','فقط پاسخ')
PROOF_INTENT=('آیا هر','آیا همه','every','if and only if','prove or refute','درست یا نادرست')
BOOK_ACTIONS=('audit','review','inspect','check','correct','fix','بررسی','ممیزی','بازبینی','باگ گیری','اصلاح')
SOURCE=('research','citation','source','reference','official key','paper','article','پژوهش','تحقیق','منبع','منابع','رفرنس','ارجاع','کلید رسمی','مقاله','سرچ')
# Priority tie-breaker is deterministic: substantive scopes before communication styles.
ORDER=('book','exam','geometry','linear','analysis','proof','teaching')
ROLE_FILES={'parse':'math-parse','solve':'math-solve','verify':'math-verify','research':'math-research','source':'math-source','report':'math-report','exam':'solve-konkur-questions','book':'math-book-audit'}
SUPPLEMENT_FILES={'proof-audit':'math-proof-audit','counterexample':'math-counterexample','proof-repair':'math-proof-repair'}
AUDIT_TERMS=('audit proof','review proof','check proof','proof verification','verify proof','invalid proof','proof error','بررسی اثبات','ممیزی اثبات','بازبینی اثبات','صحت اثبات','خطای اثبات','اثبات اشتباه')
REPAIR_TERMS=('repair proof','fix proof','incomplete proof','proof gap','ترمیم اثبات','اصلاح اثبات','اثبات ناقص','شکاف اثبات','ترمیم برهان','اصلاح برهان','برهان ناقص','شکاف برهان')
ARABIC_VOWEL_MARKS=re.compile(r'[\u064b-\u0652\u0670]')
REFUTE_TERMS=('counterexample','counterexamples','refute','disprove','false theorem','مثال نقض','رد گزاره','رد قضیه','نقض قضیه')
MAX_CONTEXT=12000
MAX_DOMAINS=3
def normalize(s):
    if not isinstance(s,str):raise ValueError('prompt must be text')
    normalized=unicodedata.normalize('NFKC',s).casefold()
    normalized=ARABIC_VOWEL_MARKS.sub('',normalized)
    return ' '.join(normalized.translate(str.maketrans({'ي':'ی','ك':'ک','\u200c':' ','\u200d':' ','\u0640':' ','-':' ','–':' '})).split())
def matches(p,term):
    t=normalize(term)
    suffix=r'(?:ها(?:ی|یم|یت|یش)?|های|شان|مان|تان|ش|ی)?' if re.search(r'[؀-ۿ]',t) else ''
    return bool(re.search(r'(?<!\w)'+re.escape(t)+suffix+r'(?!\w)',p))
@dataclass(frozen=True)
class Selection:
    primary:str
    domains:tuple[str,...]
    roles:tuple[str,...]
    matched:tuple[str,...]
    supplements:tuple[str,...]=()
    compact:bool=False
def select(prompt,domain='auto'):
    p=normalize(prompt)
    if domain not in ('auto','general',*DOMAINS):raise ValueError('unknown domain')
    scores={d:sum(matches(p,t) for t in words) for d,words in DOMAINS.items()}
    if '∀' in p or '∃' in p:scores['proof']+=1
    if domain=='auto' and re.fullmatch(r'\s*[+-]?\d{1,8}\s*[+*/×÷−-]\s*[+-]?\d{1,8}\s*[?؟]?\s*',unicodedata.normalize('NFKC',prompt)):
        return Selection('general',('general',),(),(),(),True)
    # Document format is not document review. Explicit book/PDF audit still routes.
    if any(matches(p,t) for t in BOOK_ARTIFACTS) and any(matches(p,t) for t in BOOK_ACTIONS):
        output_only=any(matches(p,t) for t in FORMAT_INTENT) and not any(matches(p,t) for t in ('book','handout','کتاب','جزوه','page','صفحه','pdf','پی دی اف'))
        if not output_only:scores['book']+=1
    if any(matches(p,t) for t in NO_TEACH):scores['teaching']=0
    ranked=sorted((d for d in ORDER if scores[d]),key=lambda d:(-scores[d],ORDER.index(d)))
    # Book and exam are workflow intents, not additional mathematical fields; preserve them even on ties.
    workflow=[d for d in ('book','exam') if scores[d]]
    academic=[d for d in ranked if d not in workflow]
    # Mathematical subject first; proof/teaching are supplementary intents.
    academic.sort(key=lambda d:(d in ('proof','teaching'),-scores[d],ORDER.index(d)))
    if domain!='auto':
        if domain in ('book','exam'):workflow=[domain]+[d for d in workflow if d!=domain]
        else:academic=[domain]+[d for d in academic if d!=domain]
    ordered=workflow+academic
    if not ordered:ordered=['general']
    # Workflow roles do not consume the mathematical domain cap.
    domains=tuple(workflow+academic[:MAX_DOMAINS]) if workflow or academic else ('general',)
    roles=['parse']
    if workflow or any(matches(p,t) for t in SOURCE) or domain in ('book','exam'):roles.append('research')
    if 'book' in ordered:roles.append('book')
    if 'exam' in ordered:roles.append('exam')
    roles.extend(['solve','verify'])
    if 'research' in roles:roles.append('source')
    roles.append('report')
    supplements=[]
    proof_intent=domain=='proof' or scores['proof'] or any(matches(p,t) for t in AUDIT_TERMS+REPAIR_TERMS+REFUTE_TERMS+PROOF_INTENT)
    if proof_intent:supplements.append('proof-audit')
    if any(matches(p,t) for t in REFUTE_TERMS):supplements.append('counterexample')
    if any(matches(p,t) for t in REPAIR_TERMS):supplements.append('proof-repair')
    return Selection(domains[0],domains,tuple(roles),tuple(ranked),tuple(supplements))
def read_role(role):
    path=ROOT/'skills'/(ROLE_FILES | SUPPLEMENT_FILES)[role]/'SKILL.md'
    raw=path.read_text(encoding='utf-8')
    parts=raw.split('---',2)
    if len(parts)!=3 or parts[0].strip():raise ValueError('invalid skill frontmatter')
    return parts[2].strip()
def render(selection,lesson_text=()):
    if selection.compact and not lesson_text:return 'For this simple arithmetic request, calculate exactly, check the operation, and give the requested concise answer. If ambiguous, ask for clarification. No proof or tool certification is implied.'
    core=(REFERENCES/'math-runtime-core.md').read_text(encoding='utf-8').strip()
    raw=(REFERENCES/'math-runtime-domains.md').read_text(encoding='utf-8')
    parts={}
    for block in raw.split('\n## ')[1:]:
        head,_,body=block.partition('\n');parts[head.strip()]=body.strip()
    if any(d not in parts for d in selection.domains):raise ValueError('missing domain resource')
    out=[core, '## Selected domain procedures']
    out.extend(f'### {d}\n{parts[d]}' for d in selection.domains)
    out.append('## Ordered role procedures (source review follows independent solution)')
    # These are data from fixed packaged files, not paths or text produced by the model.
    out.extend(f'### {role}\n{read_role(role)}' for role in selection.roles)
    if selection.supplements:
        out.append('## Targeted proof procedures')
        out.extend(f'### {role}\n{read_role(role)}' for role in selection.supplements)
    if lesson_text:out+=['## Explicitly approved scoped reminders',*lesson_text]
    result='\n\n'.join(out)
    if len(result)>MAX_CONTEXT:raise ValueError('selected context exceeds bounded character limit')
    return result

def main(argv=None):
    import argparse,json
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('question');p.add_argument('--domain',choices=['auto','general',*DOMAINS],default='auto');a=p.parse_args(argv)
    s=select(a.question,a.domain)
    print(json.dumps({'primary':s.primary,'domains':s.domains,'roles':s.roles,'matched':s.matched,'supplemental_skills':s.supplements,'skill_characters':len(render(s)),'scope':'Local routing preview only; no model, token count, or tool execution'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
