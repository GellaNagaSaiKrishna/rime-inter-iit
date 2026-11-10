# Mid-Term Report

Interim report for Rime Track 1, team 3089. Submission deadline: 23:59, 12 November 2026.

Full rules are in [AGENTS.md](AGENTS.md). Organizer requirements are in [the guidelines](../org-guidelines/rime-midterm-submission-guidelines.pdf).

## Set up on this machine

Everyone shares the `rime` account, so each person works in their own folder. All report work goes on the `report` branch. Your report clone contains only that branch and the report folders, so report work cannot change code by accident.

You need write access to the repo, and a GitHub classic token with `repo` scope and a short expiry (GitHub, Settings, Developer settings, Personal access tokens). Anyone on the `rime` account can read a saved token, so delete it after the deadline.

Run this once, with your own values in the first three lines:

```bash
NAME=yourname                # lowercase folder name
GIT_NAME="Your Name"
GIT_EMAIL=you@example.com    # an email on your GitHub account

mkdir -p ~/$NAME
cat > ~/$NAME/.gitconfig <<EOF
[user]
    name = $GIT_NAME
    email = $GIT_EMAIL
[credential]
    helper = store --file=$HOME/$NAME/.git-credentials
EOF
git config --global "includeIf.gitdir:~/$NAME/.path" "~/$NAME/.gitconfig"

cd ~/$NAME
git clone --branch report --single-branch --sparse https://github.com/Ninjacoder-vedant/rime-inter-iit.git
cd rime-inter-iit
git sparse-checkout set midterm-report org-guidelines
git config user.email        # must print your email
```

When Git asks, enter your GitHub username, and paste the token as the password. It may ask once more on your first push, then it is saved.

Commits only get your name inside `~/$NAME/`. Elsewhere Git refuses to commit.

## Code and notes

Code and notes stay on their part's branch. Do not push them to `report`, and do not merge other branches into `main` before submission. If your notes or code exist only on your laptop or in your folder, push them to your part's branch so others can use them.

| Part | Branch | Code folder |
|---|---|---|
| 1 | `daksh/rime-track1-part1-maithili` | `code-part1` |
| 2 | `part-2` | `code-part2` |
| 3 | `part3` | `code-part3` |
| 4 | `main` | `code-part4` |

Clone your part's branch next to your report clone, using a branch and folder from the table:

```bash
cd ~/$NAME
git clone --branch part3 --single-branch https://github.com/Ninjacoder-vedant/rime-inter-iit.git code-part3
```

Use this folder to change the code, and as the reference when writing your section. Push code changes only to your own part's branch:

```bash
cd ~/$NAME/code-part3
git pull --no-rebase origin part3
# edit and test
git add Part3/your_file.py
git commit -m "fix(part3): describe the change"
git pull --no-rebase origin part3
git push origin part3
```

If you clone another part's branch for reference, do not push from it.

## What to edit

Edit only the file for your part. Page budgets total about 5.65 of the 6 pages allowed, so stay within yours.

| File in `sections/` | Content | Pages |
|---|---|---|
| `00_abstract.tex` | Abstract, plain ASCII, at most 1000 characters | 0.1 |
| `01_introduction.tex` | Shared goal, overall contribution, summary table (one row per part) | 0.4 |
| `02_part1.tex` | Part 1: Data from Almost Nothing | 0.95 |
| `03_part2.tex` | Part 2: My Voice, My Languages (lead part) | 1.5 |
| `04_part3.tex` | Part 3: Say It Right | 0.95 |
| `05_part4.tex` | Part 4: Judge Without a Jury | 0.95 |
| `06_revised_plan.tex` | Combined results table (one row per number), priority order of remaining work | 0.5 |

The title block takes about 0.3 pages. References do not count toward the limit.

Each part keeps this structure. Replace the placeholder sentences and keep the headings:

- Opening paragraph, no heading: the task, why it is hard, how it is scored, what we contribute (3 to 5 sentences)
- X.1 Prior Work, Gap, and Hypothesis
- X.2 Method and Choices: include each choice the problem statement leaves open, and why
- X.3 Baselines and Evaluation: baseline, measures, controlled comparisons, error categories, test set
- X.4 Results, Failures, and Plan: results against baseline, error counts by category, failures, next steps

Also add:

- Your row in the summary table in `01_introduction.tex`
- Your numbers in `results.csv` in this folder, one row per number, with the header `track,part,language,system,measure,value,n_items`
- The same numbers in the table in `06_revised_plan.tex`, matching `results.csv` exactly
- Citations in `references.bib`, cited with `\cite{key}`. Use real records from the official venue
- Figures in `figures/`, matching file name case exactly

Do not:

- Reveal the IIT name anywhere, including code and PDF metadata. Use only team code 3089
- Edit `Interspeech.cls` or `IEEEtran.bst`
- Change margins, spacing, or fonts
- Add an appendix

Give an English translation with any non-English text, and a Latin transliteration with any non-Latin script. Wrap it in `\foreignlanguage{hindi}{...}` or `\foreignlanguage{tamil}{...}`.

## Compile

On Overleaf: set the compiler to LuaLaTeX and the main document to `main.tex`.

Locally you need a full TeX Live install (tested with TeX Live 2026). On the shared server as user `rime`, it is already installed:

```bash
export PATH="/mnt/HDD/rime/texlive/bin/x86_64-linux:$PATH"
```

Build from this folder:

```bash
latexmk -lualatex -interaction=nonstopmode main.tex
```

Check that `main.pdf` is within the page limit and has no overflowing text or tables. Then remove build files:

```bash
latexmk -c main.tex
rm -f main.bbl
```

Do not run `latexmk -C`, which also deletes `main.pdf`.

## Pull and push

Work from `~/<yourname>/rime-inter-iit`, and only on `report`. Pull before you start and before you push:

```bash
git pull --no-rebase origin report
# edit, compile, clean up
git add midterm-report/sections/04_part3.tex midterm-report/references.bib midterm-report/results.csv midterm-report/main.pdf
git commit -m "docs(report): add part 3 baselines"
git pull --no-rebase origin report
git push origin report
```

- Add files by name, and do not use `git add .`
- Commit `main.pdf` with your document changes, and no other build files
- Use conventional commit messages
- If `main.pdf` conflicts on pull, fix any source conflicts, rebuild, then `git add` the new PDF and run `git commit`

## Using Claude

For report work, start Claude inside `~/<yourname>/rime-inter-iit`, and point it at `AGENTS.md` at the start of a session so it follows the same rules:

```text
Follow @midterm-report/AGENTS.md. Write section 4.3 of midterm-report/sections/04_part3.tex using the code and notes in ~/<yourname>/code-part3/Part3.
```

Claude may ask permission to read the code folder, since it is outside the report clone. To change code, start Claude inside the code folder instead, and tell it which branch and files it may change.

Claude should compile, check every page, and clean up as `AGENTS.md` describes. Check its numbers against `results.csv` and its citations against the original papers.
