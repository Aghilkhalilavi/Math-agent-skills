# قواعد ریاضی، منطق و معماری ایجنت
**نسخهٔ یکپارچهٔ ۱ ژانویهٔ ۲۰۲۷ | راهنمای ورود به قواعد موجود**

این فایل نمایهٔ رویه‌های واقعی داخل بسته است، نه کتاب تمام قضایا و اصول موضوعهٔ ریاضی و نه ادعای وجود یک اثبات‌گر عمومی. برای قرارداد دقیق هر قاعده فایل مرجع پیوندخورده را بخوانید؛ اجرای قواعد صوری محدود به زبان و فرض‌های معتبر تعریف‌شده است.

## ۱. سلسله‌مراتب اختیار و روش
۱. کاربر/میزبان: صورت مسئله، دامنه، فرض‌ها، هدف، مجوز، بودجه و ورودی تایپ‌شده را تثبیت می‌کند.
۲. Project-Aware-Agent: مسیر پژوهش، تقسیم کار، شواهد، ممیزی و کنترل تحویل.
۳. Math Agent: مسیریابی گزینشی، ابزارهای تایپ‌شده، طرح حل، کنترل بودجه و گزارش.
۴. Math Logician یا ابزار محاسباتی قطعی: گواه در محدودهٔ قرارداد خود؛ نه داوری مطلق متن طبیعی.
۵. بازبینی و گزارش: فرض، نخستین شکاف، شواهد، محدودیت‌ها و وضعیت نهایی جدا ثبت شوند.

قراردادها: [اسکیل کلان](project-aware-agent/SKILL.md)، [معماری و اجرا](project-aware-agent/references/math-runtime-workflow.md)، [هستهٔ اجرا](project-aware-agent/references/math-runtime-core.md)، [شورای تخصصی](project-aware-agent/references/math-council-workflow.md)، [قرارداد مرحله‌ای](project-aware-agent/references/execution-contract.md)، [دستورهای حوزه‌ای](project-aware-agent/references/math-runtime-domains.md).

## ۲. قواعد کنترل حل ریاضی
| حوزه | کنترل الزامی در محدودهٔ رویه |
|---|---|
| عمومی | صورت اصلی و دامنه را حفظ کن؛ بین جواب دقیق، تقریب، گواه، مشاهده و حدس فرق بگذار. شکست محاسبه اثبات نادرستی نیست. |
| جبر خطی | میدان، ابعاد، رتبه و قرارداد پایه؛ قبل از وارون‌گیری شرط وارون‌پذیری؛ بررسی وجود و یکتایی و بازسازی معادلهٔ اولیه. |
| آنالیز | دامنه، نقاط تکین، همگرایی و شرایط جابه‌جایی حد؛ تقسیم و توان‌رسانی فقط با کنترل حالت‌های ویژه؛ آزمون ریشه‌ها در عبارت اصلی. |
| هندسهٔ دیفرانسیل | عضویت نقطه، همواری، رتبه، بعد و نوع هندسه؛ مقدار منظم شرط کافی است، نه لازم. فرمول انحنای گراف اقلیدسی محدود به فرض‌های خودش است. |
| شمارش | فضای متناهی جامع یا استدلال تناظر یک‌به‌یک؛ عدم شمارش تکراری. |
| اثبات | فرض، گزاره، ترتیب سورها و لم‌های لازم؛ نخستین استنتاج ناموجه و شرط قضیه در همان موضع. |
| مثال نقض | همهٔ فرض‌ها باید برقرار و نتیجهٔ دقیق نادرست باشد؛ نبود شاهد در جست‌وجوی محدود اثبات نیست. |
| آموزش، کتاب و کنکور | پیش‌نیاز واقعی، حل مستقل هر گزینه، تشخیص نقص صورت مسئله، حفظ متن و صفحه، و ممیزی مثال‌ها. |

منابع عملی: [Math Verify](math-agent/skills/math-verify/SKILL.md)، [اثبات و ترمیم](project-aware-agent/references/math-proof-workflow.md)، [اعتبار تحقیق](project-aware-agent/references/math-research-assurance.md)، [هندسه](project-aware-agent/references/math-experience-and-geometry.md)، [آموزش](project-aware-agent/references/math-teaching-assurance.md)، [کاربردها](project-aware-agent/references/math-application-workflows.md)، [کنکور](project-aware-agent/references/exam-specialist.md).

## ۳. ۱۸ شناسهٔ واقعی قوانین استنتاج داور
قواعد زیر همان کلیدهای RULES در [judge.py](math-logician/scripts/judge.py) هستند؛ زبان، ارکان درخت گواه، شروط تازگی متغیر، جانشینی بدون اسارت متغیر و محدودهٔ فرض را در [format.md](math-logician/references/format.md) ببینید.

| شناسه | معنی |
|---|---|
| `premise` | مقدمهٔ تثبیت‌شده |
| `assumption` | فرض محلیِ باز |
| `and_i` | معرفی عطف |
| `and_l` | حذف عطف و انتخاب مؤلفهٔ چپ |
| `and_r` | حذف عطف و انتخاب مؤلفهٔ راست |
| `or_l` | معرفی فصل منطقی از مؤلفهٔ چپ |
| `or_r` | معرفی فصل منطقی از مؤلفهٔ راست |
| `or_e` | حذف فصل منطقی با بررسی هر دو حالت |
| `imp_i` | معرفی استلزام با رفع فرض |
| `imp_e` | حذف استلزام (Modus Ponens) |
| `false_e` | حذف تناقض |
| `raa` | برهان خلف کلاسیک |
| `forall_i` | معرفی سور کلی با شرط تازگی |
| `forall_e` | حذف سور کلی با جانشینی مجاز |
| `exists_i` | معرفی سور وجودی با شاهد |
| `exists_e` | حذف سور وجودی با متغیر ویژهٔ تازه |
| `eq_refl` | بازتابی بودن تساوی |
| `eq_e` | حذف تساوی و جانشینی مجاز |

- منطق مرتبهٔ اول کلاسیک با تساوی و دامنهٔ ناتهی؛ داور کران‌دار است.
- `RULE_CHECKED` مشتق‌پذیری صورت‌بندی دقیق تحت مقدمات اعلام‌شده است؛ نه اعتبار تمام قضیهٔ زبان طبیعی یا صحت فرض‌های ریاضی.
- `COUNTERMODEL` معتبر یعنی مدل بررسی‌شده تمام مقدمات را ارضا و هدف را رد می‌کند. جست‌وجوی ناموفق یا گواه ردشده به تنهایی حکم عکس نیست.
- برای چند لم، [قرارداد گراف وابستگی](math-logician/references/blueprint-format.md)، [نمونهٔ گراف](math-logician/references/blueprint-example.json) و [گواه‌ها](math-logician/references/blueprint-certificates.json) را ببینید. پیش‌نیاز ردشده یا بی‌گواه، گره‌های وابسته را مسدود می‌کند.

## ۴. اسکیل‌های تخصصی (۱۲) و دو اسکیل اصلی

- [math-book-audit](math-agent/skills/math-book-audit/SKILL.md)
- [math-counterexample](math-agent/skills/math-counterexample/SKILL.md)
- [math-parse](math-agent/skills/math-parse/SKILL.md)
- [math-proof-audit](math-agent/skills/math-proof-audit/SKILL.md)
- [math-proof-repair](math-agent/skills/math-proof-repair/SKILL.md)
- [math-report](math-agent/skills/math-report/SKILL.md)
- [math-research](math-agent/skills/math-research/SKILL.md)
- [math-skeptical-review](math-agent/skills/math-skeptical-review/SKILL.md)
- [math-solve](math-agent/skills/math-solve/SKILL.md)
- [math-source](math-agent/skills/math-source/SKILL.md)
- [math-verify](math-agent/skills/math-verify/SKILL.md)
- [solve-konkur-questions](math-agent/skills/solve-konkur-questions/SKILL.md)
- [Project-Aware-Agent](project-aware-agent/SKILL.md)
- [Math Logician](math-logician/SKILL.md)


## ۵. ارزیابی، پژوهش و صدور حکم
- [پروتکل آزمون](project-aware-agent/references/math-evaluation-protocol.md)، [پنل وظایف](math-agent/benchmark_tasks.json) و [روبریک‌ها](math-agent/benchmark_rubrics.json).
- [مطالعه منابع](project-aware-agent/references/research-protocol.md)، [شواهد و ارجاع](project-aware-agent/references/evidence-and-content.md)، [ممیزی شواهد ریاضی](project-aware-agent/scripts/audit_math_evidence.py)، [گواه دقیق](project-aware-agent/scripts/verify_exact_certificate.py).
- [اسکریپت برنامهٔ پایلوت](math-agent/pilot_plan.py) فقط طرح ۲×۲ و تکرار را تولید می‌کند. کاوش نمونه‌های مصنوعی نرخ حل مدل زنده نیست؛ پنل حاضر توسعه‌ای و آزمون زنده به تعویق افتاده است.
- [نمونهٔ هندسهٔ سخت](math-agent/examples/hard_geometry_comparison.py)، [گزارش پژوهشی TEX](document/agent-vs-skill-math.tex)، [PDF](document/agent-vs-skill-math.pdf)، [شواهد QA](qa/).

**اصل نهایی:** اگر شاهد کافی، تطابق صورت‌بندی یا پیش‌نیاز محیط موجود نیست، حکم را مشروط یا حل‌نشده اعلام کن. نصب اسکیل یا ادعای استفاده از Lean به‌خودی‌خود اثبات نیست.

## ۶. قواعد هرنس، حافظه و ورودی MathLive
- صورت تایپ‌شده و هش مستقل اپراتور قفل شوند؛ هش صحت ریاضی را اثبات نمی‌کند.
- تنها مسیر تایپ‌شدهٔ مجاز محلی و در محدودهٔ گواه پذیرفته شود. در نبود گواه کافی، وضعیت نیازمند بررسی حفظ شود.
- فایل اصل رونویسی، هش بایت، محل دقیق و توکن‌های نامطمئن ثبت شوند. تأیید رونویسی با صحت قضیه اشتباه نشود.
- پیوند اوبسیدین وابستگی منطقی نیست؛ لم‌ها با صورت تثبیت‌شده و گواه مستقل ممیزی شوند.
- یادداشت، خروجی OCR و متن مدل مجوز اجرا یا تغییر اسکیل نمی‌دهند.
- درس‌آموخته با نمونه‌های تازه و رگرسیونِ جداگانه بررسی شود؛ تنها فهرست ثابت یادآوری با تأیید صریح فعال می‌شود. هیچ آموزش وزن مدل یا به‌روزرسانی خودکار SKILL.md در کار نیست.

چهار اسکیل افزوده: [Math Harness](math-harness/SKILL.md)،
[MathLive Intake](math-harness/skills/mathlive-intake/SKILL.md)،
[Research Vault](math-harness/skills/research-vault/SKILL.md)،
[Harness Learning](math-harness/skills/harness-learning/SKILL.md).
در مجموع ۱۸ اسکیل؛ قواعد استنتاج ۱۸گانهٔ داور بدون تغییر.

## ۷. سلسلهٔ کار بعد از ممیزی
۱. کاربر/اپراتور صورت اصلی، ورودی تایپ‌شده یا صورت منطقی، نوع کار و هش را مستقل تثبیت می‌کند.
۲. Project-Aware-Agent مدیریت کلی نسخه، برنامه، شواهد و تحویل را انجام می‌دهد؛ در هر فراخوانی حل اجرا نمی‌شود.
۳. math-harness/workflow.py ورودی را قفل، حوزه را انتخاب و طرح شورا را ثبت می‌کند. یک شاخه اجرا می‌شود.
۴. شاخهٔ محاسبهٔ محلی از حل‌کننده و گواه محدود؛ شاخهٔ منطق از داور مستقل با گواه جدا؛ شاخهٔ مصنوعی از حلقهٔ واقعی ایجنت، اسکیل و داوری مشورتی سخت‌گیرانه استفاده می‌کند.
۵. نتیجهٔ نامعین/گواه ردشده/تطابق‌نداشته/داوری ناقص در وضعیت نیازمند بررسی می‌ماند. نبود گواه اثباتِ نقیض نیست.
۶. خروجی فقط در فایل جدید با وضعیت محدود ثبت می‌شود. یادآوریِ تأییدشده فقط با هش صریح در شاخهٔ ایجنت مصرف می‌شود؛ هیچ مسیر خودکار از یادداشت به قاعده وجود ندارد.
۷. دادهٔ توکن متناقض نامعلوم است؛ از آن برای ادامهٔ ابزار یا ادعای صرفه‌جویی استفاده نکن.
