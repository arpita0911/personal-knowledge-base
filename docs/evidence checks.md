# Evidence assessment and citation verification

These two checks are the project's central contribution and what configuration **A3** adds on top of hybrid retrieval and
reranking. Retrieval-augmented generation, hybrid search, cross-encoder reranking and cited answers are established techniques
and are used here as such; the work of this project is combining them with explicit evidence checks and **measuring** whether
the checks help, using a harness that is separate from the app (`docs/evaluation.md`).

Both checks are deterministic code. They cost no extra model call. Their behaviour is described here exactly as implemented in
`src/pkb/assessment.py` and `src/pkb/verification.py`; whether they improve results on a real document collection is an empirical
question that this repository can only answer on your machine (see `docs/limitations.md`).

## 1. Before generation: is the evidence enough?

For a question and its retrieved passages the assessor computes:

| Signal | Meaning |
|---|---|
| `relevance` | Score of the best passage: the cross-encoder probability when reranking ran, else the dense cosine similarity, else a normalised fusion score. |
| `coverage` | Share of the question's content words (stop words removed, lightly stemmed) that occur in the top three passages or their headings. |
| `margin` | Best minus second-best relevance. Reported to the user; it is not thresholded. |

Verdict:

* **insufficient** when `relevance < t_low` or `coverage < c_low`. No model call is made; the answer is "I couldn't find enough evidence in your library to answer this reliably", with the reasons.
* **sufficient** when `relevance >= t_high` and `coverage >= c_high`.
* **weak** otherwise. The model is still asked, but the prompt adds a note to answer only the supported part and to say what the passages do not cover.

The four thresholds are not hand-picked. `python -m pkb eval calibrate` fits them on the labelled **dev** split of the benchmark:

* A dev question is *positive* if it is answerable and the retrieved passages contain a gold span; otherwise *negative*.
* `t_low` and `c_low` are the pair that refuses the largest share of negatives while still keeping at least 90% (`--min-keep`) of the positives. If no pair meets that cap, the best balanced accuracy is used.
* `t_high` and `c_high` are the 25th percentile of the positives' relevance and coverage.
* The result is written to `data/calibration.json` together with the dev-set sizes and a warning when a class has fewer than five questions.

Until a calibration exists, conservative defaults (`t_low 0.10`, `t_high 0.50`, `c_low 0.25`, `c_high 0.50`) are used and every
answer says so in its warnings. A calibration made with a different reranker or embedding model is ignored for the same reason.
Calibration is only as good as the labelled dev questions: with a different document collection you should expect to
re-calibrate.

## 2. After generation: is every claim backed by what it cites?

The model is asked to answer in JSON with `[S1]`-style markers and to set `status` to `answered`, `insufficient` or `conflict`.
Nothing the user sees about sources comes from the model. The verifier rebuilds it from the stored passages:

1. Markers that point at a passage which was not provided are ignored, and counted as `invalid_markers`.
2. A marker written after the full stop is moved back to the sentence it follows.
3. A sentence is a *claim* if it has at least four content words, or contains a number, or cites a passage and has a content word of its own. A claim must cite a valid passage. A short sentence (up to eight content words, no number) that hedges ("the documents do not say ...", "the sources differ") and cites nothing is exempt; a hedge that cites something, or that contains a number, is still checked.
4. A cited claim is **supported** when at least `PKB_SUPPORT_MIN` (default 0.6) of its content words occur in the passages it cites, and every number in it occurs in them.
5. Unsupported and uncited claims are **removed** from the displayed answer, and the user is told how many were removed. If nothing is left, the answer becomes "I could not ground an answer in the retrieved passages, so I am not giving one".
6. Remaining citations are renumbered in order of first use. Each shows the document, version, page, section, the stored excerpt, and the best-matching sentence highlighted.
7. A reported **conflict** is only shown as one when its citations span at least two documents. Otherwise the answer is shown normally with a warning.

With A0 to A2 the same code runs in counting mode: it never removes anything, so the evaluation can compare the unverified
answers against the verified ones on the same questions.

### What it cannot do

* It is lexical. A correct paraphrase that shares few words with its passage can be removed, and a sentence that reuses the passage's words while distorting the meaning can pass. The evaluation reports how often a correct answer was modified (`answer_modified_rate`) so you can see the cost on your own collection.
* It does not check that the cited passage *entails* the claim, only that it contains the claim's terms and numbers.
* The conflict check ensures two documents are cited, not that they truly disagree.

## Where this appears in the app

* The answer shows numbered chips. Clicking one opens that source's passage with the supporting sentence highlighted.
* **Not enough evidence** (amber) and **The sources disagree** (lavender, with both sources side by side) are separate states, not styled answers.
* "How this answer was built" lists the retrieved passages, the assessment meters against their thresholds, the citation check summary and the per-stage timings.
