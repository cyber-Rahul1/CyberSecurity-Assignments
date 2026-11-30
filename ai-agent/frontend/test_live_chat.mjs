import puppeteer from 'puppeteer';

const PROMPTS = [
  'Hi',
  'Explain SQL injection.',
  'What is AS-REP roasting?'
];

async function testLiveAgentChat() {
  console.log('Starting Live Browser Chat Generation Acceptance Test...');
  
  const browser = await puppeteer.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox']
  });

  const page = await browser.newPage();
  await page.setViewport({ width: 1280, height: 800 });

  const consoleLogs = [];
  const networkErrors = [];

  page.on('console', (msg) => {
    consoleLogs.push(`[${msg.type()}] ${msg.text()}`);
  });

  page.on('requestfailed', (req) => {
    networkErrors.push(`${req.method()} ${req.url()} - ${req.failure()?.errorText}`);
  });

  try {
    console.log('\nNavigating to Agent Console (http://127.0.0.1:5173/agent)...');
    await page.goto('http://127.0.0.1:5173/agent', { waitUntil: 'networkidle0', timeout: 15000 });

    for (let i = 0; i < PROMPTS.length; i++) {
      const prompt = PROMPTS[i];
      console.log(`\n======================================================`);
      console.log(`[TEST ${i + 1}/${PROMPTS.length}] Submitting Prompt: "${prompt}"`);
      console.log(`======================================================`);

      // Clear previous conversation first if not first prompt
      if (i > 0) {
        const clearBtn = await page.$('button::-p-text(Clear)');
        if (clearBtn) {
          await clearBtn.click();
          await new Promise((r) => setTimeout(r, 500));
        }
      }

      // Find input
      const input = await page.$('input[placeholder*="Type a cybersecurity query"]');
      if (!input) {
        throw new Error('Input field not found in Agent Console.');
      }

      await input.click({ clickCount: 3 });
      await input.type(prompt);

      // Submit
      const submitBtn = await page.$('button[type="submit"]');
      if (!submitBtn) {
        throw new Error('Submit button not found.');
      }

      console.log('Clicked Send button. Monitoring generation indicator and live response...');
      const t0 = Date.now();
      await submitBtn.click();

      // Verify generating indicator appears
      await page.waitForSelector('span::-p-text(Generating response with fine-tuned adapter...)', {
        timeout: 5000
      });
      console.log('✓ Verified: Generating indicator appeared.');

      // Wait for generating indicator to disappear (allow up to 90 seconds per prompt)
      await page.waitForFunction(
        () => !document.body.innerText.includes('Generating response with fine-tuned adapter...'),
        { timeout: 90000 }
      );
      const elapsedSec = ((Date.now() - t0) / 1000).toFixed(2);
      console.log(`✓ Verified: Generating indicator disappeared in ${elapsedSec}s.`);

      // Capture rendered assistant response
      const pageText = await page.evaluate(() => document.body.innerText);
      
      // Check for error text
      if (pageText.includes('Error communicating with model:')) {
        throw new Error('UI showed error communicating with model: ' + pageText);
      }

      // Check assistant message
      const messages = await page.evaluate(() => {
        const els = Array.from(document.querySelectorAll('.whitespace-pre-wrap'));
        return els.map(e => e.innerText);
      });
      console.log(`Total messages in DOM: ${messages.length}`);
      const latestAssistantMsg = messages[messages.length - 1];
      console.log(`Assistant Response:\n${latestAssistantMsg.slice(0, 300)}...\n`);

      if (!latestAssistantMsg || latestAssistantMsg.trim().length === 0) {
        throw new Error('Assistant response was empty!');
      }

      // Check Execution Metadata in right drawer
      const metadata = await page.evaluate(() => {
        const text = document.body.innerText;
        const intentMatch = text.match(/Detected Intent:\s*([^\n]+)/);
        const latencyMatch = text.match(/Inference Latency:\s*([^\n]+)/);
        const retrievalMatch = text.match(/Retrieval Latency:\s*([^\n]+)/);
        return {
          intent: intentMatch ? intentMatch[1].trim() : null,
          latency: latencyMatch ? latencyMatch[1].trim() : null,
          retrieval: retrievalMatch ? retrievalMatch[1].trim() : null,
        };
      });

      console.log('Live Execution Metadata extracted from DOM:');
      console.log(`  - Detected Intent: ${metadata.intent}`);
      console.log(`  - Inference Latency: ${metadata.latency}`);
      console.log(`  - Retrieval Latency: ${metadata.retrieval}`);

      if (!metadata.latency || metadata.latency === '-') {
        throw new Error('Inference latency was not populated in execution metadata!');
      }

      console.log(`✓ [TEST ${i + 1}] PASSED: "${prompt}" successfully rendered in browser!`);
    }

    console.log('\n======================================================');
    console.log('ALL 3 PROMPTS VISIBLY RENDERED IN LIVE BROWSER TEST!');
    console.log('======================================================\n');

  } catch (err) {
    console.error('\n❌ Browser Test Failed:', err);
    process.exitCode = 1;
  } finally {
    if (consoleLogs.length > 0) {
      console.log('\nBrowser Console Logs:');
      consoleLogs.slice(-10).forEach(l => console.log('  ' + l));
    }
    if (networkErrors.length > 0) {
      console.log('\nNetwork Failures:');
      networkErrors.forEach(n => console.log('  ' + n));
    }
    await browser.close();
  }
}

testLiveAgentChat();
