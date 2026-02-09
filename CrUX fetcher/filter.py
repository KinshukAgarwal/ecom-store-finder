import pandas as pd

# CONFIGURATION
INPUT_FILE = 'shopify_raw_data.csv'

def process_shopify_leads(input_file):
    print(f"Loading {input_file}...")
    
    try:
        df = pd.read_csv(input_file, on_bad_lines='skip', low_memory=False)
    except Exception as e:
        print(f"Critical Error loading file: {e}")
        return

    total_rows = len(df)
    print(f"Total domains loaded: {total_rows}")

    # 1. FILTER: Keep only domains with valid Mobile CrUX data
    if 'PHONE_HAS_CRUX' not in df.columns:
        print("Error: Column 'PHONE_HAS_CRUX' not found. Check your CSV headers.")
        return

    df_clean = df[df['PHONE_HAS_CRUX'] == True].copy()
    print(f"Domains with valid speed data: {len(df_clean)}")

    # 2. SEGMENTATION LOGIC
    # Ensure the column is numeric before filtering
    df_clean['PHONE_LCP_P75'] = pd.to_numeric(df_clean['PHONE_LCP_P75'], errors='coerce')
    df_clean['PHONE_CLS_P75'] = pd.to_numeric(df_clean['PHONE_CLS_P75'], errors='coerce')
    
    # Drop rows where LCP became NaN after numeric conversion
    df_clean = df_clean.dropna(subset=['PHONE_LCP_P75'])

    # Red Zone: Mobile Load Time (LCP) >= 4000ms
    red_zone = df_clean[df_clean['PHONE_LCP_P75'] >= 4000].copy()
    
    # Yellow Zone: Mobile Load Time (LCP) between 2500ms and 4000ms
    yellow_zone = df_clean[
        (df_clean['PHONE_LCP_P75'] >= 2500) & 
        (df_clean['PHONE_LCP_P75'] < 4000)
    ].copy()

    # High CLS: Layout Shift >= 0.25
    high_cls = df_clean[df_clean['PHONE_CLS_P75'] >= 0.25].copy()

    # 3. CLEAN UP COLUMNS FOR THE BUYER
    output_columns = {
        'DOMAIN': 'Website URL',
        'PHONE_LCP_P75': 'Mobile Load Time (ms)',
        'PHONE_CLS_P75': 'Visual Stability Score (CLS)',
        'PHONE_FID_P75': 'Interactivity Delay (ms)'
    }

    def save_list(dataframe, filename, label):
        if dataframe.empty:
            print(f"No domains found for {label}.")
            return
        
        # Check if columns exist before renaming to avoid errors
        cols_to_keep = [c for c in output_columns.keys() if c in dataframe.columns]
        out_df = dataframe[cols_to_keep].rename(columns=output_columns)
        
        # Sort by Slowest first
        if 'Mobile Load Time (ms)' in out_df.columns:
            out_df = out_df.sort_values(by='Mobile Load Time (ms)', ascending=False)
            
        out_df.to_csv(filename, index=False)
        print(f"✅ Created {filename}: {len(out_df)} leads")

    # 4. EXPORT FILES
    save_list(red_zone, 'Shopify_Leads_RED_ZONE_Critical.csv', 'Red Zone')
    save_list(yellow_zone, 'Shopify_Leads_YELLOW_ZONE_Warning.csv', 'Yellow Zone')
    save_list(high_cls, 'Shopify_Leads_HIGH_CLS_Layout_Issues.csv', 'High CLS')

    red_zone = pd.read_csv('Shopify_Leads_RED_ZONE_Critical.csv')
    yellow_zone = pd.read_csv('Shopify_Leads_YELLOW_ZONE_Warning.csv')
    high_cls = pd.read_csv('Shopify_Leads_HIGH_CLS_Layout_Issues.csv')

    def clean_and_save(df, filename):
        # Drop the empty Interactivity Delay column
        if 'Interactivity Delay (ms)' in df.columns:
            df = df.drop(columns=['Interactivity Delay (ms)'])
        
        # Save it back
        df.to_csv(filename, index=False)
        print(f"Fixed {filename}")

    clean_and_save(red_zone, 'Shopify_Leads_RED_ZONE_Critical.csv')
    clean_and_save(yellow_zone, 'Shopify_Leads_YELLOW_ZONE_Warning.csv')
    clean_and_save(high_cls, 'Shopify_Leads_HIGH_CLS_Layout_Issues.csv')

    print("\nProcessing Complete.")

if __name__ == "__main__":
    process_shopify_leads(INPUT_FILE)