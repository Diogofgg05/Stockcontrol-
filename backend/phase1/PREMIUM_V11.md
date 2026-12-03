# StockControl UI — V11 Premium Workspace

## Scope
Authenticated FastAPI /admin, based on main 8ec1dbcf plus V10 909cbd0. The offline V9 demo is unchanged. No API, database or authorization changes.

## Delivered
- Central visual tokens inherited from V10; industrial hero and 4 real operational KPIs, without fabricated history or financial values.
- Grouped navigation with original SVG icons and current-page semantics.
- Accessible native command dialog, accent-insensitive page search, Ctrl/Cmd+K, Escape and Enter. Only authorized pages are listed. Material search remains in inventory.
- Compact density toggle and responsive layouts, including smaller screens.
- Loading feedback, per-render isolated content root, and dashboard refresh on returning to a visible tab when not editing. Existing mutation-driven refresh preserved.
- V10 native dialogs, contrast improvements and reduced-motion behavior preserved.
- Browser regression assertions added; existing CI produces real desktop/mobile screenshots.

## Technology selection
Apple HIG: https://developer.apple.com/design/human-interface-guidelines/
Meta StyleX: https://engineering.fb.com/2025/11/11/web/stylex-a-styling-library-for-css-at-scale/
shadcn Vite: https://ui.shadcn.com/docs/installation/vite

Native CSS/JS retained for this incremental change because the authenticated app has no npm build pipeline and registry access was unavailable. No dependencies installed or third-party components copied. React + TypeScript + Vite + shadcn + Tailwind, with Motion and TanStack Query/Table if needed, is a candidate for a separate migration; StyleX is an alternative to Tailwind rather than an additional overlapping system. Verify versions, licenses, dependency security, lockfile and deployment integration before adopting. No claim of using Apple proprietary technologies or StyleX itself.

## Validation
JavaScript syntax parsed in a JavaScript engine. Browser and API regression suites not executed in the editing environment; CI must pass and artifacts must be reviewed before merge. Run the existing Phase 2 Complete UI workflow. No visual score or production certification is claimed.

## Still open
React migration, Storybook, global material search, inventory drawers/grid view, true server pagination and aggregates, cross-browser and WCAG audit, light/dark theme, landing page, actual before/after screenshot comparison, and features requiring new backend support. Existing API/security deployment limitations remain. No automatic refresh of editing screens or insecure optimistic writes.

## V11.1 — Visual inventory
- Table and responsive card gallery share search (accent-insensitive), category, warehouse, stock status, sort and pagination. Table remains the default. Clear filters and explicit no-match state.
- Read-only detail drawer shows the selected material, SKU, category, available/physical/reserved amounts, minimum, unit cost, warehouse balances, QR download and authorized private photo management.
- Real photos are still fetched with an in-memory bearer token. Category illustrations remain fallbacks.
- Inventory snapshot reused instead of requesting the same three collections twice; rows linked by material ID rather than response order.
- Browser assertions and screenshot targets added for gallery, detail drawer and filtering. V11 baseline four GitHub Actions workflows were successful at 65311f3; V11.1 must be tested separately.
- No new NPM packages; no server changes. Existing collection limits remain; balances and filters refer to returned data, not a complete server-side inventory search. No production readiness or visual score claimed.
