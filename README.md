# ecom-store-finder

Find Shopify storefronts from large domain lists, then run Chrome UX Report (CrUX) performance sampling to generate lead lists (slow sites, warning zone, high CLS).

This repo is split into two stages:
1. **Domain identification** (`domain finder/`): Merge top-domain lists, check DNS/IP patterns to identify Shopify-hosted domains, and export Shopify-only domain lists.
2. **CrUX analysis** (`CrUX fetcher/`): Query the CrUX API for each Shopify domain, then segment results into lead lists.

## What This Produces
- `domain finder/ecom_store_shopify_only.csv`: Shopify-only domains.
- `CrUX fetcher/crux_results.csv`: Raw CrUX results (per domain, per device).
- `CrUX fetcher/Shopify_Leads_RED_ZONE_Critical.csv`: Mobile LCP >= 4000ms.
- `CrUX fetcher/Shopify_Leads_YELLOW_ZONE_Warning.csv`: Mobile LCP 2500-3999ms.
- `CrUX fetcher/Shopify_Leads_HIGH_CLS_Layout_Issues.csv`: Mobile CLS >= 0.25.
- Sample outputs in `datasets/`.

## Repository Layout
- `domain finder/combine_remove_duplicates.py`: Merge Tranco + Majestic lists and drop duplicates.
- `domain finder/check_ip.py`: DNS/IP-based Shopify detection, chunked and resumable, writes Parquet parts.
- `domain finder/csv_to_parquet.py`: Converts Parquet parts to CSV.
- `domain finder/filter_true.py`: Extracts Shopify-only domains from the combined output.
- `CrUX fetcher/run_crux_batch.py`: CrUX API batch runner with rate limiting + resume.
- `CrUX fetcher/filter.py`: Segment CrUX data into lead lists.
- `CrUX fetcher/descending.py`: Sorts lead lists by slowest first and removes empty columns.

## Requirements
- Python 3.9+ recommended.
- Packages used across scripts: `pandas`, `requests`, `tqdm`, `dnspython`, `pyarrow`, `python-dotenv`.

Install dependencies:
```bash
pip install pandas requests tqdm dnspython pyarrow python-dotenv
```

## Stage 1: Identify Shopify Domains
1. Put source lists in `domain finder/`:
   - `majestic_million.csv` (expects column `Domain`)
   - `tranco_list.csv` (expects column `domain`)
2. Merge and dedupe:
```bash
cd "domain finder"
python combine_remove_duplicates.py
```
3. Run Shopify detection (resumable, writes Parquet parts):
```bash
python check_ip.py
```
4. Convert Parquet parts to CSV (optional):
```bash
python csv_to_parquet.py
```
5. Filter Shopify-only domains:
```bash
python filter_true.py
```

Outputs:
- `ecom_store_parquet/part_*.parquet`
- `ecom_store_csv/part_*.csv`
- `ecom_store_shopify_only.csv`

## Stage 2: CrUX Fetch + Lead Segmentation
1. Copy Shopify-only domains into `CrUX fetcher/shopify_domains.csv` with a `DOMAIN` column.
2. Set your CrUX API key:
```bash
export API_KEY="YOUR_GOOGLE_CRUX_API_KEY"
```
3. Fetch CrUX data in 1-minute batches (resumable):
```bash
cd "CrUX fetcher"
python run_crux_batch.py
```
4. Segment and clean lead lists:
```bash
python filter.py
python descending.py
```

Outputs:
- `crux_results.csv`
- `Shopify_Leads_RED_ZONE_Critical.csv`
- `Shopify_Leads_YELLOW_ZONE_Warning.csv`
- `Shopify_Leads_HIGH_CLS_Layout_Issues.csv`

## Notes And Assumptions
- Shopify detection checks A records for known Shopify IPs/ranges and CNAMEs that include `shopify.com`.
- `check_ip.py` is chunked and uses a progress file (`progress.txt`) to resume.
- `run_crux_batch.py` rate-limits to ~140 requests/minute and uses a progress file (`crux_progress.txt`) to resume.
- `run_crux_batch.py` reads `API_KEY` from the environment. If you prefer `.env`, call `load_dotenv()` at the top of the script or export the key before running.

## Large Files And Git Ignore
To keep the repo lightweight and avoid GitHub push limits, large generated data files (CSV/Parquet and similar outputs) are excluded via `.gitignore`. If you don’t see data files in this repo, that’s expected.

To regenerate data locally, follow the steps in **Stage 1** and **Stage 2** above. If you want to track large outputs in Git, consider using `git-lfs` or store them in external storage instead.
