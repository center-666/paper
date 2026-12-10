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
