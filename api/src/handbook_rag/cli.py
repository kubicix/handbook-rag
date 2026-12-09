import argparse
import asyncio
import json
import sys
from pathlib import Path

from handbook_rag.answer.language import QuestionLang
from handbook_rag.answer.pipeline import AnswerPipeline
from handbook_rag.config import Settings, get_settings
from handbook_rag.corpus.clef_import import import_clef
from handbook_rag.corpus.loader import collection_ids, corpus_stats, load_collection
from handbook_rag.corpus.store import CorpusStore
from handbook_rag.corpus.validate import validate_collection
from handbook_rag.eval.answer_eval import AnswerReport, run_answer_eval
from handbook_rag.eval.compare import CompareResult, compare_runs
from handbook_rag.eval.dataset import load_questions
from handbook_rag.eval.freeze import check_frozen, freeze
from handbook_rag.eval.labels import export_label_sheet, import_labels
from handbook_rag.eval.report import render_answer_markdown, render_retrieval_markdown
from handbook_rag.eval.retrieval_eval import (
    RetrievalReport,
    load_report,
    run_retrieval_eval,
    select_cross_lingual,
)
from handbook_rag.eval.runinfo import RunInfo, collect_run_info, git_state, question_path
from handbook_rag.index.es import make_es
from handbook_rag.index.indexer import CHUNKERS, ingest
from handbook_rag.llm.factory import make_clients
from handbook_rag.retrieval.service import SearchService, SearchUnavailable


def corpus_validate(data_dir: Path) -> int:
    """Validate every collection under data_dir; print one line per error; return the exit code."""
    ids = collection_ids(data_dir)
    if not ids:
        print(f"No collection.yaml found under {data_dir.resolve()}.")
        return 1
    errors = [f"{cid}/{e}" for cid in ids for e in validate_collection(data_dir, cid)]
    if errors:
        print(*errors, sep="\n")
        return 1
    clauses = sum(row["clauses"] for row in corpus_stats(data_dir))
    noun = "collection" if len(ids) == 1 else "collections"
    print(f"OK: {len(ids)} {noun}, {clauses} clauses")
    return 0


def corpus_stats_md(data_dir: Path) -> str:
    """Render corpus_stats as a Markdown table."""
    columns = ("collection", "lang", "translation_status", "documents", "clauses", "characters")
    numeric = ("documents", "clauses", "characters")
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---:" if c in numeric else "---" for c in columns) + " |",
    ]
    lines += [
        "| " + " | ".join(str(row[c]) for c in columns) + " |" for row in corpus_stats(data_dir)
    ]
    return "\n".join(lines)


def find_repo_root() -> Path | None:
    """Walk up from the working directory, then from this file, to the repository root.

    The root is the first directory that holds both `eval/` and `data/collections/`.
    """
    for start in (Path.cwd(), Path(__file__).resolve().parent):
        for candidate in (start, *start.parents):
            if (candidate / "eval").is_dir() and (candidate / "data" / "collections").is_dir():
                return candidate
    return None


TEST_RUNS = "eval/TEST_RUNS.md"
METHODS = ("bm25", "dense", "hybrid")


async def _retrieval_report(
    args: argparse.Namespace, repo: Path, settings: Settings
) -> RetrievalReport:
    questions = load_questions(question_path(repo, args.split, _question_lang(args)))
    scored = [q for q in questions if q.gold_clause_ids]
    skipped = 0
    if args.index_lang != args.lang:
        english = {c.clause_id for c in load_collection(settings.data_dir, "clef", args.index_lang)}
        scored, skipped = select_cross_lingual(scored, english)
    es = make_es(settings)
    try:
        search = SearchService(es, make_clients(settings)[1], settings)
        info = await collect_run_info(
            settings, args.split, repo=repo, question_lang=_question_lang(args)
        )
        rows = await run_retrieval_eval(
            search,
            scored,
            methods=METHODS,
            lang=args.index_lang,
            chunker=args.chunker,
            depth=args.depth,
        )
    finally:
        await es.close()
    config = {
        "lang": args.lang,
        "index_lang": args.index_lang,
        "chunker": args.chunker,
        "depth": args.depth,
        "candidate_depth": settings.candidate_depth,
        "methods": list(METHODS),
        "questions in split": len(questions),
        "questions scored (with gold clauses)": len(scored),
        "questions skipped (gold not in the English set)": skipped,
    }
    return RetrievalReport(info=info, config=config, rows=rows)


def _question_lang(args: argparse.Namespace) -> QuestionLang:
    """The --question-lang of a run; Turkish when the namespace was built without it."""
    return "en" if getattr(args, "question_lang", "tr") == "en" else "tr"


def _final_refusals(repo: Path) -> list[str]:
    """Reasons a --final run may not start: unfrozen sets or corpus, or a dirty tree."""
    messages = check_frozen(repo)
    if git_state(repo)[1]:
        messages.append("working tree has uncommitted changes to tracked files; commit them first")
    return messages


def _out_label(out: Path, repo: Path) -> str:
    """Results path for TEST_RUNS.md: relative to the repository root when inside it."""
    resolved = out.resolve()
    try:
        return resolved.relative_to(repo.resolve()).as_posix()
    except ValueError:
        return resolved.as_posix()


def _split_refusal(args: argparse.Namespace) -> str | None:
    """Why the split/--final or the question/index language combination is refused, if it is."""
    lang = getattr(args, "lang", "tr")
    index_lang = getattr(args, "index_lang", None) or lang
    if _question_lang(args) == "en" and (lang, index_lang) != ("tr", "tr"):
        return "English questions run on the Turkish index only"
    if args.split == "test" and not args.final:
        return "test split needs --final and a line in eval/TEST_RUNS.md"
    if args.final and args.split != "test":
        return "--final is only for --split test; a dev run is not logged"
    return None


def _run_context(args: argparse.Namespace, what: str) -> tuple[Path, Settings] | int:
    """Repository and settings of an eval run, or the exit code 2 after printing the reason."""
    if (reason := _split_refusal(args)) is not None:
        print(reason, file=sys.stderr)
        return 2
    settings = get_settings()
    if settings.llm_provider == "stub":
        print(f"stub mode cannot measure {what}; unset LLM_PROVIDER=stub", file=sys.stderr)
        return 2
    repo = args.repo if args.repo is not None else find_repo_root()
    if repo is None:
        raise SystemExit("Repository not found: no directory with eval/ and data/collections/.")
    refusals = _final_refusals(repo) if args.final else []
    if refusals:
        print(*refusals, sep="\n", file=sys.stderr)
        return 2
    if "data_dir" not in settings.model_fields_set:
        settings = settings.model_copy(update={"data_dir": repo / "data" / "collections"})
    return repo, settings


def _log_test_run(repo: Path, info: RunInfo, kind: str, out: Path) -> None:
    if info.question_lang == "en":
        kind = f"{kind} (en)"
    line = f"| {info.date} | {info.commit} | {kind} | {_out_label(out, repo)} |"
    with (repo / TEST_RUNS).open("a", encoding="utf-8", newline="\n") as log:
        log.write(line + "\n")


def retrieval_command(args: argparse.Namespace) -> int:
    """Run `eval retrieval`; a test-split run needs --final and is logged in TEST_RUNS.md."""
    context = _run_context(args, "retrieval")
    if isinstance(context, int):
        return context
    repo, settings = context
    args.chunker = args.chunker or settings.chunker
    args.index_lang = args.index_lang or args.lang
    try:
        report = asyncio.run(_retrieval_report(args, repo, settings))
    except SearchUnavailable as error:
        raise SystemExit(str(error)) from error
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report.model_dump_json(indent=2), encoding="utf-8", newline="\n")
    if args.final:
        _log_test_run(repo, report.info, "retrieval", args.out)
    print(f"wrote {args.out}")
    return 0


async def _answer_report(args: argparse.Namespace, repo: Path, settings: Settings) -> AnswerReport:
    questions = load_questions(question_path(repo, args.split, _question_lang(args)))
    es = make_es(settings)
    try:
        chat, embedder = make_clients(settings)
        pipeline = AnswerPipeline(
            SearchService(es, embedder, settings), chat, CorpusStore(settings.data_dir), settings
        )
        info = await collect_run_info(
            settings, args.split, args.repeats, repo=repo, question_lang=_question_lang(args)
        )
        rows = await run_answer_eval(pipeline, questions, repeats=args.repeats)
    finally:
        await es.close()
    config = {
        "retrieval_method": settings.retrieval_method,
        "retrieval_method_en": settings.retrieval_method_en,
        "k_context": settings.k_context,
        "candidate_depth": settings.candidate_depth,
        "chunker": settings.chunker,
        "version_trigger_rank": settings.version_trigger_rank,
        "llm_reasoning_effort": settings.llm_reasoning_effort,
        "llm_timeout_s": settings.llm_timeout_s,
        "questions in split": len(questions),
    }
    return AnswerReport(info=info, config=config, rows=rows)


def answers_command(args: argparse.Namespace) -> int:
    """Run `eval answers`; a test-split run needs --final and is logged in TEST_RUNS.md."""
    context = _run_context(args, "answers")
    if isinstance(context, int):
        return context
    repo, settings = context
    try:
        report = asyncio.run(_answer_report(args, repo, settings))
    except SearchUnavailable as error:
        raise SystemExit(str(error)) from error
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(report.model_dump_json(indent=2), encoding="utf-8", newline="\n")
    if args.final:
        _log_test_run(repo, report.info, "answers", args.out)
    print(f"wrote {args.out}")
    return 0


def _is_answer_file(path: Path) -> bool:
    return bool(json.loads(path.read_text(encoding="utf-8")).get("kind") == "answers")


def report_command(args: argparse.Namespace) -> int:
    """Run `eval report`: render a retrieval or an answers results file as Markdown."""
    if not _is_answer_file(args.input):
        if args.labels is not None:
            print("--labels only applies to an answers results file", file=sys.stderr)
            return 2
        print(render_retrieval_markdown(load_report(args.input)), end="")
        return 0
    report = AnswerReport.model_validate_json(args.input.read_text(encoding="utf-8"))
    try:
        labels = import_labels(args.labels) if args.labels is not None else None
    except (OSError, ValueError) as error:
        print(f"cannot read labels: {error}", file=sys.stderr)
        return 2
    unknown = sorted(set(labels or {}) - {r.question_id for r in report.rows})
    if unknown:
        print(
            f"warning: labels for questions not in this run: {', '.join(unknown)}", file=sys.stderr
        )
    print(render_answer_markdown(report, labels), end="")
    return 0


def labels_command(args: argparse.Namespace) -> int:
    """Run `eval labels export`: write the manual label sheet of an answers results file."""
    report = AnswerReport.model_validate_json(args.input.read_text(encoding="utf-8"))
    data_dir = get_settings().data_dir
    if not data_dir.is_dir() and (repo := find_repo_root()) is not None:
        data_dir = repo / "data" / "collections"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    export_label_sheet(report.rows, CorpusStore(data_dir), args.out)
    print(f"wrote {args.out}")
    return 0


def _positive_int(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, got {value}")
    return value


def _run_line(label: str, path: Path, report: RetrievalReport) -> str:
    config = report.config
    parts = [f"{key}: {config[key]}" for key in ("lang", "chunker", "depth", "candidate_depth")]
    parts.append(f"question language: {report.info.question_lang}")
    parts.append(f"embedding: {report.info.embed_model}")
    return f"- {label}: {path.name} ({', '.join(parts)})"


def _compare_markdown(
    args: argparse.Namespace, a: RetrievalReport, b: RetrievalReport, result: CompareResult
) -> str:
    net = (
        f"a +{result.net}" if result.net > 0 else f"b +{-result.net}" if result.net < 0 else "none"
    )
    lines = [
        f"## Comparison: {result.method}, Hit@{result.k}",
        "",
        _run_line("a", args.a, a),
        _run_line("b", args.b, b),
        "",
    ]
    if args.pair_by_id and a.info.questions_sha256 != b.info.questions_sha256:
        lines += ["paired by question ID across question files", ""]
    lines += [
        f"Hit@{result.k} a: {result.hits_a}/{result.n}, b: {result.hits_b}/{result.n}",
        f"paired (only a / only b / same): {result.only_a} / {result.only_b} / {result.same}",
        f"net wins: {net}",
        f"separated: {'yes' if result.separated else 'no'}",
    ]
    return "\n".join(lines) + "\n"


def compare_command(args: argparse.Namespace) -> int:
    """Run `eval compare`: paired Hit@k counts of two result files; exit 2 when they cannot pair."""
    try:  # pydantic's ValidationError is a ValueError
        a, b = load_report(args.a), load_report(args.b)
        result = compare_runs(a, b, method=args.method, k=args.k, pair_by_id=args.pair_by_id)
    except (OSError, ValueError) as error:
        print(f"cannot compare: {error}", file=sys.stderr)
        return 2
    print(_compare_markdown(args, a, b, result), end="")
    return 0


def eval_command(args: argparse.Namespace) -> int:
    """Run an `eval` subcommand: freeze, check-frozen, retrieval or report."""
    if args.eval_command == "retrieval":
        return retrieval_command(args)
    if args.eval_command == "answers":
        return answers_command(args)
    if args.eval_command == "labels":
        return labels_command(args)
    if args.eval_command == "report":
        return report_command(args)
    if args.eval_command == "compare":
        return compare_command(args)
    repo = args.repo if args.repo is not None else find_repo_root()
    if repo is None:
        raise SystemExit("Repository not found: no directory with eval/ and data/collections/.")
    if args.eval_command == "freeze":
        try:
            entry = freeze(repo, args.reason, args.approved_by)
        except ValueError as error:
            raise SystemExit(str(error)) from error
        print(json.dumps(entry, indent=2, ensure_ascii=False))
        return 0
    messages = check_frozen(repo)
    if messages:
        print(*messages, sep="\n")
        return 1
    print("OK")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="handbook-rag")
    commands = parser.add_subparsers(dest="command", required=True)
    ingest_cmd = commands.add_parser("ingest", help="Build the passage index for one language.")
    ingest_cmd.add_argument("--lang", choices=("tr", "en"), default="tr")
    ingest_cmd.add_argument(
        "--chunker", choices=CHUNKERS, default=None, help="Default: the CHUNKER setting."
    )
    ingest_cmd.add_argument("--data-dir", type=Path, help="Overrides DATA_DIR.")
    corpus_cmd = commands.add_parser("corpus", help="Check and describe the corpus.")
    corpus_commands = corpus_cmd.add_subparsers(dest="corpus_command", required=True)
    validate_cmd = corpus_commands.add_parser("validate", help="Validate every collection.")
    validate_cmd.add_argument("--data-dir", type=Path, help="Overrides DATA_DIR.")
    stats_cmd = corpus_commands.add_parser("stats", help="Count documents, clauses, characters.")
    stats_cmd.add_argument("--format", choices=("md",), default="md")
    stats_cmd.add_argument("--data-dir", type=Path, help="Overrides DATA_DIR.")
    import_cmd = corpus_commands.add_parser("import-clef", help="Download the Clef handbook.")
    import_cmd.add_argument("--commit", required=True, help="Commit of github.com/clef/handbook.")
    import_cmd.add_argument("--data-dir", type=Path, help="Overrides DATA_DIR.")
    eval_cmd = commands.add_parser("eval", help="Freeze and check the evaluation sets.")
    eval_commands = eval_cmd.add_subparsers(dest="eval_command", required=True)
    freeze_cmd = eval_commands.add_parser("freeze", help="Record the hashes in eval/MANIFEST.json.")
    freeze_cmd.add_argument("--reason", required=True, help="Why the freeze or change is made.")
    freeze_cmd.add_argument("--approved-by", required=True, help="Name of the owner who approved.")
    freeze_cmd.add_argument("--repo", type=Path, help="Repository root (default: found upward).")
    check_cmd = eval_commands.add_parser("check-frozen", help="Compare with the last entry.")
    check_cmd.add_argument("--repo", type=Path, help="Repository root (default: found upward).")
    retrieval_cmd = eval_commands.add_parser("retrieval", help="Score bm25, dense and hybrid.")
    retrieval_cmd.add_argument("--split", choices=("dev", "test"), required=True)
    retrieval_cmd.add_argument("--final", action="store_true", help="Required for the test split.")
    retrieval_cmd.add_argument("--lang", choices=("tr", "en"), default="tr")
    retrieval_cmd.add_argument(
        "--index-lang",
        choices=("tr", "en"),
        default=None,
        help="Language of the index searched (default: --lang). With en, Turkish questions "
        "run on the English index and only Clef questions with English gold are scored.",
    )
    retrieval_cmd.add_argument(
        "--question-lang",
        choices=("tr", "en"),
        default="tr",
        help="Language of the questions: tr reads eval/questions/<split>.jsonl, en reads "
        "<split>-en.jsonl. English questions run on the Turkish index only (keep --lang tr).",
    )
    retrieval_cmd.add_argument(
        "--chunker", choices=CHUNKERS, default=None, help="Default: the CHUNKER setting."
    )
    retrieval_cmd.add_argument(
        "--depth", type=_positive_int, default=10, help="Hits kept per method."
    )
    retrieval_cmd.add_argument("--out", type=Path, required=True, help="JSON results file.")
    retrieval_cmd.add_argument("--repo", type=Path, help="Repository root (default: found upward).")
    report_cmd = eval_commands.add_parser("report", help="Render a results file as Markdown.")
    report_cmd.add_argument("--in", dest="input", type=Path, required=True)
    report_cmd.add_argument("--labels", type=Path, help="Filled label sheet (answers files).")
    answers_cmd = eval_commands.add_parser("answers", help="Run the answer pipeline on a split.")
    answers_cmd.add_argument("--split", choices=("dev", "test"), required=True)
    answers_cmd.add_argument("--final", action="store_true", help="Required for the test split.")
    answers_cmd.add_argument(
        "--question-lang",
        choices=("tr", "en"),
        default="tr",
        help="Language of the questions: tr reads eval/questions/<split>.jsonl, en reads "
        "<split>-en.jsonl and runs prompt p7.",
    )
    answers_cmd.add_argument("--repeats", type=_positive_int, default=3)
    answers_cmd.add_argument("--out", type=Path, required=True, help="JSON results file.")
    answers_cmd.add_argument("--repo", type=Path, help="Repository root (default: found upward).")
    labels_cmd = eval_commands.add_parser("labels", help="Manual faithfulness label sheet.")
    labels_commands = labels_cmd.add_subparsers(dest="labels_command", required=True)
    export_cmd = labels_commands.add_parser("export", help="Write the sheet for repeat 1.")
    export_cmd.add_argument("--in", dest="input", type=Path, required=True)
    export_cmd.add_argument("--out", type=Path, required=True, help="CSV label sheet.")
    compare_cmd = eval_commands.add_parser("compare", help="Pair two results files on Hit@k.")
    compare_cmd.add_argument("--a", type=Path, required=True, help="First JSON results file.")
    compare_cmd.add_argument("--b", type=Path, required=True, help="Second JSON results file.")
    compare_cmd.add_argument("--method", choices=METHODS, default="hybrid")
    compare_cmd.add_argument("--k", type=_positive_int, default=3)
    compare_cmd.add_argument(
        "--pair-by-id",
        action="store_true",
        help="Pair by question ID even when the question files differ (Turkish and English).",
    )
    args = parser.parse_args(argv)
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(encoding="utf-8")  # Turkish messages must not depend on the console codepage

    if args.command == "eval":
        return eval_command(args)

    settings = get_settings()
    if args.data_dir is not None:
        settings = settings.model_copy(update={"data_dir": args.data_dir})
    elif (
        args.command == "corpus"
        and args.corpus_command in ("validate", "stats")
        and "data_dir" not in settings.model_fields_set
    ):
        repo = find_repo_root()
        if repo is not None:
            settings = settings.model_copy(update={"data_dir": repo / "data" / "collections"})
    if not settings.data_dir.is_dir():
        raise SystemExit(
            f"Data directory not found: {settings.data_dir.resolve()}. "
            "DATA_DIR is relative to the working directory; set DATA_DIR or pass --data-dir."
        )
    if args.command == "corpus":
        if args.corpus_command == "validate":
            return corpus_validate(settings.data_dir)
        if args.corpus_command == "import-clef":
            count = asyncio.run(import_clef(settings.data_dir, args.commit))
            print(f"imported {count} files")
            return 0
        print(corpus_stats_md(settings.data_dir))
        return 0
    chunker = args.chunker or settings.chunker
    count = asyncio.run(ingest(settings, lang=args.lang, chunker=chunker))
    print(f"Indexed {count} passages.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
