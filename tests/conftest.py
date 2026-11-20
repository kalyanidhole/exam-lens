from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import ROOT
from core.question_extractor import extract_questions
from core.syllabus_mapper import parse_syllabus
from core.pipeline import run_analysis


@pytest.fixture
def sample_questions():
    return extract_questions((ROOT / "data/sample_question_paper.txt").read_text())


@pytest.fixture
def sample_units():
    return parse_syllabus((ROOT / "data/sample_syllabus.txt").read_text())


@pytest.fixture
def analysis(sample_questions, sample_units):
    return run_analysis(sample_questions, sample_units, "Synthetic sample", "Five-unit sample")
