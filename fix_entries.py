import time
from playwright.sync_api import sync_playwright

def human_sleep(min_sec=1.5, max_sec=2.5):
    time.sleep(min_sec)

def clean_messy_text(text):
    """Intelligently finds overlapping/case-insensitive duplicates and extracts the correct half."""
    if len(text) < 10: 
        return text
    
    text_lower = text.lower()
    # Take the first 8 characters to search for a repeat (e.g., "senior a")
    search_chunk = text_lower[:8] 
    
    # Find where this chunk appears again further down the string
    second_idx = text_lower.find(search_chunk, 8) 
    
    if second_idx != -1:
        # The bot typed its text AFTER the website auto-filled, 
        # so the correct, complete string is the second half.
        fixed = text[second_idx:]
        
        # Clean up any trailing commas or spaces that might have gotten caught
        fixed = fixed.strip(", ")
        
        # Minor manual fix for known trailing errors from your log
        if fixed.endswith("Managerr"):
            fixed = fixed.replace("Managerr", "Manager")
        if fixed.endswith("Managerer"):
            fixed = fixed.replace("Managerer", "Manager")
            
        return fixed
        
    return text

def fix_duplicated_entries():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=50)
        context = browser.new_context()
        page = context.new_page()

        print("Opening Arbetsförmedlingen...")
        page.goto("https://arbetsformedlingen.se/for-arbetssokande/mina-sidor/aktivitetsrapportera/lagg-till-aktivitet")

        print("\n" + "="*50)
        print("⏸️  ACTION REQUIRED ⏸️")
        print("1. Log in with BankID.")
        print("2. Scroll down so you can see 'Sparade aktiviteter'.")
        print("3. Press ENTER in this terminal.")
        print("="*50)
        input("Press ENTER when ready...")

        print("\n[SYSTEM] Waiting for the saved activities list to load...")
        page.locator('button:has-text("Ändra")').first.wait_for(state="visible", timeout=30000)
        total_items = page.locator('button:has-text("Ändra")').count()
        print(f"[SYSTEM] Successfully found {total_items} activities to check. No page reloads will be used.")

        for i in range(total_items):
            print(f"\n--- Checking Item {i+1} of {total_items} ---")
            
            try:
                # Click Ändra
                btn = page.locator('button:has-text("Ändra")').nth(i)
                activity_label = btn.get_attribute("aria-label") or "Unknown Activity"
                print(f"[ACTION] Opening: {activity_label}")
                btn.click()
                
                # Wait specifically for the Avbryt button inside the form container
                cancel_btn = page.locator('.form-button-container button:has-text("Avbryt")')
                cancel_btn.wait_for(state="visible", timeout=10000)
                human_sleep(1)
                
                custom_role_input = page.locator("digi-form-input").filter(has_text="Skriv yrkesrollen").locator("input")
                
                if custom_role_input.is_visible():
                    current_text = custom_role_input.input_value()
                    fixed_text = clean_messy_text(current_text)
                    
                    if current_text != fixed_text:
                        print(f"⚠️ [DETECTED] Messy text: '{current_text}'")
                        print(f"   [FIXING TO] -> '{fixed_text}'")
                        
                        custom_role_input.click()
                        page.keyboard.press("Control+A")
                        page.keyboard.press("Backspace")
                        human_sleep(0.5)
                        custom_role_input.press_sequentially(fixed_text, delay=50)
                        
                        print("[ACTION] Clicking 'Spara'...")
                        save_btn = page.locator('.form-button-container button:has-text("Spara")')
                        save_btn.click()
                        
                        # Wait for form to close
                        cancel_btn.wait_for(state="hidden", timeout=10000)
                        print("✅ [SUCCESS] Item fixed and saved.")
                        human_sleep(2)
                        continue
                    else:
                        print("[DATA] Text is clean. No fix needed.")
                else:
                    print("[DATA] Standard role detected. No fix needed.")
                
                print("[ACTION] Clicking 'Avbryt' (Cancel)...")
                cancel_btn.click()
                cancel_btn.wait_for(state="hidden", timeout=10000)
                print("[SYSTEM] Closed. Moving to next.")
                human_sleep(1)

            except Exception as e:
                print(f"❌ [ERROR] Failed while processing item {i+1}: {e}")
                print("[SYSTEM] Attempting to close modal and continue without page reload...")
                try:
                    page.locator('.form-button-container button:has-text("Avbryt")').click()
                except:
                    pass
                human_sleep(2)

        print("\n🎉 ALL ENTRIES CHECKED AND FIXED!")
        human_sleep(2)
        browser.close()

if __name__ == "__main__":
    fix_duplicated_entries()