import json
import re

file_path = "/Users/vgneyman/Downloads/extracted_research_data.json"
output_path = "/Users/vgneyman/Downloads/extracted_research_data.json"


def has_cyrillic(text):
    return bool(re.search("[а-яА-Я]", text))


def split_respecting_parens(text):
    parts = []
    current = []
    depth = 0
    for char in text:
        if char == "(":
            depth += 1
            current.append(char)
        elif char == ")":
            depth -= 1
            current.append(char)
        elif char == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    if current:
        parts.append("".join(current))
    return parts


def clean_problem_text(text):
    if not text or text == "-":
        return "-"

    parts = split_respecting_parens(text)
    cleaned_list = []

    for part in parts:
        part = part.strip()
        if not part:
            continue

        # Check for parentheses structure: "Main (Parens)"
        # Note: parens might contain commas now
        match = re.search(r"^(.*?)\s*\((.*?)\)$", part)

        candidate = part

        if match:
            main_text = match.group(1).strip()
            parens_text = match.group(2).strip()

            # Logic: Default to main_text (removing parens)
            # Use case: "Задержка (Latency)" -> "Задержка"

            # Exception: Main is English, Parens is Russian
            # Use case: "Zero-shot learning (обучение с нуля)"

            if not has_cyrillic(main_text) and has_cyrillic(parens_text):
                # If parens text is a short term (less than 7 words?)
                if len(parens_text.split()) < 7:
                    candidate = parens_text
                else:
                    # If explanation is long, usually stick to main term
                    candidate = main_text
            else:
                candidate = main_text
        else:
            # Fallback (e.g. malformed parens)
            candidate = re.sub(r"\(.*?\)", "", part)

        # Final cleanup
        candidate = candidate.strip(" .,")

        if candidate:
            cleaned_list.append(candidate)

    # Unique & Join
    seen = set()
    final = []
    for x in cleaned_list:
        if x not in seen:
            final.append(x)
            seen.add(x)

    if not final:
        return "-"

    return ", ".join(final)


try:
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for item in data:
        # Field already renamed to 'problem' in previous run, so check 'problem'
        if "problem" in item:
            item["problem"] = clean_problem_text(item["problem"])
        # In case I re-run on original file:
        elif "решаемая проблема" in item:
            val = item["решаемая проблема"]
            del item["решаемая проблема"]
            item["problem"] = clean_problem_text(val)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("Processed 'problem' field with smarter splitting.")

except Exception as e:
    print(f"Error: {e}")
