"""Verify rendered images stay inside the previous submission's printable body."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import pymupdf

HERE=Path(__file__).resolve().parent
PT_PER_MM=72/25.4
NS={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "wp":"http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"}


def check_pdf(path,expected):
    images=[]
    with pymupdf.open(path) as document:
        for page in document:
            # 6.3 inch centered text block, 20 mm vertical margins, as in previous PDF.
            left=(page.rect.width-6.3*72)/2
            outer=pymupdf.Rect(left,20*PT_PER_MM,page.rect.width-left,page.rect.height-20*PT_PER_MM)
            for image in page.get_image_info():
                rect=pymupdf.Rect(image["bbox"])
                margins=[rect.x0-outer.x0,rect.y0-outer.y0,outer.x1-rect.x1,outer.y1-rect.y1]
                # Page box and TeX units differ slightly after PDF serialization.
                if min(margins)<-.10:
                    raise ValueError(f"Figure crosses body boundary on page {page.number+1}: {margins}")
                images.append({"page":page.number+1,"bbox_pt":list(rect),"text_body_pt":list(outer),
                               "margin_left_top_right_bottom_pt":margins})
    if len(images)!=expected:
        raise ValueError(f"Expected {expected} displayed images, found {len(images)} in {path.name}")
    return images


def audit(root,stem):
    source=(root/(stem+".md")).read_text(encoding="utf8")
    count=sum(line.startswith("![") for line in source.splitlines())
    with ZipFile(root/(stem+".docx")) as z:
        xml=ET.fromstring(z.read("word/document.xml"))
    seq=[]
    images=[]
    numkey="{"+NS["w"]+"}num"
    for node in xml.find("w:body",NS):
        seq.extend(node.findall(".//wp:inline/wp:extent",NS))
        pr=node.find("w:pPr/w:sectPr",NS) if node.tag!="{"+NS["w"]+"}sectPr" else node
        if pr is None:
            continue
        cols=int(pr.find("w:cols",NS).get(numkey,"1"))
        for ext in seq:
            w,h=int(ext.get("cx"))/12700,int(ext.get("cy"))/12700
            if cols!=1 or w>6.3*72+.1 or h>842-40*PT_PER_MM+.1:
                raise ValueError("Word figure is not in a fitting full-width section")
            images.append({"width_pt":w,"height_pt":h,"section_columns":cols})
        seq=[]
    if len(images)!=count or seq:
        raise ValueError("Missing or unassigned Word figure")
    result={"source_figures":count,"PDF":check_pdf(root/(stem+".pdf"),count),"Word":images,
            "horizontal_body_inches":6.3,"vertical_margin_mm":20,"geometry_comparison_tolerance_pt":.10}
    path=root/"figure_bounds.json"
    path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(f"{stem}: verified {count} PDF and Word figure boundaries")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder")
    parser.add_argument("stem")
    args=parser.parse_args()
    audit(HERE/args.folder,args.stem)
