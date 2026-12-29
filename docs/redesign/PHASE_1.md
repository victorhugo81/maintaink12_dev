# Redesign phase 1: audit and direction

Three pages are rebuilt as a sample: the dashboard, the work order list and the work order page.
Every other page still has the old look, on purpose. All data in the pictures is invented.

## Problems found

Checked at 1440px (desktop) and 375px (phone) as an admin, a technician and a school staff member.
"Fixed" means fixed on the three sample pages.

### High

| Problem | Status |
|---|---|
| The dashboard's "Overdue" number opened a list of all open work, not the overdue work | Fixed |
| The work order list hid work that was in progress or waiting unless you changed a filter | Fixed |
| On phones, the list filters were one or two letters wide and the top bar took about 160px | Fixed |
| The work order page was 6,781px long on a phone, with 60 controls open at once | Fixed: 2,327px |
| Almost every button and link was under 44px tall on phones | Partly fixed, see "Still open" |
| Small white text on orange is hard to read (about 2.7:1; the minimum is 4.5:1) | Fixed |
| Some scripts on the dashboard and work order page were blocked by the site's own security policy | Fixed |
| The request form starts with "Emergency" already chosen | Open, phase 3 |

### Medium

| Problem | Status |
|---|---|
| Filters and headings filled half the screen before the first work order | Fixed |
| Changing "items per page" cleared every filter | Fixed |
| The dashboard opened with empty gauges and zeros instead of work that needs attention | Fixed |
| Error messages disappeared after five seconds | Fixed |
| Completing a job without a date recorded midnight, not the real time | Fixed |
| The menu was one long list with no groups | Fixed |

### Low

| Problem | Status |
|---|---|
| The old name "AssistITk12" is still on the login page, footer and About page | Open, phase 2 |

## Proposed structure

**Menu.** Daily work is always visible: Dashboard, Work orders, Preventive maintenance, Inspections,
Facilities audit, Projects. The rest is in three groups that open: Places and assets, Reports,
Settings. Phones get a bottom bar with Home, Work, New, Assets and Menu.

**Dashboard.** What needs attention, then what to work on next, then trends. Detailed charts are
folded away. Each number at the top opens the list of exactly those work orders.

**Lists.** Tabs for common views, one row of filters, then the results. Phones show cards.

**Record pages.** Name, status and main action at the top; description and activity in the middle;
facts at the side, edited in place. Rarely used sections are folded.

| Later phase | What it adds |
|---|---|
| 2 | Dark mode, login page, shared components for every page |
| 3 | Request form, search, list beside the open work order, changes to several work orders at once |
| 4 | Every remaining page |
| 5 | New tools |

## Before and after

### Dashboard
![Dashboard on a desktop](dashboard-1440.png)
![Dashboard on a phone](dashboard-375.png)

### Work order list
![Work order list on a desktop](list-1440.png)
![Work order list on a phone](list-375.png)

### Work order page
![Work order page on a desktop](wo-1440.png)
![Work order page on a phone](wo-375.png)

## Still open

- On phones, some text links in lists and on the dashboard are under 44px tall. In the lists the
  whole card can be tapped, not only the title.
- Dark mode does not exist yet, so it was not checked.
- The specialist role was not opened in a browser. It shares the manager views with admins.
- Only Chromium was used, with phone sizes simulated. No real phone, Safari or Firefox, and no
  screen reader.
