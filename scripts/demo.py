"""Run a fully offline end-to-end sample, persist it, and export real reports."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import ROOT
from core.document_parser import extract_text
from core.question_extractor import extract_questions
from core.syllabus_mapper import parse_syllabus
from core.pipeline import run_analysis
from core.similarity_engine import SimilarityEngine
from core.report_generator import csv_report, json_report, pdf_report
from database.db import save_analysis, load_analysis


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "reports")
    parser.add_argument("--method", choices=["tfidf", "semantic"], default="tfidf")
    parser.add_argument("--use-ml", action="store_true", help="Use a trained local Bloom model if available")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    paper = ROOT / "data/sample_question_paper.txt"
    syllabus = ROOT / "data/sample_syllabus.txt"
    analysis = run_analysis(extract_questions(extract_text(paper.read_bytes(), paper.name)),
                            parse_syllabus(extract_text(syllabus.read_bytes(), syllabus.name)), paper.name, syllabus.name,
                            engine=SimilarityEngine(args.method, allow_download=False), use_ml=args.use_ml)
    save_analysis(analysis)
    assert load_analysis(analysis["id"])["summary"] == analysis["summary"]
    for extension, generate in (("csv", csv_report), ("json", json_report), ("pdf", pdf_report)):
        (args.output / f"sample_analysis.{extension}").write_bytes(generate(analysis))
    import json
    print(json.dumps(analysis["summary"], indent=2))
    print(f"Actual matching method: {analysis['settings']['method']}")
    for warning in analysis["warnings"]:
        print(f"Notice: {warning}")
    print(f"Reports: {args.output}\nSaved analysis: {analysis['id']}")


if __name__ == "__main__":
    main()
