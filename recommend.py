"""Filter by the user's constraints, then rank by use-case fit and price."""


def cpu_level(series):
    # These are rough classes for browsing, not processor benchmarks.
    if series == "Celeron":
        return 0
    if series in ["Core 3", "Core i3", "Ryzen 3"]:
        return 1
    if series in ["Core 5", "Core i5", "Core Ultra 5", "Ryzen 5", "Ryzen AI 5", "Snapdragon X"]:
        return 2
    return 3


def filter_listings(data, needs):
    # Never exceed a stated budget or quietly ignore explicit requirements.
    laptops = data
    if needs["budget"] is not None:
        laptops = laptops[laptops.price <= needs["budget"]]
    if needs["min_budget"] is not None:
        laptops = laptops[laptops.price >= needs["min_budget"]]
    if needs["brands"]:
        laptops = laptops[laptops.brand.isin(needs["brands"])]
    laptops = laptops[~laptops.brand.isin(needs["avoid_brands"])]
    laptops = laptops[laptops.ram_gb >= (needs["explicit_ram"] or 0)]
    laptops = laptops[laptops.storage_gb >= (needs["explicit_storage"] or 0)]
    if needs["ssd"]:
        laptops = laptops[laptops.drive == "SSD"]
    if needs["gpu_filter"]:
        laptops = laptops[laptops.gpu_type == needs["gpu_filter"]]
    if needs["gpu_name"]:
        laptops = laptops[laptops.gpu_model.str.upper() == needs["gpu_name"]]
    if needs["cpu_name"]:
        laptops = laptops[laptops.cpu_series.str.lower().str.endswith(needs["cpu_name"])]
    return laptops.copy()


def shortfalls(row, needs):
    """Explain each compromise if the budget cannot cover all suggested specs."""
    missing = []
    required_level = {"Entry": 1, "Mid-range": 2, "High-end": 3}
    if cpu_level(row.cpu_series) < required_level[needs["cpu"]]:
        missing.append("CPU tier")
    if row.ram_gb < needs["ram"]:
        missing.append("RAM")
    if row.storage_gb < needs["storage"]:
        missing.append("storage")
    if needs["dedicated"] and row.gpu_type != "Dedicated":
        missing.append("dedicated GPU")
    if needs["portable"] and row.display_size_inch > 14.5:
        missing.append("compact screen")
    return missing


def score(row, needs):
    # Each missed target costs 20 points. GPU-heavy uses get a bigger penalty.
    missing = shortfalls(row, needs)
    points = 100 - 20 * len(missing)
    if "dedicated GPU" in missing:
        points -= 25

    # Small bonuses distinguish models that meet the same requirements.
    if needs["dedicated"]:
        points += min(row.gpu_vram_gb, 12)
    elif row.device_category in ["Thin & Light", "Business"]:
        points += 3
    if row.display_width_px >= 1920:
        points += 2
    if row.drive == "SSD":
        points += 2
    if row.ram_gb >= 16:
        points += 2
    # Use the source rating and reward savings within the available budget.
    return points + row.rating / 10 - 10 * row.price / (needs["budget"] or 100000)


def recommend(data, needs):
    matches = filter_listings(data, needs)
    if matches.empty:
        return matches
    matches["points"] = [score(row, needs) for row in matches.itertuples()]
    matches = matches.sort_values(["points", "price"], ascending=[False, True])
    return matches.drop_duplicates("name").head(3)
