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


def clean_additional_text(text):
    if not text or text == "-":
        return "-"

    parts = split_respecting_parens(text)
    cleaned_list = []

    for part in parts:
        part = part.strip()
        if not part:
            continue

        # Check for parentheses structure: "Main (Inside)"
        match = re.search(r"^(.*?)\s*\((.*?)\)$", part)

        if match:
            main_text = match.group(1).strip()
            inside_text = match.group(2).strip()

            # Use logic from technologies:
            # If inside text contains Cyrillic, it's likely an explanation/translation -> Remove it
            # e.g., "Computer Vision (Компьютерное зрение)" -> "Computer Vision"
            if has_cyrillic(inside_text):
                if main_text:
                    cleaned_list.append(main_text)
            else:
                # If English, assumption = Abbreviation/Synonym -> Keep BOTH
                # e.g., "NLP (Natural Language Processing)" -> "NLP", "Natural Language Processing"
                # e.g., "QA (Question Answering)" -> "QA", "Question Answering"

                # Check rare case where Main is Cyrillic and Inside is English
                # e.g. "Бинарное хеширование (Binary Hashing)"
                if has_cyrillic(main_text) and not has_cyrillic(inside_text):
                    # keep both in this case? Or prefer English?
                    # Request said "clean like technologies".
                    # In technologies we had "RLHF (Reinforcement Learn...)" -> both English.
                    # Here we have translations.
                    # Let's keep both if they are translations, creates richer search index?
                    # OR does the user want english only?
                    # User said "mBART (базовая архитектура)" -> removed Russian.
                    # User said "RLHF (Reinforcement...)" -> kept both.

                    # Logic: If one part is explanation/Russian -> Remove it?
                    # But "Binary Hashing" is the legitimate term.
                    # Let's keep the English one if available.

                    cleaned_list.append(inside_text)
                    # Maybe keep Russian too if it's the main term?
                    cleaned_list.append(main_text)
                else:
                    if main_text:
                        cleaned_list.append(main_text)
                    if inside_text:
                        cleaned_list.append(inside_text)

        else:
            # Fallback
            cleaned_list.append(re.sub(r"\(.*?\)", "", part).strip())

    # Clean up individual items
    final_items = []
    for item in cleaned_list:
        item = item.strip(" .")
        if item:
            final_items.append(item)

    # Unique & Join
    seen = set()
    final_unique = []
    for x in final_items:
        if x not in seen:
            final_unique.append(x)
            seen.add(x)

    if not final_unique:
        return "-"

    return ", ".join(final_unique)


try:
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for item in data:
        if "дополнительно" in item:
            val = item["дополнительно"]
            del item["дополнительно"]
            item["additional"] = clean_additional_text(val)
        elif "additional" in item:
            item["additional"] = clean_additional_text(item["additional"])

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("Processed 'additional' field.")

except Exception as e:
    print(f"Error: {e}")
