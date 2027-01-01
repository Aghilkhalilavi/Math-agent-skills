#!/usr/bin/env python3
"""Check PDF fonts/linked destinations and mode isolation with PyMuPDF and Poppler."""
from pathlib import Path
from collections import Counter
import subprocess, sys
import fitz
p=Path(sys.argv[1]); mode=sys.argv[2] if len(sys.argv)>2 else 'full'
doc=fitz.open(p)
fonts=subprocess.check_output(['pdffonts',str(p)],text=True)
for face in ('XBNiloofar','XBNiloofar-Bold'):
    rows=[line for line in fonts.splitlines() if line.split() and line.split()[0].split('+')[-1]==face]
    assert rows and all('yes yes yes' in ' '.join(x.split()) for x in rows),f'font not embedded or no Unicode map: {face}'
assert 'NotoNaskhArabic' not in fonts and 'Amiri' not in fonts
names=doc.resolve_names(); counts=Counter(); sources={}
for i,page in enumerate(doc):
    assert page.get_text().strip(),f'blank/non-text page {i+1}'
    for link in page.get_links():
        rect=link['from']; assert page.rect.contains(rect) and 0<rect.width<page.rect.width and 0<rect.height<60,(i+1,link)
        named=link.get('nameddest',link.get('name'))
        if named:
            assert named in names, (named,'undefined destination')
            assert 0<=names[named]['page']<len(doc),(named,'bad page')
            counts[named]+=1; sources.setdefault(named,[]).append(i)
        elif link.get('kind')==fitz.LINK_GOTO:
            assert 0<=link['page']<len(doc),link
        elif link.get('kind')==fitz.LINK_URI:
            assert link['uri'].startswith('https://'),link
        else:
            raise AssertionError(f'Unexpected link {link}')
    for block in page.get_text('dict')['blocks']:
        if 'lines' not in block: continue
        for line in block['lines']:
            for span in line['spans']:
                assert page.rect.contains(fitz.Rect(span['bbox'])),(i+1,span)
ids=['RA-01','RA-02','RA-03']
if mode in ('full','answers'):
    for id in ids:
        q,a=f'question:{id}',f'answer:{id}'
        assert counts[q]==counts[a]==1,(q,counts[q],counts[a])
        assert sources[q]==[names[a]['page']] and sources[a]==[names[q]['page']],(id,sources,names)
    if mode=='full':
        assert all(counts[f'section.{n}']==2 for n in range(1,6)),counts
        assert counts['mathstatement.1.1']==1 and counts['mathstatement.2.3']==1,counts
        assert any(level==2 for level,_,_ in doc.get_toc()),'no hierarchical bookmarks'
if mode in ('practice','bank'):
    assert all(f'question:{id}' in names for id in ids),names
    assert not any(n.startswith('answer:') for n in names)
    assert not any('پاسخ RA-' in title for _,title,_ in doc.get_toc())
print(f'PASS: {p.name}, {len(doc)} pages, {sum(len(x.get_links()) for x in doc)} link annotations, {len(doc.get_toc())} bookmarks, original XB Niloofar embedded.')
