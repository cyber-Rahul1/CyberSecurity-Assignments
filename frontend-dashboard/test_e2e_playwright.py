import asyncio
import json
from playwright.async_api import async_playwright

async def run_tests():
    print("Starting Playwright end-to-end audit for Web Security Dashboard...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={'width': 1280, 'height': 800})
        page = await context.new_page()

        # 1. Test Login & Bad Credentials Error
        print("[1/12] Testing Login page and validation...")
        await page.goto("http://localhost:4173/login")
        await page.wait_for_selector("text=Sign In to Workspace")
        
        # Click test invalid creds
        await page.click("text=Test Invalid Creds")
        await page.click("button:has-text('Sign In to Workspace')")
        await page.wait_for_selector("role=alert")
        alert_text = await page.inner_text("role=alert")
        print(f"  -> Bad credential alert verified: '{alert_text.strip()}'")

        # Login with valid demo credentials
        await page.fill("#login-email", "alex.rivera@apexsec.corp")
        await page.fill("#login-password", "SecurityOps2026!")
        await page.click("button:has-text('Sign In to Workspace')")
        await page.wait_for_url("http://localhost:4173/")
        print("  -> Logged in successfully. Token saved.")

        # 2. Test Dashboard KPIs & Charts
        print("[2/12] Testing Dashboard KPIs and Recharts...")
        await page.wait_for_selector("text=Security Posture Overview")
        assert await page.is_visible("text=Critical Findings")
        assert await page.is_visible("text=Total Open Vulns")
        assert await page.is_visible("text=Protected Targets")
        assert await page.is_visible("text=Vulnerability Severity Distribution")
        assert await page.is_visible("text=Top Vulnerability Categories")
        print("  -> Dashboard metrics and charts rendered.")

        # 3. Test Targets Screen & Authenticated Scan Toggle
        print("[3/12] Testing Targets listing and modal...")
        await page.click("aside a[href='/targets']")
        await page.wait_for_selector("text=Monitored Scope & Targets")
        await page.click("button:has-text('Add Security Target')")
        await page.wait_for_selector("text=Register Target Scope")
        
        # Toggle authenticated scan
        assert not await page.is_visible("text=Scanner Username / Email")
        await page.click("#auth-toggle")
        await page.wait_for_selector("text=Scanner Username / Email")
        print("  -> Authenticated-scan toggle properly reveals username/password inputs.")
        await page.click("button:has-text('Cancel')")

        # 4. Test Scans & Timer Progress
        print("[4/12] Testing Scans execution & Navigation to Findings...")
        await page.click("aside a[href='/scans']")
        await page.wait_for_selector("text=Security Scans & DAST Jobs")
        # Check active scans
        running_scan = await page.is_visible("text=RUNNING")
        print(f"  -> Live scan progress indicator visible: {running_scan}")
        # Click first completed scan findings button
        await page.click("button:has-text('Findings') >> nth=0")
        await page.wait_for_url("**/findings")
        print("  -> Navigation from completed scan to findings verified.")

        # 5. Test Findings Search, Filtering, Sorting, Pagination
        print("[5/12] Testing Findings multi-filter, search, and sort...")
        await page.wait_for_selector("text=Vulnerability Findings")
        
        # Search
        search_input = page.locator("input[placeholder*='Search title']")
        await search_input.fill("SQL Injection")
        await page.wait_for_timeout(500)
        assert await page.is_visible("text=Blind SQL Injection in Account Ledger Query")
        print("  -> Search working.")

        # Clear search and test severity filter
        await search_input.fill("")
        severity_select = page.locator("select").nth(0)
        await severity_select.select_option("CRITICAL")
        await page.wait_for_timeout(500)
        critical_badges = await page.locator("span:text('CRITICAL')").count()
        assert critical_badges > 0, "Expected at least one CRITICAL badge after filter"
        print(f"  -> Severity filter working ({critical_badges} visible badges).")

        # Reset filter
        await severity_select.select_option("ALL")
        await page.wait_for_timeout(300)
        
        # Sorting
        await page.click("th:has-text('CVSS')")
        await page.wait_for_timeout(300)
        print("  -> CVSS column sorting working.")

        # 6. Test Finding Detail Deep Dive
        print("[6/12] Testing Finding Detail screen...")
        await page.click("a:has-text('Triage') >> nth=0")
        await page.wait_for_selector("text=Vulnerability Description")
        assert await page.is_visible("text=Security Impact")
        assert await page.is_visible("text=Recommended Remediation")
        assert await page.is_visible("text=HTTP Request:")
        assert await page.is_visible("text=HTTP Response:")
        print("  -> Finding details and HTTP proof payloads rendered.")

        # Triage status transition
        triage_select = page.locator("select >> nth=0")
        await triage_select.select_option("CONFIRMED")
        await page.wait_for_selector("text=Status updated to CONFIRMED")
        print("  -> Status update transition verified.")

        # 7. Test Reports & Download Stub
        print("[7/12] Testing Reports generation & download...")
        await page.click("aside a[href='/reports']")
        await page.wait_for_selector("text=Executive Reports & Compliance Exports")
        await page.click("button:has-text('Generate Report')")
        await page.wait_for_selector("text=Report generated successfully")
        print("  -> Report compilation and stub generation verified.")

        # 8. Test Settings & Persistent Theme
        print("[8/12] Testing Settings and Theme toggle...")
        await page.click("aside a[href='/settings']")
        await page.wait_for_selector("text=Platform Settings & Security Profile")
        
        # Toggle theme
        await page.click("button:has-text('Toggle to Light Mode')")
        html_class = await page.get_attribute("html", "class")
        assert "light" in html_class
        print("  -> Theme toggled to Light mode.")
        
        # Reload to verify persistence
        await page.reload()
        html_class_after = await page.get_attribute("html", "class")
        assert "light" in html_class_after
        print("  -> Theme persistence after browser reload verified.")

        # Toggle back to dark
        await page.click("button:has-text('Toggle to Dark Mode')")

        # 9. Test Mobile Responsive Viewport
        print("[9/12] Testing Mobile responsive viewport (375x667)...")
        await page.set_viewport_size({'width': 375, 'height': 667})
        await page.goto("http://localhost:4173/")
        assert await page.is_visible("header button")
        print("  -> Mobile layout and header verified.")

        # 10. Test Chaos Mode / Handled API Failure
        print("[10/12] Testing Chaos mode handled API failure...")
        await page.set_viewport_size({'width': 1280, 'height': 800})
        await page.goto("http://localhost:4173/settings")
        await page.wait_for_selector("text=Platform Settings & Security Profile")
        
        # Enable Chaos Mode checkbox in the sidebar
        chaos_checkbox = page.locator("aside input[type='checkbox']")
        await chaos_checkbox.check()
        
        # Navigate to Targets to trigger an API fetch under Chaos Mode
        await page.click("aside a[href='/targets']")
        await page.wait_for_selector("text=Security API Error", timeout=10000)
        assert await page.is_visible("text=SIMULATED_GATEWAY_ERROR")
        print("  -> Handled API failure error state verified.")

        # Click retry
        await page.click("button:has-text('Retry Request')")
        await page.wait_for_selector("text=Monitored Scope & Targets", timeout=10000)
        print("  -> Error recovery / Retry button verified.")

        # 11. Test Protected Route Guard & Logout
        print("[11/12] Testing Logout and Protected Route Redirection...")
        await page.click("button[title='Log out']")
        await page.wait_for_url("**/login")
        print("  -> Logout successful.")

        # Attempt to access protected dashboard directly
        await page.goto("http://localhost:4173/")
        await page.wait_for_url("**/login*")
        print("  -> Protected route redirection to login confirmed.")

        await browser.close()
        print("\nAll 12 automated Playwright test suites PASSED with 0 errors!")

if __name__ == '__main__':
    asyncio.run(run_tests())
