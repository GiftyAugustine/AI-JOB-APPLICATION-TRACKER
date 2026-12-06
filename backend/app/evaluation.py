"""
Metrics for evaluating the LLM's extraction against hand-labelled answers.

For list fields (skills, languages) we use PRECISION, RECALL and F1:

  expected (your label):  {Python, SQL, Docker}
  predicted (the LLM):    {Python, SQL, AWS}

  TP true positives  = in both                       -> Python, SQL   (2)
  FP false positives = predicted but not expected    -> AWS           (1)  "invented"
  FN false negatives = expected but not predicted    -> Docker        (1)  "missed"

  precision = TP / (TP + FP) = 2/3  "Of what the LLM said, how much was right?"
  recall    = TP / (TP + FN) = 2/3  "Of what was there, how much did it find?"
  F1        = harmonic mean of the two: one number that is only high if BOTH are high.

Why not just "accuracy"? An LLM that lists 50 skills for every posting would
find everything (recall 100%) but be mostly wrong (low precision). An LLM that
lists only "Python" would rarely be wrong but miss most things. Precision and
recall show both kinds of mistakes separately.

MICRO-AVERAGING: we add up TP/FP/FN over ALL postings, then compute the
metrics once. So a posting with 15 skills counts more than one with 2, which
is fair: there were more chances to be right or wrong.
"""
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field


@dataclass
class Counts:
    """Running totals of TP/FP/FN, with the metrics computed from them."""

    tp: int = 0
    fp: int = 0
    fn: int = 0

    def add(self, other: "Counts") -> None:
        self.tp += other.tp
        self.fp += other.fp
        self.fn += other.fn

    # @property: used like an attribute (counts.precision), computed on demand
    @property
    def precision(self) -> float:
        # Nothing predicted -> nothing wrongly predicted -> 1.0 by convention
        return 1.0 if self.tp + self.fp == 0 else self.tp / (self.tp + self.fp)

    @property
    def recall(self) -> float:
        # Nothing expected -> nothing missed -> 1.0 by convention
        return 1.0 if self.tp + self.fn == 0 else self.tp / (self.tp + self.fn)

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 0.0 if p + r == 0 else 2 * p * r / (p + r)


@dataclass
class ListComparison:
    counts: Counts
    missed: list[str] = field(default_factory=list)  # expected, not found (FN)
    extra: list[str] = field(default_factory=list)   # found, not expected (FP)


def compare_lists(
    expected: Iterable[str], predicted: Iterable[str], normalize: Callable[[str], str]
) -> ListComparison:
    """Compare two lists after normalising every item with `normalize`.

    We compare SETS of normalised names, so order and duplicates don't matter,
    and "Postgres" vs "PostgreSQL" counts as the same skill.
    `missed` and `extra` keep the original spelling, for a readable report.
    """
    expected_map = {normalize(x): x for x in expected if normalize(x)}
    predicted_map = {normalize(x): x for x in predicted if normalize(x)}
    exp_keys, pred_keys = set(expected_map), set(predicted_map)

    return ListComparison(
        counts=Counts(
            tp=len(exp_keys & pred_keys),  # & = intersection: in both
            fp=len(pred_keys - exp_keys),  # - = difference: only in predicted
            fn=len(exp_keys - pred_keys),  # only in expected
        ),
        missed=sorted(expected_map[k] for k in exp_keys - pred_keys),
        extra=sorted(predicted_map[k] for k in pred_keys - exp_keys),
    )


# German names the LLM or a label might use -> English
_LANGUAGE_NAMES = {"deutsch": "german", "englisch": "english", "französisch": "french"}


def normalize_language(name: str) -> str:
    """'German (B2)' -> 'german',  'Englisch' -> 'english'.

    We only check WHICH languages were found, not the level, because levels
    are written in too many ways ("fluent", "C1", "verhandlungssicher").
    """
    base = re.sub(r"\(.*?\)", "", name)  # remove anything in brackets
    base = base.split(",")[0].split(" - ")[0].strip().lower()
    base = base.split()[0] if base else ""  # "german fluent" -> "german"
    return _LANGUAGE_NAMES.get(base, base)


def normalize_text(text: str) -> str:
    """Lowercase, drop punctuation and extra spaces: for comparing names."""
    text = re.sub(r"[^\w\s]", " ", text.lower())
    return " ".join(text.split())


def normalize_title(title: str) -> str:
    """Job titles: also remove gender tags like (m/f/d), (m/w/d), (all genders)."""
    title = re.sub(r"\((?:m|w|f|d|x|all genders?|gn)(?:\s*/\s*\w+)*\)", "", title, flags=re.I)
    return normalize_text(title)
