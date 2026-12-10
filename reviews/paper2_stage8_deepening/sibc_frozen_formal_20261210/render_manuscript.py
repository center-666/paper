"""Build and render the independent manuscript without touching archived submissions."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt, Cm
from pypandoc import get_pandoc_path
from column_layout import apply_word, order_end_matter, tex_source
from previous_version import revised_body

HERE=Path(__file__).resolve().parent


def build(source, output):
    text=order_end_matter(source.read_text(encoding="utf8"))
    if "(figures/architecture.png)" in text:
        assets=source.parent/"figures"
        assets.mkdir(exist_ok=True)
        shutil.copyfile(HERE/"figures/architecture.png",assets/"architecture.png")
    pandoc=get_pandoc_path()
    with TemporaryDirectory(prefix="sibc-typeset-") as temp:
        work=Path(temp)
        ref=Document()
        style=ref.styles["Normal"]
        style.font.name="Times New Roman"
        style.font.size=Pt(10.5)
        style.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"),"宋体")
        for num in (1,2,3):
            st=ref.styles[f"Heading {num}"]
            st.font.name="Times New Roman"
            st.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"),"黑体")
        s=ref.sections[0]
        s.page_width,s.page_height=Cm(21),Cm(29.7)
        s.top_margin,s.bottom_margin,s.left_margin,s.right_margin=Cm(2.2),Cm(2.2),Cm(2.4),Cm(2.4)
        reference=work/"ref.docx"
        ref.save(reference)
        pdf_source=work/"columns.md"
        pdf_source.write_text(tex_source(text),encoding="utf8")
        args=[pandoc,str(pdf_source),"--from=markdown+tex_math_dollars+raw_tex","--resource-path=.","--fail-if-warnings"]
        # Formula numbering is carried as plain text in Word's display equations.
        word=re.sub(r"\\tag\{(\d+)\}",r"\\quad (\1)",text)
        md=work/"word.md"
        md.write_text(word,encoding="utf8")
        common=dict(cwd=source.parent,check=True)
        subprocess.run([pandoc,str(md),"--from=markdown+tex_math_dollars","--resource-path=.",
                        f"--reference-doc={reference}","--output",str(work/"submission.docx")],**common)
        section_columns=apply_word(work/"submission.docx")
        tex=work/"submission.tex"
        subprocess.run([*args,"--to=latex","--standalone","--template",str(HERE/"journal_template.tex"),
                        "--output",str(tex)],**common)
        for _ in range(2):
            cp=subprocess.run(["xelatex","--disable-installer","-interaction=nonstopmode","-halt-on-error",
                               "-output-directory",str(work),str(tex)],cwd=source.parent,
                               stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            if cp.returncode:
                raise RuntimeError(cp.stdout.decode("utf8",errors="replace")[-4000:])
        with ZipFile(work/"submission.docx") as z:
            xml=z.read("word/document.xml").decode()
            if "<m:oMath" not in xml:
                raise ValueError("Missing editable equations")
        directory=output/"pages"
        directory.mkdir(parents=True,exist_ok=True)
        previews=work/"previews"
        previews.mkdir()
        subprocess.run(["pdftoppm","-png","-r","120",str(work/"submission.pdf"),str(previews/"page")],check=True)
        info=subprocess.check_output(["pdfinfo",str(work/"submission.pdf")]).decode(errors="replace")
        pages=int(re.search(r"Pages:\s+(\d+)",info).group(1))
        words=Document(work/"submission.docx")
        page_checks=[]
        for i in range(1,pages+1):
            page=subprocess.check_output(["pdftotext","-f",str(i),"-l",str(i),"-enc","UTF-8",
                                          str(work/"submission.pdf"),"-"]).decode("utf8").strip()
            png=previews/("page-"+str(i).zfill(len(str(pages)))+".png")
            if not png.exists() or not page or "\ufffd" in page:
                raise ValueError(f"Invalid render or extracted text on page {i}")
            page_checks.append({"page":i,"text_characters":len(page),"png_sha256":hashlib.sha256(png.read_bytes()).hexdigest()})
        if sum(1 for _ in re.finditer(r"!\[",text))!=len(words.inline_shapes):
            raise ValueError("Word figure count differs from source")
        # Remove only previous numeric previews produced by this renderer.
        for old in directory.glob("page-*.png"):
            if re.fullmatch(r"page-\d+\.png",old.name) and not (previews/old.name).exists():
                old.unlink()
        for preview in previews.glob("page-*.png"):
            shutil.copyfile(preview,directory/preview.name)
        for ext in ("docx","pdf"):
            dest=output/(source.stem+"."+ext)
            temp_output=dest.with_suffix(dest.suffix+".new")
            shutil.copyfile(work/("submission."+ext),temp_output)
            temp_output.replace(dest)
        log=(work/"submission.log").read_text(encoding="utf8",errors="replace")
        warnings=[line for line in log.splitlines() if "Overfull" in line or "Missing character:" in line]
        checks={"source":source.name,"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
                "word_tables":len(words.tables),"word_figures":len(words.inline_shapes),"word_section_columns":section_columns,"pages":page_checks,
                "typesetting_warnings":warnings,"inspection":"render and text checks; visual inspection recorded separately"}
        (output/"render_checks.json").write_text(json.dumps(checks,indent=2)+"\n",encoding="utf8")
        print(f"Rendered {pages} pages, {len(warnings)} typesetting warnings")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--theory-proof",action="store_true")
    args=parser.parse_args()
    if args.theory_proof:
        root=HERE/"results/typesetting_check"
        root.mkdir(parents=True,exist_ok=True)
        source=root/"theory_check.md"
        source.write_text("# 固定方向安全区间偏置补偿　理论排样校样\n\n"
                          +revised_body().split("### 4.2　双容液位确认结果")[0].rstrip()+"\n",encoding="utf8")
    else:
        root=HERE/"manuscript"
        source=root/"submission.md"
    build(source,root)


if __name__=="__main__":
    main()
