#!/usr/bin/env python3
import csv
import json
import os
import re
import sys
from typing import Any, Dict, Tuple


def parse_answer(answer: str) -> Dict[str, Any]:
    if not answer or not answer.strip():
        return {}
    try:
        return json.loads(answer)
    except Exception:
        return {"raw_text": answer}


def extract_score(obj: Dict[str, Any]) -> str:
    # Look for 'score' specifically (case-insensitive)
    for k, v in obj.items():
        if k.lower() == "score":
            return str(v)
    return ""


def extract_reasoning(obj: Dict[str, Any]) -> str:
    # Collect all other fields as reasonings
    parts = []
    
    # Priority fields first? Or just alphabetical?
    # Let's check specifically for rationale/reasoning/evidence first
    preferred = ["rationale", "reasoning", "evidence", "justification", "verdict"]
    seen = set()
    
    for k in preferred:
        if k in obj and k not in seen:
            val = obj[k]
            if isinstance(val, list):
                val = json.dumps(val, ensure_ascii=False)
            
            parts.append(f"{k}: {val}")
            seen.add(k)
            
    # Add anything else not seen and not score
    for k, v in obj.items():
        if k.lower() == "score":
            continue
        if k in seen:
            continue
            
        val = v
        if isinstance(val, (dict, list)):
            val = json.dumps(val, ensure_ascii=False)
        parts.append(f"{k}: {val}")
        
    return "\n\n".join(parts)


def process_file(input_path: str):
    base_name = os.path.splitext(os.path.basename(input_path))[0]
    output_path = f"{base_name}_parsed.csv"
    
    rows_out = []
    
    with open(input_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            chat_id = row.get("chat_id", "")
            raw_answer = row.get("answer", "")
            username = row.get("answer_username", "")
            
            # Extract simple judge name if possible (everything before " Судья" or similar?)
            # The prompt implies: "judge — берём значение колонки answer_username 
            # БЕЗ названия модели".
            # In these files, username looks like "gpt-5-mini J1 — Goal Helpfulness..."
            # We must remove the model prefix if present.
            
            # Heuristic: split by first space? Or look for specific model names?
            # Let's try to remove known model prefixes or just the first word if it looks like a model.
            
            judge_clean = username.strip()
            # Common models in these files seem to be gpt-5.1 or gpt-5-mini based on filenames/context
            for model_marker in ["gpt-5.1", "gpt-5-mini", "gemini-2.5-pro", "qwen3-235b"]:
                if judge_clean.startswith(model_marker):
                    judge_clean = judge_clean[len(model_marker):].strip()
            
            parsed = parse_answer(raw_answer)
            score = extract_score(parsed)
            reasoning = extract_reasoning(parsed)
            
            rows_out.append({
                "chat_id": chat_id,
                "judge": judge_clean,
                "SCORE": score,
                "reasonings": reasoning
            })
            
    # Write output
    if rows_out:
        fieldnames = ["chat_id", "judge", "SCORE", "reasonings"]
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows_out)
        print(f"Processed {input_path} -> {output_path} ({len(rows_out)} rows)")
    else:
        print(f"No rows found in {input_path}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 process_simple.py <file1> [file2 ...]")
        sys.exit(1)
        
    for fpath in sys.argv[1:]:
        process_file(fpath)


if __name__ == "__main__":
    main()
