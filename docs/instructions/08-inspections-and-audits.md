# Inspections and facilities audits

An **inspection** is a checklist for one room, building or asset. A **facilities audit** inspects every
room of a building, one after the other.

Administrators set up two things first: a [template](#inspection-templates) with the questions, and for
audits a [cycle](#inspection-cycles) such as "2027 summer audit".

## Inspection list

Select **Inspections** in the menu.

![List of scheduled inspections](images/inspections.png)

Choose Scheduled, Completed or All. Select a due date to open the inspection.

## Inspections due

Select **Due/Overdue dashboard** on the inspection list.

![Counts and lists of due inspections](images/inspection_dashboard.png)

Shows inspections that are overdue, due today, due this week and upcoming.

## Schedule an inspection

Select **Schedule inspection** on the inspection list.

![Form for scheduling an inspection](images/add_inspection.png)

1. Choose the **Template** and the **Due date**.
2. Choose what to inspect: a facility, an asset, or one or more rooms. Choosing a site makes the lists
   shorter. If you tick several rooms, you get one inspection for each.
3. Choose the **Inspector** and add notes if needed.
4. Select **Schedule inspection**.

## Do an inspection

Open a scheduled inspection.

![Checklist with Good, Issue, Critical and N/A for each question](images/inspection_open.png)

1. Choose **Good**, **Issue**, **Critical** or **N/A** for each question. If everything is fine, select
   **Mark Complete (all good)**.
2. Add notes and a photo where useful.
3. Leave **Generate a work order for any Critical item** ticked to create one work order for everything
   marked Critical. **Issue** does not create one.
4. Select **Submit inspection results**.

A finished inspection cannot be changed.

## A finished inspection

![Results of a completed inspection](images/edit_inspection.png)

Shows who did it, when, and the result of each question.

## Start a facilities audit

Select **Facilities audit** in the menu.

![Form for starting a facilities audit](images/start_walkthrough.png)

1. Choose the cycle, the checklist, the site and the building.
2. Select **Start walkthrough**.

One inspection is created for each active room. If the audit was already started, you continue where it
stopped. Finished buildings are not listed.

## Audit a room

![Checklist for one room during an audit](images/walkthrough.png)

1. Answer each question, or select **Mark Room Complete (all good)**.
2. Select **Save & next room**. The next unfinished room opens.

The bar at the top shows how many rooms are left. You can select **Exit facilities audit** at any time
and continue later; rooms you saved are kept.

## Inspection templates

For administrators. Select **Settings**, **General**, then **Inspection templates**.

![List of inspection templates](images/inspection_templates.png)

### Add a template

![Form for a new inspection template](images/add_inspection_template.png)

1. Type a name, such as "Classroom check".
2. Choose the category and priority for work orders created by failed inspections.
3. Select **Save template**. Then add the questions.

### Edit a template

![A template with its questions](images/edit_inspection_template.png)

Under **Checklist items**, choose a preset question and its order, and select **Add item**. The bin
removes a question. If it was already used in a finished inspection, it is only turned off.

A template that has inspections cannot be deleted. Clear **Active** instead.

### Preset questions

Select the **Preset questions** tab.

![List of preset questions by category](images/template_presets.png)

These questions can be used in every template. To add one, fill in the category and question at the
bottom and select **Add preset question**.

## Inspection cycles

For administrators. Select **Settings**, **General**, then **Inspection cycles**.

![List of inspection cycles](images/inspection_cycles.png)

A cycle groups the audits of one period, so you can compare years.

### Add a cycle

![Form for a new cycle](images/add_inspection_cycle.png)

Type a name, set the start and end dates, keep **Active** ticked and select **Save cycle**.

### Edit a cycle

![Form for changing a cycle](images/edit_inspection_cycle.png)

Clear **Active** when the period is over, so no new audits start in it.

---

[All guides](README.md)
