# Enterprise UI V12 — StockControl

Reference: [TERCIS PR #30](https://github.com/Diogofgg05/tercis/pull/30), commit `4e86f5e7666ae73204748eb26a287672d50273d7` (design branch, not asserted to be production-approved).

| TERCIS source | StockControl adaptation | Status |
| --- | --- | --- |
| src/design/controls.css | enterprise-ui.css | UI tokens copied from the source; native field/button styles adapted |
| src/components/Input.tsx | native HTML fields + enterprise-ui.css | visual adaptation; native validation and events retained |
| src/components/PremiumSelect.tsx | enterprise-ui.js | searchable option popup, selected state, keyboard, disabled options, native value/events retained |
| src/design/field-system.css | enterprise-ui.css | compact forms and neutral dialog headers adapted; calendar stays native |
| ProductCard / Modal / workspace | existing V11 cards, dialogs, layout + new CSS | density, card alignment, spacing and dialog adjustments; not a full component port |

StockControl's authenticated FastAPI frontend is native JS/CSS; TERCIS uses React. No React migration or shared package is claimed. No new dependencies, backend changes or database changes. The Popover API is feature-detected; unsupported browsers keep native selects. Multiple-select controls are not enhanced. Existing permissions and server validations are unchanged by this patch.

Browser test adds popup search, empty state, Escape, keyboard selection and numeric field width assertions, and two real screenshot targets. CI is the source of execution evidence; inspect the resulting screenshots before claiming visual parity. A full cross-browser/mobile visual audit, real shared React library, remaining component-by-component migration and verified production release remain separate work.
