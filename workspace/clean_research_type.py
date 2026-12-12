import json
import re

file_path = "/Users/vgneyman/Downloads/extracted_research_data.json"
output_path = "/Users/vgneyman/Downloads/extracted_research_data.json"


def clean_type(text):
    if not text or text == "-":
        return None

    # Remove text in parentheses (often explanatory or English translation)
    # The user said: "оставляем только компании, которые являются ОБЪЕКТОМ исследования... убрать весь текст в скобках"
    # (Checking user request for THIS task: "оставляем только конкретное название (без поясняющего текста) и запятые. убираем точки и лишний текст. если тип дан и на русском, и на английском языке, оставляем только русский яызк.")

    # 1. Split by comma to handle listing
    parts = text.split(",")
    cleaned_parts = []

    for part in parts:
        # Remove parenthetical content
        part = re.sub(r"\(.*?\)", "", part)

        # Strip whitespace and dots
        part = part.strip(" .")

        if part:
            cleaned_parts.append(part)

    # filter duplicates while preserving order
    seen = set()
    unique_parts = []
    for p in cleaned_parts:
        if p not in seen:
            unique_parts.append(p)
            seen.add(p)

    return ", ".join(unique_parts)


try:
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for item in data:
        if "тип исследования" in item:
            original_value = item["тип исследования"]
            new_value = clean_type(original_value)

            # Remove old key
            del item["тип исследования"]

            # Add new key with cleaned value
            if new_value:
                item["researchType"] = new_value
            else:
                item["researchType"] = "-"  # Or keep existing logic if any

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("Successfully processed 'researchType'.")

except Exception as e:
    print(f"Error: {e}")
