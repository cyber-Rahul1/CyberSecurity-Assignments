# OWASP Juice Shop Local Lab Setup (Node.js)

## 1. Environment
- **OS:** Windows 11
- **Node.js:** `v24.15.0`
- **npm:** `11.12.1`
- **Git:** `2.53.0.windows.2`
- **Repository:** `https://github.com/juice-shop/juice-shop` (`juice-shop@20.4.0-SNAPSHOT`)
- **Local Path:** `ai-agent/labs/juice-shop/`

## 2. Installation & Startup
```powershell
git clone https://github.com/juice-shop/juice-shop.git --depth 1 ai-agent/labs/juice-shop
cd ai-agent/labs/juice-shop
npm install
npm start
```
Shutdown: Stop the background `node build/app` process.

## 3. Local Endpoint & Isolation
- **Local URL:** `http://127.0.0.1:3000`
- **API Endpoint:** `GET http://127.0.0.1:3000/api/Challenges`
- **Isolation Note:** By default, `npm start` binds to `0.0.0.0:3000` (`[::]:3000`). On a shared network, ensure Windows Defender Firewall blocks inbound port 3000 from external hosts, or configure a reverse proxy / firewall rule to restrict access to `127.0.0.1`.

## 4. Verification & Test Results
- **Smoke Test:** `python ai-agent/agent/run_agent.py --smoke-test`
- **Unit & Integration Tests:** `python -m unittest discover -s ai-agent/agent/tests -v` (**31/31 passed**).

## 5. Webhook-Enabled Startup Procedure (Loopback Only)
1. Start the isolated webhook receiver (`agent/verification/juice_shop_webhook_receiver.py`) on `127.0.0.1:<port>/<secret_path>`.
2. In PowerShell, set `CTF_KEY` (generated via `ground_truth_bootstrap.generate_ctf_key()`, never printed) and `SOLUTIONS_WEBHOOK`:
```powershell
$env:CTF_KEY = "<redacted-random-hex>"
$env:SOLUTIONS_WEBHOOK = "http://127.0.0.1:<port>/<secret_path>"
cd ai-agent/labs/juice-shop
npm start
```
*(Preserves the existing SQLite database and challenge state.)*
