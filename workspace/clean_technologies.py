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


def clean_technologies_text(text):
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

            # If inside text contains Cyrillic, it's likely an explanation/translation -> Remove it
            # e.g., "PriceNet (собственная архитектура)" -> "PriceNet"
            if has_cyrillic(inside_text):
                if main_text:
                    cleaned_list.append(main_text)
            else:
                # If English/ASCII, assume it's an abbreviation expansion or specific version -> Keep BOTH
                # e.g., "RLHF (Reinforcement Learning from Human Feedback)" -> "RLHF", "Reinforcement Learning from Human Feedback"
                if main_text:
                    cleaned_list.append(main_text)
                if inside_text:
                    cleaned_list.append(inside_text)
        else:
            # Fallback (e.g. no parens)
            # Just remove any leftover parens if regex didn't match nicely
            # (Though the regex cover the whole string case)
            if "(" in part and ")" in part:
                # Complex case? just strip parens to be safe if structure is weird
                # But usually `split_respecting_parens` handles the boundary.
                # If we have "Something (A) and (B)" in one part? Unlikely with split by comma.
                # Let's assume standard "Term (Exp)" format.
                # If standard regex failed but parens exist?
                # e.g. "Term (Exp) extra"
                clean_part = re.sub(r"\(.*?\)", "", part).strip()
                cleaned_list.append(clean_part)
            else:
                cleaned_list.append(part)

    # Clean up individual items (remove dots, trim)
    final_items = []
    for item in cleaned_list:
        # Remove trailing dots
        item = item.strip(" .")
        if item:
            final_items.append(item)

    # Unique & Join (preserve order roughly)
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
        # Handle rename
        val = None
        if "технологии" in item:
            val = item["технологии"]
            del item["технологии"]
        elif "technologies" in item:
            val = item["technologies"]

        if val is not None:
            item["technologies"] = clean_technologies_text(val)
        else:
            # If neither exists?
            pass

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("Processed 'technologies' field.")

except Exception as e:
    print(f"Error: {e}")
