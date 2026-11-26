# Web Security Scanning Dashboard

## Purpose

Build a frontend dashboard for security analysts to manage authorized web application and API targets, launch simulated scans, monitor scan status, review vulnerability findings, and generate reports.

This assignment is a frontend-only implementation. Scanning and backend logic are handled separately; the frontend must use a local JSON mock API or Mock Service Worker (MSW). No real scanning functionality should be implemented as part of this project.

## Required technology stack

- React 18
- TypeScript
- Vite
- Tailwind CSS
- React Router
- Recharts
- Local JSON or MSW for mock API behavior

## Required screens

1. **Login** — validated email/password form, mock authentication, and protected routes.
2. **Dashboard** — target and scan summary metrics, severity breakdown, charts, and recent scans.
3. **Targets** — target listing and add, edit, and remove interactions.
4. **Scans** — scan history, status and progress presentation, and a mock new-scan action.
5. **Findings** — searchable, filterable, sortable, and paginated findings table.
6. **Finding Detail** — finding description, severity, category, CWE, affected location, request/response evidence, remediation, and status update.
7. **Reports and Settings** — report listing and mock download/generation actions, profile settings, persistent theme toggle, and placeholder API-key field.

## Functional and quality expectations

- Use real client-side routes and protect application routes behind mock login.
- Provide loading, empty, and error states for data views.
- Simulate API latency and at least one handled API error.
- Keep target changes and finding status updates in client-side state for the session.
- Support combined search, filters, sorting, and pagination on the findings screen.
- Persist the light/dark theme across reloads.
- Use accessible semantic structure, keyboard-operable controls, visible focus indicators, and sufficient color contrast.
- Keep the code typed, linted, formatted, and free of avoidable console errors.

## Suggested implementation order

Prioritize the login flow, dashboard, findings table, and finding detail screen. Then complete targets, scans, reports, and settings. Record assumptions and any incomplete scope in this README as implementation progresses.

## Initial status

This directory is a documentation scaffold only. The Vite application has not been generated and no dependencies have been installed.
