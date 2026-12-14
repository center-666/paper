# /// script
# requires-python = "==3.15.*"
# dependencies = ["python-docx==1.2.0","pypandoc-binary==1.17","pymupdf==1.28.2","pillow","numpy==2.5.5"]
# ///
"""Assemble the supplied manuscript without changing its original summary tables."""
from pathlib import Path
import re,json,subprocess,tempfile,copy,hashlib
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH,WD_LINE_SPACING,WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pypandoc import get_pandoc_path
import pymupdf
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
NAME="SIBC_华理学报投稿审阅稿"
TITLE="随机事件触发远程状态估计中的恒定偏置攻击补偿"
ENGLISH="Compensation for Constant Bias Attacks in Stochastic Event-Triggered Remote State Estimation"

def word_source(s):
    def repl(m):
        eq=m[1]
        tag=re.search(r"\\tag\{([AB]?\d+)\}",eq)
        if tag:
            label=r"\quad\text{("+tag[1]+")}"
            eq=eq[:tag.start()]
            end=re.search(r"\\end\{(?:matrix|aligned|gathered)\}\s*$",eq)
            eq=eq[:end.start()]+label+eq[end.start():] if end else eq+label
        return "\n\n$$"+eq+"$$\n\n"
    return re.sub(r"\$\$(.*?)\$\$",repl,s,flags=re.S)

def font(obj,size,east="宋体"):
    obj.font.name="Times New Roman";obj.font.size=Pt(size);obj.font.color.rgb=RGBColor(0,0,0)
    pr=obj.element.get_or_add_rPr()
    f=pr.rFonts
    if f is None:f=OxmlElement("w:rFonts");pr.insert(0,f)
    for k in list(f.attrib):
        if k.lower().endswith("theme"):del f.attrib[k]
    f.set(qn("w:eastAsia"),east)

def section_marker(base,columns):
    p=OxmlElement("w:p");pr=OxmlElement("w:pPr");p.append(pr)
    space=OxmlElement("w:spacing")
    for k,v in [("before","0"),("after","0"),("line","20"),("lineRule","exact")]:space.set(qn("w:"+k),v)
    pr.append(space)
    sec=copy.deepcopy(base)
    typ=sec.find(qn("w:type"))
    if typ is None:typ=OxmlElement("w:type");sec.insert(0,typ)
    typ.set(qn("w:val"),"continuous")
    cols=sec.find(qn("w:cols"))
    if cols is None:cols=OxmlElement("w:cols");sec.append(cols)
    cols.set(qn("w:num"),str(columns));cols.set(qn("w:space"),"397")
    pr.append(sec);return p

def build_docx(text):
    path=HERE/(NAME+".docx")
    with tempfile.TemporaryDirectory() as tmp:
        raw=Path(tmp)/"source.docx"
        subprocess.run([get_pandoc_path(),"-f","markdown-implicit_figures-smart","-t","docx","--wrap=none","-o",str(raw)],
            input=word_source(text),encoding="utf8",cwd=HERE,check=True)
        doc=Document(raw)
    sec=doc.sections[0]
    sec.page_width=Cm(21);sec.page_height=Cm(29.7)
    sec.top_margin=Cm(1.7);sec.bottom_margin=Cm(1.65)
    sec.left_margin=sec.right_margin=Cm(1.8)
    sec.header_distance=Cm(.8);sec.footer_distance=Cm(.8)
    base=sec._sectPr
    for name in ["Normal","Body Text","First Paragraph","Compact"]:
        if name not in doc.styles:continue
        st=doc.styles[name];font(st,9.5)
        f=st.paragraph_format;f.first_line_indent=Pt(20);f.space_before=Pt(0);f.space_after=Pt(2)
        f.line_spacing=Pt(13.4);f.line_spacing_rule=WD_LINE_SPACING.AT_LEAST
        f.widow_control=True
    for level,size in [(1,15),(2,12),(3,10.5)]:
        st=doc.styles[f"Heading {level}"];font(st,size,"黑体")
        st.font.bold=True;f=st.paragraph_format;f.first_line_indent=Pt(0)
        f.space_before=Pt(5);f.space_after=Pt(2);f.keep_with_next=True
    body=doc.element.body
    for p in doc.paragraphs:
        t=p.text;f=p.paragraph_format
        if p._p.xpath(".//m:oMathPara"):
            f.first_line_indent=Pt(0);f.space_before=Pt(3);f.space_after=Pt(3)
            f.line_spacing=1.0;f.keep_together=True
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if t.startswith(("摘要","关键词","中图分类号","Abstract","Key words")):
            f.first_line_indent=Pt(0)
            for run in p.runs:font(run,9)
        if t.startswith(("图 ","Fig. ","表 ","Table ","注　")):
            f.first_line_indent=Pt(0);f.line_spacing=1.0;f.space_after=Pt(2);f.space_before=Pt(1)
            f.keep_together=True
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER if not t.startswith("注　") else WD_ALIGN_PARAGRAPH.JUSTIFY
            for run in p.runs:font(run,9)
            f.keep_with_next=not t.startswith(("Fig.","注　"))
        if p._p.xpath(".//w:drawing"):
            f.first_line_indent=Pt(0);f.keep_with_next=True;f.line_spacing=1.
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if re.match(r"^\[\d+\]",t):
            match=re.match(r"^(\[\d+\])\s*(.*)$",t)
            value=match[1]+"\t"+match[2]
            if "DOI: " in value:
                prefix,doi=value.split("DOI: ",1)
                doi=re.sub(r"([/.])",lambda m:m[1]+chr(0x200b),doi)
                value=prefix+"DOI: "+doi
            p.clear()
            p.add_run(value)
            p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
            f.first_line_indent=-Cm(.65);f.left_indent=Cm(.65);f.space_after=Pt(1);f.line_spacing=1.0
            f.tab_stops.clear_all()
            f.tab_stops.add_tab_stop(Cm(.65),WD_TAB_ALIGNMENT.LEFT)
            f.keep_together=True
            for run in p.runs:font(run,8.5)
        if t==TITLE:
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:font(run,17,"黑体")
        if t==ENGLISH:
            p.style="Normal";p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            f.first_line_indent=Pt(0);f.keep_with_next=True
            for run in p.runs:font(run,11);run.bold=True

    # Collapse the existing three-step algorithm into a full-width editable frame.
    paras=list(doc.paragraphs)
    start=next(i for i,p in enumerate(paras) if p.text.startswith("算法 1"))
    end=next(i for i in range(start,len(paras)) if paras[i].text.startswith("注　"))
    nodes=[p._p for p in paras[start:end+1]]
    algorithm=doc.add_table(rows=len(nodes),cols=1)
    for row,node in zip(algorithm.rows,nodes):
        cell=row.cells[0]
        cell._tc.remove(cell.paragraphs[0]._p)
        cell._tc.append(copy.deepcopy(node))
    nodes[0].addprevious(algorithm._tbl)
    for node in nodes:body.remove(node)

    for k,table in enumerate(doc.tables):
        widths = ([17.4] if len(table.columns)==1 else
                  [.65,1.15,1.6,1.6,1.6,1.55,1.60,2.65,2.50,2.50] if len(table.columns)==10 else
                  [0.9,1.5,2.3,1.6,1.5,4.1,2.7,2.8] if len(table.columns)==8 else
                  ([1.7,2.55,3.95,2.6,3.3,3.3] if k==1 else [1.7,3.3,2.6,3.2,3.3,3.3]) if len(table.columns)==6 else
                  [2.5,2.0,2.8,2.65,2.0,2.8,2.65] if len(table.columns)==7 else
                  [1.3,3.25,3.55,4.5,4.2] if len(table.columns)==5 else
                  [1.4,3.2,3.3,4.75,4.75])
        table.autofit=False
        for col,w in zip(table.columns,widths):col.width=Cm(w)
        borders=table._tbl.tblPr.find(qn("w:tblBorders"))
        if borders is None:borders=OxmlElement("w:tblBorders");table._tbl.tblPr.append(borders)
        for edge in ["top","bottom","left","right","insideH","insideV"]:
            e=OxmlElement("w:"+edge);e.set(qn("w:val"),"single" if edge in ("top","bottom") else "nil")
            e.set(qn("w:sz"),"9");e.set(qn("w:color"),"000000");borders.append(e)
        for i,row in enumerate(table.rows):
            pr=row._tr.get_or_add_trPr();pr.append(OxmlElement("w:cantSplit"))
            if i==0:pr.append(OxmlElement("w:tblHeader"))
            for j,cell in enumerate(row.cells):
                cell.width=Cm(widths[j])
                tc=cell._tc.get_or_add_tcPr()
                margin=OxmlElement("w:tcMar")
                for edge,value in [("left","35"),("right","35"),("top","15"),("bottom","15")]:
                    e=OxmlElement("w:"+edge);e.set(qn("w:w"),value);e.set(qn("w:type"),"dxa");margin.append(e)
                tc.append(margin)
                for shading in list(tc.findall(qn("w:shd"))):tc.remove(shading)
                highlighted=(k==1 and row.cells[1].text=="SIBC") or (k==2 and row.cells[0].text=="SIBC") or (k==3 and row.cells[2].text=="区间 (SIBC)")
                if highlighted:
                    shading=OxmlElement("w:shd")
                    shading.set(qn("w:fill"),"EEF4FA")
                    tc.append(shading)
                if (k==1 and i==6) or (k==3 and i in (3,5,7)):
                    bs=OxmlElement("w:tcBorders")
                    line=OxmlElement("w:top")
                    line.set(qn("w:val"),"single")
                    line.set(qn("w:color"),"BDC5CC")
                    line.set(qn("w:sz"),"3")
                    bs.append(line)
                    tc.append(bs)
                if i==0:
                    bs=OxmlElement("w:tcBorders");bottom=OxmlElement("w:bottom")
                    bottom.set(qn("w:val"),"single");bottom.set(qn("w:sz"),"5");bs.append(bottom);tc.append(bs)
                for p in cell.paragraphs:
                    p.paragraph_format.first_line_indent=Pt(0)
                    p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(1)
                    p.paragraph_format.line_spacing=1.0
                    p.paragraph_format.keep_with_next=i<len(table.rows)-1
                    if len(table.columns)==1:
                        p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
                    elif len(table.columns) in (6,7,8,10) and j>=2:
                        p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
                    else:
                        p.alignment=WD_ALIGN_PARAGRAPH.CENTER
                    if i==5 and len(table.columns) in (8,10):
                        p.paragraph_format.space_before=Pt(3)
                    if i>1 and len(table.columns)==7 and row.cells[0].text.strip():
                        p.paragraph_format.space_before=Pt(3)
                    for run in p.runs:font(run,9 if len(table.columns)==1 else 8.5)
                    if highlighted and ((k==1 and j in (1,4,5)) or (k==2 and j in (0,1,3,4,6)) or (k==3 and j in (2,4,5))):
                        for run in p.runs:run.bold=True
                    if i==0 and k in (1,2):p.alignment=WD_ALIGN_PARAGRAPH.CENTER
                    if len(table.columns)==10 and i>0 and row.cells[1].text.strip()=="SIBC" and cell.text.strip()=="0" and j>=8:
                        for run in p.runs:run.bold=True
                    if len(table.columns)==7 and i>0 and row.cells[2].text.strip()=="区间" and j==4:
                        for run in p.runs:run.bold=True
    # Full-width blocks surrounded by continuous column sections.
    children=list(body)
    wide=[]
    for i,node in enumerate(children):
        if node.tag==qn("w:tbl"):
            if len(node.xpath("./w:tr[1]/w:tc"))==1:
                begin=i
                while begin>0 and not "".join(children[begin].xpath(".//w:t/text()")).startswith("3.3"):
                    begin-=1
                end=i+1
            else:
                begin=i-2;end=i+2
            wide.append((begin,end))
        elif node.find(".//"+qn("w:drawing")) is not None:
            wide.append((i,min(i+3,len(children)-1)))
    # Figure captions occupy two paragraphs, with a following optional note.
    for index,(start,end) in enumerate(wide):
        if end<len(children) and "".join(n.text or "" for n in children[end].iter(qn("w:t"))).startswith("注　"):
            wide[index]=(start,end+1)
    for start,end in sorted(wide,reverse=True):
        children[start].addprevious(section_marker(base,2))
        children[end-1].addnext(section_marker(base,1))
    for p in doc.paragraphs:
        if p.text.startswith("中图分类号"):p._p.addnext(section_marker(base,1))
        if p.text==ENGLISH:p._p.addprevious(section_marker(base,2))
    cols=base.find(qn("w:cols"))
    if cols is None:cols=OxmlElement("w:cols");base.append(cols)
    cols.set(qn("w:num"),"1")
    typ=base.find(qn("w:type"))
    if typ is None:typ=OxmlElement("w:type");base.insert(0,typ)
    typ.set(qn("w:val"),"continuous")
    for shape in doc.inline_shapes:
        ratio=shape.height/shape.width;shape.width=Cm(16.51);shape.height=int(shape.width*ratio)
    for p in doc.paragraphs:
        if p.text.startswith("Abstract"):
            p.paragraph_format.line_spacing=Pt(11.5)
            p.paragraph_format.keep_together=True
            p.paragraph_format.keep_with_next=True
        if p.text.startswith("Key words"):p.paragraph_format.keep_together=True
    # The attack-free comparison has two explicit parent headings.
    normal=doc.tables[2]
    parent=normal.add_row()
    normal._tbl.insert(2,parent._tr)
    parent.cells[0].text="方法"
    parent.cells[1].merge(parent.cells[3]).text="Z = 2 cm⁻²"
    parent.cells[4].merge(parent.cells[6]).text="Z = 4 cm⁻²"
    normal.rows[1].cells[0].text=""
    normal.rows[0].cells[0].merge(normal.rows[1].cells[0])
    parent=normal.rows[0]
    pr=parent._tr.get_or_add_trPr()
    pr.append(OxmlElement("w:tblHeader"))
    pr.append(OxmlElement("w:cantSplit"))
    for cell in parent.cells:
        for p in cell.paragraphs:
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent=Pt(0)
            p.paragraph_format.space_after=Pt(1)
            p.paragraph_format.line_spacing=1.0
            for run in p.runs:
                font(run,8.5)
                run.bold=True
    for cell in normal.rows[1].cells[1:]:
        for p in cell.paragraphs:
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    for table in doc.tables[1:]:
        for p in table.rows[0].cells[0].paragraphs:
            p.paragraph_format.keep_with_next=True
    footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    fld=OxmlElement("w:fldSimple");fld.set(qn("w:instr"),"PAGE");footer._p.append(fld)
    doc.core_properties.title=TITLE;doc.core_properties.author="";doc.core_properties.last_modified_by=""
    doc.save(path)
    return path

def export_pdf(path):
    vb='''Set w=CreateObject("Word.Application")
w.Visible=False
w.DisplayAlerts=0
Set d=w.Documents.Open(WScript.Arguments(0),False,True)
d.Repaginate
d.ExportAsFixedFormat WScript.Arguments(1),17
d.Close False
w.Quit
'''
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"export.vbs";f.write_text(vb,encoding="ascii")
        subprocess.run(["cscript","//nologo",str(f),str(path),str(path.with_suffix(".pdf"))],check=True)
    pdf=path.with_suffix(".pdf")
    vector_figures=[HERE/'figures'/f for f in ['fig1_system.pdf','fig2_mechanism.pdf','fig3_mean_mse.pdf']]
    with pymupdf.open(pdf) as document:
        index=0
        for page in document:
            rects=[]
            for img in page.get_images(full=True):
                rects.extend(page.get_image_rects(img[0]))
            for rect in sorted(rects,key=lambda r:r.y0):
                page.add_redact_annot(rect,fill=(1,1,1))
                page.apply_redactions(images=1,graphics=0,text=0)
                with pymupdf.open(vector_figures[index]) as figure:
                    page.show_pdf_page(rect,figure,0)
                index+=1
        assert index==3,index
        temporary=pdf.with_name('vector_export.pdf')
        document.save(temporary,garbage=4,deflate=True)
    temporary.replace(pdf)
    return pdf

def render(path):
    dest=HERE/"pages";dest.mkdir(exist_ok=True)
    with pymupdf.open(path) as pdf:
        for stale in dest.glob('page_*.png'):
            if int(stale.stem.split('_')[1])>len(pdf):stale.unlink()
        sheet=Image.new("RGB",(960,460*((len(pdf)+2)//3)),"#eee")
        texts=[]
        for i,p in enumerate(pdf):
            pix=p.get_pixmap(matrix=pymupdf.Matrix(1.7,1.7),alpha=False)
            pix.save(dest/f"page_{i+1:02d}.png")
            im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples);im.thumbnail((308,436))
            xx=320*(i%3);yy=460*(i//3);sheet.paste(im,(xx,yy))
            ImageDraw.Draw(sheet).text((xx+4,yy+438),str(i+1),fill="black")
            texts.append(p.get_text())
        sheet.save(dest/"overview.png")
        (HERE/"pdf_text.txt").write_text("\n".join(texts),encoding="utf8")
        print("pages",len(pdf))
