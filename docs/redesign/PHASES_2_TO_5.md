# Redesign phases 2 to 5: result

Every page now has the new design, and six new tools are in place. All data in the pictures is
invented. In each picture the old page is on the left and the new page on the right.

![Request form, search, assets and facility, before and after](core-1440.png)
![Projects, reports, users and preventive maintenance, before and after](pages-1440.png)
![Request form and assets on a phone, before and after](phone-375.png)

## What changed

| Phase | Result |
|---|---|
| 2 Foundation | One layout, one stylesheet, Ctrl+K search and actions, new login page |
| 3 Core pages | Shorter request form with clear errors, search, split view, changes to several work orders at once |
| 4 Remaining pages | Every list, form, report and settings page |
| 5 New tools | Calendar, My work, Parts, QR labels and scan page, Workload grid, Meter readings |

## Who can use the new tools

| Tool | Admin | Specialist | Technician | Staff |
|---|---|---|---|---|
| Calendar | Move everything | Move work orders | Move work orders, own site | No |
| My work | Yes | Yes | Yes | No |
| Parts | Manage | Manage | View and use | No |
| QR labels | Print | Print | Print, own site | No |
| Scan page | Yes | Yes | Yes | Report a problem |
| Meter readings | Add and delete | Add | Add, own site | No |

## Behavior worth knowing

- Moving a work order on the calendar changes the planned date, never the due date.
- Time from the My work timer has no hourly rate, so it adds no labor cost until a rate is entered.
- Removing a part from a work order puts it back in stock.

## Not built, for a later decision

Sizes are rough: small is one new page, medium is a few pages and tables, large touches much of the site.

| Option | Size | Why it needs a decision |
|---|---|---|
| Community facility booking | Large | Needs approval rules, fees, insurance and a public calendar |
| Purchase orders | Medium to large | Overlaps with the district's finance system |
| Requests without signing in | Medium | Needs protection against spam and a rule for what the public may see |
| Offline use | Large | Needs rules for when two people change the same work order |
