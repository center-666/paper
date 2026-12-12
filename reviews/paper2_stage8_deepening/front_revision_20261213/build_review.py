# /// script
# requires-python = "==3.15.*"
# dependencies = ["python-docx==1.2.0","pypandoc-binary==1.17","pymupdf==1.28.2","pillow"]
# ///
"""Compile the excerpt with editable Word equations; export and proof the same document."""
from pathlib import Path
from copy import deepcopy
import re, subprocess, tempfile
from docx import Document
from docx.shared import Cm, Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pypandoc import get_pandoc_path
from PIL import Image,ImageDraw
import pymupdf

HERE=Path(__file__).resolve().parent
NAME="SIBC_前半部分精修稿"

def font(style,sz,east="宋体"):
    style.font.name="Times New Roman"
    style.font.size=Pt(sz)
    style.font.color.rgb=RGBColor(0,0,0)
    fonts=style.element.get_or_add_rPr().rFonts
    for key in list(fonts.attrib):
        if key.lower().endswith("theme"):del fonts.attrib[key]
    fonts.set(qn("w:eastAsia"),east)

def section_end(model,cols):
    p=OxmlElement("w:p");pr=OxmlElement("w:pPr");p.append(pr)
    space=OxmlElement("w:spacing")
    for k,v in [("before","0"),("after","0"),("line","20"),("lineRule","exact")]:space.set(qn("w:"+k),v)
    pr.append(space)
    props=deepcopy(model)
    col=props.find(qn("w:cols"));col.set(qn("w:num"),str(cols));col.set(qn("w:space"),"385")
    pr.append(props)
    return p

def word_source(text):
    def display(m):
        eq=m[1].strip()
        match=re.search(r"\\tag\{(\d+)\}$",eq)
        if match:
            number=match[1];eq=eq[:match.start()].rstrip()
            label=r"\quad\text{("+number+r")}"
            end=re.search(r"\\end\{(aligned|gathered)\}$",eq)
            if end:eq=eq[:end.start()].rstrip()+label+eq[end.start():]
            else:eq+=label
        eq=eq.replace(r"\begin{aligned}",r"\begin{gathered}").replace(r"\end{aligned}",r"\end{gathered}").replace("&","")
        return "\n\n$$\n"+eq+"\n$$\n\n"
    return re.sub(r"\$\$(.*?)\$\$",display,text,flags=re.S)

def build():
    text=(HERE/"前半部分.md").read_text(encoding="utf8")
    path=HERE/(NAME+".docx")
    with tempfile.TemporaryDirectory() as tmp:
        raw=Path(tmp)/"input.docx"
        subprocess.run([get_pandoc_path(),"-f","markdown-implicit_figures-smart","-t","docx","--wrap=none","-o",str(raw)],input=word_source(text),encoding="utf8",cwd=HERE,check=True)
        doc=Document(raw)
    sec=doc.sections[0]
    sec.page_width=Cm(21);sec.page_height=Cm(29.7)
    sec.left_margin=sec.right_margin=Cm(1.85);sec.top_margin=Cm(1.7);sec.bottom_margin=Cm(1.75)
    body=doc.element.body;props=body.sectPr
    stype=props.get_or_add_type();stype.set(qn("w:val"),"continuous")
    columns=props.find(qn("w:cols"))
    if columns is None:
        columns=OxmlElement("w:cols");props.append(columns)
    columns.set(qn("w:num"),"2");columns.set(qn("w:space"),"385")
    for style_name in ("Normal","Body Text","First Paragraph","Compact"):
        if style_name not in doc.styles:continue
        st=doc.styles[style_name];font(st,10)
        f=st.paragraph_format;f.first_line_indent=Pt(20);f.space_after=Pt(2.5);f.space_before=Pt(0);f.line_spacing=1.06
    for name,size in [("Heading 1",15),("Heading 2",12),("Heading 3",10.5)]:
        st=doc.styles[name];font(st,size,"黑体");st.font.bold=True
        st.paragraph_format.keep_with_next=True;st.paragraph_format.first_line_indent=Pt(0)
        st.paragraph_format.space_before=Pt(7);st.paragraph_format.space_after=Pt(3)
    for p in doc.paragraphs:
        f=p.paragraph_format;t=p.text
        if t.startswith(("随机事件触发远程状态估计中的恒定","Compensation for Constant")):
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER;f.space_before=Pt(2);f.space_after=Pt(4)
        if t.startswith(("摘要","Abstract","关键词","Key words")):
            f.first_line_indent=Pt(0);f.space_after=Pt(3)
        if t.startswith("Key words"):p._p.addnext(section_end(props,1))
        if p._p.xpath(".//w:drawing"):
            p._p.addprevious(section_end(props,2))
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER;f.first_line_indent=Pt(0);f.keep_with_next=True;f.line_spacing=1
        if t.startswith(("图 1","Fig. 1")):
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER;f.first_line_indent=Pt(0);f.space_after=Pt(1)
            f.keep_with_next=t.startswith("图")
            for run in p.runs:font(run,8.5)
            if t.startswith("Fig. 1"):p._p.addnext(section_end(props,1))
        if p._p.xpath(".//m:oMathPara"):
            f.first_line_indent=Pt(0);f.space_before=Pt(2);f.space_after=Pt(3);f.line_spacing=1
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if t.startswith(("算法 1","步骤 ","初始化","[第 4 节")):
            f.first_line_indent=Pt(0);f.keep_together=True
            f.keep_with_next=t.startswith(("算法 1","初始化"))
        if t.startswith("[第 4 节"):
            f.space_before=Pt(5);f.space_after=Pt(6)
        if t.startswith("附录"):
            f.keep_with_next=True
        if re.match(r"^\[\d+\]",t):
            f.first_line_indent=Pt(-12);f.left_indent=Pt(12)
            f.line_spacing=1.0;f.space_after=Pt(3)
            for run in p.runs:font(run,9)
    for shp in doc.inline_shapes:
        ratio=shp.height/shp.width;shp.width=Inches(5.95);shp.height=int(shp.width*ratio)
    foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.CENTER
    page=OxmlElement("w:fldSimple");page.set(qn("w:instr"),"PAGE");foot._p.append(page)
    doc.core_properties.title=text.splitlines()[0][2:];doc.core_properties.author="";doc.core_properties.last_modified_by=""
    doc.save(path)
    pdf=path.with_suffix(".pdf")
    vb='''Set w=CreateObject("Word.Application")
w.Visible=False
w.DisplayAlerts=0
Set d=w.Documents.Open(WScript.Arguments(0), False, True)
d.Repaginate
d.ExportAsFixedFormat WScript.Arguments(1), 17
d.Close False
w.Quit
'''
    with tempfile.TemporaryDirectory() as tmp:
        v=Path(tmp)/"export.vbs";v.write_text(vb,encoding="ascii")
        subprocess.run(["cscript","//nologo",str(v),str(path),str(pdf)],check=True)
    out=HERE/"页图";out.mkdir(exist_ok=True)
    with pymupdf.open(pdf) as pages:
        sheet=Image.new("RGB",(930,((len(pages)+2)//3)*450),"#eee")
        for i,page in enumerate(pages,1):
            pix=page.get_pixmap(matrix=pymupdf.Matrix(1.65,1.65),alpha=False);pix.save(out/f"page_{i:02}.png")
            im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples);im.thumbnail((300,425))
            x=310*((i-1)%3);y=450*((i-1)//3);sheet.paste(im,(x,y));ImageDraw.Draw(sheet).text((x+4,y+427),str(i),fill="black")
        sheet.save(out/"总览.png")
        print("pages",len(pages))
if __name__=="__main__":build()
