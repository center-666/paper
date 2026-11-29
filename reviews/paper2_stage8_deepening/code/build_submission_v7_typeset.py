"""Typeset the v7 Markdown source as PDF and editable Word."""
# /// script
# dependencies = ["pypandoc-binary>=1.15", "python-docx>=1.1"]
# ///
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from pypandoc import get_pandoc_path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "manuscript_submission_v7.md"
PANDOC = get_pandoc_path()

def md_to_latex(text: str) -> str:
    return subprocess.run([PANDOC, "-f", "markdown-implicit_figures-smart", "-t", "latex", "--wrap=none"],
                          input=text, encoding="utf8", check=True, stdout=subprocess.PIPE).stdout


def parse_exhibits(text: str) -> tuple[str, dict[str, str]]:
    exhibits: dict[str, str] = {}
    lines = text.splitlines()
    output: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        image_match = re.fullmatch(r"!\[\]\(([^)]+)\)\{width=[^}]+\}", line.strip())
        if image_match:
            path = image_match.group(1)
            caption = lines[i + 2].strip().strip("*\\")
            english_caption = lines[i + 3].strip().strip("*\\")
            note = lines[i + 5].strip() if i + 5 < len(lines) and lines[i + 5].startswith("注：") else ""
            key = f"V7EXHIBIT{len(exhibits) + 1}TOKEN"
            figure = rf"\begin{{figure*}}[t]\centering\includegraphics[width=.98\textwidth]{{{(ROOT / path).with_suffix('.pdf').as_posix()}}}\caption*{{{md_to_latex(caption)}}}\caption*{{{md_to_latex(english_caption)}}}\captionsetup{{font=footnotesize}}\caption*{{{md_to_latex(note)}}}\end{{figure*}}"
            exhibits[key] = figure
            output.extend(["", key, ""])
            i += 6 if note else 4
            continue
        if line.startswith("**表"):
            caption = line.strip().strip("*\\")
            english_caption = lines[i + 1].strip().strip("*\\")
            table_lines: list[str] = []
            j = i + 3
            while j < len(lines) and lines[j].startswith("|"):
                table_lines.append(lines[j])
                j += 1
            rows = []
            for row in table_lines:
                if re.fullmatch(r"[|:\- ]+", row):
                    continue
                rows.append([cell.strip() for cell in row.strip("|").split("|")])
            ncol = len(rows[0])
            spec = "l" + "r" * (ncol - 1)
            latex_rows = [" & ".join(md_to_latex(cell).strip() for cell in row) for row in rows]
            key = f"V7EXHIBIT{len(exhibits) + 1}TOKEN"
            table = (rf"\begin{{table*}}[t]\centering\scriptsize\caption*{{{md_to_latex(caption)}}}\caption*{{{md_to_latex(english_caption)}}}"
                     + r"\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.12}"
                     + rf"\begin{{tabular*}}{{\textwidth}}{{@{{\extracolsep{{\fill}}}}{spec}@{{}}}}\toprule "
                     + latex_rows[0] + r"\tabularnewline\midrule " + r"\tabularnewline ".join(latex_rows[1:])
                     + r"\tabularnewline\bottomrule\end{tabular*}"
                     + r"\end{table*}")
            exhibits[key] = table
            output.extend(["", key, ""])
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and lines[j].startswith("注："):
                note = md_to_latex(lines[j]).strip()
                exhibits[key] = table.removesuffix(r"\end{table*}") + r"\caption*{" + note + r"}\end{table*}"
                j += 1
                output.append("")
            i = j
            continue
        output.append(line)
        i += 1
    return "\n".join(output), exhibits


LATEX_PREAMBLE = r"""\documentclass[a4paper,twocolumn,UTF8,fontset=windows,zihao=5]{ctexart}
\usepackage[left=18mm,right=18mm,top=20mm,bottom=20mm,columnsep=7mm]{geometry}
\usepackage{amsmath,amssymb,array,booktabs,graphicx,setspace,caption,hyperref}
\setmainfont{Times New Roman}
\hypersetup{hidelinks,pdfauthor={},pdftitle={基于幅值区间的事件触发偏置补偿方法}}
\setcounter{secnumdepth}{-1}
\ctexset{section={format=\centering\heiti\zihao{3},beforeskip=10pt,afterskip=5pt},subsection={format=\heiti\zihao{4},beforeskip=7pt,afterskip=3pt}}
\setstretch{1.24}
\raggedbottom\setlength{\emergencystretch}{1.5em}\setlength{\parindent}{2em}\setlength{\parskip}{1pt plus .2pt}
\setlength{\abovedisplayskip}{4pt plus 1pt minus 1pt}\setlength{\belowdisplayskip}{4pt plus 1pt minus 1pt}
\setlength{\textfloatsep}{8pt plus 2pt minus 2pt}\setlength{\dbltextfloatsep}{8pt plus 2pt minus 2pt}
\setlength{\floatsep}{6pt plus 2pt minus 2pt}\setlength{\dblfloatsep}{6pt plus 2pt minus 2pt}
\renewcommand{\topfraction}{0.92}\renewcommand{\dbltopfraction}{0.92}
\renewcommand{\textfraction}{0.06}\renewcommand{\floatpagefraction}{0.75}\renewcommand{\dblfloatpagefraction}{0.75}
\setcounter{topnumber}{3}\setcounter{dbltopnumber}{2}\setcounter{totalnumber}{5}
\captionsetup{font=small,labelfont=bf,labelsep=quad}
\newcommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\begin{document}
"""


def build_pdf(text: str, out: Path) -> None:
    # Isolate the bilingual title block from the two-column body.
    title = text.splitlines()[0].removeprefix("# ")
    abstract = re.search(r"\*\*摘　要\*\*\s*(.*?)\n\n\*\*关键词\*\*", text, re.S).group(1)
    keywords = re.search(r"\*\*关键词\*\*\s*(.*?)\n\n\*\*中图分类号", text, re.S).group(1)
    class_code = re.search(r"\*\*中图分类号\*\*\s*(.*?)\n", text).group(1)
    title_block = (r"\twocolumn[{\centering\heiti\zihao{2} " + md_to_latex(title) + r"\par\vspace{4pt}"
                   + r"\small\noindent\textbf{摘　要}\quad " + md_to_latex(abstract)
                   + r"\par\smallskip\noindent\textbf{关键词}\quad " + md_to_latex(keywords)
                   + r"\par\smallskip\noindent\textbf{中图分类号}\quad " + md_to_latex(class_code)
                   + r"\par\vspace{4pt}}]")
    class_line_end = text.index("\n", re.search(r"\*\*\u4e2d\u56fe\u5206\u7c7b\u53f7\*\*", text).start())
    body = text[class_line_end:].strip()
    english_start = body.index("## Interval-Based Compensation")
    english = body[english_start:]
    body = body[:english_start]
    body, exhibits = parse_exhibits(body)
    algorithm = re.search(r"(?ms)^\*\*算法1.*?^\*\*输出\*\*[^\n]*", body)
    if algorithm:
        title, details = algorithm.group().split("\n", 1)
        frame = r"\par\noindent\begin{minipage}{\columnwidth}\small\hrule\smallskip "
        frame += md_to_latex(title.rstrip(chr(92))).strip() + r"\par\smallskip\hrule\smallskip "
        frame += md_to_latex(details).strip() + r"\par\smallskip\hrule\end{minipage}\par"
        body = body[:algorithm.start()] + "V7ALGORITHMTOKEN" + body[algorithm.end():]
        exhibits["V7ALGORITHMTOKEN"] = frame
    # Place the architecture figure after the system description. Keep figures 2 and 3 on separate pages.
    for tag in ("V7EXHIBIT1TOKEN", "V7EXHIBIT3TOKEN", "V7EXHIBIT4TOKEN"):
        body = body.replace(tag, "")
    body = body.replace("## 2", "\n\nV7EXHIBIT1TOKEN\n\n## 2", 1)
    body = body.replace("### 4.2", "\n\nV7EXHIBIT3TOKEN\n\n### 4.2", 1)
    body = body.replace("### 4.3", "\n\nV7EXHIBIT4TOKEN\n\n### 4.3", 1)
    latex_body = md_to_latex(body)
    for key, value in exhibits.items():
        latex_body = latex_body.replace(key, value)

    en_title = english.splitlines()[0].removeprefix("## ")
    en_abstract = re.search(r"\*\*Abstract\*\*\s*(.*?)\n\n\*\*Key words\*\*", english, re.S).group(1)
    en_keywords = re.search(r"\*\*Key words\*\*\s*(.*?)\n\n## 参考文献", english, re.S).group(1)
    refs = english.split("## 参考文献", 1)[1]
    # Keep the English abstract and references in normal two-column flow after the conclusion.
    latex_end = (r"\section*{" + md_to_latex(en_title) + r"}\noindent\textbf{Abstract}\quad "
                 + md_to_latex(en_abstract) + r"\par\smallskip\noindent\textbf{Key words}\quad "
                 + md_to_latex(en_keywords) + r"\section*{参考文献}" + md_to_latex(refs)
                 + r"\end{document}")
    tex = out.parent / "manuscript_v7.tex"
    tex.write_text(LATEX_PREAMBLE + title_block + latex_body + latex_end, encoding="utf8")
    for _ in range(2):
        proc = subprocess.run(["xelatex", "-halt-on-error", "-interaction=batchmode",
                               "-output-directory=" + str(out.parent), str(tex)],
                              cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if proc.returncode:
            log = (out.parent / "manuscript_v7.log").read_text(encoding="utf8", errors="replace")
            raise RuntimeError(log[-6000:])
    out.write_bytes((out.parent / "manuscript_v7.pdf").read_bytes())


def set_font(style, east: str, size: float) -> None:
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), east)


def build_docx(text: str, output: Path) -> None:
    def word_gathered(match: re.Match[str]) -> str:
        inner = match.group(1).replace("&", " ")
        return r"\begin{gathered}" + inner + r"\end{gathered}"

    clean = re.sub(r"\\begin\{aligned\}(.*?)\\end\{aligned\}", word_gathered, text, flags=re.S)
    with TemporaryDirectory(prefix="paper2-v7-docx-") as temp_name:
        temp = Path(temp_name)
        raw = temp / "raw.docx"
        subprocess.run([PANDOC, "-f", "markdown-implicit_figures-smart", "-t", "docx", "--wrap=none", "-o", str(raw)],
                       input=clean, encoding="utf8", check=True, cwd=ROOT)
        doc = Document(raw)
        doc.core_properties.author = ""
        doc.core_properties.title = "基于幅值区间的事件触发偏置补偿方法"
        sec = doc.sections[0]
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin = sec.right_margin = Cm(1.8)
        sec.top_margin = sec.bottom_margin = Cm(2.0)
        cols = sec._sectPr.find(qn("w:cols"))
        if cols is None:
            cols = OxmlElement("w:cols")
            sec._sectPr.append(cols)
        cols.set(qn("w:num"), "2")
        cols.set(qn("w:space"), "397")
        normal = doc.styles["Normal"]
        set_font(normal, "宋体", 10.5)
        normal.paragraph_format.line_spacing = Pt(14)
        normal.paragraph_format.space_after = Pt(0)
        normal.paragraph_format.first_line_indent = Pt(21)
        for level, size in [(1, 16), (2, 14), (3, 12)]:
            style = doc.styles[f"Heading {level}"]
            set_font(style, "黑体", size)
            style.paragraph_format.first_line_indent = Pt(0)
            style.paragraph_format.keep_with_next = True
        for para in doc.paragraphs:
            if para.style.name == "Heading 1":
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if para.text.startswith(("图", "Fig.", "表", "Table", "算法", "Algorithm", "注：", "参考文献")):
                para.paragraph_format.first_line_indent = Pt(0)
            if para.text.startswith(("表", "Table")):
                para.paragraph_format.keep_with_next = True
            if para.text.startswith("注："):
                para.paragraph_format.keep_together = True
            if para._p.xpath(".//w:drawing"):
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                para.paragraph_format.first_line_indent = Pt(0)
                para.paragraph_format.keep_with_next = True
        for image in doc.inline_shapes:
            width = Cm(16)
            image.height = int(image.height * width / image.width)
            image.width = width
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        para.paragraph_format.first_line_indent = Pt(0)
                        para.paragraph_format.line_spacing = 1.0
                        for run in para.runs:
                            run.font.size = Pt(8.5)

        # Put full-width figures and tables in continuous one-column sections.
        body = doc.element.body
        children = list(body.iterchildren())
        index_by_id = {id(node): index for index, node in enumerate(children)}
        wide_blocks: list[tuple[int, int]] = []
        for para in doc.paragraphs:
            if para._p.getparent() is not body or not para._p.xpath(".//w:drawing"):
                continue
            start = index_by_id[id(para._p)]
            end = start
            if start + 1 < len(children) and children[start + 1].tag == qn("w:p"):
                end = start + 1
                if end + 1 < len(children) and "注：" in "".join(children[end + 1].itertext()):
                    end += 1
            wide_blocks.append((start, end))
        for table in doc.tables:
            if table._tbl.getparent() is not body:
                continue
            end = index_by_id[id(table._tbl)]
            start = end - 1 if end and children[end - 1].tag == qn("w:p") else end
            wide_blocks.append((start, end))

        base_sect_pr = deepcopy(body.sectPr)

        def section_marker(column_count: int):
            marker = OxmlElement("w:p")
            ppr = OxmlElement("w:pPr")
            sect_pr = deepcopy(base_sect_pr)
            sect_type = sect_pr.find(qn("w:type"))
            if sect_type is None:
                sect_type = OxmlElement("w:type")
                sect_pr.insert(0, sect_type)
            sect_type.set(qn("w:val"), "continuous")
            cols = sect_pr.find(qn("w:cols"))
            if cols is None:
                cols = OxmlElement("w:cols")
                sect_pr.append(cols)
            cols.set(qn("w:num"), str(column_count))
            cols.set(qn("w:space"), "397")
            ppr.append(sect_pr)
            marker.append(ppr)
            return marker

        for start, end in sorted(wide_blocks, reverse=True):
            body.insert(start, section_marker(2))
            body.insert(end + 2, section_marker(1))
        final_cols = body.sectPr.find(qn("w:cols"))
        if final_cols is None:
            final_cols = OxmlElement("w:cols")
            body.sectPr.append(final_cols)
        final_cols.set(qn("w:num"), "2")
        final_cols.set(qn("w:space"), "397")
        doc.save(output)


def main() -> None:
    text = SOURCE.read_text(encoding="utf8")
    with TemporaryDirectory(prefix="paper2-v7-build-") as temp_name:
        temporary_pdf = Path(temp_name) / "manuscript_submission_v7.pdf"
        build_pdf(text, temporary_pdf)
        SOURCE.with_suffix(".pdf").write_bytes(temporary_pdf.read_bytes())
    build_docx(text, ROOT / "manuscript_submission_v7.docx")


if __name__ == "__main__":
    main()
