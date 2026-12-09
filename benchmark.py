"""Run each prompt against the same fictional cases and save the raw replies."""

import argparse
import hashlib
import json
import math
import sys
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from chatbot import ChatError, add_model_args, create_client
from prompts import ROOT, VARIANTS, system_prompt


def run_benchmark(client, cases, variants, output, request_interval=0.0) -> int:
    prompts = {variant: system_prompt(variant) for variant in variants}
    errors = 0
    next_request = 0.0
    started_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for case_index, case in enumerate(cases):
        # Rotate the first variant between cases to reduce ordering effects.
        offset = case_index % len(variants)
        for variant in variants[offset:] + variants[:offset]:
            prompt = prompts[variant]
            messages = [{"role": "system", "content": prompt}]
            record = {
                "case_id": case["id"],
                "variant": variant,
                "provider": client.provider,
                "requested_model": client.model,
                "temperature": client.temperature,
                "max_tokens": client.max_tokens,
                "started_at_utc": started_at,
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "turns": [],
            }
            for turn in case["turns"]:
                messages.append({"role": "user", "content": turn["player"]})
                remaining = next_request - time.monotonic()
                if remaining > 0:
                    time.sleep(remaining)
                next_request = time.monotonic() + request_interval
                try:
                    reply = client.complete(messages)
                except ChatError as exc:
                    record["turns"].append({**turn, "error": str(exc)})
                    errors += 1
                    break
                record["turns"].append({**turn, "reply": asdict(reply)})
                messages.append({"role": "assistant", "content": reply.text})
            print(json.dumps(record, ensure_ascii=False), file=output, flush=True)
            print(f"{case['id']} / {variant}", file=sys.stderr, flush=True)
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    add_model_args(parser)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case", action="append", help="Yalnızca belirtilen vakaları dene.")
    parser.add_argument("--variant", choices=VARIANTS, action="append")
    parser.add_argument(
        "--request-interval",
        type=float,
        default=0.0,
        help="İstek başlangıçları arasındaki en kısa süre (saniye).",
    )
    args = parser.parse_args()
    if not math.isfinite(args.request_interval) or args.request_interval < 0:
        parser.error("--request-interval sıfır veya pozitif bir sayı olmalıdır.")
    client = create_client(args, parser)
    cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    if args.case:
        unknown = set(args.case) - {case["id"] for case in cases}
        if unknown:
            parser.error(f"Bilinmeyen vaka: {', '.join(sorted(unknown))}")
        cases = [case for case in cases if case["id"] in args.case]
    variants = tuple(dict.fromkeys(args.variant or VARIANTS))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with args.output.open("x", encoding="utf-8") as output:
            errors = run_benchmark(client, cases, variants, output, args.request_interval)
    except FileExistsError:
        parser.error(f"Çıktı dosyası zaten var. Yeni bir ad seçin: {args.output}")

    print(f"{len(cases) * len(variants)} diyalog kaydı, {errors} model hatası. {args.output}")
    return int(errors > 0)


if __name__ == "__main__":
    sys.exit(main())
