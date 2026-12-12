import json
import re

file_path = "/Users/vgneyman/Downloads/extracted_research_data.json"
output_path = "/Users/vgneyman/Downloads/extracted_research_data.json"


def clean_companies(text):
    if not text or text in ["-", "—"] or str(text).lower() == "null":
        return "-"

    # Pre-cleaning
    text = re.sub(r"[\*\n]", " ", text).strip()

    # check for meaningless default text
    if (
        "анонимизировано" in text.lower()
        or "крупной e-commerce платформы" in text.lower()
    ):
        pass

    # List of known entities in this data that SHOULD be kept (E-commerce / Brands):
    whitelist = [
        "Amazon",
        "eBay",
        "Alibaba",
        "Walmart",
        "Zalando",
        "Taobao",
        "Tmall",
        "Rakuten",
        "Wildberries",
        "Wayfair",
        "Farfetch",
        "Flipkart",
        "ASOS",
        "Nike",
        "Adidas",
        "H&M",
        "Zara",
        "Shein",
        "Target",
        "Best Buy",
        "Home Depot",
        "Apple",
        "Sony",
        "Canon",
        "Samsung",
        "BMW",
        "IKEA",
        "Poshmark",
        "Etsy",
        "Shopify",
        "Mercari",
        "JD.com",
        "Meituan",
        "Pinduoduo",
        "Shopee",
        "Lazada",
        "Coupang",
        "Allegro",
        "Ozon",
        "Macy's",
        "Costco",
        "Kroger",
        "Lowe's",
        "Tesco",
        "Carrefour",
        "Uber",
        "Lyft",
        "Airbnb",
        "Booking.com",
        "Expedia",
        "Netflix",
        "Close5",
        "ShopBot",
        "Pailitao",
        "Juhuasuan",
        "Idle Fish",
        "Xianyu",
        "AliExpress",
        "1688",
        "Lianhua",
        "Intime",
        "Fliggy",
        "Youku",
        "Yelp",
        "TripAdvisor",
        "Pinterest",
        "Twitter",
        "Snapchat",
    ]

    # List of things to DEFINITELY remove (Tech, Tools, Datasets):
    blacklist = [
        "Google",
        "Bing",
        "Baidu",
        "Yahoo",
        "Yandex",
        "Facebook",
        "Meta",
        "Instagram",
        "WhatsApp",
        "Messenger",
        "OpenAI",
        "Anthropic",
        "DeepMind",
        "Microsoft",
        "NVIDIA",
        "Intel",
        "AMD",
        "Kaggle",
        "GitHub",
        "HuggingFace",
        "ImageNet",
        "COCO",
        "Fashion-MNIST",
        "DeepFashion",
        "PyTorch",
        "TensorFlow",
        "Keras",
        "Scikit-learn",
        "Pandas",
        "NumPy",
        "BERT",
        "GPT",
        "LLM",
        "CNN",
        "RNN",
        "LSTM",
        "Transformer",
        "AWS",
        "Azure",
        "GCP",
        "Oracle",
        "IBM",
        "SAP",
        "Salesforce",
        "Mechanical Turk",
        "CrowdFlower",
        "Appen",
        "Visa",
        "Mastercard",
        "PayPal",
        "Stripe",
        "Alipay",
        "WeChat Pay",
        "ResNet",
        "VGG",
        "AlexNet",
        "Word2Vec",
        "GloVe",
        "YouTube",
        "Flickr",
        "Hugging Face",
        "Dataset",
        "Datasets",
        "Stanford",
    ]

    # 1. Clean Parentheses content first
    # "Amazon (датасеты...)" -> "Amazon"
    text_no_parens = re.sub(r"\(.*?\)", "", text)

    # 2. Split by comma
    parts = text_no_parens.split(",")

    final_list = []

    for part in parts:
        part = part.strip()
        if not part:
            continue

        # Remove trailing junk
        part = part.strip(" .,;:—-*")
        if not part:
            continue  # FIX: Check for empty string after second strip

        # If part is long sentence, scan for Whitelist
        if len(part) > 25:
            found_in_sentence = []
            for w in whitelist:
                # regex word boundary check
                if re.search(r"\b" + re.escape(w) + r"\b", part, re.IGNORECASE):
                    found_in_sentence.append(w)

            if found_in_sentence:
                final_list.extend(found_in_sentence)
            continue

        # Short part.
        # Check Blacklist
        is_bad = False

        # Check against blacklist using substring or exact?
        # "Google Images" vs "Google"
        for b in blacklist:
            # If the blacklisted word is the Whole part or a significant part of it
            if b.lower() == part.lower() or b.lower() in part.lower():
                is_bad = True
                break

        if is_bad:
            continue

        # Check if it looks like a valid name (Title case, no obvious junk)
        if not part[0].isupper() and part not in ["eBay", "iPhone"]:
            # Check if it is in whitelist despite case?
            in_white = False
            for w in whitelist:
                if w.lower() == part.lower():
                    final_list.append(w)
                    in_white = True
                    break
            if in_white:
                continue

            # If not in whitelist and not uppercase, assume noise
            continue

        # Skip generic Russian words commonly found
        if part.lower() in [
            "в статье",
            "упоминается",
            "примеры",
            "датасеты",
            "данные",
            "авторы",
            "источник",
            "приложения",
            "исследование",
            "модели",
            "подход",
        ]:
            continue

        final_list.append(part)

    # Unique & Sort
    final_list = sorted(list(set(final_list)))

    if not final_list:
        return "-"

    return ", ".join(final_list)


try:
    print("Loading file...")
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"Processing {len(data)} items...")
    count_changes = 0
    for item in data:
        if "companies" in item:
            original = item["companies"]
            cleaned = clean_companies(original)
            if original != cleaned:
                # print(f"Cleaned: '{original}' -> '{cleaned}'")
                item["companies"] = cleaned
                count_changes += 1

    print(f"Saving file... {count_changes} items updated.")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Done. File updated: {output_path}")

except Exception as e:
    print(f"Error: {e}")
    import traceback

    traceback.print_exc()
