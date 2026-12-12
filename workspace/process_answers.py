import csv
import json
import sys

# Increase CSV field size limit just in case
csv.field_size_limit(sys.maxsize)

INPUT_FILE = 'input.csv'
OUTPUT_FILE = 'output.csv'

def get_clean_value(value):
    """Extracts the string from the list if it's a list, otherwise returns the value."""
    if isinstance(value, list) and len(value) > 0:
        return value[0]
    return value

def main():
    print("Step 1: Scanning for all unique keys in the 'answer' column...")
    unique_keys = set()
    
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            if 'answer' not in reader.fieldnames:
                print(f"Error: 'answer' column not found in {INPUT_FILE}")
                return

            for row in reader:
                answer_str = row.get('answer', '')
                if not answer_str:
                    continue
                
                try:
                    answer_json = json.loads(answer_str)
                    if isinstance(answer_json, dict):
                        unique_keys.update(answer_json.keys())
                except json.JSONDecodeError:
                    continue
    except FileNotFoundError:
        print(f"Error: {INPUT_FILE} not found. Please export your SQL results to this file first.")
        return

    sorted_keys = sorted(list(unique_keys))
    print(f"Found {len(sorted_keys)} unique keys.")

    print("Step 2: Processing rows and writing to output...")
    
    with open(INPUT_FILE, 'r', encoding='utf-8') as f_in, \
         open(OUTPUT_FILE, 'w', encoding='utf-8', newline='') as f_out:
        
        reader = csv.DictReader(f_in)
        
        # Create new fieldnames: original columns + new extracted keys
        fieldnames = reader.fieldnames + sorted_keys
        
        writer = csv.DictWriter(f_out, fieldnames=fieldnames)
        writer.writeheader()
        
        count = 0
        for row in reader:
            answer_str = row.get('answer', '')
            
            # Initialize all new columns to empty string or None
            for key in sorted_keys:
                row[key] = None
                
            if answer_str:
                try:
                    answer_json = json.loads(answer_str)
                    if isinstance(answer_json, dict):
                        for key, value in answer_json.items():
                            if key in sorted_keys:
                                row[key] = get_clean_value(value)
                except json.JSONDecodeError:
                    pass # Keep None if parsing fails
            
            writer.writerow(row)
            count += 1
            if count % 1000 == 0:
                print(f"Processed {count} rows...", end='\r')

    print(f"\nDone! Processed {count} rows. Results saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
