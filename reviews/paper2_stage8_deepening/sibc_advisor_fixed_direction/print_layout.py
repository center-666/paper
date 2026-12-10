"""Set the bilingual figure captions and full-width tables for the review copy."""
import re
from column_layout import tex_source
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from copy import deepcopy

def pdf_columns(text):
    layout=tex_source(text)
    def figure(m):
        zh,en,path=m.groups()
        return ("~~~{=latex}\n"+r"\begin{figure}[H]\centering"+
                r"\includegraphics[width=.92\linewidth]{"+path+"}"+
                r"\caption*{"+zh+r"\\ "+en+r"}\end{figure}"+"\n~~~")
    layout=re.sub(r"!\[(图\d[^]]*?)。 *(Fig\. [^]]*)\]\((figures/[^)]+)\)",figure,layout)
    def tabular(m):
        rows=[line.strip("|").split("|") for line in m[0].splitlines()]
        spec="lrrrrr" if len(rows[0])==6 else "llrrrrr"
        lines=[r"\begin{center}\begin{tabular}{"+spec+r"}\toprule"]
        for i,row in enumerate(rows):
            if i==1:
                lines.append(r"\midrule")
                continue
            cells=[s.strip().replace("%",r"\%") for s in row]
            lines.append(" & ".join(cells)+r"\\")
        lines.append(r"\bottomrule\end{tabular}\end{center}")
        return "~~~{=latex}\n"+"\n".join(lines)+"\n~~~"
    return re.sub(r"(?m)^\|.*(?:\n\|.*)*",tabular,layout)

def finish_word(path):
    doc=Document(path)
    for p in doc.paragraphs:
        if p._p.xpath(".//m:oMathPara"):
            p.paragraph_format.keep_together=True
        if p._p.xpath(".//w:drawing"):
            p.paragraph_format.line_spacing=1
            p.paragraph_format.first_line_indent=Pt(0)
            p.paragraph_format.keep_with_next=True
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if p.style.name.startswith("Heading"):
            p.style.font.color.rgb=RGBColor.from_string("000000")
        if p.text.startswith("Abstract:"):
            p.paragraph_format.keep_together=True
        if p.text.startswith("Constant-Bias Compensation Using"):
            previous=p.insert_paragraph_before()._p
            pr=deepcopy(doc.sections[-1]._sectPr)
            previous.get_or_add_pPr().append(pr)
            doc.sections[-1]._sectPr.find(qn("w:cols")).set(qn("w:num"),"1")
        if (p.text.startswith("图") and "。Fig. " in p.text) or (p.text.startswith("表") and "　Table " in p.text):
            title=p.text.replace("。Fig. ","\nFig. ").replace("　Table ","\nTable ")
            p.text=title
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_together=True
            p.paragraph_format.keep_with_next=title.startswith("表")
            p.paragraph_format.first_line_indent=Pt(0)
    for table,widths in zip(doc.tables,((1.6,1.4,1.85,3.65,3.65,3.65),(4.0,1.15,2.0,2.15,2.15,2.15,2.15))):
        table.autofit=False
        for col,w in zip(table.columns,widths):
            col.width=Cm(w)
            for cell in col.cells:
                cell.width=Cm(w)
        for row in table.rows:
            row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    doc.save(path)
