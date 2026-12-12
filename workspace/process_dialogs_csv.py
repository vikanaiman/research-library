import csv

input_path = "/Users/vgneyman/Downloads/Диалоги с Rufus ai.csv"
output_path = "/Users/vgneyman/Downloads/Dialogs_consolidated.csv"


def process_csv():
    print(f"Processing {input_path}...")

    try:
        with open(input_path, "r", encoding="utf-8") as fin:
            # Check for BOM just in case, though usually 'utf-8-sig' handles it if passed
            pass
    except UnicodeDecodeError:
        print("UTF-8 decode error, trying utf-8-sig")
        encoding = "utf-8-sig"
    else:
        encoding = "utf-8"

    with (
        open(input_path, "r", encoding=encoding) as fin,
        open(output_path, "w", encoding="utf-8", newline="") as fout,
    ):
        reader = csv.reader(fin)
        writer = csv.writer(fout)

        try:
            headers = next(reader)
        except StopIteration:
            print("Empty file")
            return

        writer.writerow(headers)

        current_row_data = None
        current_dialog_lines = []

        row_count = 0
        dialog_count = 0

        for row in reader:
            if not row:
                continue

            # chat_id is in column 0
            if len(row) > 0:
                chat_id = row[0].strip()
            else:
                chat_id = ""

            # dialog text is in column 1
            if len(row) > 1:
                dialog_text = row[1]
            else:
                dialog_text = ""

            if chat_id:
                # If we have a previous dialog collecting, write it out
                if current_row_data:
                    # Join lines. rstrip() removes trailing empty lines from the file logic
                    full_dialog = "\n".join(current_dialog_lines).rstrip()
                    current_row_data[1] = full_dialog
                    writer.writerow(current_row_data)
                    dialog_count += 1

                # Start new dialog context
                current_row_data = row
                current_dialog_lines = [dialog_text]
            else:
                # It's a continuation of the current dialog
                if current_row_data:
                    current_dialog_lines.append(dialog_text)

            row_count += 1

        # Write the very last collected dialog
        if current_row_data:
            full_dialog = "\n".join(current_dialog_lines).rstrip()
            current_row_data[1] = full_dialog
            writer.writerow(current_row_data)
            dialog_count += 1

        print(f"Finished. Scanned {row_count} rows.")
        print(f"Consolidated into {dialog_count} unique dialog rows.")
        print(f"Saved to {output_path}")


if __name__ == "__main__":
    process_csv()
