import requests
import pandas as pd
import time
import os
import threading
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
from dotenv import load_dotenv

# =====================================================
# CONFIG
# =====================================================
API_KEY = os.getenv("API_KEY")
CRUX_URL = "https://chromeuxreport.googleapis.com/v1/records:queryRecord"

INPUT_CSV = "./shopify_domains.csv"   # DOMAIN column
OUTPUT_CSV = "./crux_results.csv"
PROGRESS_FILE = "./crux_progress.txt"

REQUESTS_PER_MIN = 140
WINDOW_SECONDS = 60
DOMAINS_PER_BATCH = REQUESTS_PER_MIN // 2  # 70 domains
MAX_WORKERS = 8  # sweet spot for CrUX

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; CrUX-Bot/1.0)"
}

# =====================================================
# LOAD PROGRESS
# =====================================================
start_row = int(open(PROGRESS_FILE).read()) if os.path.exists(PROGRESS_FILE) else 0
print(f"🔁 Resuming from row: {start_row}")

domains = pd.read_csv(INPUT_CSV)["DOMAIN"].astype(str).tolist()
total_domains = len(domains)

# =====================================================
# GLOBAL RATE LIMITER (THREAD-SAFE)
# =====================================================
lock = threading.Lock()
window_start = time.time()
request_count = 0

def rate_limit():
    global window_start, request_count
    with lock:
        request_count += 1
        if request_count >= REQUESTS_PER_MIN:
            elapsed = time.time() - window_start
            if elapsed < WINDOW_SECONDS:
                time.sleep(WINDOW_SECONDS - elapsed)
            window_start = time.time()
            request_count = 0

# =====================================================
# CANONICAL ORIGIN RESOLUTION
# =====================================================
canonical_cache = {}

def resolve_canonical_origin(domain):
    if domain in canonical_cache:
        return canonical_cache[domain]

    try:
        r = requests.get(
            f"https://{domain}",
            allow_redirects=True,
            timeout=15,
            headers=HEADERS
        )
        parsed = urlparse(r.url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        canonical_cache[domain] = origin
        return origin
    except Exception:
        canonical_cache[domain] = None
        return None

# =====================================================
# CRUX FETCH
# =====================================================
def fetch_crux(origin, form_factor):
    payload = {
        "origin": origin,
        "formFactor": form_factor
    }

    try:
        r = requests.post(
            f"{CRUX_URL}?key={API_KEY}",
            json=payload,
            timeout=20
        )
    except Exception:
        rate_limit()
        return None

    rate_limit()

    if r.status_code != 200:
        return None

    return r.json().get("record")

# =====================================================
# METRIC PARSER
# =====================================================
def get_p75(record, metric):
    try:
        return record["metrics"][metric]["percentiles"]["p75"]
    except Exception:
        return None

# =====================================================
# PROCESS ONE DOMAIN (PARALLEL UNIT)
# =====================================================
def process_domain(domain):
    row = {"DOMAIN": domain}

    canonical = resolve_canonical_origin(domain)

    origins = []
    if canonical:
        origins.append(canonical)

    origins.extend([
        f"https://{domain}",
        f"https://www.{domain}"
    ])

    origins = list(dict.fromkeys(origins))

    row["CANONICAL_ORIGIN"] = canonical
    row["REDIRECTED"] = canonical is not None and canonical not in origins[1:]

    for device in ["PHONE", "DESKTOP"]:
        record = None
        used_origin = None

        for origin in origins:
            record = fetch_crux(origin, device)
            if record:
                used_origin = origin
                break

        row[f"{device}_HAS_CRUX"] = record is not None
        row[f"{device}_ORIGIN_USED"] = used_origin

        if not record:
            row[f"{device}_LCP_P75"] = None
            row[f"{device}_FID_P75"] = None
            row[f"{device}_CLS_P75"] = None
            continue

        row[f"{device}_LCP_P75"] = get_p75(record, "largest_contentful_paint")
        row[f"{device}_FID_P75"] = get_p75(record, "first_input_delay")
        row[f"{device}_CLS_P75"] = get_p75(record, "cumulative_layout_shift")

    return row

# =====================================================
# MAIN LOOP (1-MINUTE ATOMIC BATCHES)
# =====================================================
rows_processed = start_row
header_written = os.path.exists(OUTPUT_CSV)

with open(OUTPUT_CSV, "a", newline="", encoding="utf-8") as out_f:

    while rows_processed < total_domains:
        batch_start = time.time()

        batch = domains[
            rows_processed : rows_processed + DOMAINS_PER_BATCH
        ]

        results = []

        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = [
                executor.submit(process_domain, domain)
                for domain in batch
            ]

            for future in tqdm(as_completed(futures), total=len(futures), desc="🌐 CrUX batch"):
                results.append(future.result())

        df = pd.DataFrame(results)
        df.to_csv(out_f, index=False, header=not header_written)
        header_written = True

        rows_processed += len(batch)
        with open(PROGRESS_FILE, "w") as p:
            p.write(str(rows_processed))

        elapsed = time.time() - batch_start
        if elapsed < 60:
            time.sleep(60 - elapsed)

        print(f"✅ Saved up to row {rows_processed}")

print("🎉 CrUX processing complete.")
