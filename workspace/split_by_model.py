#!/usr/bin/env python3
import argparse
import csv
import json
import os
import re
from collections import defaultdict
from typing import Any, Dict, Iterable, Tuple


def sanitize_filename(value: str) -> str:
    value = value.strip()
    value = value.replace(os.sep, "_")
    value = re.sub(r"\s+", "_", value)
    value = re.sub(r"[^A-Za-z0-9._-]", "_", value)
    value = re.sub(r"_+", "_", value)
    return value.strip("_") or "unknown"


def normalize_spaces(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def compute_judge(answer_username: str, model: str) -> str:
    if answer_username is None:
        return ""
    s = str(answer_username)

    # Remove exact model token anywhere, then normalize whitespace.
    # Example: "gpt-5.1 Судья 1: ..." -> "Судья 1: ..."
    s = re.sub(rf"\b{re.escape(model)}\b", "", s)

    # Common separators around the removed token.
    s = s.replace("  ", " ")
    return normalize_spaces(s)


def flatten_json(value: Any, prefix: str = "") -> Dict[str, str]:
    out: Dict[str, str] = {}

    def add(k: str, v: Any) -> None:
        if v is None:
            out[k] = ""
        elif isinstance(v, (str, int, float, bool)):
            out[k] = str(v)
        else:
            # Keep complex values as JSON strings.
            out[k] = json.dumps(v, ensure_ascii=False)

    if isinstance(value, dict):
        for k, v in value.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, dict):
                out.update(flatten_json(v, key))
            elif isinstance(v, list):
                # Lists are stored as JSON strings (schema varies a lot).
                add(key, v)
            else:
                add(key, v)
        return out

    if isinstance(value, list):
        add(prefix or "items", value)
        return out

    add(prefix or "value", value)
    return out


def iter_json_scalars(obj: Any, prefix: str = "") -> Iterable[Tuple[str, Any]]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            yield from iter_json_scalars(v, key)
        return

    if isinstance(obj, list):
        for idx, item in enumerate(obj):
            key = f"{prefix}[{idx}]" if prefix else f"[{idx}]"
            yield from iter_json_scalars(item, key)
        return

    yield prefix or "value", obj


def extract_score(obj: Any) -> str:
    if obj is None:
        return ""

    priority = [
        "score",
        "final_score",
        "finalScore",
        "final_evaluation",
        "final_rating",
        "evaluation",
        "rating",
        "analysis.final_score",
        "analysis.finalScore",
    ]

    scalar_map: Dict[str, Any] = {}
    numeric_values = []
    for k, v in iter_json_scalars(obj):
        scalar_map[k] = v
        if isinstance(v, (int, float)):
            numeric_values.append(v)
        elif isinstance(v, str):
            try:
                numeric_values.append(float(v))
            except Exception:
                pass

    # Try priority keys first.
    picked = None
    for k in priority:
        if k in scalar_map:
            picked = scalar_map[k]
            break

    if picked is None:
        # Fallback: any key that looks like score.
        for k, v in scalar_map.items():
            if re.search(r"(^|\\.)(score|final_score|finalscore|evaluation|rating)$", k, re.IGNORECASE):
                picked = v
                break

    if picked is None:
        return ""

    try:
        score = float(picked)
    except Exception:
        return ""

    # Keep original score scale (as provided), just normalize to int string.
    score_int = int(round(score))
    return str(score_int)


def extract_reasonings(obj: Any) -> str:
    if obj is None:
        return ""

    want = re.compile(r"reason|reasoning|justif|rationale|summary|verdict|analysis", re.IGNORECASE)
    scoreish = re.compile(r"(^|\\.)(score|final_score|finalscore|evaluation|rating)$", re.IGNORECASE)

    parts = []
    for k, v in iter_json_scalars(obj):
        if scoreish.search(k):
            continue
        if not want.search(k):
            continue
        if isinstance(v, str) and v.strip():
            parts.append(f"{k}: {v.strip()}")

    if parts:
        return "\n\n".join(parts)

    # If we didn't match anything, fallback to collecting *all* string scalars.
    fallback_parts = []
    for k, v in iter_json_scalars(obj):
        if isinstance(v, str) and v.strip():
            fallback_parts.append(f"{k}: {v.strip()}")
    return "\n\n".join(fallback_parts)


def parse_answer(answer: str) -> Dict[str, str]:
    if answer is None:
        return {}
    text = str(answer)
    if not text.strip():
        return {}

    try:
        obj = json.loads(text)
    except Exception:
        # Preserve unparseable answers rather than dropping them.
        obj = {"text": text}

    return flatten_json(obj)


def parse_answer_obj(answer: str) -> Any:
    if answer is None:
        return None
    text = str(answer)
    if not text.strip():
        return None
    try:
        return json.loads(text)
    except Exception:
        return {"text": text}


def read_rows(input_csv: str) -> Iterable[Dict[str, str]]:
    with open(input_csv, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            yield row


def build_outputs(input_csv: str) -> Tuple[Dict[str, list], Dict[str, set]]:
    rows_by_model: Dict[str, list] = defaultdict(list)
    keys_by_model: Dict[str, set] = defaultdict(set)

    for row in read_rows(input_csv):
        model = (row.get("model") or "").strip()
        answer_username = row.get("answer_username") or ""

        base = {
            "chat_id": row.get("chat_id", ""),
            "judge": compute_judge(answer_username, model),
            "error": row.get("error", ""),
        }

        # Gemini responses have a very wide schema; keep them compact.
        if model == "gemini-2.5-pro":
            obj = parse_answer_obj(row.get("answer", ""))
            merged = {
                **base,
                "SCORE": extract_score(obj),
                "reasonings": extract_reasonings(obj),
            }
            keys_by_model[model].update({"SCORE", "reasonings"})
            rows_by_model[model].append(merged)
        else:
            parsed = parse_answer(row.get("answer", ""))
            keys_by_model[model].update(parsed.keys())

            merged = {**base, **parsed}
            rows_by_model[model].append(merged)

    return rows_by_model, keys_by_model


def write_model_csv(output_path: str, rows: list, parsed_keys: Iterable[str]) -> None:
    parsed_keys_sorted = sorted(parsed_keys)
    fieldnames = ["chat_id", "judge", "error", *parsed_keys_sorted]

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=fieldnames,
            extrasaction="ignore",
            quoting=csv.QUOTE_MINIMAL,
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main() -> int:
    parser = argparse.ArgumentParser(description="Split a CSV into per-model CSVs and expand JSON in 'answer' into columns.")
    parser.add_argument("input", help="Input CSV path")
    parser.add_argument("--out-dir", default=None, help="Output directory (default: alongside input)")
    args = parser.parse_args()

    input_csv = os.path.abspath(args.input)
    out_dir = os.path.abspath(args.out_dir) if args.out_dir else os.path.dirname(input_csv)

    rows_by_model, keys_by_model = build_outputs(input_csv)

    base_name = os.path.splitext(os.path.basename(input_csv))[0]

    models = sorted(rows_by_model.keys())
    if len(models) != 4:
        print(f"WARNING: expected 4 models, found {len(models)}: {models}")

    for model in models:
        safe_model = sanitize_filename(model)
        output_path = os.path.join(out_dir, f"{base_name}__model={safe_model}.csv")
        write_model_csv(output_path, rows_by_model[model], keys_by_model[model])
        print(f"WROTE: {output_path}")
        print(f"  rows={len(rows_by_model[model])} parsed_cols={len(keys_by_model[model])}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
