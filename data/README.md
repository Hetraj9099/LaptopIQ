# Data sources

LaptopIQ uses Indian Smartprix laptop listings collected by Abhinav Choudhary (@abhinavflac). The reference period is December 2025. There are no generated training rows and no currency conversion.

| Included file | Origin | Use |
|---|---|---|
| `laptops.csv` | [Kaggle, Laptops Cleaned Dataset, version 1](https://www.kaggle.com/datasets/githubmasterin/laptops-cleaned-dataset/versions/1) | 992 structured listings with prices in Indian rupees |
| `laptops_raw.csv` | [Original Smartprix records](https://github.com/abhinavflac/laptops-specs-dataset/blob/main/data/raw/laptops_raw.csv) | 1,011 original rows with unrounded display sizes, storage types and graphics descriptions |

The publisher identifies the [dataset as CC0](https://github.com/abhinavflac/laptops-specs-dataset/blob/main/README.md). The source repository also includes an MIT license, reproduced in [SOURCE_LICENSE.txt](SOURCE_LICENSE.txt).

## Cleaning in LaptopIQ

- Drop duplicate source rows. Remove currency symbols and separators from the raw prices and match by normalized model name and price. All 992 structured entries have a unique match. The raw file supplies extra specifications only.
- Restore the original screen measurements and distinguish SSD from eMMC. Correct two Intel series labels using the source model information. Some source titles and specifications disagree. For hardware comparisons the structured fields take precedence over the title.
- Recover the two Apple GPU descriptions recorded only in the raw file. Exclude six other listings whose GPU type cannot be determined. Integrated GPUs have zero dedicated VRAM. No prices are filled in or estimated during cleaning.
- Use the remaining 986 rows for analysis, recommendations and model development. Their listed prices range from ₹12,490 to ₹6,05,990. The median is ₹67,990.

The listing mix describes this catalogue, not brand sales or market share across India. Historical prices, source ratings and model descriptions may contain errors. There is no live connection to any shopping site.
