"""Apply the geometry of the previous submission to LaTeX and editable Word sections."""
from copy import deepcopy
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


def order_end_matter(text):
    english = re.search(r"(?m)^## [A-Za-z].*$", text)
    references = re.search(r"(?m)^## 参考文献\s*$",text)
    if english and references and english.start()<references.start():
        return (text[:english.start()].rstrip()+"\n\n"+text[references.start():].strip()
                +"\n\n"+text[english.start():references.start()].strip()+"\n")
    return text


def tex_source(text):
    blocks=re.split(r"\n\s*\n",text.strip())
    result=[]
    body=False
    columns=1
    bibliography=False
    english=False
    for block in blocks:
        if re.match(r"^## \d",block) or block.startswith(("## 参考文献","工业信息物理系统")):
            body=True
        elif re.match(r"^## [A-Za-z]",block):
            body=False
            english=True
        if block=="## 参考文献":
            if columns==2:
                result.append("~~~{=latex}\n"+r"\end{multicols}"+"\n~~~")
            result.append("~~~{=latex}\n"+r"\begingroup\fontsize{9.4bp}{13.5bp}\selectfont\setlength{\columnsep}{7mm}\begin{multicols}{2}"+"\n~~~")
            columns=2
            bibliography=True
        wide=bool(re.match(r"^(?:\||!\[|表\d|图\d)",block))
        desired=2 if body and not wide else 1
        if desired!=columns:
            marker=r"\begin{multicols}{2}" if desired==2 else r"\end{multicols}"
            if bibliography and desired==1:
                marker+=r"\endgroup"
                bibliography=False
            result.append("~~~{=latex}\n"+marker+"\n~~~")
            columns=desired
        if block.startswith("# "):
            title=block.removeprefix("# ").strip()
            result.append("~~~{=latex}\n"+r"\begingroup\centering\heiti\fontsize{17bp}{21bp}\selectfont "+title+r"\par\endgroup"+"\n~~~")
        elif english and block.startswith("## "):
            result.append("~~~{=latex}\n"+r"\noindent\begin{minipage}{\textwidth}\fontsize{9bp}{11bp}\selectfont\begin{center}\bfseries "+block[3:]+r"\end{center}"+"\n~~~")
        elif bibliography and re.match(r"^\[\d+\]",block):
            item=re.match(r"^\[(\d+)\]\s+(.+)$",block,re.S)
            content=re.sub(r"DOI:\s*(10\.[^\s]+?)\.\s*$",lambda m:"DOI: "+r"\nolinkurl{"+m.group(1)+"}.",item.group(2))
            result.append("~~~{=latex}\n"+r"\noindent\hangindent=1.8em\hangafter=1 ["+item.group(1)+r"] "+content.replace("&",r"\&").replace("_",r"\_")+r"\par"+"\n~~~")
        elif re.match(r"^表\d",block) and "　Table " in block:
            zh,en=block.split("　Table ",1)
            result.append("~~~{=latex}\n"+r"\begin{center}\small\bfseries "+zh+r"\\ Table "+en+r"\end{center}"+"\n~~~")
        elif block.startswith("|"):
            result.append("~~~{=latex}\n"+r"\begingroup\fontsize{8.5bp}{10.5bp}\selectfont\setlength{\tabcolsep}{3pt}"+"\n~~~")
            result.append(block)
            result.append("~~~{=latex}\n"+r"\endgroup"+"\n~~~")
        else:
            result.append(block)
    if columns==2:
        result.append("~~~{=latex}\n"+r"\end{multicols}"+(r"\endgroup" if bibliography else "")+"\n~~~")
    if english:
        result.append("~~~{=latex}\n"+r"\end{minipage}"+"\n~~~")
    return "\n\n".join(result)+"\n"


def apply_word(path):
    doc=Document(path)
    section=doc.sections[0]
    section.page_width,section.page_height=Cm(21),Cm(29.7)
    section.left_margin=section.right_margin=Cm((21-16.002)/2)
    section.top_margin=section.bottom_margin=Cm(2)
    normal=doc.styles["Normal"]
    normal.font.size=Pt(10)
    normal.paragraph_format.line_spacing=Pt(14.75)
    normal.paragraph_format.first_line_indent=Pt(20)
    normal.paragraph_format.space_after=Pt(1)
    body=doc.element.body
    final=body.sectPr
    base=deepcopy(final)
    def layout(pr,number):
        kind=pr.find(qn("w:type"))
        if kind is None:
            kind=OxmlElement("w:type")
            pr.insert_element_before(kind,"w:pgSz","w:pgMar","w:cols")
        kind.set(qn("w:val"),"continuous")
        cols=pr.find(qn("w:cols"))
        if cols is None:
            cols=OxmlElement("w:cols")
            pr.append(cols)
        cols.set(qn("w:num"),str(number))
        cols.set(qn("w:space"),"567")
    def end_section(before,number):
        p=OxmlElement("w:p")
        pp=OxmlElement("w:pPr")
        spacing=OxmlElement("w:spacing")
        for name,value in (("before","0"),("after","0"),("line","20"),("lineRule","exact")):
            spacing.set(qn("w:"+name),value)
        pp.append(spacing)
        pr=deepcopy(base)
        layout(pr,number)
        pp.append(pr)
        p.append(pp)
        before.addprevious(p)
    body_text=False
    columns=1
    sections=[]
    for node in list(body):
        if node is final:
            continue
        label="".join(t.text or "" for t in node.iter(qn("w:t")))
        if re.match(r"^\d+　",label) or label=="参考文献" or label.startswith("工业信息物理系统"):
            body_text=True
        elif label.startswith(("Fixed-Direction Safe Interval Bias Compensation", "Interval Bias Compensation for")):
            body_text=False
        wide=(node.tag==qn("w:tbl") or next(node.iter(qn("w:drawing")),None) is not None
              or bool(re.match(r"^(图|表)\d",label)))
        desired=2 if body_text and not wide else 1
        if desired!=columns:
            end_section(node,columns)
            sections.append(columns)
            columns=desired
    layout(final,columns)
    sections.append(columns)
    for paragraph in doc.paragraphs:
        if paragraph.style.name.startswith("Heading"):
            paragraph.paragraph_format.first_line_indent=Pt(0)
            paragraph.paragraph_format.keep_with_next=True
            if paragraph.style.name=="Heading 1":
                paragraph.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if paragraph._p.xpath(".//m:oMathPara"):
            paragraph.paragraph_format.first_line_indent=Pt(0)
            paragraph.paragraph_format.line_spacing=1
        if paragraph.text.startswith(("摘要","关键词","Abstract","Keywords","中图分类号","表","图","[")):
            paragraph.paragraph_format.first_line_indent=Pt(0)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.first_line_indent=Pt(0)
                    p.paragraph_format.line_spacing=1
                    for run in p.runs:
                        run.font.size=Pt(8.5)
    for shape in doc.inline_shapes:
        if shape.width>Cm(15):
            shape.height=int(shape.height*Cm(15)/shape.width)
            shape.width=Cm(15)
    if 2 not in sections:
        raise ValueError("Editable Word document has no two-column body section")
    doc.save(path)
    return sections
