# Nabz Financial-Health Snapshot Methodology (v1.0)

**Educational information only. Not investment advice. Not a credit rating.**

---

## 1. Purpose and Scope

The Nabz Financial-Health Snapshot summarizes a company's published annual financial statements into a single transparent **0–100 score** across four equal-weight pillars (**25% each**):

1. **Leverage** (solvency and debt burden)
2. **Liquidity** (short-term bill-paying cushion)
3. **Profitability** (margins and return on shareholders' equity)
4. **Trend** (3-year net profit growth consistency)

### Who is scored in v1.0?

- **Included**: Non-financial companies in the KSE-30 universe.
- **Excluded (`Not Scored (Financial Sector)`)**: Commercial banks, insurers, modarabas, leasing firms, investment banks/holding companies, and securities firms. Financial institutions hold customer deposits or policy reserves as core operating liabilities, so standard corporate debt-to-equity and current ratios do not apply to them.

---

## 2. How Linear Scoring Works

Every pillar maps a financial ratio onto a **0 to 100** scale using two fixed thresholds stored in `config/scoring.yaml`:

- At or beyond the **best threshold** -> **100**
- At or beyond the **worst threshold** -> **0**
- Between the two thresholds -> **straight-line (linear) interpolation**

For metrics where **higher is better** (for example, Current Ratio):

$$\text{Score} = \text{clamp}\left(\frac{\text{Value} - \text{Worst}}{\text{Best} - \text{Worst}} \times 100,\ 0,\ 100\right)$$

For metrics where **lower is better** (for example, Debt-to-Equity):

$$\text{Score} = \text{clamp}\left(\frac{\text{Worst} - \text{Value}}{\text{Worst} - \text{Best}} \times 100,\ 0,\ 100\right)$$

---

## 3. The Four Pillars (25% Weight Each)

| Pillar | Formula | Best Threshold (100) | Worst Threshold (0) | Special Rules |
| --- | --- | --- | --- | --- |
| **Leverage** | `total_debt / total_equity` | `<= 0.25x` | `>= 2.00x` | If `total_equity <= 0`, score = `0.0` |
| **Liquidity** | `current_assets / current_liabilities` | `>= 2.00x` | `<= 0.60x` | If `current_liabilities <= 0` and `current_assets > 0`, score = `100.0` |
| **Profitability** | Average of Net Margin score and ROE score | Net Margin `>= 20%`, ROE `>= 25%` | Net Margin `<= 0%`, ROE `<= 0%` | If `revenue <= 0`, pillar is missing; if `total_equity <= 0`, ROE sub-score = `0.0` |
| **Trend** | 3-year Net Profit CAGR (`FY_t` vs `FY_{t-3}`) | `>= +15%` | `<= -15%` | Any loss year (`net_profit <= 0`) in the 4-year window caps the pillar at `40.0`; latest-year loss -> `0.0` |

All monetary inputs are stored in **PKR thousands (`'000`)**. Ratios cancel out units, so keeping all items in PKR `'000` is self-consistent.

---

## 4. Worked Example (First-Year Student Walkthrough)

Suppose a cement company has the following audited annual figures (PKR `'000`):

- **Latest FY2025**: Revenue = `100,000,000`, Net Profit = `15,000,000`, Total Equity = `80,000,000`, Total Debt = `30,000,000`, Current Assets = `45,000,000`, Current Liabilities = `25,000,000`.
- **Net Profit History**: FY2022 = `10,000,000`, FY2023 = `11,500,000`, FY2024 = `13,000,000`, FY2025 = `15,000,000`.

Step-by-step:

1. **Leverage**:
   $$\text{Debt / Equity} = \frac{30,000,000}{80,000,000} = 0.375$$
   $$\text{Score} = \frac{2.00 - 0.375}{2.00 - 0.25} \times 100 = \frac{1.625}{1.75} \times 100 = 92.86$$

2. **Liquidity**:
   $$\text{Current Ratio} = \frac{45,000,000}{25,000,000} = 1.80$$
   $$\text{Score} = \frac{1.80 - 0.60}{2.00 - 0.60} \times 100 = \frac{1.20}{1.40} \times 100 = 85.71$$

3. **Profitability**:
   - Net Margin = $15,000,000 / 100,000,000 = 15.0\%$ -> $(0.15 - 0.0) / (0.20 - 0.0) \times 100 = 75.00$
   - ROE = $15,000,000 / 80,000,000 = 18.75\%$ -> $(0.1875 - 0.0) / (0.25 - 0.0) \times 100 = 75.00$
   - Pillar Score = $(75.00 + 75.00) / 2 = 75.00$

4. **Trend**:
   $$\text{3Y CAGR} = \left(\frac{15,000,000}{10,000,000}\right)^{1/3} - 1 = 14.47\%$$
   $$\text{Score} = \frac{0.1447 - (-0.15)}{0.15 - (-0.15)} \times 100 = 98.24$$
   No loss year occurred in FY2022–FY2025, so no cap applies.

5. **Total Score & Band**:
   $$\text{Total} = \frac{92.86 + 85.71 + 75.00 + 98.24}{4} = 87.95 \rightarrow \mathbf{Healthy}$$

---

## 5. Missing Data & Edge Cases

Nabz **never** guesses or fills in missing financial figures:

- **Minimum 3 Pillars**: If at least 3 of the 4 pillars are computable, the total score is the average of the available pillars. If fewer than 3 pillars are computable, the company receives `Insufficient Data`.
- **Negative or Zero Equity**: Signals severe balance-sheet stress. Leverage scores `0.0`, and the ROE component of Profitability scores `0.0` (avoiding meaningless positive ratios from dividing a loss by negative equity).
- **Zero Revenue**: Net margin is mathematically undefined, so the Profitability pillar is marked missing.
- **Loss Years in Trend**:
  - If the latest fiscal year has `net_profit <= 0`, Trend scores `0.0`.
  - If the base year (`t-3`) has `net_profit <= 0` and the latest year is profitable, CAGR is undefined and the turnaround is capped at `40.0`.
  - If an intermediate year (`t-2` or `t-1`) has a loss, the calculated CAGR score is capped at `40.0`.

---

## 6. Descriptive Bands (Not a Credit Rating)

| Total Score | Band | Meaning |
| --- | --- | --- |
| `75.0 – 100.0` | **Healthy** | Strong ratios across the computed pillars relative to fixed v1.0 thresholds |
| `50.0 – 74.99` | **Mixed** | Moderate financial ratios or uneven performance across pillars |
| `0.0 – 49.99` | **Stretched** | Weak ratios on leverage, liquidity, profitability, or earnings trend |
| `< 3 pillars` | **Insufficient Data** | Required annual report fields have not yet been verified and loaded |
| Financial sector | **Not Scored (Financial Sector)** | Excluded from v1.0 corporate ratio framework |

---

*Educational information only. Not investment advice. Not a credit rating.*
