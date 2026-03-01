# ==============================================================================
# Script Name: Arbetsförmedlingen Activity Automator
# Owner/Author: Ramesh / Winniio AB
# Description: Automates monthly job reporting with a smart pre-check filter.
# ==============================================================================

import csv
import time
from playwright.sync_api import sync_playwright

def human_sleep(min_sec=1.0, max_sec=2.0):
    time.sleep(min_sec)

def clamp_to_feb_2026(date_str):
    if not date_str or date_str < "2026-02-01": return "2026-02-01"
    if date_str > "2026-02-28": return "2026-02-28"
    return date_str

def automate_activity_report():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=50)
        context = browser.new_context()
        page = context.new_page()

        print("Opening Arbetsförmedlingen...")
        page.goto("https://arbetsformedlingen.se/for-arbetssokande/mina-sidor/aktivitetsrapportera/lagg-till-aktivitet")

        print("\n" + "="*50)
        print("⏸️  ACTION REQUIRED ⏸️")
        print("Log in with BankID, ensure the page is loaded, and press ENTER.")
        print("="*50)
        input("Press ENTER when ready...")

        print("\n[Step 0] Verifying page load and fetching existing entries...")
        try:
            page.locator("#soktjobb-soktTjanst-search").wait_for(state="visible", timeout=60000)
        except:
            print("❌ Timeout: Could not find the form.")
            browser.close()
            return

        # ==========================================
        # STEP 0: PRE-CHECK & FILTERING
        # ==========================================
        existing_combos = set()
        try:
            # Give the portal a moment to load the "Sparade aktiviteter" list
            page.locator(".fb-row.semi-bold").first.wait_for(state="visible", timeout=5000)
            saved_items = page.locator(".fb-row.semi-bold").all_inner_texts()
            
            for item in saved_items:
                # Save the exact text in lowercase to our temporary memory set
                existing_combos.add(item.lower().strip())
                
            print(f"[SYSTEM] Found {len(existing_combos)} existing activities in your portal.")
        except Exception:
            print("[SYSTEM] No existing activities found. Assuming a clean slate.")

        jobs_to_add = []
        print("\n[SYSTEM] Comparing jobs.csv against portal memory...")
        
        with open('jobs.csv', mode='r', encoding='utf-8-sig') as file:
            reader = csv.DictReader(file)
            for row in reader:
                job_role = row['Profession'].strip()
                employer = row['Employer'].strip()
                
                # Check if this role & employer exist together in any of the saved strings
                is_duplicate = False
                for existing in existing_combos:
                    if job_role.lower() in existing and employer.lower() in existing:
                        is_duplicate = True
                        break
                
                if is_duplicate:
                    print(f"  ⏩ [FILTERED] Skipping '{job_role}' at '{employer}'")
                else:
                    jobs_to_add.append(row)

        if not jobs_to_add:
            print("\n🎉 [SYSTEM] All jobs from the CSV are already added! Nothing left to do.")
            human_sleep(2)
            browser.close()
            return

        print(f"\n[SYSTEM] Proceeding to add {len(jobs_to_add)} NEW entries...\n")

        # ==========================================
        # EXECUTION LOOP (Only runs on new items)
        # ==========================================
        extent_map = {"Heltid": "HELTID", "Deltid": "DELTID", "Timmar vid behov": "NAGRA_TIMMAR", "Full time": "HELTID"}
        location_map = {"Sverige": "SVERIGE", "Obestämd ort": "Obestämd ort", "Utomlands": "Utomlands", "Sweden": "SVERIGE"}

        for row in jobs_to_add:
            job_role = row['Profession'].strip()
            employer = row['Employer'].strip()
            test_date = clamp_to_feb_2026(row['Date Applied'].strip())
            city = row['Postal City'].strip() if row['Postal City'].strip() else "Göteborg"

            print(f"--- Adding: {job_role} at {employer} ---")
            
            try:
                # 1. Yrkesroll
                page.locator("#soktjobb-soktTjanst-search").click()
                page.locator("#soktjobb-soktTjanst-search").press_sequentially(job_role, delay=50)
                human_sleep(1.5) 
                
                not_found_btn = page.locator('button:has-text("Hittar inte yrkesrollen")')
                
                if not_found_btn.is_visible():
                    not_found_btn.click()
                    human_sleep(1.5)
                    
                    custom_role_input = page.locator("digi-form-input").filter(has_text="Skriv yrkesrollen").locator("input")
                    custom_role_input.click()
                    
                    # Highlight and clear any auto-filled messy text
                    page.keyboard.press("Control+A")
                    page.keyboard.press("Backspace")
                    human_sleep(0.5)
                    
                    custom_role_input.press_sequentially(job_role, delay=50)
                else:
                    page.keyboard.press("ArrowDown")
                    human_sleep(0.5)
                    page.keyboard.press("Enter")

                # 2. Arbetsgivaren
                page.locator("#soktjobb-arbetsgivare").click()
                page.locator("#soktjobb-arbetsgivare").press_sequentially(employer, delay=50)
                human_sleep(1)

                # 3. Omfattning
                extent_val = extent_map.get(row['Extent'], "HELTID")
                page.locator(f'input[name="soktjobb-omfattning"][value="{extent_val}"]').evaluate("node => node.click()")
                
                # 4. Plats
                loc_val = location_map.get(row['Location Category'], "SVERIGE")
                page.locator(f'input[name="soktjobb"][value="{loc_val}"]').evaluate("node => node.click()")
                human_sleep(1)
                
                if loc_val == "SVERIGE" and city:
                    city_input = page.get_by_placeholder("Sök ort", exact=False)
                    if city_input.count() == 0:
                        city_input = page.get_by_label("Sök och välj ort", exact=False)
                    city_input.first.click()
                    city_input.first.press_sequentially(city, delay=50)
                    human_sleep(1.5) 
                    page.keyboard.press("ArrowDown")
                    human_sleep(0.5)
                    page.keyboard.press("Enter")

                # 5. Annons
                ad_val = "soktjobb" if row['Ad'].lower() in ['ja', 'yes'] else "intresseanmalan"
                page.locator(f'input[name="typ"][value="{ad_val}"]').evaluate("node => node.click()")

                # 6. Datum
                page.locator("#soktjobb-aktivitetsdatum").click()
                page.locator("#soktjobb-aktivitetsdatum").fill(test_date)
                human_sleep(1)

                # 7. Spara
                save_btn = page.locator('.form-button-container button:has-text("Spara")')
                if save_btn.count() == 0:
                    save_btn = page.locator('button[type="submit"]:has-text("Spara")')
                save_btn.click()

                # 8. Confirm Addition
                print(f"Waiting for save to process...")
                # The form goes blank after a save. Waiting for the search box to reappear is the safest confirmation.
                page.locator("#soktjobb-soktTjanst-search").wait_for(state="visible", timeout=15000)
                print(f"✅ SUCCESS: {job_role} logged!\n")
                human_sleep(2) 

            except Exception as e:
                print(f"❌ Error processing {job_role}: {e}")
                # Failsafe: if the bot gets stuck, cancel out so it can safely move to the next item
                try:
                    page.locator('.form-button-container button:has-text("Avbryt")').click()
                except:
                    pass
                human_sleep(2)
                continue

        print("🎉 ALL NEW JOBS ADDED SUCCESSFULLY!")
        human_sleep(3)
        browser.close()

if __name__ == "__main__":
    automate_activity_report()