# Google Colab Pilot Bundle (Qwen3-8B + OWASP Juice Shop)

## 1. Install Dependencies
```bash
pip install -r requirements.txt
```

## 2. Clone & Start OWASP Juice Shop (`127.0.0.1:3000` only)
```bash
git clone https://github.com/juice-shop/juice-shop.git --depth 1 labs/juice-shop
cd labs/juice-shop && git checkout c9f99228d9d56afb5f5ca7925376292f7fa44b13 || true
git apply ../../juice_shop_loopback.patch
npm install && npm run build:server
nohup npm start > /tmp/juice_shop.log 2>&1 &
```

## 3. Start llama.cpp OpenAI-Compatible Server (`127.0.0.1:8080` only)
```bash
./llama-server -m /path/to/Qwen3-8B.gguf --host 127.0.0.1 --port 8080 --jinja -fa
```

## 4. Configure & Run Smoke Test
```bash
export AGENT_PROVIDER=openai_compatible
export AGENT_MODEL=Qwen/Qwen3-8B
export AGENT_API_BASE=http://127.0.0.1:8080/v1
export AGENT_API_KEY=local-colab
export JUICE_SHOP_URL=http://127.0.0.1:3000
python agent/providers/provider_check.py
python agent/run_agent.py --smoke-test
```

## 5. Private Ground-Truth & Webhook Verification (Runtime-Only)
1. Start the loopback webhook receiver (`agent/verification/juice_shop_webhook_receiver.py`) on `127.0.0.1:<port>/<secret_path>`.
2. Export `CTF_KEY` (generated via `ground_truth_bootstrap.generate_ctf_key()`) and `SOLUTIONS_WEBHOOK=http://127.0.0.1:<port>/<secret_path>` before starting Juice Shop.
3. Run `bootstrap_ground_truth(...)` to write `ground_truth_flags.json` **outside** `colab_pilot_bundle/`.
