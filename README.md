# Math Agent Skill Council — Noto و Harness 1.1.0
**تهیه‌کننده: عقیل خلیلاوی**

پروژه‌ای برای حل مسئله‌های ریاضی با ورودی ساختاریافته، انتخاب اسکیل و بررسی مستقل گواه. Harness یک اجرای آفلاین را از تثبیت ورودی تا ثبت وضعیت گواه هماهنگ می‌کند.

| اگر می‌خواهید… | از اینجا شروع کنید |
|---|---|
| یک مسئلهٔ ریاضی حل کنید | [راهنمای Math Agent](math-agent/README.md) و [اسکیل محاسبهٔ نمادین](math-agent/skills/math-sympy/SKILL.md) |
| گواه، مدل نقض یا زنجیرهٔ لم‌ها را بررسی کنید | [Math Logician](math-logician/SKILL.md) و [قواعد ریاضی](MATH-RULES.md) |
| برهان را در Lean بسازید یا ترمیم کنید | [Lean Proof رسمی](math-agent/skills/lean-proof/SKILL.md) و [نمونهٔ سه‌لمی](math-agent/examples/NotoBlueprint.lean) |
| اجرای آفلاین را با ورودی تثبیت‌شده ثبت کنید | [راهنمای Harness](math-harness/README.md) و [اسکیل Harness](math-harness/SKILL.md) |
| یک پروژهٔ پژوهشی یا آموزشی را مدیریت کنید | [Project-Aware-Agent](project-aware-agent/SKILL.md) |

## شروع سریع

با Python 3.10 یا جدیدتر، از ریشهٔ مخزن محیط مجزا بسازید و وابستگی‌ها را نصب کنید:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r math-agent/requirements.txt -r project-aware-agent/requirements-core.txt
```

در PowerShell برای فعال‌سازی محیط، `.\.venv\Scripts\Activate.ps1` را اجرا کنید. پس از نصب، این نمونه‌ها آفلاین اجرا می‌شوند:

```bash
python -X utf8 math-agent/math_agent.py math-agent/examples/13-graph-curvature.json
python -X utf8 math-agent/agent_runtime.py council-plan "برهان سه‌لمی را بررسی کن"
python -X utf8 math-agent/agent_runtime.py logic --task math-logician/references/example.json --certificate math-logician/references/example-proof.json --expected-task-sha256 fc881fc08405b20b2f0811c49aca0866aa8aafe51eff71204abc05edc8f5e8ab
```

| خروجی | معنی |
|---|---|
| `VERIFIED` و `CERTIFICATE_VALID` | محاسبهٔ انحنای نمونه مقدار `-4` دارد و گواه برای ورودی تایپ‌شده معتبر است. |
| `PLAN_ONLY` | حوزه، اسکیل‌ها و نقش‌های پیشنهادی شورا نمایش داده شدند. |
| `RULE_CHECKED` | داور گام‌های گواه را تحت مقدمات ثبت‌شده پذیرفت. |
| `INVALID_INPUT` | فایل، آرگومان یا هش ورودی نامعتبر است. جزئیات را در `finding` بخوانید. |

## یک اجرای کامل با Harness

از ریشهٔ مخزن، نمونهٔ تغییر پایه را با هش ثابتِ ورودی همراه بسته اجرا کنید:

```bash
python -X utf8 math-harness/workflow.py math-harness/examples/workflow-typed.json --expected-sha256 c4d346ddbba36aa88423a9f079cc0a78a93389faecc7d03377ce18879767665c
```

خروجی مورد انتظار `TYPED_CERTIFICATE_ONLY` و مختصات `[1, 2]` است.
برای ورودی خودتان، ابتدا صورت و دادهٔ تایپ‌شده را بررسی و هش را مستقل ثبت کنید.
برای شاخهٔ منطق یا اجرای ایجنت با پاسخ‌های شبیه‌سازی‌شده از
[نمونه‌های سه شاخه](math-harness/README.md) استفاده کنید. الگوهای
[Vault](math-harness/vault/README.md) برای ثبت شواهد‌اند و
[راهنمای MathLive](math-harness/skills/mathlive-intake/SKILL.md) نحوهٔ بررسی رونویسی را توضیح می‌دهد.

## اسکیل‌های اختیاری برای Lean و حل نمادین

- [Lean Proof رسمی](math-agent/skills/lean-proof/SKILL.md) را هنگام ساخت یا ترمیم برهان Lean بخوانید. این نسخه از [مخزن Lean](https://github.com/leanprover/skills/tree/7d3da0282e7b724b07620e45cf212f2e05e19334/skills/lean-proof) با [مجوز Apache-2.0](math-agent/skills/lean-proof/LICENSE) در بسته قرار دارد. برای تحویل، نمونه را با فرمان Lean پایین صفحه بررسی کنید و گزارش وابستگی به اصول موضوعه را بخوانید.
- [Math SymPy](math-agent/skills/math-sympy/SKILL.md) رویهٔ کوتاه Noto برای ثبت فرض‌ها، حل دقیق و کنترل مستقل است. از ریشهٔ مخزن، `python -X utf8 math-agent/math_agent.py math-agent/examples/11-linear-system.json` دستگاه نمونه را اجرا می‌کند. برای انتگرال، ورودی را به `math-agent/examples/10-integral.json` تغییر دهید و وضعیت گواه را در JSON بررسی کنید.

میزبان این دو رویه را برای درخواست مرتبط به‌صورت صریح بارگذاری می‌کند.

## اجرای آزمون‌ها

از ریشهٔ مخزن در Bash یا WSL:

```bash
(cd math-agent && python -X utf8 -m unittest discover -s tests -q)
(cd math-logician && python -X utf8 -m unittest discover -s scripts -q)
(cd math-harness && python -X utf8 -m unittest discover -s tests -q)
(cd project-aware-agent && python -X utf8 -m unittest discover -s tests -q)
```

نتایج نسخهٔ Harness و آزمون‌های حدود اعتبار را در [گزارش ممیزی](qa/hierarchy-audit.md) ببینید. آزمون گواه هر چهار رابط مدل با پاسخ شبیه‌سازی‌شده اجرا می‌شود. آزمون‌های اختیاری به ابزارهای محیط وابسته‌اند.

گزینهٔ `--require-binding` در حالت ایجنت، پاسخ تایپ‌شدهٔ ناسازگار یا بدون گواه را متوقف می‌کند؛ تطابق گواه، اثبات صحت متن یا تطابق صورت مسئله نیست. برای فراخوانی مدل زنده نیاز به تنظیم مدل، اتصال و اجازهٔ هزینه است. مقایسهٔ هندسه از تزریق خطای کنترل‌شده استفاده می‌کند، نه خروجی واقعی چهار مدل. توکن و هزینهٔ واقعی، نرخ صحت مدل و Lean عمومی سنجیده نشده‌اند.

گزارش تاریخی خط‌به‌خط نسخهٔ قبلی سند در `qa/document-audit.md` و کنترل نمادین هفت مثال در `qa/document-math-check.json` است. مثال تزریق خطای هندسه شامل کنترل مثبت و گواه درست برای نقطهٔ اشتباه نیز هست؛ هر دو حالت ایجنت در کنترل دوم پاسخ را «تأییدنشده» می‌گذارند.

## داور مستقل منطق ریاضی

پوشهٔ math-logician/ شامل اسکیل، داور قطعی Python، ۱۸ شناسهٔ قاعده،
بررسی مدل متناهی، نمونه و آزمون است. دستورهای زیر از math-agent/ اجرا می‌شوند؛
تثبیت task.json با کاربر/میزبان است. مدل مجاز به کنترل یا تغییر آن نیست.

    python agent_runtime.py logic --task ../math-logician/references/example.json --certificate ../math-logician/references/example-proof.json
    python agent_runtime.py logic --task ../math-logician/references/quantifier-task.json --countermodel ../math-logician/references/quantifier-model.json
    python agent_runtime.py logic --task ../math-logician/references/quantifier-task.json --search-domain 2

کد خروج ۲ هم می‌تواند مثال نقض و هم نتیجهٔ نامعین باشد؛ JSON را بخوانید.
قواعد/شاهد فقط صورت‌بندی دقیق و فرض‌های اعلام‌شده را می‌سنجند. نبود مدل
نقض، اثبات نیست. این مسیر از رابط‌های مدل و ابزارهای محاسباتی جدا است؛
منطق در PDF مستند شده و گزارش‌های QA جزئیات اجراهای پیشین را نگه می‌دارند.


## اولویت اختیار و دروازهٔ تحویل

کاربر/میزبان (هدف، فرض‌ها، بودجه، صورت تایپ‌شده) ← اسکیل کلان مدیریت پروژه ←
اجرای Math Agent و رویه‌های منتخب ← شاهد محاسباتی یا داور منطقی مستقل ← کنترل تحویل ← گزارش.
--trusted-job FILE دادهٔ تایپ‌شدهٔ از پیش تثبیت‌شده را قفل می‌کند؛
--require-proof-review نقد کامل را شرط تحویل می‌کند. حتی بدون حالت سخت‌گیرانه،
یافتن ایراد مؤثر و نبود بازبینی روشنِ همان پاسخ، تحویل را متوقف می‌کند.
logic --expected-task-sha256 DIGEST قفل مستقل صورت‌بندی منطقی است.
همهٔ این کنترل‌ها محدود به ورودی کدگذاری‌شده‌اند. گزارش پژوهش و سازندگان مشابه:
qa/similar-projects.md؛ شواهد آزمون‌های تازه: qa/hierarchy-checks.json.


## طرح برهان چندلمی

مسئلهٔ پیچیده را پیش از حل به گزاره‌های وابسته تقسیم کنید؛ میزبان هش طرح
و فرض‌های سراسری را مستقل تثبیت می‌کند. داور هر لم را با گواه صوری خود
بررسی می‌کند. لم ردشده یا بی‌گواه، همهٔ گره‌های وابسته را مسدود می‌کند.
نمونهٔ سه‌لمی واقعی، شرح ورودی و دستور اجرا در math-logician/references/
و نتیجهٔ آزمون در qa/blueprint-results.json است. این مسیر آفلاین از حل‌کننده
جداست و صحت فرض‌ها یا صورت‌بندی متن طبیعی را تضمین نمی‌کند.

### اجرای نمونهٔ سه‌لمی در Lean

فایل [NotoBlueprint.lean](math-agent/examples/NotoBlueprint.lean) همان
فرض‌ها و وابستگی‌های نمونهٔ JSON را پیاده می‌کند. لم نخست `Q a` را به دست
می‌آورد، لم دوم از آن `R a` را نتیجه می‌گیرد و لم سوم `Q a ∧ R a` را می‌سازد.
از ریشهٔ بسته، با Lean 4 در دسترس، اجرا کنید:

```bash
lean -DwarningAsError=true math-agent/examples/NotoBlueprint.lean
```

در WSL با Lean 4.19.0 این فرمان با کد خروج صفر اجرا شد.
`#print axioms` برای `L1`، `L2`، `L3` و قضیهٔ نهایی `blueprint`
پیام `does not depend on any axioms` را چاپ کرد. قضیهٔ نهایی
هر سه فرض نمونه را به‌صورت آرگومان صریح می‌گیرد. داور JSON نیز با هش
تثبیت‌شدهٔ طرح، نتیجهٔ `BLUEPRINT_RULE_CHECKED` را برای هر سه لم ثبت کرد.

برای بررسی همین فایل از رابط JSON، پس از ساخت [Lean REPL](https://github.com/leanprover-community/repl/tree/v4.19.0)
هم‌نسخه با Lean، دستور زیر را از پوشهٔ مخزن REPL اجرا کنید:

```bash
lake env python3 /path/to/Noto/math-agent/examples/check_noto_blueprint_repl.py --repl .lake/build/bin/repl
```

نسخهٔ 4.19.0 در WSL وضعیت `LEAN_REPL_CHECKED` و فهرست چهار گزارهٔ
بدون وابستگی به اصول موضوعه را برگرداند.


## شورای تخصصی ریاضی

هفت مسئولیت مکمل (نه هفت فراخوانی همیشگی): مهندس پرامپت، معمار ایجنت،
معمار اسکیل، ریاضی‌دان پژوهشگر، منطق‌دان، اعتبارسنج صوری و داور شکاک.
از math-agent/ دستور council-plan برای پیش‌نمایش آفلاین، و --council
برای سیاست اجرایی اختیاری استفاده می‌شود. انتخاب جداگانهٔ بازبین با هر دو
گزینهٔ --reviewer-provider و --reviewer-model ممکن است؛ با اجازهٔ هزینه و
افشای داده به مدل انتخابی. بودجه برای همهٔ مراحل مشترک است.
داوری صوری با مسیر جداگانهٔ logic و blueprint در اختیار میزبان باقی می‌ماند.
نتایج آزمایش مصنوعی و طرح در qa/council-results.json و qa/council-design.md.

### مرز ماژول‌ها

| ماژول | نقش اختصاصی |
|---|---|
| Math Agent / benchmark.py | اجرای کنترل‌شدهٔ مدل و ابزار؛ ثبت کوشش‌ها و داوری دقیق خروجی، فقط با اجازهٔ صریح برای اجرای زنده |
| Math Agent / proof_review.py | نقد مدل و اصلاح محدود؛ اعتبارسنجی قالب و محتوا، نه هستهٔ اثبات |
| Math Harness | تثبیت ورودی، انتخاب شاخهٔ آفلاین و ثبت وضعیت گواه |
| Math Logician | داوری قطعی گواهِ کدگذاری‌شده و مدل متناهی، مستقل از مسیر تولید پاسخ |
| Project-Aware-Agent / audit_math_evidence.py | ممیزی ساختاری قرارداد شواهد، وابستگی و شناسه‌ها در دفتر پروژه؛ نه داوری متن برهان |
| Project-Aware-Agent / evaluate_paired_runs.py | تجمیع نتایج زوجی از پیش ثبت‌شده، نه اجرا یا احراز اصالت داده |
| Math Agent / math-evaluation.py | حساب‌ها و کنترل‌های نمادین توسعه؛ نه مقایسهٔ مدل زنده |

این تفکیک به‌معنای صحت بی‌نقص ریاضی، امنیت مطلق یا اثربخشی تجربی نیست. سرور MCP محلی پوشش باریک ابزار محاسباتی تایپ‌شده است؛ نه اتصال Lean عمومی. قالب آموزشی یک دارایی اختیاری است؛ فقط برای همان کار بارگیری شود، ولی برای قابلیت بازتولید در بسته می‌ماند.

### بنچمارک

`python benchmark.py --plan` صرفاً برنامهٔ توسعهٔ ۱۲۸ سلولی را نشان می‌دهد. `pilot_plan.py` برای برنامهٔ مستقل چهار وظیفه × چهار وضعیت × دو تکرار طراحی شده و فقط برنامه تولید می‌کند. مسائل/روبریک مستقل هنوز باید توسط ارزیاب تهیه شوند. اجرا و درجه‌بندی پایلوت و اتصال زنده خارج از این انتشار است.

## سند و شواهد انتشار

- [PDF نسخهٔ Noto](document/agent-vs-skill-math.pdf) ۳۱ صفحه و ۱۰۷ منبع دارد. برای ساخت یا صدور بستهٔ مستقل همراه قلم‌ها، [راهنمای XeLaTeX](document/BUILD.txt) را ببینید.
- [ممیزی Harness 1.1.0](qa/hierarchy-audit.md)، [منابع معماری Harness](math-harness/SOURCES.md) و [هش فایل‌ها](SHA256SUMS) جزئیات بازتولید را می‌دهند.
- [راهنمای میزبان](AGENTS.md) مسیر انتخاب اسکیل را مشخص می‌کند. [QA نسخهٔ پایهٔ Noto](qa/integrated-release-2027-01-01.md) سابقهٔ نسخهٔ ۲۷ صفحه‌ای را نگه می‌دارد.
