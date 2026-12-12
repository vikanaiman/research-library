import ast

print("Starting script...")
import csv
import re


def extract_diff(before_node, after_node, mappings):
    if type(before_node) != type(after_node):
        return

    if isinstance(before_node, list):
        # We assume lists are ordered and length-matched, or we iterate minimum length
        # But if length differs, we might get misalignment. Assuming structure is preserved.
        for b_item, a_item in zip(before_node, after_node):
            extract_diff(b_item, a_item, mappings)
    elif isinstance(before_node, dict):
        for key in after_node:
            if key in before_node:
                extract_diff(before_node[key], after_node[key], mappings)
    elif isinstance(before_node, str):
        b_str = before_node
        a_str = after_node

        # Split by tags, capture regex group wraps delimiters in the result list
        # Tag pattern: <TAG-#N> e.g. <PHONE-#0>
        # Pattern: <[A-Z]+-#\d+>
        parts = re.split(r"(<[A-Z]+-#\d+>)", a_str)

        current_idx = 0
        pending_tags = []

        for part in parts:
            if not part:
                continue

            # Check if part is a tag
            if re.match(r"^<[A-Z]+-#\d+>$", part):
                pending_tags.append(part)
            else:
                # It's static text. Find it in the 'before' string.
                found_idx = b_str.find(part, current_idx)

                if found_idx == -1:
                    # Text mismatch or significant change not just tags.
                    # We continue search from current_idx to allow fuzzy robustness?
                    # But if we can't find the anchor, we can't determine the value for pending_tags.
                    # For safety, let's just clear pending tags to avoid misattribution.
                    pending_tags = []
                    continue

                # Text between current_idx and found_idx corresponds to pending_tags
                extracted_value = b_str[current_idx:found_idx]

                if pending_tags:
                    if len(pending_tags) == 1:
                        mappings[pending_tags[0]] = extracted_value
                    else:
                        # Adjacent tags without separator. Combine them.
                        combined_key = " + ".join(pending_tags)
                        mappings[combined_key] = extracted_value
                    pending_tags = []

                current_idx = found_idx + len(part)

        # If string ends with tags
        if pending_tags:
            extracted_value = b_str[current_idx:]
            if len(pending_tags) == 1:
                mappings[pending_tags[0]] = extracted_value
            else:
                combined_key = " + ".join(pending_tags)
                mappings[combined_key] = extracted_value


def natural_sort_key(s):
    # Splits string into list of integers and non-integers for natural sorting
    return [
        int(text) if text.isdigit() else text.lower() for text in re.split(r"(\d+)", s)
    ]


def main():
    input_path = "/Users/vgneyman/Downloads/Баги анонимайзера.csv"
    # We will write to a new file to stay safe, user can overwrite if desired
    output_path = "/Users/vgneyman/Downloads/Баги анонимайзера_processed.csv"

    print(f"Reading from: {input_path}")

    with (
        open(input_path, "r", encoding="utf-8") as f_in,
        open(output_path, "w", encoding="utf-8", newline="") as f_out,
    ):
        reader = csv.reader(f_in)
        writer = csv.writer(f_out)

        try:
            headers = next(reader)
        except StopIteration:
            print("Empty file")
            return

        headers.append("diff_mappings")
        writer.writerow(headers)

        for row_idx, row in enumerate(reader, 1):
            if len(row) < 2:
                writer.writerow(row)
                continue

            before_str, after_str = row[0], row[1]

            mapping_str = ""
            try:
                # Parse JSON-like strings
                before_data = ast.literal_eval(before_str)
                after_data = ast.literal_eval(after_str)

                mappings = {}
                extract_diff(before_data, after_data, mappings)

                # Sort mappings naturally
                sorted_keys = sorted(mappings.keys(), key=natural_sort_key)

                lines = []
                for k in sorted_keys:
                    lines.append(f"{k}: {mappings[k]}")

                mapping_str = "\n".join(lines)

            except Exception as e:
                mapping_str = f"Error: {e}"
                print(f"Error on row {row_idx}: {e}")
                if row_idx == 1:
                    print(f"Failing string repr: {repr(before_str)}")

            writer.writerow([before_str, after_str, mapping_str])

    print(f"Done. Output saved to: {output_path}")


if __name__ == "__main__":
    main()
