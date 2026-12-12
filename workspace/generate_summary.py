import json
from collections import defaultdict

file_path = "/Users/vgneyman/Downloads/workspace/extracted_research_data.json"
output_path = "/Users/vgneyman/Downloads/workspace/unique_values_summary.md"

fields = [
    "companies",
    "researchType",
    "problem",
    "application",
    "technologies",
    "additional",
]
counters = {field: defaultdict(int) for field in fields}

try:
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for item in data:
        for field in fields:
            if field in item and item[field] and item[field] != "-":
                # Split by comma
                values = [v.strip() for v in item[field].split(",") if v.strip()]
                for v in values:
                    counters[field][v] += 1

    # Generate content
    output_lines = []

    for field in fields:
        output_lines.append(f"# {field}")

        # Sort by alphabet (key), case-insensitive
        sorted_items = sorted(counters[field].items(), key=lambda x: x[0].lower())

        for value, count in sorted_items:
            output_lines.append(f"- {value} ({count})")

        output_lines.append("")  # Empty line between sections

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(output_lines))

    print(f"Summary written to {output_path}")

except Exception as e:
    print(f"Error: {e}")
