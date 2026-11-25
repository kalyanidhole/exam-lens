# Methods and evaluation

## Verb rules and learned ML

| Approach | What it does | What it does not establish |
|---|---|---|
| Verb-based Bloom rules | Match configured action verbs, use the earliest cue, explain the rationale and indicate qualitative support | A verb alone cannot establish cognitive demand; rule support is not a measured probability |
| TF-IDF cosine baseline | Weight shared words/bigrams and compare lexical vectors; use a small plural-normalization heuristic | Synonymy, conceptual equivalence and complete syllabus coverage |
| Supervised Bloom model | Learn text/label associations through TF-IDF and Logistic Regression | Generalization beyond the small demonstration dataset or calibrated confidence |

Bloom taxonomy concerns cognitive demand, not the difficulty that a particular student experiences. All automated labels are reviewable estimates. A similarity percentage is a cosine score, not a probability that the finding is correct.

## Demonstration training corpus

`data/bloom_training_data.csv` contains 90 readable authored examples, 15 per level. These are illustrative labels created for this project, not a sampled university dataset or independent expert review. Some wording is deliberately straightforward to exercise the training pipeline. Teachers should review the labels before reuse. Verb overlap, small sample size and common domain terms limit any conclusions about real examinations.

The trainer validates labels, strips whitespace, checks conflicting duplicate texts and deduplicates before splitting. It uses a reproducible stratified seed-42 holdout of 22 questions and 68 training questions. It reports measurements from the holdout, then refits the deployed model on all 90 examples. The deployed model was not itself measured on a second independent set.

Measured during implementation with Python 3.11 and the installed Scikit-learn environment:

| Holdout measurement | Value |
|---|---:|
| Accuracy | 0.7273 |
| Macro precision | 0.7250 |
| Macro recall | 0.7361 |
| Macro F1 | 0.7183 |
| Training examples | 68 |
| Holdout examples | 22 |

These results describe only this synthetic split and are **not academic validation**. Full per-class results and confusion matrix are written by `python -m ml.train_model` to `ml/models/bloom.metrics.json`. Different package versions or revised data can change results.

Confusion matrix, rows=true labels and columns=predicted labels, in the order Remember, Understand, Apply, Analyze, Evaluate, Create:

```text
              R  U  Ap An E  C
Remember      3  0  0  0  1  0
Understand    1  2  0  1  0  0
Apply         0  0  3  0  0  0
Analyze       0  1  0  2  0  0
Evaluate      0  0  2  0  2  0
Create        0  0  0  0  0  4
```

## Similarity and mapping evaluation

The offline tests verify exact matches, unique pairs, ordering, no self-comparison,
threshold bounds, empty vocabulary, known syllabus assignments, and unassigned
questions. Older saved method names are handled using local TF-IDF for new
comparisons, with a warning and current thresholds.

The sample's repeated supervised-learning question is detected lexically. Its
advantages/benefits paraphrase illustrates a limitation: TF-IDF may miss similar
ideas when the wording differs. Thresholds require teacher adjustment on actual
course material. No precision/recall claim is made for duplicate detection or
syllabus mapping because an independently annotated reference set is unavailable.

## Heuristic quality score

The score is a weighted sum of coverage, mapping, uniqueness, distribution and marks-completeness components, disclosed in README and the PDF. No empirical calibration or university endorsement exists. A narrowly scoped exam may intentionally omit units or use one Bloom level; that can be pedagogically correct despite a lower heuristic score. Teachers must compare raw measurements against the actual assessment blueprint.

## Recommended academic evaluation

Have multiple subject experts independently label a representative, permissioned question corpus. Reconcile disagreements and report agreement. Split by paper/course to reduce leakage; evaluate Bloom macro F1, duplicate pair precision/recall, and mapping accuracy/rejection behavior on held-out papers. Calibrate thresholds and probabilities on separate development data. Measure runtime and memory on a stated CPU machine across paper sizes. Report failures and uncertainty alongside aggregate metrics. None of these future study results is implied by this prototype.
