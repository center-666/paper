"""Typeset the final manuscript source as PDF and editable Word."""
# /// script
# dependencies = ["pypandoc-binary>=1.15", "python-docx>=1.1"]
# ///
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory, gettempdir

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from pypandoc import get_pandoc_path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "manuscript_submission_final.md"
PANDOC = get_pandoc_path()
ENGLISH_TITLE = "Constant-Bias Compensation in Stochastic Event-Triggered Remote State Estimation"

def md_to_latex(text: str) -> str:
    return subprocess.run([PANDOC, "-f", "markdown-implicit_figures-smart", "-t", "latex", "--wrap=none"],
                          input=text, encoding="utf8", check=True, stdout=subprocess.PIPE).stdout


def validate_source(text: str) -> None:
    if "??" in text:
        raise ValueError("The manuscript source contains an encoding placeholder.")

    expected_figures = [
        "submission_evidence/final_figures/architecture.png",
        "submission_evidence/final_figures/two_tank_dynamics.png",
        "submission_evidence/final_figures/mean_cumulative_gain.png",
    ]
    figure_paths = re.findall(r"!\[\]\(([^)]+\.png)\)", text)
    if figure_paths != expected_figures:
        raise ValueError(f"Unexpected figure order or count: {figure_paths}")
    for image_path in figure_paths:
        if not (ROOT / image_path).is_file() or not (ROOT / Path(image_path).with_suffix(".pdf")).is_file():
            raise FileNotFoundError(f"Both PNG and vector PDF are required for {image_path}")

    if text.count("**图") != 3 or text.count("**Fig.") != 3:
        raise ValueError("The final source must contain three bilingual figure captions.")
    if text.count("**表") != 2 or text.count("**Table") != 2:
        raise ValueError("The final source must contain two bilingual table captions.")
    if ENGLISH_TITLE not in text:
        raise ValueError("The English title heading is missing or misspelled.")
    if "J =" not in text or "\\mathcal W" not in text:
        raise ValueError("The cumulative actual-improvement definition is missing.")
    if "输出限幅未激活" not in text:
        raise ValueError("Corollary 2 is missing the inactive-output-limit condition.")
    for removed_term in ("FI-d", "漂移松弛", "1202", "decay_2panel"):
        if removed_term in text:
            raise ValueError(f"A removed bias-decay item remains in the final source: {removed_term}")
    if re.search(r"(?m)^### 4\.3|图\s*4|Fig\.\s*4", text):
        raise ValueError("The removed Section 4.3 or Figure 4 remains in the final source.")

    references = text.split("## 参考文献", 1)[1].split("## " + ENGLISH_TITLE, 1)[0]
    entries = re.findall(r"(?m)^\[(\d{1,2})\]\t(.+)$", references)
    if len(entries) != 27:
        raise ValueError("The final source must retain all 27 references.")
    for _, entry in entries:
        doi = re.search(r"DOI:\s*(.+)$", entry)
        if doi and any(character.isspace() for character in doi.group(1)):
            raise ValueError("A DOI contains an embedded space.")


def references_to_latex(references: str) -> str:
    formatted = []
    for line in references.splitlines():
        match = re.match(r"^\[(\d{1,2})\]\t(.+)$", line)
        if match is None:
            continue
        number, content = match.groups()
        rendered = md_to_latex(content).strip()
        rendered = re.sub(
            r"DOI:\s*(10\.[A-Za-z0-9./-]+)",
            lambda doi: r"\mbox{DOI: \url{" + doi.group(1).rstrip(".") + "}.}",
            rendered,
        )
        formatted.append(
            r"\noindent\begin{minipage}{\linewidth}\noindent\hangindent=2.2em\hangafter=1"
            + r"\makebox[2.2em][l]{[" + number + r"]}" + rendered
            + r"\par\end{minipage}\par\vspace{1.4pt}"
        )
    if len(formatted) != 27:
        raise ValueError(f"Expected 27 formatted references, found {len(formatted)}")
    return "\n".join(formatted)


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
            j = i + 4
            note = ""
            if j < len(lines) and lines[j].startswith("注："):
                note = lines[j]
                j += 1
            key = f"V12EXHIBIT{len(exhibits) + 1}TOKEN"
            width = re.search(r'width="([\d.]+in)"', line).group(1)
            caption_lines = [md_to_latex(c).strip() for c in (caption, english_caption, note) if c]
            exhibits[key] = (r"\begin{minipage}{\textwidth}\centering\small"
                             + rf"\includegraphics[width={width}]{{{(ROOT/path).with_suffix('.pdf').as_posix()}}}\par "
                             + r"\vspace{3pt}\footnotesize " + r"\par ".join(caption_lines) + r"\end{minipage}")
            output.extend(["", key, ""])
            i = j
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
            fractions = [.13,.14,.13,.20,.17,.23] if "表1" in caption else [.20,.09,.15,.15,.24,.17]
            spec = "@{}" + "".join(
                rf">{{\centering\arraybackslash}}p{{\dimexpr {part}\textwidth-6pt\relax}}"
                for part in fractions) + "@{}"
            latex_rows = []
            for row_index, row in enumerate(rows):
                cells = []
                for column_index, cell in enumerate(row):
                    rendered = r"\mbox{\rmfamily -}" if cell == "-" else md_to_latex(cell).strip()
                    cells.append(rendered)
                latex_rows.append(" & ".join(cells))
            key = f"V12EXHIBIT{len(exhibits) + 1}TOKEN"
            table = (r"\begin{table*}[t]\centering"
                     + r"\captionsetup{position=top,font=footnotesize,skip=2pt,justification=centering,singlelinecheck=false}"
                     + r"\caption*{" + md_to_latex(caption).strip() + r"\par "
                     + md_to_latex(english_caption).strip() + r"}\scriptsize "
                     + r"\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.12}"
                     + rf"\begin{{tabular*}}{{\textwidth}}{{{spec}}}\toprule "
                     + latex_rows[0] + r"\tabularnewline\midrule " + r"\tabularnewline ".join(latex_rows[1:])
                     + r"\tabularnewline\bottomrule\end{tabular*}"
                     + r"\end{table*}")
            exhibits[key] = table
            output.extend(["", key, ""])
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and lines[j].startswith("注："):
                note = md_to_latex(lines[j]).strip()
                exhibits[key] = table.removesuffix(r"\end{table*}") + r"\par\smallskip\raggedright " + note + r"\end{table*}"
                j += 1
                output.append("")
            i = j
            continue
        output.append(line)
        i += 1
    return "\n".join(output), exhibits


LATEX_PREAMBLE = r"""\documentclass[a4paper,UTF8,fontset=windows,zihao=5]{ctexart}
\usepackage[textwidth=6.3in,top=20mm,bottom=20mm,columnsep=10mm]{geometry}
\usepackage{amsmath,amssymb,array,booktabs,graphicx,setspace,caption,hyperref,multicol,float,bm}
\setmainfont{Times New Roman}
\setCJKmainfont{SimSun}[BoldFont=SimHei]
\xeCJKsetup{PunctStyle=plain}
\makeatletter
% Tables occupy the full text width between multicols blocks.
% Preserve the required table*[t] source block and keep its contents indivisible.
% H places this single grouped table at its marked source location in multicols.
\renewenvironment{table*}[1][t]{\table[H]}{\endtable}
\renewcommand\normalsize{\@setfontsize\normalsize{10bp}{14.75bp}}
\renewcommand\small{\@setfontsize\small{9bp}{12bp}}
\renewcommand\footnotesize{\@setfontsize\footnotesize{8.8bp}{11.4bp}}
\renewcommand\scriptsize{\@setfontsize\scriptsize{8.8bp}{11.4bp}}
\makeatother
\hypersetup{hidelinks,pdfauthor={},pdftitle={随机事件触发远程状态估计中的恒定偏置补偿}}
\setcounter{secnumdepth}{-1}
\ctexset{section={format=\centering\heiti\fontsize{12}{16}\selectfont,beforeskip=10pt,afterskip=5pt},subsection={format=\heiti\fontsize{10.5}{14}\selectfont,beforeskip=7pt,afterskip=3pt}}
\setstretch{1.0}\normalsize
\setlength{\columnsep}{10mm}\setlength{\multicolsep}{5pt}\tolerance=2600
\raggedbottom\raggedcolumns\setlength{\emergencystretch}{1.5em}\setlength{\parindent}{2em}\setlength{\parskip}{1pt plus .2pt}
\setlength{\abovedisplayskip}{4pt plus 1pt minus 1pt}\setlength{\belowdisplayskip}{4pt plus 1pt minus 1pt}
\setlength{\textfloatsep}{8pt plus 2pt minus 2pt}\setlength{\dbltextfloatsep}{8pt plus 2pt minus 2pt}
\setlength{\intextsep}{0pt}
\setlength{\floatsep}{6pt plus 2pt minus 2pt}\setlength{\dblfloatsep}{6pt plus 2pt minus 2pt}
\renewcommand{\topfraction}{0.85}\renewcommand{\dbltopfraction}{0.85}
\renewcommand{\textfraction}{0.10}\renewcommand{\floatpagefraction}{0.75}\renewcommand{\dblfloatpagefraction}{0.75}
\setcounter{topnumber}{3}\setcounter{dbltopnumber}{2}\setcounter{totalnumber}{5}
\captionsetup{font=small,labelfont=bf,labelsep=quad}
\newcommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\begin{document}
"""


def build_pdf(text: str, out: Path) -> None:
    # Isolate the bilingual title block from the two-column body.
    title = text.splitlines()[0].removeprefix("# ")
    abstract = re.search(r"\*\*摘要：\*\*\s*(.*?)\n\n\*\*关键词：\*\*", text, re.S).group(1)
    keywords = re.search(r"\*\*关键词：\*\*\s*(.*?)\n\n\*\*中图分类号：", text, re.S).group(1)
    class_code = re.search(r"\*\*中图分类号：\*\*\s*(.*?)\n", text).group(1)
    title_block = (r"\begingroup\centering\heiti\fontsize{18}{22}\selectfont " + md_to_latex(title) + r"\par\endgroup\smallskip "
                   + r"\small\noindent\textbf{摘要：} " + md_to_latex(abstract)
                   + r"\par\smallskip\noindent\textbf{关键词：} " + md_to_latex(keywords)
                   + r"\par\smallskip\noindent\textbf{中图分类号：} " + md_to_latex(class_code)
                   + r"\par\normalsize\begin{multicols}{2}")
    class_line_end = text.index("\n", re.search(r"\*\*中图分类号：\*\*", text).start())
    body = text[class_line_end:].strip()
    reference_start = body.index("## 参考文献")
    english_start = body.index("## " + ENGLISH_TITLE)
    references = body[reference_start:english_start].split("\n",1)[1]
    english = body[english_start:]
    body = body[:reference_start]
    body, exhibits = parse_exhibits(body)
    # Show the system diagram after introducing the correction and before the risk derivation.
    architecture_key = next(key for key, value in exhibits.items() if "architecture.pdf" in value)
    body = body.replace(f"\n{architecture_key}\n", "\n", 1)
    body = body.replace("\n给定真参数 ", f"\n{architecture_key}\n\n给定真参数 ", 1)
    dynamics_key = next(key for key, value in exhibits.items() if "two_tank_dynamics.pdf" in value)
    # Introduce the panels before the plot and report the observed response after it.
    body = re.sub(
        rf"(图2展示[^\n]+?)(第511拍[^\n]+)\n+{dynamics_key}\n+",
        lambda match: f"{match[1]}\n\n{dynamics_key}\n\n{match[2]}\n\n",
        body,
        count=1,
    )
    algorithm = re.search(
        r"(?ms)^(在同一方向认证与输出限幅框架下[^\n]+)\n\n(\*\*算法1[^\n]+)\n(.*?^\*\*输出\*\*[^\n]*)",
        body,
    )
    if algorithm:
        explanation, title, details = algorithm.groups()
        frame = r"\par\noindent\begin{minipage}{\linewidth}"
        frame += md_to_latex(explanation).strip() + r"\par\smallskip\small\noindent\hrule\smallskip "
        frame += md_to_latex(title.rstrip(chr(92))).strip() + r"\par\smallskip\hrule\smallskip "
        frame += md_to_latex(details).strip() + r"\par\smallskip\hrule\end{minipage}\par\smallskip"
        body = body[:algorithm.start()] + "V12ALGORITHMTOKEN" + body[algorithm.end():]
        exhibits["V12ALGORITHMTOKEN"] = frame
    coverage_note = re.search(r"(?m)^引理2给出预设更新时刻集合上的同时覆盖性[^\n]+", body)
    if coverage_note:
        body = body[:coverage_note.start()] + "COVERAGENOTETOKEN" + body[coverage_note.end():]
        exhibits["COVERAGENOTETOKEN"] = (
            r"\begin{samepage}" + md_to_latex(coverage_note[0]).strip() + r"\par\end{samepage}"
        )
    intro, chapters = body.split("## 1　", 1)
    latex_body = md_to_latex(intro) + md_to_latex("## 1　" + chapters)
    for key, value in exhibits.items():
        if "EXHIBIT" in key:
            break_before = r"\vspace{6pt}" if r"\begin{table*}" in value and "Table 2" in value else ""
            no_indent = "" if value.startswith(r"\begin{table*}") else r"\noindent "
            value = (r"\end{multicols}" + break_before + no_indent + value
                     + r"\par\vspace{6pt}\begin{multicols}{2}")
        latex_body = latex_body.replace(key, value)
    en_title = english.splitlines()[0].removeprefix("## ")
    title_first, title_second = en_title.split(" in Stochastic ", 1)
    en_title_tex = md_to_latex(title_first).strip() + r"\newline " + md_to_latex("in Stochastic " + title_second).strip()
    en_abstract = re.search(r"\*\*Abstract:\*\*\s*(.*?)\n\n\*\*Key words:\*\*", english, re.S).group(1)
    en_keywords = english.split("**Key words:**",1)[1].strip()
    latex_end = (r"\end{multicols}\setlength{\columnsep}{7mm}\begin{multicols}{2}\section*{参考文献}{\fontsize{9.4}{13.5}\selectfont\setlength{\parskip}{0pt}\urlstyle{same} "
                 + references_to_latex(references) + r"}\end{multicols}"
                 + r"\par\medskip\noindent\begin{minipage}{\textwidth}\begingroup\centering\fontsize{8.3}{9.5}\selectfont "
                 + r"{\bfseries\fontsize{11}{13}\selectfont "
                 + en_title_tex
                 + r"\par}\smallskip "
                 + r"Author(s): \underline{\hspace{40mm}}\par "
                 + r"Affiliation(s): \underline{\hspace{60mm}}\par\endgroup\smallskip "
                 + r"\raggedright\fontsize{10}{14}\selectfont "
                 + r"\textbf{Abstract:} " + md_to_latex(en_abstract)
                 + r"\par\smallskip\textbf{Key words:} " + md_to_latex(en_keywords)
                 + r"\par\end{minipage}\end{document}")
    tex = out.parent / "manuscript_submission_final.tex"
    tex.write_text(LATEX_PREAMBLE + title_block + latex_body + latex_end, encoding="utf8")
    for _ in range(2):
        proc = subprocess.run(["xelatex", "--disable-installer", "-halt-on-error", "-interaction=batchmode",
                               "-output-directory=" + str(out.parent), str(tex)],
                              cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if proc.returncode:
            log = (out.parent / "manuscript_submission_final.log").read_text(encoding="utf8", errors="replace")
            raise RuntimeError(log[-6000:])
    log = tex.with_suffix(".log").read_text(encoding="utf8", errors="replace")
    for line in log.splitlines():
        if "Overfull" in line or "Missing character:" in line:
            print(line)
    validation = Path(gettempdir()) / "paper2-final-validation"
    validation.mkdir(exist_ok=True)
    (validation / "build.log").write_text(log, encoding="utf8")
    (validation / "layout.tex").write_text(tex.read_text(encoding="utf8"), encoding="utf8")
    out.write_bytes((out.parent / "manuscript_submission_final.pdf").read_bytes())


def set_font(style, east: str, size: float) -> None:
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), east)


def build_docx(text: str, output: Path) -> None:
    # Place Figure 1 next to the output model so it can fit before the risk derivation.
    architecture = re.search(
        r"(?ms)^!\[\]\([^\n]+/architecture\.png\)[^\n]*\n\n.*?^注：[^\n]+",
        text,
    )
    if architecture:
        text = text[:architecture.start()] + text[architecture.end():]
        text = text.replace("\n给定真参数 ", f"\n{architecture[0]}\n\n给定真参数 ", 1)

    def word_gathered(match: re.Match[str]) -> str:
        inner = re.sub(
            r"\\begin\{(bmatrix|cases)\}.*?\\end\{\1\}|&",
            lambda part: " " if part[0] == "&" else part[0],
            match.group(1), flags=re.S,
        )
        return r"\begin{gathered}" + inner + r"\end{gathered}"

    clean = re.sub(r"\\begin\{aligned\}(.*?)\\end\{aligned\}", word_gathered, text, flags=re.S)
    def word_numbered_display(match: re.Match[str]) -> str:
        tagged = re.fullmatch(r"(.*)\\tag\{(\d+)\}\s*", match[1], flags=re.S)
        if tagged is None:
            return match[0]
        equation, number = tagged.groups()
        label = rf"\ \text{{({number})}}"
        trailing = r"\end{gathered}"
        equation = equation.strip()
        if equation.endswith(trailing):
            equation = equation.removesuffix(trailing).rstrip() + label + trailing
        else:
            equation += label
        return f"$$\n{equation}\n$$"

    # Pandoc converts display equations to editable OMML and discards TeX tags.
    clean = re.sub(r"\$\$(.*?)\$\$", word_numbered_display, clean, flags=re.S)
    # Preserve the matrix columns when stripping alignment markers for Word.
    clean = re.sub(r"(?m)^(\*\*(?:图\d|表\d|Fig\.|Table).+?\*\*)\n(?=\*\*|注：)", r"\1  \n", clean)
    clean = re.sub(r"(?m)^(\*\*(?:算法1|Algorithm 1)[^\n]+\*\*)$", r"\1  ", clean)
    with TemporaryDirectory(prefix="paper2-final-docx-") as temp_name:
        temp = Path(temp_name)
        raw = temp / "raw.docx"
        subprocess.run([PANDOC, "-f", "markdown-implicit_figures-smart", "-t", "docx", "--wrap=none", "-o", str(raw)],
                       input=clean, encoding="utf8", check=True, cwd=ROOT)
        doc = Document(raw)
        for paragraph in doc.paragraphs:
            match = re.match(r"^\[(\d{1,2})\]\s+(.+)$", paragraph.text)
            if match is None:
                continue
            number, content = match.groups()
            for run in list(paragraph.runs):
                paragraph._p.remove(run._r)
            paragraph.add_run(f"[{number}]\t{content}")
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            paragraph.paragraph_format.left_indent = Cm(.75)
            paragraph.paragraph_format.first_line_indent = Cm(-.75)
            paragraph.paragraph_format.tab_stops.add_tab_stop(Cm(.75), WD_TAB_ALIGNMENT.LEFT)
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.keep_together = True
            paragraph.paragraph_format.line_spacing = Pt(11)
        doc.core_properties.author = ""
        doc.core_properties.title = "随机事件触发远程状态估计中的恒定偏置补偿"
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
        normal.paragraph_format.line_spacing = Pt(13.5)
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
            is_exhibit_title = re.match(r"^(?:[图表]\d+　|Fig\. \d+　|Table \d+　)", para.text)
            if is_exhibit_title or para.text.startswith(("算法", "Algorithm", "注：", "参考文献")):
                para.paragraph_format.first_line_indent = Pt(0)
            if is_exhibit_title:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                para.paragraph_format.keep_with_next = True
            if para.text.startswith("注："):
                para.paragraph_format.keep_together = True
            if para._p.xpath(".//w:drawing"):
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                para.paragraph_format.first_line_indent = Pt(0)
                para.paragraph_format.line_spacing = 1.0
                para.paragraph_format.keep_together = True
                para.paragraph_format.keep_with_next = True
            elif para._p.xpath(".//m:oMathPara"):
                para.paragraph_format.line_spacing = 1.0
        for image in doc.inline_shapes:
            width = Cm(16.002)
            image.height = int(image.height * width / image.width)
            image.width = width
        for table in doc.tables:
            for row_number, row in enumerate(table.rows):
                no_split = OxmlElement("w:cantSplit")
                row._tr.get_or_add_trPr().append(no_split)
                for cell in row.cells:
                    for para in cell.paragraphs:
                        para.paragraph_format.first_line_indent = Pt(0)
                        para.paragraph_format.line_spacing = 1.0
                        para.paragraph_format.keep_with_next = row_number + 1 < len(table.rows)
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
            if end + 1 < len(children) and "注：" in "".join(children[end + 1].itertext()):
                for cell in table.rows[-1].cells:
                    for para in cell.paragraphs:
                        para.paragraph_format.keep_with_next = True
                end += 1
            wide_blocks.append((start, end))

        base_sect_pr = deepcopy(body.sectPr)

        def section_marker(column_count: int):
            marker = OxmlElement("w:p")
            ppr = OxmlElement("w:pPr")
            spacing = OxmlElement("w:spacing")
            for name, value in (("before", "0"), ("after", "0"), ("line", "20"), ("lineRule", "exact")):
                spacing.set(qn(f"w:{name}"), value)
            ppr.append(spacing)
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
        metadata = next(para for para in doc.paragraphs if para.text.startswith("中图分类号"))
        metadata._p.addnext(section_marker(1))
        for para in doc.paragraphs[:4]:
            para.paragraph_format.first_line_indent = Pt(0)
        final_cols = body.sectPr.find(qn("w:cols"))
        if final_cols is None:
            final_cols = OxmlElement("w:cols")
            body.sectPr.append(final_cols)
        final_cols.set(qn("w:num"), "2")
        final_cols.set(qn("w:space"), "397")

        # Remove template theme-font overrides and give every text style explicit fonts.
        for style in doc.styles:
            if hasattr(style, "font"):
                set_font(style, "宋体", 10.5)
        for level, size in [(1, 16), (2, 14), (3, 12)]:
            set_font(doc.styles[f"Heading {level}"], "黑体", size)
        for fonts in doc.styles.element.xpath(".//w:rFonts"):
            for key in list(fonts.attrib):
                if key.lower().endswith("theme"):
                    del fonts.attrib[key]
            for key, val in [("ascii","Times New Roman"),("hAnsi","Times New Roman"),("eastAsia","宋体"),("cs","Times New Roman")]:
                if key != "eastAsia" or fonts.get(qn("w:eastAsia")) is None:
                    fonts.set(qn("w:"+key),val)
        for para in doc.paragraphs:
            is_caption = para.text.startswith("注：") or re.match(
                r"^(?:[图表]\d+　|Fig\. \d+　|Table \d+　)", para.text,
            )
            is_heading = para.style.name.startswith("Heading")
            is_reference = re.match(r"^\[\d{1,2}\]\t", para.text) is not None
            if is_caption:
                para.paragraph_format.line_spacing = Pt(12)
                para.paragraph_format.space_after = Pt(0)
                para.paragraph_format.space_before = Pt(0)
            elif not is_heading and not is_reference and not para._p.xpath(".//w:drawing"):
                para.paragraph_format.space_before = Pt(0)
                para.paragraph_format.space_after = Pt(2)
                para.paragraph_format.line_spacing = Pt(13.5)
                para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.AT_LEAST
            for run in para.runs:
                run.font.name = "Times New Roman"
                run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"),"黑体" if is_heading else "宋体")
                if is_reference:
                    run.font.size = Pt(9.2)
                elif not is_heading:
                    run.font.size = Pt(9 if is_caption else 10.5)
            if is_caption and not para.text.startswith("注："):
                para.paragraph_format.keep_with_next = True
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        for run in para.runs:
                            run.font.name = "Times New Roman"
                            run.font.size = Pt(9)
                            run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"),"宋体")
        for fonts in doc.element.xpath(".//w:rFonts"):
            for key in list(fonts.attrib):
                if key.lower().endswith("theme"):
                    del fonts.attrib[key]
        for root in (doc.styles.element, doc.element):
            for color in root.xpath(".//w:color"):
                color.attrib.clear()
                color.set(qn("w:val"),"000000")
        for key in ("author","last_modified_by"):
            setattr(doc.core_properties,key,"")

        # End the two-column bibliography before the final full-width English block.
        for para in doc.paragraphs:
            if para.text.startswith(ENGLISH_TITLE):
                para._p.addprevious(section_marker(2))
                para.style = doc.styles["Normal"]
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                para.paragraph_format.first_line_indent = Pt(0)
                para.paragraph_format.keep_together = True
                para.paragraph_format.keep_with_next = True
                para.paragraph_format.space_before = Pt(0)
                para.paragraph_format.space_after = Pt(4)
                para.paragraph_format.line_spacing = Pt(13)
                for run in para.runs:
                    run.bold = True
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(11)
                    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
                break
        body.sectPr.find(qn("w:cols")).set(qn("w:num"),"1")
        final_section_type = body.sectPr.find(qn("w:type"))
        if final_section_type is None:
            final_section_type = OxmlElement("w:type")
            body.sectPr.insert(0, final_section_type)
        final_section_type.set(qn("w:val"), "continuous")
        doc.save(output)


def validate_outputs(docx_path: Path, pdf_path: Path) -> None:
    doc = Document(docx_path)
    word_text = [paragraph.text for paragraph in doc.paragraphs]
    word_text.extend(
        paragraph.text
        for table in doc.tables
        for row in table.rows
        for cell in row.cells
        for paragraph in cell.paragraphs
    )
    if any("??" in value for value in word_text):
        raise ValueError("The generated DOCX contains an encoding placeholder.")
    if not any(ENGLISH_TITLE in value for value in word_text):
        raise ValueError("The generated DOCX does not contain the complete English title.")
    if len(doc.tables) != 2 or len(doc.inline_shapes) != 3:
        raise ValueError(
            f"The generated DOCX should contain two tables and three figures, "
            f"found {len(doc.tables)} tables and {len(doc.inline_shapes)} figures."
        )
    math_objects = len(doc.element.body.xpath(".//m:oMath"))
    if math_objects < 100:
        raise ValueError(f"The generated DOCX is missing display or inline equations, found {math_objects} math objects.")
    display_labels = [
        label for label in doc.element.body.xpath(".//m:oMathPara//m:t/text()")
        if re.fullmatch(r"\(\d+\)", label)
    ]
    if display_labels != [f"({number})" for number in range(1, 14)]:
        raise ValueError(f"The generated DOCX has incorrect equation labels: {display_labels}")

    extracted = subprocess.run(
        ["pdftotext", str(pdf_path), "-"],
        check=True,
        capture_output=True,
        encoding="utf8",
    ).stdout
    if "??" in extracted:
        raise ValueError("The generated PDF contains an encoding placeholder.")
    if not extracted.strip() or len(extracted.split("\f")) < 2:
        raise ValueError("The generated PDF has no extractable multi-page text.")


def main() -> None:
    text = SOURCE.read_text(encoding="utf8")
    validate_source(text)
    with TemporaryDirectory(prefix="paper2-final-build-") as temp_name:
        temp = Path(temp_name)
        temporary_pdf = temp / "manuscript_submission_final.pdf"
        temporary_docx = temp / "manuscript_submission_final.docx"
        build_pdf(text, temporary_pdf)
        build_docx(text, temporary_docx)
        validate_outputs(temporary_docx, temporary_pdf)
        (ROOT / temporary_docx.name).write_bytes(temporary_docx.read_bytes())
        (ROOT / temporary_pdf.name).write_bytes(temporary_pdf.read_bytes())


if __name__ == "__main__":
    main()
