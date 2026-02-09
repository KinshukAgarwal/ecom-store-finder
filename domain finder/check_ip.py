import pandas as pd
import ipaddress
import dns.resolver
from tqdm import tqdm
from concurrent.futures import ThreadPoolExecutor, as_completed
import os

# -----------------------------
# Shopify IP definitions
# -----------------------------
SHOPIFY_SINGLE_IPS = {
    ipaddress.ip_address("23.227.38.32"),
    ipaddress.ip_address("23.227.38.36"),
    ipaddress.ip_address("23.227.38.65"),
}

SHOPIFY_IP_RANGES = [
    (ipaddress.ip_address("23.227.38.65"),
     ipaddress.ip_address("23.227.38.74"))
]

SHOPIFY_SUBNETS = [
    ipaddress.ip_network("23.227.40.0/24"),
    ipaddress.ip_network("23.227.41.0/24"),
]

# -----------------------------
# DNS resolver
# -----------------------------
resolver = dns.resolver.Resolver()
resolver.timeout = 1.5
resolver.lifetime = 1.5

def is_shopify_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
        if ip in SHOPIFY_SINGLE_IPS:
            return True
        for start, end in SHOPIFY_IP_RANGES:
            if start <= ip <= end:
                return True
        for subnet in SHOPIFY_SUBNETS:
            if ip in subnet:
                return True
        return False
    except Exception:
        return False

def is_shopify_domain(domain: str) -> bool:
    domain = domain.strip().lower()

    try:
        for rdata in resolver.resolve(domain, "A", raise_on_no_answer=False):
            if is_shopify_ip(rdata.address):
                return True
    except Exception:
        pass

    try:
        for rdata in resolver.resolve(domain, "CNAME", raise_on_no_answer=False):
            if "shopify.com" in str(rdata.target).lower():
                return True
    except Exception:
        pass

    return False

# -----------------------------
# Paths
# -----------------------------
input_path = "./combined_data.csv"
output_dir = "./ecom_store_parquet"
progress_path = "./progress.txt"

chunksize = 50_000
max_threads = 50

os.makedirs(output_dir, exist_ok=True)

# -----------------------------
# Resume
# -----------------------------
start_row = int(open(progress_path).read()) if os.path.exists(progress_path) else 0
print(f"🔁 Resuming from row: {start_row}")

reader = pd.read_csv(
    input_path,
    chunksize=chunksize,
    skiprows=range(1, start_row + 1) if start_row > 0 else None
)

rows_processed = start_row
part = start_row // chunksize

for chunk in reader:
    domains = chunk["DOMAIN"].astype(str).tolist()
    results = [False] * len(domains)

    with ThreadPoolExecutor(max_workers=max_threads) as ex:
        futures = {ex.submit(is_shopify_domain, d): i for i, d in enumerate(domains)}
        for f in tqdm(as_completed(futures), total=len(domains)):
            results[futures[f]] = f.result() if not f.exception() else False

    chunk["IS_SHOPIFY"] = results
    chunk = chunk.replace("\x00", "", regex=True)

    out_path = f"{output_dir}/part_{part:05d}.parquet"
    chunk.to_parquet(out_path, engine="pyarrow", compression="snappy")

    rows_processed += len(chunk)
    part += 1

    with open(progress_path, "w") as p:
        p.write(str(rows_processed))

    print(f"✅ Saved {out_path}")

print("🎉 Processing complete.")
