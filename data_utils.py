"""Load and clean the two public Smartprix files. Prices are already in INR."""

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
FEATURES = [
    "brand", "device_category", "cpu_series", "cpu_core_count",
    "ram_gb", "storage_gb", "display_size_inch", "display_width_px",
    "display_height_px", "gpu_vram_gb",
]


def model_key(names):
    """Match the same laptop in the raw and structured files."""
    names = names.str.split(" (", regex=False).str[0].str.lower()
    names = names.str.replace("laptops?", "", regex=True)
    return names.str.replace("[^a-z0-9]", "", regex=True)


def load_data():
    laptops = pd.read_csv(ROOT / "data/laptops.csv").drop_duplicates()
    raw = pd.read_csv(ROOT / "data/laptops_raw.csv").drop_duplicates()

    # Restore exact screen sizes (e.g. 15.6, rounded down to 15 in laptops.csv).
    raw["price"] = raw["price"].str.replace(r"\D", "", regex=True).astype(int)
    raw["key"] = model_key(raw["model"])
    laptops["key"] = model_key(laptops["model"])
    raw["drive"] = raw["storage"].str.extract("(SSD|eMMC)")
    details = raw[["key", "price", "display", "graphics", "drive"]]
    laptops = laptops.merge(details, on=["key", "price"], how="left", validate="1:1")
    laptops["display_size_inch"] = laptops["display"].str.split().str[0].astype(float)

    # Two MacBook listings have GPU details only in the original file.
    apple = (laptops["brand"] == "apple") & (laptops["graphics"] == "10-Core GPU")
    laptops.loc[apple, "gpu_model"] = "Apple 10-Core GPU"
    laptops.loc[apple, "gpu_type"] = "Integrated"
    laptops.loc[apple, "gpu_brand"] = "Apple"
    # Integrated graphics share system memory. Only dedicated VRAM counts here.
    laptops.loc[laptops["gpu_type"] == "Integrated", "gpu_vram_gb"] = 0
    required = FEATURES + ["model", "gpu_type", "gpu_model", "price"]
    laptops = laptops.dropna(subset=required).copy()
    laptops = laptops[laptops["price"] > 0].reset_index(drop=True)
    laptops["gpu_vram_gb"] = laptops["gpu_vram_gb"].astype(int)

    # Use consistent labels in the UI and in training.
    laptops["brand"] = laptops["brand"].str.title().replace({"Hp": "HP", "Msi": "MSI"})
    laptops["cpu_series"] = laptops["cpu_series"].replace({"210H": "Core 5"})
    laptops.loc[laptops["cpu_model"] == "100U", "cpu_series"] = "Core 3"
    laptops["cpu_series"] = laptops["cpu_series"].str.replace("Core I", "Core i")
    laptops["cpu_series"] = laptops["cpu_series"].str.replace("Ryzen Ai", "Ryzen AI")
    laptops["os_name"] = laptops["os_name"].replace({"Mac": "macOS", "Chrome": "ChromeOS"})
    laptops["name"] = laptops["model"].str.split(" (", regex=False).str[0]
    laptops["name"] = laptops["name"].str.replace("\u200e", "").str.strip()
    return laptops.drop(columns=["key", "display", "graphics"])


def inr(amount):
    """Group digits in the Indian style, for example ₹1,25,000."""
    digits = str(round(amount))
    if len(digits) <= 3:
        return "₹" + digits
    groups = [digits[-3:]]
    digits = digits[:-3]
    while digits:
        groups.insert(0, digits[-2:])
        digits = digits[:-2]
    return "₹" + ",".join(groups)


def storage_label(gb):
    if gb >= 1024 and gb % 1024 == 0:
        return f"{gb // 1024} TB"
    return f"{gb} GB"


def processor(row):
    if row.cpu_brand == "Apple":
        return "Apple " + row.cpu_model
    if row.cpu_brand == "Snapdragon":
        return "Snapdragon X " + row.cpu_model
    return f"{row.cpu_brand} {row.cpu_series} {row.cpu_model}"


if __name__ == "__main__":
    data = load_data()
    print(f"{len(data)} listings from {data.brand.nunique()} brands")
    print("Median listed price", inr(data.price.median()))
    print(data[FEATURES + ["price"]].head().to_string(index=False))
