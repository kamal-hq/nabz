# Manual Financials Entry Checklist

Public company summary pages on PSX provide annual `Sales` (revenue) and `Profit after Taxation` (net profit) in **PKR thousands (`'000`)**, but do not publish full balance-sheet items (`total_assets`, `total_liabilities`, `total_equity`, `current_assets`, `current_liabilities`, `total_debt`).

Fill missing fields in `data/seed/financials_seed.csv` (all monetary values in **PKR '000**) from audited annual reports, set `source` (e.g. `Annual Report FY2025`) and `verified=1`, then re-run `python -m nabz ingest` and `python -m nabz score`.

## Priority 1 — Non-Financial Companies (Scored in v1.0)

| Symbol | Sector | Fiscal Year | Missing Fields |
| --- | --- | ---: | --- |
| ATRL | REFINERY | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| ATRL | REFINERY | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| ATRL | REFINERY | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| ATRL | REFINERY | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| ATRL | REFINERY | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| DGKC | CEMENT | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| DGKC | CEMENT | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| DGKC | CEMENT | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| DGKC | CEMENT | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| DGKC | CEMENT | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| EFERT | FERTILIZER | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| EFERT | FERTILIZER | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| EFERT | FERTILIZER | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| EFERT | FERTILIZER | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| EFERT | FERTILIZER | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FATIMA | FERTILIZER | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FATIMA | FERTILIZER | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FATIMA | FERTILIZER | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FATIMA | FERTILIZER | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FATIMA | FERTILIZER | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FCCL | CEMENT | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FCCL | CEMENT | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FCCL | CEMENT | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FCCL | CEMENT | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FCCL | CEMENT | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FFC | FERTILIZER | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FFC | FERTILIZER | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FFC | FERTILIZER | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FFC | FERTILIZER | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| FFC | FERTILIZER | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| HUBC | POWER GENERATION & DISTRIBUTION | 2026 | revenue, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| HUBC | POWER GENERATION & DISTRIBUTION | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| HUBC | POWER GENERATION & DISTRIBUTION | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| HUBC | POWER GENERATION & DISTRIBUTION | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| HUBC | POWER GENERATION & DISTRIBUTION | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| KEL | POWER GENERATION & DISTRIBUTION | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| KEL | POWER GENERATION & DISTRIBUTION | 2025 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| KEL | POWER GENERATION & DISTRIBUTION | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| KEL | POWER GENERATION & DISTRIBUTION | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| KEL | POWER GENERATION & DISTRIBUTION | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| LUCK | CEMENT | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| LUCK | CEMENT | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| LUCK | CEMENT | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| LUCK | CEMENT | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| LUCK | CEMENT | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MARI | OIL & GAS EXPLORATION COMPANIES | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MARI | OIL & GAS EXPLORATION COMPANIES | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MARI | OIL & GAS EXPLORATION COMPANIES | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MARI | OIL & GAS EXPLORATION COMPANIES | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MARI | OIL & GAS EXPLORATION COMPANIES | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MLCF | CEMENT | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MLCF | CEMENT | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MLCF | CEMENT | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MLCF | CEMENT | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MLCF | CEMENT | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| NRL | REFINERY | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| NRL | REFINERY | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| NRL | REFINERY | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| NRL | REFINERY | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| NRL | REFINERY | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| OGDC | OIL & GAS EXPLORATION COMPANIES | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| OGDC | OIL & GAS EXPLORATION COMPANIES | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| OGDC | OIL & GAS EXPLORATION COMPANIES | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| OGDC | OIL & GAS EXPLORATION COMPANIES | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| OGDC | OIL & GAS EXPLORATION COMPANIES | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PAEL | CABLE & ELECTRICAL GOODS | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PAEL | CABLE & ELECTRICAL GOODS | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PAEL | CABLE & ELECTRICAL GOODS | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PAEL | CABLE & ELECTRICAL GOODS | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PAEL | CABLE & ELECTRICAL GOODS | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| POL | OIL & GAS EXPLORATION COMPANIES | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| POL | OIL & GAS EXPLORATION COMPANIES | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| POL | OIL & GAS EXPLORATION COMPANIES | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| POL | OIL & GAS EXPLORATION COMPANIES | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| POL | OIL & GAS EXPLORATION COMPANIES | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PPL | OIL & GAS EXPLORATION COMPANIES | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PPL | OIL & GAS EXPLORATION COMPANIES | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PPL | OIL & GAS EXPLORATION COMPANIES | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PPL | OIL & GAS EXPLORATION COMPANIES | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PPL | OIL & GAS EXPLORATION COMPANIES | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PSO | OIL & GAS MARKETING COMPANIES | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PSO | OIL & GAS MARKETING COMPANIES | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PSO | OIL & GAS MARKETING COMPANIES | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PSO | OIL & GAS MARKETING COMPANIES | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PSO | OIL & GAS MARKETING COMPANIES | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PTC | TECHNOLOGY & COMMUNICATION | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PTC | TECHNOLOGY & COMMUNICATION | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PTC | TECHNOLOGY & COMMUNICATION | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PTC | TECHNOLOGY & COMMUNICATION | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| PTC | TECHNOLOGY & COMMUNICATION | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SAZEW | AUTOMOBILE ASSEMBLER | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SAZEW | AUTOMOBILE ASSEMBLER | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SAZEW | AUTOMOBILE ASSEMBLER | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SAZEW | AUTOMOBILE ASSEMBLER | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SAZEW | AUTOMOBILE ASSEMBLER | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SEARL | PHARMACEUTICALS | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SEARL | PHARMACEUTICALS | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SEARL | PHARMACEUTICALS | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SEARL | PHARMACEUTICALS | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SEARL | PHARMACEUTICALS | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SNGP | OIL & GAS MARKETING COMPANIES | 2026 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SNGP | OIL & GAS MARKETING COMPANIES | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SNGP | OIL & GAS MARKETING COMPANIES | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SNGP | OIL & GAS MARKETING COMPANIES | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SNGP | OIL & GAS MARKETING COMPANIES | 2022 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SYS | TECHNOLOGY & COMMUNICATION | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SYS | TECHNOLOGY & COMMUNICATION | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SYS | TECHNOLOGY & COMMUNICATION | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SYS | TECHNOLOGY & COMMUNICATION | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| SYS | TECHNOLOGY & COMMUNICATION | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |

## Priority 2 — Financial-Sector Companies (Excluded from v1.0 Scoring)

| Symbol | Sector | Fiscal Year | Missing Fields |
| --- | --- | ---: | --- |
| BAFL | COMMERCIAL BANKS | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| BAFL | COMMERCIAL BANKS | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| BAFL | COMMERCIAL BANKS | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| BAFL | COMMERCIAL BANKS | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| BAFL | COMMERCIAL BANKS | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| BOP | COMMERCIAL BANKS | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| BOP | COMMERCIAL BANKS | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| BOP | COMMERCIAL BANKS | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| BOP | COMMERCIAL BANKS | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| BOP | COMMERCIAL BANKS | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| ENGROH | INV. BANKS / INV. COS. / SECURITIES COS. | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| ENGROH | INV. BANKS / INV. COS. / SECURITIES COS. | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| ENGROH | INV. BANKS / INV. COS. / SECURITIES COS. | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| ENGROH | INV. BANKS / INV. COS. / SECURITIES COS. | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| ENGROH | INV. BANKS / INV. COS. / SECURITIES COS. | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| HBL | COMMERCIAL BANKS | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| HBL | COMMERCIAL BANKS | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| HBL | COMMERCIAL BANKS | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| HBL | COMMERCIAL BANKS | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| HBL | COMMERCIAL BANKS | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MCB | COMMERCIAL BANKS | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MCB | COMMERCIAL BANKS | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MCB | COMMERCIAL BANKS | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MCB | COMMERCIAL BANKS | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MCB | COMMERCIAL BANKS | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MEBL | COMMERCIAL BANKS | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MEBL | COMMERCIAL BANKS | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MEBL | COMMERCIAL BANKS | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MEBL | COMMERCIAL BANKS | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| MEBL | COMMERCIAL BANKS | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| NBP | COMMERCIAL BANKS | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| NBP | COMMERCIAL BANKS | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| NBP | COMMERCIAL BANKS | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| NBP | COMMERCIAL BANKS | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| NBP | COMMERCIAL BANKS | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| UBL | COMMERCIAL BANKS | 2026 | revenue, net_profit, total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| UBL | COMMERCIAL BANKS | 2025 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| UBL | COMMERCIAL BANKS | 2024 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| UBL | COMMERCIAL BANKS | 2023 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
| UBL | COMMERCIAL BANKS | 2022 | total_assets, total_liabilities, total_equity, current_assets, current_liabilities, total_debt |
