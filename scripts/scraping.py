from playwright.sync_api import sync_playwright
import pandas as pd
import sys
import time
from io import StringIO 
import re 
import random
import os

# --- Configuration ---
#
ZIP_FILE = r'../data/raw/Updated Zip Codes.csv'
MAX_ZIPS_TO_RUN = 200 # Run only the first 5 ZIP codes for testing
OUTPUT_FILENAME = '../data/raw/BWB_Water_Data_Consolidated.xlsx'
# ---------------------

def scrape_data(plz):
    """Scrapes data for a single PLZ, returning two clean DataFrames."""
    table1_html = ""
    table2_html = ""
    
    with sync_playwright() as p:
        # Use headless=True for faster, scalable scraping 
        # You can revert to headless=False if debugging network issues
        browser = p.chromium.launch(headless=True) 
        page = browser.new_page()

        try:
            print(f"-> Navigating to website...")
            page.goto("https://www.bwb.de/de/analysedaten-nach-postleitzahlen.php", timeout=90000)

            # HANDLE COOKIE DIALOG (Robust click)
            cookie_button_selector = "#CybotCookiebotDialogBodyButtonAccept"
            try:
                page.click(cookie_button_selector, timeout=5000)
            except Exception:
                pass
            
            # FILL INPUT FIELD 
            time.sleep(1) # Pause to let page settle
            plz_input_selector = "input[name='PLZ']"
            
            # Use aggressive JavaScript to set value
            page.evaluate(
                """(args) => {document.querySelector(args.selector).value = args.value;}""", 
                {'selector': plz_input_selector, 'value': plz}
            )
            # Trigger change event
            page.evaluate(
                """(args) => {document.querySelector(args.selector).dispatchEvent(new Event('change'));}""",
                {'selector': plz_input_selector}
            )
            
            # CLICK SEARCH BUTTON
            search_button_selector = "input[name='send']"
            page.evaluate("""(selector) => {document.querySelector(selector).click();}""", search_button_selector)
            
            # WAIT FOR RESULTS AND EXTRACT HTML
            page.wait_for_selector("table.h2owerte", timeout=30000)
            table1_html = page.locator("table.h2owerte").evaluate("el => el.outerHTML")

            page.wait_for_selector("table.h2oAna", timeout=30000)
            table2_html = page.locator("table.h2oAna").evaluate("el => el.outerHTML")
            
            print(f"-> Successfully extracted HTML.")

        except Exception as e:
            print(f"-> ERROR: Scraping failed for PLZ {plz}: {e}", file=sys.stderr)
            return None, None
        finally:
            browser.close()

    # --- PARSING AND CLEANING ---
    if not table1_html or not table2_html:
        return None, None
    
    try:
        # DF1: Standard parsing (Header=0 ensures column alignment, decimal=',' ensures number format)
        df1 = pd.read_html(StringIO(table1_html), decimal=',', header=0)[0]
        df1['PLZ'] = plz
        df1['Table_Source'] = 'h2owerte'
        
        # DF2: Brute-force cleanup for the tricky second table
        cleaned_html = table2_html.encode('iso-8859-1').decode('iso-8859-1')
        # Regex replacement: find digits, comma, digits (e.g., 11,9) and replace with period (11.9)
        cleaned_html = re.sub(r'(\d+),(\d+)', r'\1.\2', cleaned_html)

        # Parse the cleaned HTML (no need for decimal=',' anymore)
        df2 = pd.read_html(StringIO(cleaned_html), header=0)[0] 
        df2['PLZ'] = plz
        df2['Table_Source'] = 'h2oAna'
        
        print(f"-> Dataframes successfully parsed and cleaned.")
        return df1, df2
        
    except Exception as e:
        print(f"-> ERROR: Parsing failed for PLZ {plz}: {e}", file=sys.stderr)
        return None, None

# =========================================================================
##  Main Execution Loop
# =========================================================================

def main():
    # 1. READ ZIP CODES
    try:
        
        zip_df = pd.read_csv(ZIP_FILE, encoding='cp1252', sep=';')
        
        # Extract the 'zipcode' column and convert to string list
        all_zip_codes = zip_df['zipcode'].astype(str).tolist()
        
        # 2. SELECT ONLY THE FIRST MAX_ZIPS_TO_RUN for testing
        zip_codes_to_run = all_zip_codes[:MAX_ZIPS_TO_RUN]
        
    except FileNotFoundError:
        print(f"\nFATAL ERROR: ZIP file '{ZIP_FILE}' not found.")
        sys.exit(1)
    except KeyError:
        print(f"\nFATAL ERROR: Could not find 'zipcode' column in '{ZIP_FILE}'.")
        print("Please ensure the CSV file has a column named 'zipcode'.")
        sys.exit(1)
    except Exception as e:
        print(f"\nAn error occurred while reading the ZIP file: {e}")
        sys.exit(1)

    print(f"\nFound {len(all_zip_codes)} total ZIP codes.")
    print(f"Running test for the first {MAX_ZIPS_TO_RUN} ZIP codes: {zip_codes_to_run}")

    # 3. Initialize master lists
    all_h2owerte_data = []
    all_h2oAna_data = []
    total_zips_scraped = 0

    # 4. Iterate and scrape
    for i, plz in enumerate(zip_codes_to_run):
        print(f"\n--- Processing {i+1}/{MAX_ZIPS_TO_RUN}: PLZ {plz} ---")
        
        df1_result, df2_result = scrape_data(plz)
        
        if df1_result is not None and df2_result is not None:
            all_h2owerte_data.append(df1_result)
            all_h2oAna_data.append(df2_result)
            total_zips_scraped += 1
        
        # 5. Add a randomized delay (Throttling)
        delay = random.uniform(5, 10)
        print(f"-> Waiting {delay:.2f} seconds before next request...")
        time.sleep(delay)

    # 6. Final Data Consolidation and Saving
    if all_h2owerte_data:
        master_df1 = pd.concat(all_h2owerte_data, ignore_index=True)
        master_df2 = pd.concat(all_h2oAna_data, ignore_index=True)

        # Save to a single Excel file with two sheets
        with pd.ExcelWriter(OUTPUT_FILENAME, engine='xlsxwriter') as writer:
            master_df1.to_excel(writer, sheet_name='H2O_Werte_Data', index=False)
            master_df2.to_excel(writer, sheet_name='H2O_Ana_Data', index=False)

        print("\n" + "="*70)
        print(f"SUCCESSFULLY PROCESSED {total_zips_scraped} ZIP CODES.")
        print(f"Data saved to a single file: {OUTPUT_FILENAME}")
        print("Sheets: H2O_Werte_Data and H2O_Ana_Data")
        print("="*70)

    else:
        print("\nNo data was successfully scraped. Please review the errors above.")


if __name__ == '__main__':
    main()