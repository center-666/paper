# /// script
# requires-python = "==3.15.*"
# dependencies = ["python-docx==1.2.0","pypandoc-binary==1.17","pymupdf==1.28.2","pillow","numpy==2.5.5"]
# ///
from pathlib import Path
import re
import json
import sys
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from lxml import etree

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parent / "hlust_review_20261213"
sys.path.insert(0, str(HERE))
import assemble

NAME = "SIBC_华理学报终稿_送师兄版"
DATA = HERE / "data"

if __name__=="__main__":
    assemble.HERE=HERE
    assemble.NAME=NAME
    source=(HERE/"manuscript.md").read_text(encoding="utf8")
    doc=assemble.build_docx(source)
    editable=assemble.Document(doc)
    for table in editable.tables:
        if len(table.columns)>1:
            for cell in table.rows[-1].cells:
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.keep_with_next=True
    for name in ('Normal','Body Text','First Paragraph','Compact'):
        if name in editable.styles:
            editable.styles[name].paragraph_format.line_spacing=assemble.Pt(12.3)
            editable.styles[name].paragraph_format.space_after=assemble.Pt(1)
    for paragraph in editable.paragraphs:
        if re.match(r'^\[\d+\]',paragraph.text):
            paragraph.paragraph_format.space_after=assemble.Pt(2)
            paragraph.paragraph_format.line_spacing=assemble.Pt(11)
            for run in paragraph.runs:run.font.size=assemble.Pt(8.8)
    settings=editable.settings.element
    math=settings.find(assemble.qn('m:mathPr'))
    if math is None:
        math=assemble.OxmlElement('m:mathPr')
        settings.append(math)
    face=math.find(assemble.qn('m:mathFont'))
    if face is None:
        face=assemble.OxmlElement('m:mathFont')
        math.append(face)
    face.set(assemble.qn('m:val'),'Cambria Math')
    editable.save(doc)
    assemble.render(assemble.export_pdf(doc))
    # Word uses the SVG vector image and retains the 600 dpi PNG fallback.
    editable=assemble.Document(doc)
    svg_namespace="http://schemas.microsoft.com/office/drawing/2016/SVG/main"
    for shape,name in zip(editable.inline_shapes,('fig1_system','fig2_mechanism','fig3_mean_mse')):
        part=Part(PackURI(f'/word/media/{name}.svg'),'image/svg+xml',
            (HERE/'figures'/f'{name}.svg').read_bytes(),editable.part.package)
        relationship=editable.part.relate_to(part,RELATIONSHIP_TYPE.IMAGE)
        blip=shape._inline.xpath('.//a:blip')[0]
        extensions=assemble.OxmlElement('a:extLst')
        extension=assemble.OxmlElement('a:ext')
        extension.set('uri','{96DAC541-7B7A-43D3-8B79-37D633B846F1}')
        vector=etree.Element(f'{{{svg_namespace}}}svgBlip',nsmap={'asvg':svg_namespace})
        vector.set(assemble.qn('r:embed'),relationship)
        extension.append(vector)
        extensions.append(extension)
        blip.append(extensions)
    editable.save(doc)
