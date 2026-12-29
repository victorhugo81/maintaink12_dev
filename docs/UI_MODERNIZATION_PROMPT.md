# Modernize Maintaink12: design, UX and missing tools

You are working in the Maintaink12 repository, a maintenance management system (CMMS) for
K-12 school districts. The interface looks outdated. Redesign it to look and feel like a
current product, improve the workflows, and add the tools listed below.

Read `application/CLAUDE.md` and `docs/PROJECT_PLAN.md` first. They record conventions,
security rules and non-goals that still apply. Where this prompt conflicts with the old
visual design notes in `application/CLAUDE.md`, this prompt wins; update those notes as you go.

## Who uses it

| Role | Where they work | What matters most |
|---|---|---|
| Staff (teachers, office) | Phone or laptop, a few times a year | Report a problem in under a minute; see what happened to it |
| Technician | Phone, all day, often one-handed | What do I do next; update it quickly |
| Specialist | Desktop | Triage, assign, schedule, spot what is overdue |
| Admin | Desktop | Overview, costs, reports, settings |

## Fixed constraints

- **Keep the primary color, navy `#083D5D`**, for the sidebar or brand areas, primary
  buttons, links and selected states. Derive a full tint and shade scale from it. Keep the
  logo unchanged.
- Keep the stack: Flask, Jinja templates, Bootstrap, plain CSS and JavaScript, no build step.
  Ask before adding a frontend library, and ship any you add from `application/static`.
- The Content Security Policy blocks inline scripts without a nonce and every inline handler
  such as `onclick`. Follow the existing nonce and `data-autosubmit` patterns.
- Preserve all routes, permissions, site scoping, CSRF protection and audit logging. New
  pages reuse the existing helpers (`can_access_site`, `can_access_work_order`,
  `is_admin` and so on).
- Database changes need an Alembic migration that works on PostgreSQL, and must not lose data.
- Do not touch the data in the running Docker database. Use a separate throwaway database
  with invented demo data for development and screenshots.

## Reference products

Look at the public product pages and help centers of MaintainX, Limble, UpKeep, FMX and
Incident IQ. Learn from their layout and workflows; do not copy their branding, artwork or
text. Patterns worth studying:

- MaintainX shows work orders in four views: split (list beside details), table, calendar
  and workload.
- FMX, which targets schools, puts a shared organization calendar at the center.
- The mobile apps put a technician's own work first, with large controls.

If you cannot open a page, say so rather than guessing what it shows.

## Problems visible today

Confirm these yourself with screenshots, then add what you find:

- Heavy, solid header bars on list and form pages, and orange table headers whose white text
  has poor contrast.
- Filters take up half the work order page before the first row appears. On a 1440px screen
  the due date column is cut off.
- The top bar's search, create button and user menu float mid-row instead of aligning to the
  page edges.
- Colors outside the palette: bright blue (`#1D4ED8`), indigo (`#1A237E`) and others compete
  with the navy.
- The logo's white background shows as a box on the navy sidebar. Place it on a deliberate
  light surface; do not redraw it.
- The dashboard opens with large gauges, several of them "N/A", and tiles showing zero,
  instead of the work that needs attention.
- The sidebar is long, and every item has equal weight.
- The login page, footer and About window still say "AssistITk12". Change them to
  "Maintaink12".
- Over 100 `!important` rules, plus inline styles in about 25 templates.

## Part 1: design

- **Foundation:** define color, type, spacing, radius and shadow tokens in `style.css`, then
  build components from them: buttons, inputs, tables, badges, tabs, cards, side panels,
  dialogs, toasts, empty states and loading states. Replace old rules instead of layering
  new overrides on top.
- **Look:** calm and compact. Neutral backgrounds, thin borders, few shadows, clear type
  hierarchy, sentence case. Color carries meaning: status, priority, errors, the main
  action. The logo's orange may appear as a rare accent, never behind small white text.
- **Navigation:** group the sidebar by task, make it collapsible, and move rarely used setup
  pages into one Settings area. On phones use a bottom bar with the few items that role needs.
- **Dark mode:** follow the system setting, with a manual switch in the profile menu.
- **Accessibility:** WCAG 2.2 AA contrast, visible focus, full keyboard use, labels on every
  control, touch targets of at least 44px on phones, and respect for reduced motion. Never
  show status by color alone.

## Part 2: workflows

- **Work order list:** one compact filter row with the rest behind a "Filters" button,
  removable filter chips, sortable columns, saved views (mine, unassigned, overdue), and
  bulk assign, status and priority changes. Keep the existing table and board, and add the
  split view.
- **Work order page:** conversation and activity on one side, properties on the other.
  Status, assignee, priority and due date can be edited in place.
- **Request form for staff:** where, what, a photo, submit. Hide everything they do not need.
  Afterwards show a confirmation with the request number and a way to follow its progress.
- **Dashboard by role:** start with what needs action now (overdue, unassigned, due today),
  then trends. Each number opens the matching filtered list. Hide panels that have no data
  or explain how to fill them.
- **Search:** open from anywhere with Ctrl+K or Cmd+K, covering records and common actions.
- **Forms:** group long forms, validate next to the field, keep the save button in reach, and
  warn before losing changes.
- **Phones:** tables become cards, with no sideways page scrolling at 375px.

## Part 3: missing tools

First confirm each one is really missing. Extend existing models and modules rather than
duplicating them. In priority order:

1. **Calendar:** month, week and day views of work orders, preventive maintenance,
   inspections and project tasks, filtered by site, technician and type. Drag to reschedule
   for those with permission. Include school breaks and closures, so work can be planned
   around them.
2. **My work (technicians):** today's and overdue jobs in order, with start, pause and
   complete buttons, a timer that records labor through the existing labor entries, photos
   and notes. Design it for a phone.
3. **Parts and inventory:** parts with stock per location, minimum levels, cost and preferred
   vendor. Using a part on a work order reduces stock and feeds the existing material costs.
   Low-stock list and notification, plus a history of every stock change. Existing free-text
   materials keep working.
4. **QR labels and scan page:** the app makes QR codes for assets only. Add rooms and
   facilities, printable label sheets, and a mobile page behind each code showing condition,
   open work and history, with a "Report a problem here" button that fills in the location.
5. **Workload view:** each technician's assigned work per day or week, with drag to reassign.
   Build on the existing technician workload page.
6. **Meter readings:** record readings such as run hours or mileage on assets, and let
   maintenance plans trigger by reading as well as by date.

Do not build these without asking: community facility booking, purchase orders, public
requests without login, or offline use. List them as future options with a rough size for each.

## How to work

Work on a new branch, one phase at a time. **After each phase, stop, show the result and wait
for approval.**

1. **Audit and direction.** Screenshot the main pages at 1440px and 375px. Write a short list
   of problems by severity and the proposed page structure. Build one direction as a working
   sample: dashboard, work order list and work order page. Change nothing else yet.
2. **Foundation:** tokens, components, navigation, login page, dark mode.
3. **Core pages:** dashboard, work orders, request form, search.
4. **Remaining pages:** every other template, so no old-style page is left.
5. **New tools:** one at a time, in the order above, each with its migration, permissions,
   tests and navigation entry, stopping after each.

For every phase:

- Run the full test suite on SQLite and on PostgreSQL (see the README). Add tests for new
  behavior, including who is not allowed to do it. Do not weaken a test to make it pass.
- Open the changed pages in a real browser as each affected role, at 1440px and 375px, in
  light and dark mode. Check the browser console for errors, including blocked scripts.
- Compare before and after screenshots, and fix what looks wrong before showing them.
- Update `CHANGELOG.md`, `application/CLAUDE.md` and the README screenshots.

A phase is done when its pages meet the points above, the tests pass, and the summary states
plainly what changed, what was not checked and what is still open.

Start with phase 1.
