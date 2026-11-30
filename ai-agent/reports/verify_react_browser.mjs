import puppeteer from 'puppeteer';
import * as path from 'path';

async function runBrowserTest() {
  console.log("Connecting/launching Puppeteer...");
  const browser = await puppeteer.launch({
    headless: "new",
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--window-size=1440,900']
  });

  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900 });

  page.on('console', msg => console.log('PAGE LOG:', msg.text()));
  page.on('pageerror', err => console.log('PAGE ERROR:', err.toString()));

  console.log("Navigating to http://127.0.0.1:5173/agent...");
  await page.goto('http://127.0.0.1:5173/agent', { waitUntil: 'networkidle2', timeout: 30000 });

  console.log("Waiting for Agent Console input...");
  const inputSelector = 'input[type="text"]';
  await page.waitForSelector(inputSelector);

  // Test A: Check errorHandlingChallenge status
  const promptA = "Check the current status of the errorHandlingChallenge in our authorized local OWASP Juice Shop lab. Use the registered tools and report the actual result.";
  console.log("Submitting Test A prompt:", promptA);

  await page.type(inputSelector, promptA);
  await page.keyboard.press('Enter');

  console.log("Waiting for response and tool execution timeline...");
  // Wait up to 60s for tool timeline and response
  await page.waitForFunction(() => {
    return document.body.innerText.includes('ReAct Tool Execution Timeline') ||
           document.body.innerText.includes('get_juice_shop_challenge_status') ||
           document.body.innerText.includes('Error communicating with model');
  }, { timeout: 60000 });

  // Additional wait for final text synthesis
  await page.waitForTimeout ? page.waitForTimeout(5000) : new Promise(r => setTimeout(r, 5000));

  const screenshotA = path.resolve('ai-agent/reports/test_a_tool_timeline.png');
  await page.screenshot({ path: screenshotA, fullPage: true });
  console.log("Captured Test A screenshot at:", screenshotA);

  // Test B: GET request to /rest/products/search?q=
  const promptB = "Use the registered HTTP tool to issue a GET request to /rest/products/search?q=1 in our authorized local Juice Shop.";
  console.log("Submitting Test B prompt:", promptB);

  await page.type(inputSelector, promptB);
  await page.keyboard.press('Enter');

  console.log("Waiting for Test B response and tool execution timeline...");
  await page.waitForFunction(() => {
    const text = document.body.innerText;
    return text.includes('http_request_juice_shop') ||
           text.includes('Error communicating with model');
  }, { timeout: 60000 });

  await new Promise(r => setTimeout(r, 5000));

  const screenshotB = path.resolve('ai-agent/reports/test_b_tool_timeline.png');
  await page.screenshot({ path: screenshotB, fullPage: true });
  console.log("Captured Test B screenshot at:", screenshotB);

  await browser.close();
  console.log("Browser test complete!");
}

runBrowserTest().catch(err => {
  console.error("Test failed:", err);
  process.exit(1);
});
