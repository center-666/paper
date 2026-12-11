"""Apply grouped headings and horizontal rules to the editable review tables."""
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

def style_tables(doc):
    widths=((1.7,14.5),(1.35,1.35,1.52,1.52,1.52,1.52,1.52,1.40,1.40,1.40,1.75),
            (4.3,1.15,2.15,2.45,2.45,2.45,2.45))
    for number,(table,sizes) in enumerate(zip(doc.tables,widths,strict=True),start=-1):
        table.autofit=False
        for column,width in zip(table.columns,sizes,strict=True):
            column.width=Cm(width)
            for cell in column.cells:
                cell.width=Cm(width)
        if number==0:
            for left,right in ((2,6),(7,10)):
                title=table.cell(0,left).text
                table.cell(0,left).merge(table.cell(0,right)).text=title
        for i,row in enumerate(table.rows):
            for j,cell in enumerate(row.cells):
                for p in cell.paragraphs:
                    p.alignment=WD_ALIGN_PARAGRAPH.CENTER if i==0 else WD_ALIGN_PARAGRAPH.RIGHT
                    p.paragraph_format.keep_with_next=i<len(table.rows)-1
                    if number==-1:
                        p.alignment=WD_ALIGN_PARAGRAPH.LEFT
                    if number==1 and j<2:
                        p.alignment=WD_ALIGN_PARAGRAPH.LEFT
                    if number==1 and i in (5,9,13):
                        p.paragraph_format.space_before=Pt(4)
                edges=OxmlElement("w:tcBorders")
                for side in ("top","bottom","left","right"):
                    border=OxmlElement("w:"+side)
                    visible=(side=="top" and i==0) or (side=="bottom" and i in
                             ((1,len(table.rows)-1) if number==0 else (0,len(table.rows)-1)))
                    border.set(qn("w:val"),"single" if visible else "nil")
                    if visible:
                        border.set(qn("w:sz"),"12" if side=="top" or i==len(table.rows)-1 else "6")
                    edges.append(border)
                cell._tc.get_or_add_tcPr().append(edges)

def style_submission_tables(doc):
    """Size the algorithm and compact numerical tables in the current submission."""
    layouts=((1.5,15.3),(4.1,12.7),(1.8,2.4,3.1,3.1,3.3,3.3),
             (3.1,2.05,2.5,2.13,2.42,2.42,1.98),(3.1,2.05,2.5,2.13,2.42,2.42,1.98))
    for idx,(table,widths) in enumerate(zip(doc.tables,layouts,strict=True)):
        table.autofit=False
        for col,w in zip(table.columns,widths,strict=True):
            col.width=Cm(w)
            for cell in col.cells:
                cell.width=Cm(w)
        for i,row in enumerate(table.rows):
            for j,cell in enumerate(row.cells):
                pr=cell._tc.get_or_add_tcPr()
                if idx==2:
                    margins=OxmlElement("w:tcMar")
                    for side in ("top","start","bottom","end"):
                        margin=OxmlElement("w:"+side)
                        margin.set(qn("w:w"),"35")
                        margin.set(qn("w:type"),"dxa")
                        margins.append(margin)
                    pr.append(margins)
                if (idx==2 and j>=4) or (idx in (3,4) and i>=3):
                    sh=OxmlElement("w:shd")
                    sh.set(qn("w:fill"),"F2F6FA")
                    pr.append(sh)
                edges=OxmlElement("w:tcBorders")
                for side in ("top","bottom","left","right"):
                    edge=OxmlElement("w:"+side)
                    visible=(side=="top" and i==0) or (side=="bottom" and i in (0,len(table.rows)-1))
                    edge.set(qn("w:val"),"single" if visible else "nil")
                    if visible:
                        edge.set(qn("w:sz"),"12" if i==len(table.rows)-1 or side=="top" else "6")
                    edges.append(edge)
                pr.append(edges)
                for p in cell.paragraphs:
                    p.alignment=WD_ALIGN_PARAGRAPH.LEFT if idx==0 or j==0 else WD_ALIGN_PARAGRAPH.RIGHT
                    p.paragraph_format.space_after=Pt(0)
                    p.paragraph_format.space_before=Pt(0)
                    if idx==2:
                        for run in p.runs:
                            run.font.size=Pt(8)
                    if idx==0 and j==1 and 4<=i<26:
                        # Markdown readers discard leading whitespace in table cells.
                        raw=p.text
                        if raw.startswith("　"):
                            for run in p.runs:
                                run.text=run.text.lstrip("　")
                                if run.text:
                                    break
                        level=(0,1,2,2,1,2,3,4,4,4,3,2,1,2,3,4,4,3,2,2,1,0)[i-4]
                        p.paragraph_format.left_indent=Pt(9*level)
                    p.paragraph_format.keep_with_next=i+1<len(table.rows)
