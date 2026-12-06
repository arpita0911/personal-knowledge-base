# Usage guide

The app is called **Marginalia**; its mascot is Dewey, a library cat. It has three pages, chosen in the left sidebar (a top
bar on phones). Everything happens on your computer.

## Library

* **Add documents.** Drop PDF, DOCX, TXT or Markdown files on the dashed box, or click it. Several files at once are fine. Each file is read, cleaned, split into passages, embedded and indexed in the background; the card shows *Waiting*, *Reading*, then *Shelved* (or *Failed*).
* **Duplicates.** Uploading the same file twice is refused with a message; nothing is indexed twice.
* **Failed files.** A card marked *Failed* shows why (for example a scanned PDF without a text layer, a password-protected PDF, or an empty file) and a **Try again** button.
* **Replace a document with a newer version** (upload icon on the card). The old version stays searchable until the new one is fully indexed, then the old passages disappear completely, so answers never mix versions.
* **Re-index** (refresh icon). Use it when a card says *Needs reindex*, which happens after you change chunking or embedding settings.
* **Inspect passages** (page icon) lists exactly what was indexed, with page and section.
* **Date, tags and shelf** (tag icon). Giving a document a date lets an answer say which of two disagreeing sources is newer.
* **Rename, download the original, delete.** Delete removes the file, its passages and its vectors. Earlier answers in your history keep the excerpts they cited.
* **Shelves.** Create shelves in the sidebar to group documents; selecting a shelf filters the library and limits questions to it.
* **Search and filter** the library by name or tag, or by status.

## Ask

Type a question and press **Enter** (Shift+Enter for a new line).

* The answer is written only from your documents. Numbered chips such as **1** open the passage behind a claim, with the supporting sentence highlighted, the document, version, page and section.
* **Not enough evidence** (amber) means the documents do not appear to contain the answer. The app says so rather than guessing, and lists why.
* **The sources disagree** (lavender) means two documents give different answers. Both are shown side by side with their dates when they have one.
* **Something went wrong** (rose) usually means Ollama is not running or the model is missing; the message says what to do.
* **How this answer was built** opens the retrieved passages, the evidence meters, the citation check and the timings. Use it to understand a surprising answer.
* The **configuration** menu next to the Ask button selects A0 to A3 (`docs/evaluation.md`). A3, "Evidence-aware", is the default and the one to use day to day; the others exist so you can compare.
* **Earlier questions** on the right reopens a saved exchange. Clear history removes them all.
* Questions that compare documents work the same way: ask "How do X and Y differ on Z?" and expect citations from both.

## Experiments

Shows finished evaluation runs (created from the command line; `docs/evaluation.md`): all metrics per configuration with bars,
95% intervals and a star on the best, correctness by question type, and the full configuration of the run. With no runs it says
how to create one.

## Command line

```
.venv\Scripts\python.exe -m pkb serve                      # start the app
.venv\Scripts\python.exe -m pkb ingest paper.pdf notes.md  # add files without the browser (--tags a,b)
.venv\Scripts\python.exe -m pkb query "What is ...?" --arm A3 [--json]
.venv\Scripts\python.exe -m pkb check-index [--repair]     # compare SQLite, full-text and vector indexes
.venv\Scripts\python.exe -m pkb doctor                     # Ollama, model and libraries
.venv\Scripts\python.exe -m pkb eval validate              # also: build-corpus, ingest, calibrate, run
```

## Keyboard and accessibility

Every control is reachable by keyboard; the upload box opens with Enter or Space; dialogs close with Escape; a "Skip to content"
link appears on the first Tab. Colours are checked for contrast in both themes, and animations stop when your system asks for
reduced motion. The theme button (bottom of the sidebar) switches between *Lamplight* (dark) and *Daylight*.

## Your data

Documents, the index, history and logs stay in the `data` and `logs` folders of the project. Nothing is sent anywhere. The app
has no login, so it listens on `127.0.0.1` only; keep it that way on a shared network.
