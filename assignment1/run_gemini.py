"""Run both Assignment 1 prompts for each of the three paper pairs."""

import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
PAIRS = ("pair1", "pair2", "pair3")
STRATEGIES = ("direct", "structured")
OUTPUT_FIELDS = {"conflicting_claim", "conflict_type", "explanation"}
DEFAULT_MODEL = "gemini-3.5-flash-lite"


def load_prompts(prompt_dir: Path) -> dict[str, str]:
    prompts = {}
    for pair in PAIRS:
        for strategy in STRATEGIES:
            name = f"{pair}_{strategy}"
            path = prompt_dir / f"{name}.txt"
            text = path.read_bytes().decode("utf-8")
            if not text.strip():
                raise ValueError(f"{path} is empty")
            prompts[name] = text
    return prompts


def ask_gemini(prompt: str, api_key: str, model: str) -> str:
    model = quote(model.removeprefix("models/"), safe="")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
    request = Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )

    try:
        with urlopen(request, timeout=120) as response:
            payload = json.load(response)
    except HTTPError as exc:
        status = exc.code
        exc.close()
        raise RuntimeError(f"Gemini returned HTTP {status} {exc.reason}") from None
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"Could not complete the Gemini request ({exc})") from None

    if not payload.get("candidates"):
        reason = payload.get("promptFeedback", {}).get("blockReason", "unknown")
        raise RuntimeError(f"Gemini returned no candidate ({reason})")

    candidate = payload["candidates"][0]
    parts = candidate.get("content", {}).get("parts", [])
    text = "".join(part.get("text", "") for part in parts if not part.get("thought"))
    if not text.strip():
        reason = candidate.get("finishReason", "unknown")
        raise RuntimeError(f"Gemini returned no answer text ({reason})")
    return text


def parse_answer(text: str) -> dict[str, str]:
    text = text.strip()
    fence = re.fullmatch(r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n[ \t]*```", text, re.I | re.S)
    if fence:
        text = fence.group(1)
    answer = json.loads(text)
    if not isinstance(answer, dict) or set(answer) != OUTPUT_FIELDS:
        raise ValueError("the JSON object must contain exactly the three assignment fields")
    if not all(isinstance(value, str) and value.strip() for value in answer.values()):
        raise ValueError("each field must contain a non-empty string")
    return answer


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="check and copy the six finished prompts without calling Gemini")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Gemini model ID (default: {DEFAULT_MODEL})")
    parser.add_argument("--prompts", type=Path, default=ROOT / "prompts", help="directory with the six finished prompts")
    parser.add_argument("--out", type=Path, default=ROOT / "runs", help="parent directory for generated files")
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not args.dry_run and not api_key:
        parser.error("set GEMINI_API_KEY or use --dry-run to check the prompts locally")

    try:
        prompts = load_prompts(args.prompts)
        args.out.mkdir(parents=True, exist_ok=True)
        run = Path(tempfile.mkdtemp(prefix="dry-run-" if args.dry_run else "gemini-", dir=args.out))
        prompt_dir = run / "prompts"
        prompt_dir.mkdir()
        for name, prompt in prompts.items():
            (prompt_dir / f"{name}.txt").write_bytes(prompt.encode("utf-8"))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    print(f"Saved {len(prompts)} prompts to {prompt_dir}")
    if args.dry_run:
        return 0

    answers = run / "outputs"
    answers.mkdir()
    (run / "model.txt").write_text(f"{args.model}\n", encoding="utf-8")
    failures = 0
    for name, prompt in prompts.items():
        try:
            raw = ask_gemini(prompt, api_key, args.model)
        except (RuntimeError, ValueError) as exc:
            print(f"{name}: {exc}", file=sys.stderr)
            failures += 1
            continue

        try:
            answer = parse_answer(raw)
        except ValueError as exc:
            raw_path = answers / f"{name}.txt"
            raw_path.write_text(raw, encoding="utf-8")
            print(f"{name}: invalid answer ({exc}). Raw response saved to {raw_path}", file=sys.stderr)
            failures += 1
            continue

        path = answers / f"{name}.json"
        path.write_text(json.dumps(answer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Saved {path}")

    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())
