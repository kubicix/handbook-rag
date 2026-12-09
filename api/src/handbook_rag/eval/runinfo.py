"""The stamp every published results file carries: commit, hashes, models, hardware."""

import os
import subprocess
from datetime import date
from pathlib import Path

import httpx
from pydantic import BaseModel

from handbook_rag.answer.language import QuestionLang
from handbook_rag.answer.prompts import PROMPTS
from handbook_rag.config import Settings
from handbook_rag.eval.freeze import corpus_tree_sha256, file_sha256

UNKNOWN = "unknown"


class RunInfo(BaseModel):
    date: str
    commit: str
    dirty: bool
    corpus_sha256: str
    questions_sha256: str
    split: str
    embed_model: str
    embed_digest: str
    llm_model: str
    llm_digest: str
    prompt_version: str
    hardware: str
    repeats: int
    question_lang: str = "tr"  # results files from before M7 carry no language: Turkish


def _git(repo: Path, *args: str) -> str | None:
    try:
        done = subprocess.run(
            ["git", *args], cwd=repo, capture_output=True, text=True, check=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout


# Files a published-run workflow rewrites between runs; they do not make a tree dirty.
_IGNORED_CHANGES = ("eval/TEST_RUNS.md", "docs/results/")


def _is_tracked_change(line: str) -> bool:
    path = line[3:].split(" -> ")[-1].strip().strip('"')
    return not path.startswith(_IGNORED_CHANGES)


def git_state(repo: Path) -> tuple[str, bool]:
    """(HEAD commit, dirty). Dirty means tracked files changed, ignoring `_IGNORED_CHANGES`.

    Untracked files do not count. When git cannot answer, the commit is "unknown" and dirty
    is True.
    """
    head = _git(repo, "rev-parse", "HEAD")
    status = _git(repo, "status", "--porcelain", "--untracked-files=no")
    if head is None or status is None:
        return (UNKNOWN, True)
    return (head.strip(), any(_is_tracked_change(line) for line in status.splitlines()))


def _ollama_root(base_url: str) -> str:
    root = base_url.rstrip("/")
    return root[: -len("/v1")] if root.endswith("/v1") else root


async def ollama_digest(client: httpx.AsyncClient, base_url: str, model: str) -> str:
    """Digest of `model` from Ollama's GET /api/tags; "unknown" if not Ollama or unreachable."""
    try:
        response = await client.get(f"{_ollama_root(base_url)}/api/tags")
        models = response.json()["models"] if response.status_code == 200 else []
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return UNKNOWN
    names = {model, model if ":" in model else f"{model}:latest"}
    for entry in models:
        if isinstance(entry, dict) and (entry.get("name") in names or entry.get("model") in names):
            return str(entry.get("digest") or UNKNOWN)
    return UNKNOWN


async def _digests(settings: Settings) -> tuple[str, str, str, str]:
    """(embed model, embed digest, llm model, llm digest); stub runs are marked as stub."""
    if settings.llm_provider == "stub":
        return ("stub", "n/a (stub)", "stub", "n/a (stub)")
    async with httpx.AsyncClient(timeout=5.0) as client:
        embed = await ollama_digest(client, settings.effective_embed_base_url, settings.embed_model)
        llm = await ollama_digest(client, settings.llm_base_url, settings.llm_model)
    return (settings.embed_model, embed, settings.llm_model, llm)


def question_path(repo: Path, split: str, question_lang: QuestionLang = "tr") -> Path:
    """The question file of a split: `{split}.jsonl`, or `{split}-en.jsonl` for English."""
    suffix = "-en" if question_lang == "en" else ""
    return repo / "eval" / "questions" / f"{split}{suffix}.jsonl"


async def collect_run_info(
    settings: Settings,
    split: str,
    repeats: int = 1,
    *,
    repo: Path,
    question_lang: QuestionLang = "tr",
) -> RunInfo:
    """Stamp for a run in `repo`: git state, corpus and question hashes, models, hardware.

    The question hash is that of the file for `question_lang`; the prompt version is the one
    that language runs with.
    """
    commit, dirty = git_state(repo)
    embed_model, embed_digest, llm_model, llm_digest = await _digests(settings)
    return RunInfo(
        date=date.today().isoformat(),
        commit=commit,
        dirty=dirty,
        corpus_sha256=corpus_tree_sha256(settings.data_dir),
        questions_sha256=file_sha256(question_path(repo, split, question_lang)),
        split=split,
        embed_model=embed_model,
        embed_digest=embed_digest,
        llm_model=llm_model,
        llm_digest=llm_digest,
        prompt_version=PROMPTS[question_lang][0],
        hardware=os.environ.get("HANDBOOK_HARDWARE") or UNKNOWN,
        repeats=repeats,
        question_lang=question_lang,
    )
