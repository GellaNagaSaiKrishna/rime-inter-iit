# Communication and Style

- Write in a direct, concise, information-dense, and technical manner.
- Keep language simple, clear, minimal, and easy to understand with logical progression and zero redundancy.
- Do not use emojis, em-dashes, fluff, filler, or marketing language.
- Avoid fancy bullet formatting, especially bold prefixes or titles at the beginning of bullet points. Use plain, simple bullets.
- Use inclusive, modern terminology at all times.
- Focus on understanding and applying underlying core concepts rather than surface jargon.
- Aim for the shortest possible output that completely satisfies all requirements.

# Repository and Environment Management

- Keep this file lean. Only add new guidelines or project instructions with explicit user permission.
- Keep .gitignore minimal. Only add entries when required and do not bloat it.
- Use conventional commits for all git commit messages.
- Commit the final main.pdf with every document change. Do not commit other compiler output or temporary LaTeX files (.aux, .bbl, .blg, .log, .out, .fls, .fdb_latexmk, .synctex.gz).
- Use a project-local temp/ directory as an ephemeral scratchpad and delete it after task completion. Never use system /tmp/.
- This repository synchronizes directly with an Overleaf project via GitHub. Every change must remain strictly compatible with Overleaf.
- Overleaf projects use LuaLaTeX as the selected compiler engine with main.tex as the main document.
- File system paths and asset file names are case-sensitive on Overleaf Linux containers. Match exact case when referencing images, bib files, and tex source files.
- Verify every document change compiles cleanly with latexmk -lualatex -interaction=nonstopmode main.tex before completing a task.
- Rasterize compiled PDFs into PNGs inside temp/ using gs -dNOPAUSE -dBATCH -sDEVICE=png16m -r200 -sOutputFile=temp/page_%d.png main.pdf and visually inspect every page with read to verify float placement, margin adherence, and layout before completing a task.
- Clean auxiliary build artifacts using latexmk -c main.tex and rm -f main.bbl before completing a task. Keep the final main.pdf in this folder. Never run latexmk -C, which deletes it.

# Document Architecture and Style Files

- Never modify Interspeech.cls or IEEEtran.bst under any circumstance.
- Use the official Interspeech 2026 Paper Kit. The document class must be \documentclass[cameraready]{Interspeech}.
- Use main.tex as the primary main document compiled with LuaLaTeX.
- Structure document content modularly inside sections/ using separate section files included into main.tex using \input{sections/...}.
- Follow the section file sequence in sections/: 00_abstract.tex, 01_introduction.tex, 02_part1.tex, 03_part2.tex, 04_part3.tex, 05_part4.tex, 06_revised_plan.tex. References follow directly.
- Each part section opens with a 3 to 5 sentence paragraph with no heading (task, why it is hard, how it is scored, contribution), then has exactly four subsections in this order: Prior Work, Gap, and Hypothesis (X.1); Method and Choices (X.2); Baselines and Evaluation (X.3); Results, Failures, and Plan (X.4).
- Keep part-specific framing out of 01_introduction.tex, which holds only the shared goal and the overall contribution. There is no summary table; each part states its gap, hypothesis and baseline in X.1 and X.3. There is no combined results table; results.csv lists every number, and section 06 summarises them in text.
- Store all plots, diagrams, and image assets in figures/, loaded via \graphicspath{{figures/}} declared in main.tex.
- Interspeech.cls sets the layout: A4 paper, 170 mm by 235 mm text block, two columns of 80 mm with 10 mm separation, 9 pt body text.
- Center the paper title, author block, and full-width figures or tables across both columns.
- Ensure all text, tables, and figures fit completely within margins without overflowing.
- Never use negative \vspace, modify \baselinestretch, or alter page geometry and margins.
- Ensure all necessary fonts are embedded directly within the generated PDF.
- Interspeech.cls already loads graphicx, amsmath, amssymb, bm, booktabs, caption, siunitx, url, enumitem, xcolor, tikz, lineno, and hyperref. Do not load them again.
- Load babel, array, multirow, and microtype in main.tex.

# Multilingual and Indic Setup in LuaLaTeX

- For multilingual and non-Latin script processing in LuaLaTeX, use package babel with \usepackage[english,bidi=default]{babel}.
- Set the main Roman body font to TeX Gyre Termes via \babelfont{rm}, which provides Times Roman glyphs under LuaLaTeX and ships with TeX Live.
- Never rely on host OS system fonts. macOS ships Apple-specific fonts (such as Kohinoor Devanagari) while Overleaf Linux ships Debian-specific fonts (such as Lohit Devanagari), causing missing-font compilation failures across platforms.
- When Indic or non-Latin scripts are required, place open-source font files (such as Google Noto fonts in TTF or OTF format) directly inside a project-local fonts/ directory tracked in git.
- Load local script fonts in babel using the Path option: \babelfont[<language>]{rm}[Path=fonts/, Extension=.ttf, BoldFont=<BoldFont>]{<RegularFont>}.
- Declare the language locale using \babelprovide[import]{<language>}.
- Wrap non-English text fragments in \foreignlanguage{<language>}{<text>}.
- Accompany any text in languages other than English with English translations. Accompany non-Latin scripts with Latin transliterations.

# Submission Modes and Anonymity

- The mid-term report uses \documentclass[cameraready]{Interspeech}, which shows the team block and removes line numbers.
- With no class option, review mode adds line numbers, prints Anonymous submission to Interspeech 2026, and hides the address and email.
- Never reveal the IIT name in the report or submission code, in any mode, including PDF metadata. Use only the registered team code in the author, address, and email fields. A violation gets a strict penalty.
- Ensure all text in the submission is visible and addressed exclusively to human readers. Never include hidden text or prompt injections.

# Title and Author Formatting

- Write the title in title case using APA style capitalization. Do not use all-capital letters except for acronyms (such as BLEU) or proper nouns (such as English).
- Declare authors with \author[affiliation={<number>}]{<given>}{<family>}, then \address{...}, \email{...}, and \keywords{...} before \begin{document}.

# Typography and Hierarchy

- Interspeech.cls sets heading styles: centered bold numbered sections, bold numbered subsections, italic numbered subsubsections. Do not restyle them.
- Keep the abstract in plain ASCII, without citations, and at most 1000 characters.
- Number displayed equations with equation environments (\begin{equation} ... \end{equation}) and cross-reference them using \ref or \eqref.
- Never use raw TeX $$ ... $$ for displayed math, as it breaks lineno margin line numbering in review mode. Always use \begin{equation} ... \end{equation} or amsmath environments (align, gather, multline).
- Define labels on sections, subsections, figures, tables, and equations with \label{<key>} and cross-reference with \ref{<key>}.

# Mid-Term Content and Limits

- Follow ../org-guidelines/rime-midterm-submission-guidelines.pdf. If this file conflicts with it, the guidelines win.
- The limit is 6 pages. Everything except references counts, including figures and tables. There is no appendix.
- The organizers set no required template. Interspeech.cls is the team's choice, and the end-term report uses double-column conference format.
- The report must explicitly cover the following:
  - Problem framing and prior work: relevant prior work, a stated contribution, the precise gap in prior work, a testable hypothesis, and a reason why it should work (X.1 of each part, 10 points).
  - Baselines and evaluation setup: the baseline running for every part, how it is measured, the controlled comparisons designed, and errors divided by category (X.3 defines the categories and X.4 gives the counts, 5 points).
  - Early results: first results against the baselines on the team's own development data (X.4 and section 06, shared 10 points).
  - Revised plan: a failure analysis and a plan for the remaining work that follows from it (X.4 and section 06, shared 10 points).
  - Your choices: where the problem statement is silent, the choice made and why (X.2 of each part).
  - Part 4 systems: the name of every TTS system in the Part 4 test set (section 05, in a subsubsection of X.3).
- Numbers in tables and text must match results.csv.

# Submission Package

- Submit one ZIP named <team_code>_midterm.zip containing only report.pdf, results.csv, and test_set.zip. Extra files get a penalty.
- Copy the final main.pdf to report.pdf in the ZIP.
- results.csv is UTF-8 with a header row and one row per number. Columns are track, part (1, 2, 3, or 4), language (hi, ta, or en; hi-en or ta-en for Part 3; bho, hne, mag, or mai for Part 1), system (baseline or current), measure (name from the problem statement scoring tables), value, and n_items.
- test_set.zip layout and per-part requirements are in sections 1.3 and 2 of the guidelines. Do not put consent forms in it.
- The portal locks at 23:59 on 12 November 2026 and evaluates the last uploaded version.

# Tables, Figures, and Accessibility

- Position tables and figures close to their first point of mention in the body text.
- Center tables and figures with \centering.
- Format tables using booktabs (\toprule, \midrule, \bottomrule, \cmidrule) and avoid vertical rules.
- Use single-column floats (figure, table) by default. Use starred two-column environments (figure star, table star) for wide elements spanning both columns.
- Place two-column floats (\begin{table*}[t], \begin{figure*}[t]) early enough in the source text so LaTeX does not defer them past References.
- For side-by-side subfigures within a two-column float, use \includegraphics[width=0.48\linewidth]{...} \hfill \includegraphics[width=0.48\linewidth]{...} inside \begin{figure*}.
- Scale image widths explicitly with graphicx options such as [width=\columnwidth] or [width=\linewidth].
- Place table captions above the table and figure captions below the figure, as Interspeech.cls configures the caption package with tableposition=top.
- Never override or customize default caption font sizes, dimensions, or spacing.
- Ensure all figures and tables maintain complete readability in grayscale. Do not use color as the sole means of conveying essential distinctions.
- Conform fonts within figures to document fonts as closely as possible.

# Citations and Bibliography

- Maintain bibliography entries in references.bib, rendered by IEEEtran.bst with \bibliographystyle{IEEEtran} and \bibliography{references}.
- Cite with \cite{<key>}, which produces numeric citations. Collapse multiple citations into one command (e.g., \cite{key1,key2}). The natbib commands \citet and \citep are not available.
- Never use a citation as the grammatical subject of a sentence. Write "Author et al. \cite{key} showed" instead of "\cite{key} showed".
- Reference the refereed archival publication version when a paper has appeared in multiple venues.
- Source BibTeX records directly from official archival venues (ACL Anthology, ISCA Archive, IEEE Xplore, official proceedings, OpenReview, or arXiv). Never use fabricated or AI-reformatted citations, and never truncate author lists with "and others" in .bib files.
- Protect capital letters in BibTeX title fields using curly braces (such as {BERT}, {L1}, {I}ndic).
- Include DOI or URL fields for every reference entry whenever available.
- Write accented characters in BibTeX entries using standard TeX macros ({\\"a}, {\\^e}, {\\`i}, {\\'u}, {\\~n}, {\\c c}).
