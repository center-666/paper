# /// script
# requires-python = "==3.15.*"
# dependencies = ["python-docx==1.2.0","pymupdf==1.28.2"]
# ///
from pathlib import Path
import re,json,hashlib,unicodedata
from docx import Document
import pymupdf

here=Path(__file__).resolve().parent
src=here.parent/'hlust_concise'
name="SIBC_华理学报清洁终稿"
doc=Document(here/(name+".docx"))
old=Document(src/'SIBC_华理学报精简版.docx')
assert len(doc.tables)==3 and len(doc.inline_shapes)==3
for k in (1,2):
    for a,b in zip(doc.tables[k].rows[1:],old.tables[k].rows[1:],strict=True):
        assert [c.text for c in a.cells]==[c.text for c in b.cells]
        if any('SIBC' in c.text for c in a.cells):
            assert all(c._tc.xpath('./w:tcPr/w:shd/@w:fill')==['EEF4FA'] for c in a.cells)
            for j in (1 if k==1 else 2,4,5):
                assert all(run.bold for run in a.cells[j].paragraphs[0].runs if run.text)
md=(here/'manuscript.md').read_text(encoding='utf8')
assert not re.search(r'轨迹|步|条(?!件)|\\bar\{(?:z|\\lambda)\}|\\mathrm\{new\}|D_\{j,t\}|\\phi\(u\)',md)
assert len([p for p in doc.paragraphs if re.match(r'^\[\d+\]',p.text) and p.alignment==0 and p.paragraph_format.first_line_indent.pt<0])==30
labels=[v for v in doc.element.xpath('.//m:oMathPara//m:t/text()') if re.fullmatch(r'\([AB]?\d+\)',v)]
assert labels==[f'({n})' for n in range(1,16)]+[f'(A{n})' for n in range(1,5)]+['(B1)','(B2)']
with pymupdf.open(here/(name+'.pdf')) as pdf:
    assert len(pdf)==len(list((here/'pages').glob('page_*.png')))==8
    pages=[unicodedata.normalize('NFKC',p.get_text()) for p in pdf]
    text=''.join(pages)
    assert not re.search(r'轨迹|步|条(?!件)|中位启动|评价窗口终点',re.sub(r'\s+','',text))
    assert text.count('ε')==md.count(r'\varepsilon'),(text.count('ε'),md.count(r'\varepsilon'))
    fonts={f[0]:f[3] for p in pdf for f in p.get_fonts() if 'CambriaMath' in f[3]}
    assert fonts and all(pdf.extract_font(x)[3] for x in fonts)
    assert all(label in text for label in labels)
    out=dict(pages=len(pdf),math_objects=len(doc.element.xpath('.//m:oMath')),equations=labels,epsilon_glyphs_per_page=[p.count('ε') for p in pages],references=30,tables_match_frozen_edition=True)
out['sha256']={ext:hashlib.sha256((here/(name+'.'+ext)).read_bytes()).hexdigest() for ext in ('docx','pdf')}
(here/'verification.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(out)
