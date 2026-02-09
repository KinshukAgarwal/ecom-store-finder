import pandas as pd
import os

# List of your files to process
files = [
    'Shopify_Leads_RED_ZONE_Critical.csv',
    'Shopify_Leads_YELLOW_ZONE_Warning.csv',
    'Shopify_Leads_HIGH_CLS_Layout_Issues.csv'
]

def sort_and_clean_leads():
    for filename in files:
        if not os.path.exists(filename):
            print(f"⚠️ Skipped: {filename} (File not found)")
            continue
            
        print(f"Processing {filename}...")
        
        # Read the CSV
        df = pd.read_csv(filename)
        
        # 1. REMOVE EMPTY COLUMN (if it exists)
        if 'Interactivity Delay (ms)' in df.columns:
            df = df.drop(columns=['Interactivity Delay (ms)'])
            print(f"   - Removed empty 'Interactivity Delay' column")

        # 2. SORT DESCENDING (Slowest sites first)
        # We check if the column exists first to avoid errors
        if 'Mobile Load Time (ms)' in df.columns:
            # Ensure the column is numeric so it sorts 10000 > 9000 (not alphabetically)
            df['Mobile Load Time (ms)'] = pd.to_numeric(df['Mobile Load Time (ms)'], errors='coerce')
            
            # Sort: ascending=False means Highest Numbers (Slowest) at the top
            df = df.sort_values(by='Mobile Load Time (ms)', ascending=False)
            print(f"   - Sorted {len(df)} rows by Load Time (Slowest → Fastest)")
        else:
            print("   - Warning: 'Mobile Load Time (ms)' column not found.")

        # 3. OVERWRITE THE FILE
        df.to_csv(filename, index=False)
        print(f"✅ Saved updated {filename}\n")

if __name__ == "__main__":
    sort_and_clean_leads()