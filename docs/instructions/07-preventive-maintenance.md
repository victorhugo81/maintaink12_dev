# Preventive maintenance

Preventive maintenance (PM) is regular work, such as changing filters every three months. A **plan**
says what to do and how often. The app then creates the work orders.

## Preventive maintenance page

Select **Preventive maintenance** in the menu.

![Counts and lists of due and upcoming maintenance](images/pm_dashboard.png)

Shows what is overdue, due today, due this week and upcoming. Select an asset to open it.

Work orders are created every night for everything that is due. Administrators can select **Run PM
generation now** to do it at once. Running it twice does not create duplicates.

## Plan list

For administrators. Select **Settings**, then **Maintenance plans**.

![List of maintenance plans](images/maintenance_plans.png)

The pencil edits a plan. The bin turns it off; work orders it already created stay.

## Add a plan

Select **Add PM plan**.

![Form for a new maintenance plan](images/add_maintenance_plan.png)

1. **Plan name:** for example "Change HVAC filters".
2. **Target:** choose one asset, or every asset of a type. Not both.
3. **Frequency:** how often. For **Custom**, also fill in the number of days. Leave **First due date**
   empty to start today.
4. **Also by meter:** optional. Choose a meter and a number, such as every 250 run hours. The work is
   then due by date or by meter, whichever comes first.
5. **Generated work order:** the category, priority, person, team and instructions for each job.
6. Select **Save plan**.

## Edit a plan

![A maintenance plan with its checklist and schedules](images/edit_maintenance_plan.png)

- Change the fields and select **Save plan**. Clear **Active** to turn the plan off.
- **Checklist items:** tasks the technician ticks off on each work order. Type one and select
  **Add item**.
- **Schedules:** the next due date for each asset, and the last work order that was created.

Meter numbers come from the asset. See [Meter readings](09-places-and-assets.md#meter-readings).

---

[All guides](README.md)
