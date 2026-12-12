import re

file_path = "/Users/vgneyman/Downloads/extracted_research_data.json"
output_path = "/Users/vgneyman/Downloads/extracted_research_data.json"


def aggressive_clean(text):
    if not text or text in ["-", "—"]:
        return "-"

    # Pre-cleaning: remove newlines and markdown
    text = text.replace("\n", " ").strip()
    # Remove leading/trailing bold
    text = re.sub(r"^\*\*", "", text)
    text = re.sub(r"\*\*$", "", text)
    text = text.strip("*")

    # If text is basically empty or "none"
    if not text or text.lower() in ["none", "n/a"]:
        return "-"

    # Specific check for long explanatory text that starts with a dash or parenthesis
    # E.g. "— (В статье используется...)"
    if text.startswith("—") or text.startswith("("):
        # It's likely a comment, not a company name if it's the WHOLE string.
        # But we might have valid companies before it?
        # Check if it contains known big company names, if not, kill it.
        pass

    # Split by comma to process individual potential entities
    parts = text.split(",")

    cleaned_entities = []

    # Stop phrases that indicate the REST of the string is irrelevant context
    # e.g. "упоминаются ... как примеры"

    for part in parts:
        part = part.strip()
        if not part:
            continue

        # 1. Extract purely the name before any parenthesis
        # "Amazon (датасеты...)" -> "Amazon"
        name_match = re.match(r"^([^(\[]+)", part)
        if name_match:
            candidate_name = name_match.group(1).strip()
        else:
            candidate_name = part

        # 2. Check if the candidate itself is a "stop word" or description
        lower_cand = candidate_name.lower()

        # List of generic words that are definitely NOT companies
        generic_terms = [
            "в статье",
            "используется",
            "датасет",
            "но её название",
            "крупной e-commerce",
            "платформы",
            "упоминается",
            "пример",
            "контекст",
            "соревнования",
            "baselines",
            "сравнения",
            "источник",
            "данных",
            "авторы",
            "исследования",
            "—",
            "-",
        ]

        is_generic = False
        for term in generic_terms:
            if term in lower_cand:
                is_generic = True
                break

        # Also check inside the parentheses for this part to see if we should exclude the MAIN candidate
        # E.g. "Google (инфраструктура)" -> Exclude "Google" entirely based on user request "оставляем только ОБЪЕКТ"
        # User said: "Google (Google Cloud Engine для инфраструктуры)... надо убрать" -> So if parens say "infrastructure", drop it.
        # User said: "Amazon (датасеты...)" -> "должно быть — Amazon". Wait.
        # User said: "Amazon, упоминаются Walmart и Alibaba как примеры" -> "Amazon, Walmart, Alibaba"

        # Contradiction check:
        # Case A: "Google (infrastructure)" -> User said remove.
        # Case B: "Amazon (datasets)" -> User said keep Amazon.
        # Why?
        # Maybe: Amazon IS the object (E-commerce), Google Cloud is just a tool.
        # Maybe: If the parenthesis says "dataset", we keep the company because it's their data = relevant?
        # User prompt 1: "оставляем только компании, которые являются ОБЪЕКТОМ исследования. ... Google (Cloud Engine) ... надо убрать. ... Kaggle (источник данных) ... надо убрать".
        # So "Source of data" = REMOVE?
        # But in Prompt 2: "Amazon (датасеты ShopBench...) (должно быть — Amazon)".
        # This is tricky. Amazon IS the e-commerce context. Kaggle is just a repo.
        # So we keep "E-commerce/Retail brands" even if they update datasets, but remove "Tech providers" if used for infra?

        # Strategy:
        # We will extract the Entity Name.
        # We will look at the FULL original string part to see if it allows us to keep it.
        # But cleaning "Amazon (foo)" to "Amazon" is safe-ish for the name.
        # The hard part is DECIDING whether to keep Amazon or drop it.

        # Let's try to identify "E-commerce / Retail / Brand" entities vs "Tech / Repo / Abstract".
        # It's hard to do programmatically perfectly without list.

        # Alternative based on user instruction:
        # "Amazon ... (нужно было оставить ...)"

        # Let's focus on cleaning the string first:
        # 1. Remove (...) content.
        # 2. Extract capitalized words?
        # 3. Filter out common stopwords.

        cleaned_candidate = re.sub(r"\(.*?\)", "", part).strip()
        cleaned_candidate = re.sub(r"\[.*?\]", "", cleaned_candidate).strip()

        # If the part was "упоминаются Walmart и Alibaba как примеры"
        # cleaned_candidate = "упоминаются Walmart и Alibaba как примеры"
        # We need to extract Entities from this sentence.

        # Heuristic: Extract Capitalized Words sequences.
        # e.g. "Walmart", "Alibaba".

        tokens = cleaned_candidate.split()
        current_entity = []

        # Simple extraction of capitalized words that are not at start of sentence (hard to know start)
        # But company names are usually capitalized.

        # Regex for potential company names: [A-Z][a-zA-Z0-9]*
        # Note: Russian text might have "В статье..." -> "В" is cap.

        # Let's try to catch explicitly known companies + heuristic.

        # Let's just blindly clean parentheses first, then look at what remains.
        # If what remains is a long sentence, we try to extract common names.

        if len(cleaned_candidate) > 40 or " " in cleaned_candidate:
            # Likely a sentence.
            # "упоминаются Walmart и Alibaba как примеры"
            # Extract knowns or capitalized.
            found_in_sentence = []
            # Regex for potential name: Title Case words, possibly joined.
            # Exclude Russian words starting with uppercase if they are common (Start of sentence)
            # Actually, simpler:
            # Just split by space, take Upper.

            words = cleaned_candidate.split()
            for w in words:
                # Check if word is capitalized and alphanumeric
                # Allow - like "Coca-Cola"
                if w[0].isupper() and len(w) > 1:
                    # Filter out common starting words
                    if w.lower() in [
                        "в",
                        "на",
                        "для",
                        "авторы",
                        "это",
                        "как",
                        "примеры",
                        "но",
                        "однако",
                    ]:
                        continue
                    # Strip punctuation
                    w_clean = w.strip(".,;:")
                    if len(w_clean) > 1:
                        found_in_sentence.append(w_clean)

            if found_in_sentence:
                cleaned_entities.extend(found_in_sentence)
            else:
                # If no capitalized words found (rare for company), skip
                pass
        else:
            # Short string, likely a name.
            # "Amazon"
            cleaned_candidate = cleaned_candidate.strip(" .,;:")
            if cleaned_candidate and not is_generic:
                cleaned_entities.append(cleaned_candidate)

    # Post-processing filter
    # Remove duplicates
    cleaned_entities = sorted(list(set(cleaned_entities)))

    # Remove known non-companies that might have looked like one
    final_list = []

    blacklist = [
        "ChatGPT",
        "GPT-4",
        "LLM",
        "BERT",
        "PyTorch",
        "TensorFlow",
        "API",
        "Transformer",
        "Vision",
        "GitHub",
        "Python",
        "OpenAI",
        "Anthropic",
        "ResNet",
        "ImageNet",
        "Kaggle",
        "Google Cloud",
        "AWS",
        "Azure",
        "RTX",
        "NVIDIA",
        "SaaS",
        "PaaS",
        "Data",
        "Dataset",
        "Mobile",
        "Android",
        "iOS",
        "Windows",
        "Linux",
        "Web",
        "Internet",
        "App",
        # User said remove "Google (Cloud Engine)". Does he want Google removed if it is the paper author?
        # Usually yes if it's not the "Object" (E-commerce store).
        # "Google Shopping" is E-commerce. "Google" as author is not.
    ]

    # User specific examples check:
    # "Amazon (датасеты ShopBench...)" -> Amazon. (We kept Amazon, removed parens).
    # "Kaggle (источник)" -> Removed. (How? Kaggle is capitalized).
    # We need to ban "Kaggle".

    for ent in cleaned_entities:
        is_blacklisted = False
        for b in blacklist:
            if b.lower() == ent.lower():
                is_blacklisted = True
                break

        # Check if it looks like a Russian common word
        if re.search(r"[А-Яа-я]", ent):
            # It's Russian. High chance it's not a company unless it's Wildberries/Ozon/Yandex but those usually Latin too.
            # Or "Сбер".
            # Assume Russian capitalized words are likely NOT companies in this context unless verified?
            # Or text filler.
            # "В", "Однако". We filtered some.
            # Let's look at extracted Russian words.
            pass

        if not is_blacklisted:
            final_list.append(ent)

    if not final_list:
        return "-"

    return ", ".join(final_list)


# Test function
def test():
    examples = [
        "Amazon, упоминаются Walmart и Alibaba как примеры масштабируемых каталогов",
        "Amazon (датасеты ShopBench, ESCI, Reviews и контекст соревнования KDD Cup)",
        "—\n*(В статье используется датасет «крупной e-commerce платформы», но её название анонимизировано. Упоминается ChatGPT, но только как пример возможностей LLM, а не как инструмент реализации).*",
        "Google Images (источник данных), Kaggle (источник данных), eBay (упомянут как потенциальная сфера применения).",
    ]

    for ex in examples:
        print(f"IN: {ex}\nOUT: {aggressive_clean(ex)}\n---")


test()
