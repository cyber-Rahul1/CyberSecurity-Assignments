# APEXSHIELD — Web Security Scanning Dashboard (SecOps v2.4)

An enterprise-grade, high-fidelity Web Security Scanning & Vulnerability Management Dashboard built with **React 18**, **TypeScript**, **Tailwind CSS v4**, **Vite**, **React Router v6**, and **Recharts**.

Designed specifically for security analysts, penetration testers, and SecOps leads to monitor authorized perimeter assets, launch dynamic application security testing (DAST) scans, triage vulnerability findings, inspect HTTP request/response evidence with proof-of-concept payloads, and generate audit-ready compliance reports.

---

## Technical Stack & Architecture

- **Core Framework**: React 18 with TypeScript 5 (`react-ts`)
- **Build System & Dev Server**: Vite with fast HMR
- **Styling & Design System**: Tailwind CSS v4 (`@tailwindcss/vite`) with custom cybersecurity SaaS styling (rich dark theme `#070b14` / `#0d1424`, high-contrast severity tiers, responsive desktop sidebar & mobile drawer)
- **Routing & Navigation**: React Router v6 with authenticated route guards (`<ProtectedRoute>`)
- **Data Visualization**: Recharts (interactive Severity Pie Chart with CVSS color mapping, Category Frequency Bar Chart)
- **Iconography**: Lucide React
- **Mock API Service**: Session-persisted, latency-simulated service layer (`src/services/api.ts`) supporting 300–800ms delays and interactive chaos/failure simulation

---

## Implemented Screens & Features

### 1. Login Screen (`/login`)
- Authenticated login interface with email and passkey validation.
- Remembers user session in `localStorage`.
- Protected route redirection with post-login return paths.
- Default demo credentials: `alex.rivera@apexsec.corp` / `SecurityOps2026!`.

### 2. Security Dashboard (`/`)
- **KPI Telemetry Cards**: Critical findings, total vulnerabilities, active scanned perimeter targets, running crawler jobs.
- **Vulnerability Severity Distribution**: Interactive donut pie chart colored by CVSS severity (Critical `#ef4444`, High `#f97316`, Medium `#f59e0b`, Low `#3b82f6`, Info `#64748b`).
- **OWASP Category Frequency Chart**: Bar chart highlighting top vulnerability types across active assets.
- **Recent Scans Table**: Live execution status, animated progress bars, and detected findings counts.

### 3. Targets Management (`/targets`)
- Full CRUD interface for monitored assets.
- Support for Web Apps, API Gateways, and Microservices across Production, Staging, and Development environments.
- Criticality tiers (Tier 1 Critical to Tier 4 Low).
- Form validation for target names and valid HTTP/HTTPS URLs.
- 7 pre-configured realistic financial/banking targets.

### 4. Scans & DAST Crawler (`/scans`)
- Scan history table with scan profiles (Comprehensive Full, OWASP Top 10, API Fuzzing, Surface Discovery).
- Real-time animated progress ticker for active scans (advancing progress every 2s).
- New scan launcher modal with target selection and scan profile configuration.
- 11 pre-seeded scans across multiple states: `RUNNING`, `COMPLETED`, `QUEUED`, `FAILED`, and `STOPPED`.

### 5. Vulnerability Findings (`/findings`)
- Comprehensive table listing 45 realistic vulnerabilities (SQL injection, SSRF, BOLA/IDOR, Stored XSS, SAML signature exclusion, path traversal, XXE, CORS misconfiguration, etc.).
- Multi-vector search across vulnerability title, CWE identifier, URL path, and target name.
- Combined filter controls: Severity, Triage Status, and Category.
- Multi-field sorting by CVSS score, discovery date, and vulnerability title.
- Client-side pagination with dynamic page size and summary metrics.

### 6. Finding Detail Deep Dive (`/findings/:id`)
- Severity, CWE, CVSS score, and category badges.
- Affected HTTP method and path display.
- Detailed technical description and business security impact.
- Contextual remediation guidelines.
- **Proof-of-Concept & Exploitation Evidence**: Formatted HTTP Request, HTTP Response, and raw PoC signature payloads.
- **Triage Status Selector**: Update status between `Open`, `Confirmed Bug`, `Remediation In Progress`, `Resolved & Verified`, and `False Positive` with immediate session persistence.

### 7. Reports & Platform Settings (`/reports` & `/settings`)
- **Compliance Reports**: Executive summary PDF generation, CSV spreadsheet exports, and JSON SIEM ingestion feeds.
- **Download Stub**: Instant client-side generation and download of signed compliance report artifacts.
- **Settings**: Analyst profile overview, API access key management with reveal/hide toggle, and theme controls.
- **Persistent Light / Dark Theme**: Global theme provider toggle saved to browser storage.
- **Chaos Mode / Handled API Failure**: Interactive sidebar toggle that triggers an intentional `503 Service Unavailable` API failure on the next request, demonstrating robust error boundary and retry mechanisms.

---

## Seed Data Quality

The project exceeds all baseline assignment dataset quotas:
- **7 Targets** (exceeds requirement of 6):
  1. Apex Core Banking API (`https://api.apexbank-internal.net`)
  2. Customer Portal Web App (`https://portal.apexbank.com`)
  3. Merchant Checkout Service (`https://pay-gateway.apexpay.io`)
  4. Partner Integration Sandbox (`https://staging-partner.apexbank.net`)
  5. Internal Employee SSO Portal (`https://auth-corp.apexinternal.local`)
  6. Mobile BFF Service v3 (`https://bff-mobile-dev.apexinternal.net`)
  7. Vault Key Management Broker (`https://kms-internal.apexcloud.corp`)
- **11 Scans** (exceeds requirement of 10): Active, completed, queued, and stopped executions.
- **45 Realistic Vulnerabilities** (exceeds requirement of 40): Covering injection, broken auth, SSRF, XSS, cryptographic failures, and security misconfigurations.

---

## Local Setup & Development Instructions

### Prerequisites
- Node.js (v18.0.0 or higher, tested on Node v24.15.0)
- npm (v9.0.0 or higher)

### Installation

```bash
# Navigate to the frontend-dashboard directory
cd frontend-dashboard

# Install dependencies
npm install

# Start development server
npm run dev
```

The application will be accessible at `http://localhost:5173`.

### Production Build & Verification

```bash
# Compile TypeScript and generate production Vite bundle
npm run build

# Preview production build locally
npm run preview
```

---

## Vercel Deployment Instructions

1. Push the repository to GitHub.
2. In the [Vercel Dashboard](https://vercel.com/new), select **Import Project** and point to your repository.
3. Configure **Root Directory**: `frontend-dashboard`.
4. Build settings will auto-detect Vite:
   - **Framework Preset**: Vite
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
   - **Install Command**: `npm install`
5. Click **Deploy**.
