# Mathbook 2.5.0 — آنالیز حقیقی، قالب فارسی ماژولار

## اجرای مستقیم
در همان پوشه‌ای که `main.tex` و `fonts/` قرار دارند اجرا کنید:
```bash
bash scripts/build.sh full digital oneside
bash scripts/build.sh practice mono twoside
bash scripts/build.sh answers digital oneside
bash scripts/build.sh review digital oneside
bash scripts/build.sh bank digital oneside
bash scripts/build.sh full ink oneside
```
یا برای TEX مستقل (در کنار `fonts/`)، ابتدا فایل را از سورس ماژولار تولید کنید:
```bash
python scripts/flatten.py Mathbook-2.5.0.tex
xelatex -no-shell-escape -halt-on-error Mathbook-2.5.0.tex
xelatex -no-shell-escape -halt-on-error Mathbook-2.5.0.tex
xelatex -no-shell-escape -halt-on-error Mathbook-2.5.0.tex
```
پیش‌نیاز: XeLaTeX و بسته‌های fontspec، babel (یا XePersian)، amsmath، tcolorbox، TikZ، PGFPlots، hyperref، needspace و بسته‌های جدول. چهار وزن اصلی XB Niloofar به‌همراه مجوز OFL در fonts/ قرار دارند. فایل مستقل را یا همراه پوشه fonts استفاده کنید یا چهار وزن فونت را نصب کنید. هیچ قلم فارسی دیگری خودکار جایگزین نمی‌شود. رشتهٔ فونت و شناسهٔ قالب در لاگ ثبت می‌شوند؛ `pdffonts` باید خانوادهٔ XBNiloofar و XBNiloofar-Bold تعبیه‌شده را نشان دهد.

## تغییر محتوا و طراحی
- config/settings.tex: حالت‌های full، practice، bank، answers، tips، review، formula؛ و digital، ink، mono، oneside/twoside.
- config/fonts.tex: مسیر و سیاست قلم؛ config/colors.tex: شش رنگ معنایی؛ config/metadata.tex: عنوان و مشخصات کتاب.
- ثبت سؤال با `RegisterQuestion` و حل با `RegisterSolution`؛ شناسه‌ها یکتا و باید جفت باشند. بلوک‌های پاسخ در نسخهٔ تمرین/بانک رندر نمی‌شوند؛ حالت answers صورت و پاسخ را دارد تا پیوند برگشت معتبر باشد.
- نمونه فهرست با `ContentsEntry{label}{عنوان}` تولید می‌شود: شماره صفحه خودکار و کلیک‌پذیر است. هر بخش جدید را با برچسب یکتا ثبت و یک ورودی فهرست اضافه کنید؛ نشانک‌های PDF از section/subsection تولید می‌شوند.
- برای متن لاتین از `en`، متن فارسی داخل شکل یا جدول از `fa` و برای پیوندهای متن فارسی از `MathLink`، `MathExternal` و `RefStatement` استفاده کنید تا محدودهٔ لینک RTL خراب نشود.
- ستون‌های MathTable را به ترتیب دیداری چپ به راست بنویسید. سؤال‌ها نمونه‌های تألیفی‌اند، نه دفترچه‌های رسمی.
- `python tests/check_source.py` بررسی حفاظت از سؤال RA-01 و شناسه‌ها؛ `tests/stress.tex` برای آزمون فشار.
- `python scripts/flatten.py Mathbook-2.5.0.tex` برای ساخت TEX مستقل از سورس ماژولار.
- build.sh فقط پس از سه پاس و کنترل شناسهٔ قالب و لاگ PDF جدید را منتشر می‌کند. کنترل بصری و اعتبار علمی جداگانه ضروری است.
- مسیر XePersian برای میزبان مجهز حفظ شده؛ نسخهٔ تحویلی با Babel XeTeX و خود XB Niloofar ساخته شده است. ترتیب کپی/جست‌وجوی فارسی در بعضی خواننده‌های PDF محدودیت دارد.
