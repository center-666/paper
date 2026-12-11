"""Typeset the final manuscript source as PDF and editable Word."""
# /// script
# requires-python = "==3.15.*"
# dependencies = ["pypandoc-binary==1.17","python-docx==1.2.0","numpy==2.5.5","scipy==1.18.1","matplotlib==3.11.2","pymupdf==1.28.2"]
# ///
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import re
import subprocess
import unicodedata

import pymupdf
from tempfile import TemporaryDirectory, gettempdir

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from pypandoc import get_pandoc_path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "manuscript_submission_final.md"
PANDOC = get_pandoc_path()
ENGLISH_TITLE = "Interval Bias Compensation for Stochastic Event-Triggered Remote Estimation"

def md_to_latex(text: str) -> str:
    return subprocess.run([PANDOC, "-f", "markdown-implicit_figures-smart", "-t", "latex", "--wrap=none"],
                          input=text, encoding="utf8", check=True, stdout=subprocess.PIPE).stdout


def audit_terms(text):
    terms=("轨","数据包","收包","拍","静默步","强档","中档","误动","退化","首证","存活组","外包","工况","变体","冻结设置","冻结实现","配对误差尺度","同频点补偿","常态保真度","可行解释",
           "记录似然","混合观测似然","观测自适应子集","零偏差假设集合","触发函数零点","最不利偏差","累计偏置幅值的可行幅值闭区间",
           "Clopper-Pearson","配对 t 区间","第 9990 顺序统计量","见证点","坏域","停时","参考测度","门控早退","四舍六入五成双",
           "Brent","OMP_NUM_THREADS","Intel Core","Windows","Python","C++","NumPy","MSVC","P95","11442 步","718 步","编号 1888")
    errors=[term for term in terms if term.casefold() in text.casefold()]
    if errors:
        raise ValueError(f"Manuscript wording: {errors}")


def validate_source(text: str) -> None:
    if any(ord(c)<32 and c not in "\r\n\t" for c in text):
        raise ValueError("Invalid control character in manuscript")
    if "??" in text:
        raise ValueError("The manuscript source contains an encoding placeholder.")

    expected_figures = [
        "submission_evidence/packet_rt0_final/figures/system.png",
        "submission_evidence/packet_rt0_final/figures/errors.png",
        "submission_evidence/packet_rt0_final/figures/means.png",
        "submission_evidence/packet_rt0_final/figures/risk.png",
    ]
    figure_paths = re.findall(r"!\[\]\(([^)]+\.png)\)", text)
    if figure_paths != expected_figures:
        raise ValueError(f"Unexpected figure order or count: {figure_paths}")
    for image_path in figure_paths:
        if not (ROOT / image_path).is_file() or not (ROOT / Path(image_path).with_suffix(".pdf")).is_file():
            raise FileNotFoundError(f"Both PNG and vector PDF are required for {image_path}")

    if text.count("**图") != 4 or text.count("**Fig.") != 4:
        raise ValueError("The final source must contain four bilingual figure captions.")
    if text.count("**表") != 4 or text.count("**Table") != 4:
        raise ValueError("The final source must contain four bilingual table captions.")
    if ENGLISH_TITLE not in text:
        raise ValueError("The English title heading is missing or misspelled.")
    references = text.split("## 参考文献", 1)[1].split("## " + ENGLISH_TITLE, 1)[0]
    entries = re.findall(r"(?m)^\[(\d{1,2})\]\t(.+)$", references)
    if len(entries) != 29:
        raise ValueError("The final source must retain 29 cited references.")
    numbers = list(range(1,30))
    assert [int(i) for i,_ in entries]==numbers
    cited = []
    for start,end in re.findall(r"\[(\d+)(?:[–-](\d+))?\]",text.split("## 参考文献",1)[0]):
        for num in range(int(start),int(end or start)+1):
            if num not in cited:
                cited.append(num)
    if cited != numbers:
        raise ValueError(f"Literature citations are out of sequence: {cited}")
    intro=text.split("## 0　引言",1)[1].split("## 1　",1)[0]
    assert len([p for p in intro.strip().split("\n\n") if p.strip()])==5
    intro_chars=len(re.sub(r"\[[^\]]+\]|\$[^$]+\$", "", intro))
    if intro_chars < 1050:
        raise ValueError(f"The expanded introduction is too short: {intro_chars} Chinese and Latin characters")
    expected_abstract="双容液位耦合数值模型仿真表明"
    if expected_abstract not in text or "window-averaged MSE" not in text or "relative to the nominal estimate" not in text:
        raise ValueError("The Chinese or English abstract is missing a required result or MSE term")
    assert "### 4.3" not in text and "### 4.2　仿真结果与对比分析" in text
    audit_terms(text)
    if any(term in text for term in ("伴随", "消融", "adjoint", "固定幅值区间传播", "1-8", "触发状 状态后验")):
        raise ValueError("Obsolete method or malformed probability in submission")
    steps = re.findall(r"(?m)^\| (\d+) \| ", text.split("**算法1",1)[1].split("注：",1)[0])
    if steps != [str(i) for i in range(1,23)]:
        raise ValueError(f"Unexpected algorithm steps: {steps}")
    required = (r"标量量测 $y_t\in\mathbb{R}$，$\boldsymbol{A}$、$\boldsymbol{B}$、$\boldsymbol{C}$",
                r"\boldsymbol{F}_t=(\boldsymbol{I}-\boldsymbol{K}_{\gamma_t,t}\boldsymbol{C})\boldsymbol{A}",
                r"等价于以 $\hat{y}_t^-$ 为虚拟量测",r"有限时域 $[0,T]$",r"概率至多为 $\varepsilon$",
                r"以至少 $1-\varepsilon$ 的概率","偏置为 $+0.35",
                "相邻零点之间的对数似然严格凹")
    required += (r"\hat{\boldsymbol{x}}_t^{\mathrm{c}}=\hat{\boldsymbol{x}}_t-\boldsymbol{\delta}_t^{\mathrm{c}}",
                 r"\hat{\boldsymbol{x}}_t^{\theta,-}", r"J_t(\hat{\boldsymbol{x}}_t)",
                 r"\nu_{\theta,s}", r"\tilde y_{\theta,s}", r"\mathcal{T}_{\mathrm{u}}", r"\delta_{\max}")
    if len(re.findall(r'!\[\]\(.+?\)\{width="6\.10in"\}', text)) != 4:
        raise ValueError("Submission figures must all use their designed 6.10-inch width")
    legacy = r"\\boldsymbol\s*(?:\{(?:m|a|\\mu)\}|[ma](?=_))|R_t\(|(?<![A-Za-z])a_\{\\max\}|(?<![A-Za-z])(?:e|v)_\{\\theta,|\\mathcal\s*(?:\{T\}|T)_q"
    if re.search(legacy, text):
        raise ValueError("A legacy estimator, correction or risk symbol remains in the source")
    if any(token not in text for token in required) or re.search(r"(?m)^\s*。\s*$|l_1\.",text):
        raise ValueError(f"Missing symbols: {[v for v in required if v not in text]}")
    for prefix,count in (("图",4),("表",4)):
        if re.findall(r"(?m)^\*\*"+prefix+r"(\d+)",text) != [str(i) for i in range(1,count+1)]:
            raise ValueError("Caption numbering differs from manuscript order")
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
    if len(formatted) != 29:
        raise ValueError(f"Expected 29 formatted references, found {len(formatted)}")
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
        if line.startswith("**算法1"):
            title = line.strip("*")
            j = i + 2
            rows = []
            while j < len(lines) and lines[j].startswith("|"):
                if not re.fullmatch(r"[|:\- ]+",lines[j]):
                    left,raw = lines[j].strip("|").split("|")
                    left=left.strip()
                    indent=raw.count("\u3000",0,len(raw)-len(raw.lstrip()))
                    right=raw.strip()
                    rule = r"\midrule " if not rows else ""
                    rows.append(left+" & "+rf"\hspace*{{{indent}em}}"+md_to_latex(right).strip()+r"\tabularnewline "+rule)
                j += 1
            assert len(rows)==26
            while not lines[j].strip():
                j += 1
            assert lines[j].startswith("注：")
            key = f"V12EXHIBIT{len(exhibits) + 1}TOKEN"
            exhibits[key] = (r"\begin{minipage}{\textwidth}\centering\small\textbf{" + title
                             + r"}\par\smallskip\begin{tabular*}{\textwidth}{@{}p{.09\linewidth}@{\hspace{.02\linewidth}}p{.89\linewidth}@{}}\toprule "
                             + "".join(rows) + r"\bottomrule\end{tabular*}\par\smallskip\raggedright\footnotesize "
                             + md_to_latex(lines[j]).strip()+r"\end{minipage}")
            output.extend(["",key,""])
            i = j + 1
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
            if ncol not in (2,6,7):
                raise ValueError(f"Unexpected table width {ncol}")
            latex_rows = []
            for row_idx,row in enumerate(rows):
                cells=[]
                for col_idx,cell in enumerate(row):
                    shaded = (ncol==6 and col_idx>=4) or (ncol==7 and row_idx>=3)
                    content=cell.replace("**","").replace("%",r"\%").replace("✓",r"$\checkmark$").replace("×",r"$\times$")
                    content=re.sub(r"<br>(.*)",lambda match:r"\newline{\scriptsize "+match.group(1)+"}",content)
                    if "**" in cell:
                        content=r"\textbf{"+content+"}"
                    if shaded:
                        content=r"\cellcolor{sibctint}"+content
                    if ncol==7 and row_idx==0:
                        content=content.replace("无攻击误补偿率",r"\shortstack{无攻击\\误补偿率}").replace("攻击单步恶化率",r"\shortstack{攻击单步\\恶化率}").replace("攻击累计恶化率",r"\shortstack{攻击累计\\恶化率}")
                    cells.append(content)
                latex_rows.append(" & ".join(cells)+r"\tabularnewline "+(r"\midrule " if row_idx==0 else ""))
            key = f"V12EXHIBIT{len(exhibits) + 1}TOKEN"
            if ncol==2:
                widths=(.32,.68)
            elif ncol==6:
                widths=(.105,.15,.18,.18,.1925,.1925)
            else:
                widths=(.183,.12,.15,.124,.149,.149,.125)
            spec="".join((r">{\centering\arraybackslash}" if ncol==6 else r">{\raggedright\arraybackslash}" if idx==0 else r">{\raggedleft\arraybackslash}")
                         +rf"p{{\dimexpr {w}\textwidth-2\tabcolsep\relax}}" for idx,w in enumerate(widths))
            table = (r"\begin{minipage}{\textwidth}\centering\footnotesize "
                     + md_to_latex(caption).strip()+r"\par "+md_to_latex(english_caption).strip()+r"\par\smallskip "
                     + (r"\fontsize{8}{10}\selectfont\setlength{\tabcolsep}{2pt}\renewcommand{\arraystretch}{1.12}" if ncol==6 else r"\fontsize{9.2}{12}\selectfont\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.09}")
                     + rf"\begin{{tabular*}}{{\textwidth}}{{{spec}}}\toprule "
                     + "".join(latex_rows)+r"\bottomrule\end{tabular*}\end{minipage}")
            exhibits[key] = table
            output.extend(["", key, ""])
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and lines[j].startswith("注："):
                note = md_to_latex(lines[j]).strip()
                exhibits[key] = table.removesuffix(r"\end{minipage}") + r"\par\smallskip\raggedright\footnotesize " + note + r"\end{minipage}"
                j += 1
                output.append("")
            i = j
            continue
        output.append(line)
        i += 1
    return "\n".join(output), exhibits


LATEX_PREAMBLE = r"""\documentclass[a4paper,UTF8,fontset=windows,zihao=5]{ctexart}
\usepackage[textwidth=6.75in,top=16mm,bottom=16mm,columnsep=10mm]{geometry}
\usepackage[table]{xcolor}
\definecolor{sibctint}{HTML}{F2F6FA}
\usepackage{amsmath,amssymb,array,booktabs,graphicx,setspace,caption,hyperref,multicol,float,bm}
\setmainfont{Times New Roman}
\setCJKmainfont{SimSun}[BoldFont=SimHei]
\xeCJKsetup{PunctStyle=plain}
\makeatletter
% Tables occupy the full text width between multicols blocks.
% Preserve the required table*[t] source block and keep its contents indivisible.
% H places this single grouped table at its marked source location in multicols.
\renewenvironment{table*}[1][t]{\table[H]}{\endtable}
\renewcommand\normalsize{\@setfontsize\normalsize{9.5bp}{11.8bp}}
\renewcommand\small{\@setfontsize\small{9bp}{12bp}}
\renewcommand\footnotesize{\@setfontsize\footnotesize{8.8bp}{11.4bp}}
\renewcommand\scriptsize{\@setfontsize\scriptsize{8.8bp}{11.4bp}}
\makeatother
\hypersetup{hidelinks,pdfauthor={},pdftitle={随机事件触发远程估计的区间偏置补偿}}
\setcounter{secnumdepth}{-1}
\ctexset{section={format=\centering\heiti\fontsize{12}{16}\selectfont,beforeskip=10pt,afterskip=5pt},subsection={format=\heiti\fontsize{10.5}{14}\selectfont,beforeskip=7pt,afterskip=3pt}}
\setstretch{1.0}\normalsize
\setlength{\heavyrulewidth}{1.5pt}\setlength{\lightrulewidth}{.75pt}
\setlength{\columnsep}{8mm}\setlength{\multicolsep}{5pt}\tolerance=2600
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
    en_title_tex = md_to_latex(en_title).strip()
    en_abstract = re.search(r"\*\*Abstract:\*\*\s*(.*?)\n\n\*\*Key words:\*\*", english, re.S).group(1)
    en_keywords = english.split("**Key words:**",1)[1].strip()
    latex_end = (r"\end{multicols}\setlength{\columnsep}{7mm}\begin{multicols}{2}\section*{参考文献}{\fontsize{10}{11.5}\selectfont\setlength{\parskip}{0pt}\urlstyle{same} "
                 + references_to_latex(references) + r"}\end{multicols}"
                 + r"\par\medskip\noindent\begin{minipage}{\textwidth}\begingroup\centering\fontsize{8.5}{9.5}\selectfont "
                 + r"{\bfseries\fontsize{11}{13}\selectfont "
                 + en_title_tex
                 + r"\par}\smallskip "
                 + r"\endgroup\smallskip "
                 + r"\raggedright\fontsize{9.2}{10.8}\selectfont "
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
    # The Computer Modern Roman uppercase Delta glyph is drawn correctly by
    # XeTeX, but its default text map exports the increment operator (U+2206).
    # Correct this glyph's search/copy text without changing its outline.
    with pymupdf.open(tex.with_suffix(".pdf")) as pdf:
        for font in {f for page in pdf for f in page.get_fonts()}:
            if not re.fullmatch(r"(?:[A-Z]+\+)?CMR\d+", font[3]):
                continue
            kind, ref = pdf.xref_get_key(font[0], "ToUnicode")
            if kind == "xref":
                cmap = int(ref.split()[0])
                stream = pdf.xref_stream(cmap)
                corrected = stream.replace(b"<01> <2206>", b"<01> <0394>")
                if corrected != stream:
                    pdf.update_stream(cmap, corrected)
        data = pdf.tobytes(deflate=True)
    out.write_bytes(data)


def set_font(style, east: str, size: float) -> None:
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), east)


def build_docx(text: str, output: Path) -> None:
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
        doc.core_properties.title = "随机事件触发远程估计的区间偏置补偿"
        sec = doc.sections[0]
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin = sec.right_margin = Cm(1.65)
        sec.top_margin = sec.bottom_margin = Cm(1.65)
        cols = sec._sectPr.find(qn("w:cols"))
        if cols is None:
            cols = OxmlElement("w:cols")
            sec._sectPr.append(cols)
        cols.set(qn("w:num"), "2")
        cols.set(qn("w:space"), "397")
        normal = doc.styles["Normal"]
        set_font(normal, "宋体", 9.5)
        normal.paragraph_format.line_spacing = Pt(11.8)
        normal.paragraph_format.space_after = Pt(0)
        normal.paragraph_format.first_line_indent = Pt(21)
        for level, size in [(1, 16), (2, 14), (3, 12)]:
            style = doc.styles[f"Heading {level}"]
            set_font(style, "黑体", size)
            style.paragraph_format.first_line_indent = Pt(0)
            style.paragraph_format.keep_with_next = True
            style.paragraph_format.space_before = Pt(5)
            style.paragraph_format.space_after = Pt(2)
        for para in doc.paragraphs:
            if para.style.name == "Heading 1":
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            is_exhibit_title = re.match(r"^(?:[图表]\d+　|Fig\. \d+　|Table \d+　)", para.text)
            if is_exhibit_title or para.text.startswith(("算法", "Algorithm", "注：", "参考文献")):
                para.paragraph_format.first_line_indent = Pt(0)
            if para.text.startswith("算法1"):
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                para.paragraph_format.keep_with_next = True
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

        from review_word_tables import style_submission_tables
        style_submission_tables(doc)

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
            if para.text.startswith("PC 与 AF 的相对降幅"):
                para.paragraph_format.keep_together = True
            is_heading = para.style.name.startswith("Heading")
            is_reference = re.match(r"^\[\d{1,2}\]\t", para.text) is not None
            if is_caption:
                para.paragraph_format.keep_together = True
                para.paragraph_format.line_spacing = Pt(12)
                para.paragraph_format.space_after = Pt(0)
                para.paragraph_format.space_before = Pt(0)
            elif not is_heading and not is_reference and not para._p.xpath(".//w:drawing"):
                para.paragraph_format.space_before = Pt(0)
                para.paragraph_format.space_after = Pt(1)
                para.paragraph_format.line_spacing = Pt(12.2)
                para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.AT_LEAST
            for run in para.runs:
                run.font.name = "Times New Roman"
                run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"),"黑体" if is_heading else "宋体")
                if is_reference:
                    run.font.size = Pt(9.2)
                elif not is_heading:
                    run.font.size = Pt(8.5 if is_caption else 9.5)
            if is_caption and not para.text.startswith("注："):
                para.paragraph_format.keep_with_next = para.text.startswith("表") or "注：" not in para.text
        for table_index, table in enumerate(doc.tables):
            for row_index, row in enumerate(table.rows):
                for cell in row.cells:
                    for para in cell.paragraphs:
                        if table_index == 2:
                            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            if row_index and "Δ=" in para.text:
                                value, interval = para.text.split("Δ=")
                                para.clear()
                                para.add_run(value).add_break()
                                para.add_run("Δ=" + interval)
                        for run in para.runs:
                            run.font.name = "Times New Roman"
                            run.font.size = Pt(8 if table_index == 2 else 9)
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
        english = False
        for paragraph in doc.paragraphs:
            if paragraph.text.startswith(ENGLISH_TITLE):
                english = True
            if english:
                paragraph.paragraph_format.keep_together = True
                paragraph.paragraph_format.keep_with_next = not paragraph.text.startswith("Key words:")
                if not paragraph.text.startswith(ENGLISH_TITLE):
                    paragraph.paragraph_format.first_line_indent = Pt(0)
                    paragraph.paragraph_format.line_spacing = Pt(12.4)
                    for run in paragraph.runs:
                        run.font.size = Pt(10)
        # Pandoc initially clamps pictures to its default content width.
        # Apply the design width after the full-width Word sections exist.
        for shape in doc.inline_shapes:
            height = round(Inches(6.10) * shape.height / shape.width)
            shape.width = Inches(6.10)
            shape.height = height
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
    if len(doc.tables) != 5 or len(doc.inline_shapes) != 4:
        raise ValueError(
            f"The generated DOCX should contain the algorithm frame, four data tables and four figures, "
            f"found {len(doc.tables)} tables and {len(doc.inline_shapes)} figures."
        )
    if any(shape.width != Inches(6.10) for shape in doc.inline_shapes):
        raise ValueError("The editable figures have an incorrect print width")
    if [(len(tab.rows),len(tab.columns)) for tab in doc.tables] != [(26,2),(7,2),(6,6),(5,7),(5,7)]:
        raise ValueError("Unexpected algorithm or table dimensions in Word")
    source_rows=re.findall(r"(?m)^\| (?:0|[+−]0\.\d+) \| (.+) \|$",SOURCE.read_text(encoding="utf8"))
    for row,source_row in zip(doc.tables[2].rows[1:],source_rows,strict=True):
        expected=[re.sub(r"<[^>]+>","",cell) for cell in source_row.replace("**","").split(" | ")]
        expected=[re.sub(r"\$[^$]*\$","",cell) for cell in expected]
        if [cell.text.replace("\n","") for cell in row.cells[1:]]!=expected:
            raise ValueError("The exported Word MSE columns differ from the source")
    math_objects = len(doc.element.body.xpath(".//m:oMath"))
    if math_objects < 100:
        raise ValueError(f"The generated DOCX is missing display or inline equations, found {math_objects} math objects.")
    display_labels = [
        label for label in doc.element.body.xpath(".//m:oMathPara//m:t/text()")
        if re.fullmatch(r"\(\d+\)", label)
    ]
    if display_labels != [f"({number})" for number in range(1, 9)]:
        raise ValueError(f"The generated DOCX has incorrect equation labels: {display_labels}")

    extracted = subprocess.run(
        ["pdftotext", str(pdf_path), "-"],
        check=True,
        capture_output=True,
        encoding="utf8",
    ).stdout
    normalized = unicodedata.normalize("NFKC", extracted)
    word_math = unicodedata.normalize("NFKC", "".join(doc.element.body.xpath(".//m:t/text()")))
    for symbol in ("ε", "τ", "ζ", "Δ"):
        if symbol not in normalized or symbol not in word_math:
            raise ValueError(f"Missing mathematical symbol {symbol} in the PDF or Word equations.")
    audit_terms(extracted)
    audit_terms("\n".join(word_text))
    if "??" in extracted:
        raise ValueError("The generated PDF contains an encoding placeholder.")
    if not extracted.strip() or len(extracted.split("\f")) < 2:
        raise ValueError("The generated PDF has no extractable multi-page text.")


def export_tables(pdf_path: Path) -> None:
    """Export the same typeset cells, headings and notes as in the submission PDF."""
    directory = ROOT / "submission_evidence/packet_rt0_final/tables"
    directory.mkdir(exist_ok=True)
    with pymupdf.open(pdf_path) as source:
        table_notes=("注：表中列出","注：各格","注：括号内","注：MSE 单位")
        for number,prefix in enumerate(table_notes,1):
            title = f"Table {number} "
            hits = [(page.number, block) for page in source for block in page.get_text("blocks") if title in block[4]]
            if len(hits)!=1:
                raise ValueError(f"Could not locate unique caption for {title}")
            index,heading = hits[0]
            page=source[index]
            note=next(b for b in page.get_text("blocks") if b[1]>heading[1] and b[4].startswith(prefix))
            blocks=page.get_text("blocks")
            chinese=next(b for b in blocks if f"表{number}" in b[4].replace(" ","") and abs(b[1]-heading[1])<25)
            margin=(page.rect.width-6.75*72)/2
            clip=pymupdf.Rect(margin-2,min(chinese[1],heading[1])-3,page.rect.width-margin+2,note[3]+4)
            with pymupdf.open() as table:
                target=table.new_page(width=clip.width,height=clip.height)
                target.show_pdf_page(target.rect,source,index,clip=clip)
                table.subset_fonts()
                table.save(directory/f"table{number}.pdf",garbage=4,deflate=True)
                target.get_pixmap(dpi=600).save(directory/f"table{number}.png")


def build_verification(directory: Path) -> None:
    from pymupdf import open as open_pdf
    evidence = ROOT / "submission_evidence/packet_rt0_final"
    source = (evidence/"verification.md").read_text(encoding="utf8")
    tex = directory/"verification.tex"
    tex.write_text(LATEX_PREAMBLE + md_to_latex(source) + r"\end{document}", encoding="utf8")
    subprocess.run(["xelatex","--disable-installer","-halt-on-error","-interaction=batchmode",tex.name],
                   cwd=directory,check=True,stdout=subprocess.DEVNULL)
    with open_pdf(tex.with_suffix(".pdf")) as note:
        if len(note)!=1:
            raise ValueError("Verification record must fit one page.")
    (evidence/"verification.pdf").write_bytes(tex.with_suffix(".pdf").read_bytes())


def main() -> None:
    import build_final_figures
    import prepare_submission_final
    prepare_submission_final.main()
    build_final_figures.main()
    text = SOURCE.read_text(encoding="utf8")
    validate_source(text)
    with TemporaryDirectory(prefix="paper2-final-build-") as temp_name:
        temp = Path(temp_name)
        temporary_pdf = temp / "manuscript_submission_final.pdf"
        temporary_docx = temp / "manuscript_submission_final.docx"
        build_pdf(text, temporary_pdf)
        build_docx(text, temporary_docx)
        validate_outputs(temporary_docx, temporary_pdf)
        export_tables(temporary_pdf)
        build_verification(temp)
        (ROOT / temporary_docx.name).write_bytes(temporary_docx.read_bytes())
        (ROOT / temporary_pdf.name).write_bytes(temporary_pdf.read_bytes())


if __name__ == "__main__":
    main()
