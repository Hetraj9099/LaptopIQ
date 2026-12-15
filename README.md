# LaptopIQ

A small Streamlit app for predicting laptop prices and comparing Indian laptop listings. It runs locally with Python. No account or API key is needed.

![LaptopIQ dashboard showing an overview of December 2025 Indian laptop prices](assets/dashboard-preview.png)

**Prices have two meanings.** A listed price is an INR asking price recorded in December 2025. An estimated price is a prediction based on that same snapshot. Neither is a current shop quote. Check the exact model, specifications and current price with a seller before buying.

## Start the app

The data and trained model are included. There is no need to retrain the model before using the dashboard.

**Windows** — Install 64-bit Python 3.12 if necessary, extract the ZIP, open the LaptopIQ folder and double-click `Run LaptopIQ.bat`. On first launch it creates a local Python environment and installs packages from the internet. Later launches use that environment. Keep the terminal open while using the app. Press Ctrl+C to stop it.

**Manual setup** — Open a terminal inside the folder containing `app.py`. These commands use Python 3.12 on Windows.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On macOS or Linux, use the equivalent commands below.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Open the local URL printed by Streamlit, usually [http://127.0.0.1:8501](http://127.0.0.1:8501). Run from the project folder so Streamlit can find the theme and static files. If another app uses that port, add `--server.port 8510` to the last command.

## A short demonstration

1. Open **Dashboard**. Check the number of listings, median price and price distribution.
2. Select **Ask AI Advisor**. Try “I need a lightweight laptop for college and coding under ₹60,000”. Review the suggested hardware and three matching listings.
3. Try “Gaming and programming with 16GB RAM under 80k”. Select **Compare these laptops**, then turn on **Show differences only**. Use the search field to replace a model.
4. Try “Gaming under ₹30,000”. Check the trade-offs. The advisor keeps the spending cap even if a suitable GPU is unavailable.
5. Open **Price Predictor**. Predict the default configuration, change the RAM, then predict again. Compare the estimate with the historical listings below it.
6. Open **Analytics**, filter by brand and price, then expand **Browse matching listings**. Open **Model Performance** and change the regressor to see how the plotted errors change.

## How the project works

| File | Purpose |
|---|---|
| `app.py` | Starts Streamlit, loads the data and switches pages |
| `data_utils.py` | Matches source records, prepares ten input columns and formats INR |
| `train.py` | Splits the data, trains three models, calculates the scores and saves the winner |
| `intent.py` | Reads everyday English requests using keywords and regular expressions |
| `recommend.py` | Filters real listings and ranks the remaining models |
| `shopping.py` | Displays the predictor, advisor and comparison tool |
| `charts.py`, `insights.py` | Build Matplotlib charts and the dashboard, analytics and evaluation pages |
| `ui.py`, `assets/`, `static/` | Shared display helpers, style, icons and artwork |
| `models/` | Saved Joblib pipeline, evaluation report and predictions for the evaluation plots |
| `tests/` | Unit tests and Streamlit workflow tests |

### Data preparation

The [dataset notes](data/README.md) list the original files and their sources. Pandas joins each structured listing with its original specifications using a normalized model name and listed price. This restores screen sizes such as 15.6 inches and two missing graphics descriptions. Six records with unknown graphics are excluded. This leaves **986 listings across 19 brands**.

The ten inputs are brand, laptop type, CPU series, CPU core count, RAM, storage, screen size, horizontal resolution, vertical resolution and dedicated graphics memory. The price is the target. The identifier, source rating and product name are excluded from model inputs. Integrated graphics count as zero dedicated video memory.

### Price prediction

1. Group the 986 laptops into 691 distinct input configurations. Split those groups 80/20 with random seed 42. Identical configurations stay together. This gives 787 training rows and 199 held-out rows.
2. Convert the three text columns to indicator columns with scikit-learn’s OneHotEncoder. The pipeline learns the categories from the training rows. Numeric inputs pass through unchanged.
3. Train and evaluate each regressor on the same split. Linear Regression learns a weighted sum. A Decision Tree splits rows using a series of questions. Random Forest averages the predictions of 100 trees.
4. Select the lowest mean absolute error (MAE). Refit that pipeline on all 986 listings and save it as `models/best_model.joblib`. The report preserves the scores calculated before refitting.

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| Linear Regression | ₹12,469 | ₹18,658 | 0.8917 |
| Decision Tree Regressor | ₹10,412 | ₹19,044 | 0.8872 |
| **Random Forest Regressor** | **₹9,336** | **₹15,473** | **0.9255** |

MAE is the average absolute difference between estimated and listed prices. RMSE squares each error before averaging and taking a square root, so large errors matter more. R² compares the errors with a baseline that predicts the mean price. A score of 1 indicates a perfect fit.

These results use one holdout for model selection. They are not an independent estimate of performance on future listings. An MAE of ₹9,336 does not guarantee that any particular estimate will be within ₹9,336 of the real price. Some configurations are rare or hypothetical. Build quality, exact processor generation, battery, discounts and many other factors are outside the model.

### Offline advisor

The advisor is a rule-based recommender. Price prediction is the machine learning component. A typed budget such as “60k”, “₹60,000” or “1.2 lakh” takes priority over the slider. For several activities the advisor takes the strongest hardware target from the relevant profiles. For example, study plus coding suggests at least 16 GB RAM, 512 GB storage and a mid-range CPU.

The advisor first enforces the budget and recognized requests for brands, minimum RAM, storage and selected CPU or graphics terms. It then subtracts points for each missed use-case target, with a larger penalty for missing dedicated graphics on GPU-heavy tasks. Small bonuses reward useful hardware and the source rating. Spending more of the budget reduces the score. The best three distinct model names are displayed with their listed prices. When fewer qualify, only the matching number is shown.

The rules understand common English phrases and can miss unusual wording. Check the interpreted budget and hardware. “Everyday” is the fallback for an unknown activity. Screen size approximates portability because weight is unavailable. CPU tiers are rough guidelines. The data cannot verify battery life or a particular game's frame rate.

## Reproduce the results

Run these commands from the project folder using the environment created above. On macOS or Linux, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe data_utils.py
.\.venv\Scripts\python.exe train.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The first command prints a cleaned sample. The second replaces the three files in `models/`. Restart Streamlit after retraining. The tests cover data quality, INR formatting, language parsing, budget limits, recommendation quality, evaluation metrics, model persistence and interactive page workflows. Streamlit may print a harmless missing ScriptRunContext warning during AppTest initialization.

Only load Joblib files you trust. If the model is missing or incompatible, run `train.py` with the pinned package versions. The [artwork notes](assets/ARTWORK.md) record the dashboard image prompt and icon credits.
