"""Small, offline rules for interpreting a laptop request written in English."""

import re


# Each profile gives a starting point, not a hardware compatibility guarantee.
#                      RAM (GB), disk (GB), CPU tier, dedicated graphics
PROFILES = {
    "Everyday":         (8,  256, "Entry",     False),
    "Study":            (8,  256, "Entry",     False),
    "Office":           (8,  512, "Entry",     False),
    "Coding":           (16, 512, "Mid-range", False),
    "Light gaming":     (16, 512, "Mid-range", False),
    "Gaming":           (16, 512, "Mid-range", True),
    "Design":           (16, 512, "Mid-range", False),
    "Video editing":    (16, 1024, "High-end", True),
    "Machine learning": (16, 512, "High-end",  True),
}
CPU_TIERS = ["Entry", "Mid-range", "High-end"]

# The vertical bar means "or". Whole words prevent "ML" matching inside "HTML".
KEYWORDS = {
    "Study": r"students?|studies|study|studying|school|college|university|classes|lectures|assignments|notes",
    "Office": r"office|business|excel|presentations?|work from home|spreadsheets?|meetings?|accounting",
    "Coding": r"coding|code|programming|development|developer|python|java|web dev|cse|computer science|android studio",
    "Light gaming": r"(?:light|casual|occasional|basic) (?:gaming|games?)",
    "Gaming": r"gaming|gamers?|games?|esports|valorant|gta|fortnite|minecraft|pubg",
    "Design": r"design(?:ing|er)?|photoshop|photo editor|illustrator|figma|cad|autocad|blender|3d modelling|3d modeling|rendering",
    "Video editing": r"videos?[ -]?edit(?:ing|or)?|editing videos?|premiere|davinci|after effects|editing",
    "Machine learning": r"machine learning|deep learning|data science|ml|ai|pytorch|tensorflow",
}
BRANDS = [
    "Lenovo", "HP", "Dell", "Asus", "Acer", "MSI", "Apple", "Samsung", "Microsoft",
    "Infinix", "Alienware", "Gigabyte", "Motorola", "Ultimus", "Thomson", "Chuwi",
    "Colorful", "Walker", "LG", "Xiaomi", "Realme", "Honor",
]


def find_budget(text):
    """Return (minimum, maximum) in rupees. A single budget normally sets a cap."""
    text = re.sub(r"(?<=\d),(?=\d)", "", text)  # 1,20,000 becomes 120000
    text = re.sub(r"\b(\d+(?:\.\d+)?[kl]?)\s*(?:rs\.?|inr|rupees?)\b", r"₹\1", text)
    units = r"lakhs?|lacs?|l|thousand|k"
    separator = r"\s*(?:to|and|[-–—])\s*"
    # In "45 to 60k", the first number also uses the second number's unit.
    short_range = rf"\b(\d{{1,3}}(?:\.\d+)?){separator}(\d+(?:\.\d+)?)\s*({units})\b"
    text = re.sub(short_range, r"\1\3 to \2\3", text)

    amount = rf"(?<!\w)(₹|inr|rs\.?)?\s*(\d{{1,9}}(?:\.\d+)?)\s*({units})?\b"
    prices = []
    for match in re.finditer(amount, text):
        currency, number, unit = match.groups()
        multiplier = 1
        if unit in ("k", "thousand"):
            multiplier = 1000
        elif unit:
            multiplier = 100000
        price = round(float(number) * multiplier)
        # Skip RAM, display resolutions like 4K, and GPU models like RTX 4060.
        prefix = text[:match.start()].strip()
        stated_budget = currency or re.search(r"\b(budget|under|below|max|upto|up to)$", prefix)
        hardware = re.search(r"\b(rtx|gtx|rx|ryzen|core|i[3579])\s*$", prefix)
        size = re.match(r"\s*(gb|tb|mhz|hz|pixels)\b", text[match.end():])
        if not unit and not stated_budget and (price < 1000 or hardware or size or 2000 <= price <= 2030):
            continue
        if not stated_budget and unit == "k" and price in (2000, 4000, 8000):
            continue
        prices.append(price)
        before_price = prefix
    if not prices:
        return None, None
    if len(prices) > 1:
        return min(prices), max(prices)
    lower_limit = re.search(r"\b(?:at least|above|over|more than|minimum)(?: budget)?$", before_price)
    if lower_limit and not re.search(r"\b(?:don't|dont) (?:want to )?spend", before_price):
        return prices[0], None
    return None, prices[0]


def has_word(text, pattern):
    return re.search(r"\b(?:" + pattern + r")\b", text) is not None


def parse_request(text):
    """Extract preferences and combine the strongest targets across use cases."""
    text = " ".join(text.lower().replace("’", "'").split())
    text = re.sub(r"(gb|tb)(ram|ssd|hdd)", r"\1 \2", text)
    text = re.sub(r"\b(?:no|not) (?:more than|above|over)\b", "under", text)
    minimum, budget = find_budget(text)
    text = re.sub(r"\bmac(?:book)?s?\b", "apple", text)
    text = text.replace("microsoft office", "office")
    text = text.replace("photo editing", "photo editor")  # Exclude from video editing.

    # Separate phrases like "no gaming" and "avoid HP" from the positive requests.
    exclude = (r"\b(?:no|not|never|don't|dont|without|avoid|except|excluding)\b.*?"
               r"(?=[.,;!?]|\b(?:but|just|mostly|mainly|with|prefer|only|and)\b|$)")
    negative = " ".join(re.findall(exclude, text))
    positive = re.sub(exclude, " ", text)
    uses = []
    for use, pattern in KEYWORDS.items():
        if use == "Gaming" and "Light gaming" in uses:
            continue
        if has_word(positive, pattern):
            uses.append(use)
    if not uses:
        uses = ["Everyday"]

    ram, storage, cpu, dedicated = PROFILES["Everyday"]
    for use in uses:
        memory, disk, tier, graphics = PROFILES[use]
        ram = max(ram, memory)
        storage = max(storage, disk)
        if CPU_TIERS.index(tier) > CPU_TIERS.index(cpu):
            cpu = tier
        dedicated = dedicated or graphics

    # Keep explicit requests separate from suggested targets for filtering.
    memory = re.search(r"\b(4|8|12|16|24|32|36|48|64|96)\s*gb\b"
                       r"(?!\s*(?:ssd|hdd|storage|vram|graphics|gpu|rtx|nvidia))", positive)
    disk = re.search(r"\b(128|256|500|512|1000|1024|2048|4096)\s*gb\b(?!\s*ram)", positive)
    terabytes = re.search(r"\b(\d{1,3})\s*tb\b", positive)
    explicit_ram = int(memory.group(1)) if memory else None
    explicit_storage = int(disk.group(1)) if disk else None
    if terabytes:
        explicit_storage = int(terabytes.group(1)) * 1024

    graphics = r"dedicated|discrete|nvidia|geforce|(?:rtx|gtx)\s*\d*|radeon rx|graphics? card|dgpu"
    gpu_filter = None
    if has_word(positive, r"blender|rendering|3d"):
        dedicated = True
    if has_word(positive, graphics):
        dedicated = True
        gpu_filter = "Dedicated"
    if has_word(negative, graphics) or has_word(positive, "integrated only|integrated graphics only"):
        dedicated = False
        gpu_filter = "Integrated"
    gpu_name = re.search(r"\b(rtx|gtx)\s*(\d{4})(?:\s*(ti))?\b", positive)
    cpu_name = re.search(r"\b(i[3579]|ryzen [3579]|core ultra [579]|m[345])\b", positive)
    return {
        "uses": uses,
        "budget": budget,
        "min_budget": minimum,
        "ram": max(ram, explicit_ram or 0),
        "storage": max(storage, explicit_storage or 0),
        "cpu": cpu,
        "dedicated": dedicated,
        "portable": has_word(positive, r"portable|portability|light[- ]?weight|light laptop|travel|thin|compact|easy to carry"),
        "brands": [brand for brand in BRANDS if has_word(positive, brand.lower())],
        "avoid_brands": [brand for brand in BRANDS if has_word(negative, brand.lower())],
        "explicit_ram": explicit_ram,
        "explicit_storage": explicit_storage,
        "ssd": has_word(positive, "ssd"),
        "gpu_filter": gpu_filter,
        "gpu_name": " ".join(gpu_name.groups("")).strip().upper() if gpu_name else None,
        "cpu_name": cpu_name.group() if cpu_name else None,
    }
