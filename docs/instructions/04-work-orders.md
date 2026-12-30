# Work orders

A work order is one job. It can come from a request, from staff, from a maintenance plan or from an
inspection.

## Work order list

Select **Work orders** in the menu.

![Work order list with tabs, filters and rows](images/work_orders.png)

- **Tabs:** Open, Assigned to me, Unassigned, Overdue, Finished and All. "Open" means everything that
  is not finished.
- **Filters:** search by number or title, or choose a status, priority or person. **More filters** has
  category, site and source. Your choices appear as tags; select one to remove it, or **Clear all**.
- **Column headings:** select one to sort.
- **Row:** select the title to open the work order.

### Save a filter

![Naming a filter to save it](images/save_filter.png)

1. Choose your filters, then select **Save filter**.
2. Type a name and select **Save**. It becomes a tab beside the others, only for you.

To change it, save other filters under the same name. To remove it, open its tab and select **Delete
saved filter**. You can keep up to 20.

The **Work orders** link at the top of a work order takes you back to the list as you left it.

### Change several at once

![Three work orders selected and the bar for changing them](images/bulk.png)

1. Tick the boxes beside the work orders. The box at the top selects the whole page.
2. In the bar at the bottom, choose a person, a priority or a status. You can set more than one.
3. Select **Apply**.

You can change up to 100 at a time. A work order that cannot take the change is left as it was, and a
message says why.

## Split view

Select **Split** at the top right.

![List on the left and the chosen work order on the right](images/work_orders_split.png)

Select a work order on the left to see it on the right. Assign it, or change its priority or status,
then select **Update**. **Open** shows the full page.

## Board view

Select **Board** at the top right.

![Board with one column for each status](images/work_orders_board.png)

Each column is a status. Drag a card to another column to change its status. If the move is not
allowed, the card goes back and a message says why. For example, a work order cannot be closed
without a resolution.

## New work order: quick request

Select **New work order** at the top.

![Quick request form](images/request_work_order.png)

Works like [Report a problem](03-report-a-problem.md). Choose the site first; the buildings and rooms
follow from it.

## New work order: full form

Select the arrow beside **New work order**, then **Full work order**.

![Full work order form](images/add_work_order.png)

1. **What:** title, description, category and priority.
2. **Where:** site, facility, room and asset.
3. **Who and when:** the person or team, the scheduled date, the due date, a vendor or a project.
4. **Cost and resolution:** optional. Add them later if you do not know them yet.
5. Select **Save work order**.

The **scheduled date** is when you plan to do the work. The **due date** is when it must be done.

## Work order page

![One work order with description, activity, files and details](images/edit_work_order.png)

- **Main button:** the next usual step, such as **Resume work** or **Complete**.
- **Details:** change the person, priority, due date or place right there. A bar appears when something
  changed; select **Save** to keep it or **Discard** to undo it. **More details** has the scheduled
  date, team, vendor, project, costs and resolution.
- **Activity:** comments and status changes. Write a comment and select **Post comment**.
- **Internal:** tick **Internal: only maintenance staff can see this** before posting to hide a comment
  from the requester and other school staff. Notes on a status change are not hidden.
- **Photos and files:** choose a JPG, PNG or PDF up to 12 MB, then select **Save** in the bar.

These sections open when you select them:

| Section | Use it to |
|---|---|
| Labor | Add a person's hours and hourly rate. Enter hours, or a start and end time |
| Materials | Use a part from stock, or describe something bought elsewhere |
| Cost | Add vendor and other costs, and see the total |
| PM checklist | Tick off tasks. Only on work from a maintenance plan. Select **Save checklist** |
| Recurring issue | See similar work from the last 12 months |

Removing a stock part from **Materials** puts it back in stock.

![An internal comment marked with a lock](images/internal_comment.png)

## Change the status

Select **Change status** on the work order page.

![Change status window](images/dialog_status.png)

1. Choose the new status. Only allowed steps are listed.
2. Fill in what is asked. When completing, say what was done. Leave the finish date empty if it was
   just now.
3. Add a note if it helps, and select **Update status**.

To complete a job, it must be **In Progress** first. To close it, it needs a resolution.

---

[All guides](README.md)
