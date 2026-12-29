# Administration

For administrators. Everything here is under **Settings** in the menu. The one exception: specialists
and technicians also have **Users**, for people at their own site.

## Set up a new district

Do these in order, because each step needs the one before:

1. [Settings](#settings): the district's name and the mail server
2. [Sites](#sites): each school or office
3. [Facilities and rooms](09-places-and-assets.md), or [import them](14-import-and-audit-log.md#csv-import)
4. [Users](#users)
5. [Categories](#categories) and [priorities](#priorities): check the lists that come with the app
6. [Asset types and assets](09-places-and-assets.md#assets)
7. [Maintenance plans](07-preventive-maintenance.md#add-a-plan)

## Settings

Select **Settings**, then **General**.

![Settings page with name, email and links to more settings](images/organization.png)

- **Organization:** the name shown on the sign-in page. Select **Save settings**.
- **Email:** the mail server that sends notifications. Ask your IT team for these values. Use TLS with
  port 587 or SSL with port 465, not both. Select **Save email settings**, then send yourself a test
  with **Send test**.
- **More settings:** links to the lists described below.

Without a mail server the app works, but nobody gets emails. Temporary passwords are then shown to
you on screen, so you can pass them on.

## Users

Select **Settings**, then **Users**.

![List of users with their site and role](images/users.png)

Search by name, or filter by site and role.

When someone leaves, set their status to **Inactive** instead of deleting them. They can no longer sign
in, and their work stays on record. Only a person who is not on any record, such as one added by
mistake, can be deleted.

### Add a user

![Form for a new user](images/add_user.png)

1. Type the name and email. The email is what they sign in with.
2. Choose the role and site. [What each role can do](README.md#what-each-role-can-do).
3. Type a first password with at least 12 characters, an uppercase letter, a lowercase letter, a number
   and a special character.
4. Select **Save user**, and tell the person their password in a safe way. They can change it on their
   profile.

### Edit a user

![Form for changing a user](images/edit_user.png)

Change what you need and select **Save user**.

If someone forgot their password, select **Send temporary password**. The new password is emailed to
them. If no mail server is set up, it is shown to you once: copy it and give it to the person in a safe
way. They must change it when they sign in. Only administrators can do this.

## Roles

Select **Settings**, then **Roles**.

![List of roles](images/roles.png)

The four built-in roles, Admin, Specialist, Technician and Staff, cannot be changed or deleted.

### Add or edit a role

![Form for a new role](images/add_role.png)

![Form for changing a role](images/edit_role.png)

Type a name and select **Save role**. A new role is only a name: people with it can do the same as Staff. A
role that people still have cannot be deleted.

## Sites

Select **Settings**, then **Sites**.

![List of sites](images/sites.png)

A site is a school or an office. The eye opens its overview and the pencil edits it. A site
that has people, buildings or work orders cannot be deleted.

### Add a site

![Form for a new site](images/add_site.png)

Fill in the name, type, codes, short name and address. The principal's contact details are optional.
Select **Save site**.

### Edit a site

![Form for changing a site](images/edit_site.png)

### Site overview

Select **Places and assets**, then **Site details**. It opens your own site. Administrators and
specialists can pick another site at the top right.

![Overview of one site](images/site_details.png)

- **Site health:** the average score of the site's buildings this month. The key under the dial says
  what the numbers mean.
- **Site information** and **Facilities audit:** contact details, and how many rooms are inspected.
- **Overdue, Open, Pending, Closed:** select a number to see those work orders.
- **Asset scores:** the average condition of each system. Assets are grouped by the category of their
  [asset type](09-places-and-assets.md#asset-types), or by the type if it has no category. **Up** or **Down** compares with a
  year ago and shows only when there is a score from then. Open **Lowest scores** to see which assets
  need attention first.
- **Facility health score:** each building's score and the measures behind it.

## Vendors

Select **Settings**, then **Vendors**.

![List of vendors](images/vendors.png)

The bin turns a vendor off. Past work orders keep it. **Performance view** opens the
[vendor report](12-reports.md#vendor-performance).

### Add or edit a vendor

![Form for a new vendor](images/add_vendor.png)

![Form for changing a vendor](images/edit_vendor.png)

Type the name and contact details. Fill in **Contract end** to get an alert before the contract ends.
Select **Save vendor**.

## Categories

Select **Settings**, **General**, then **Categories**. These are the types of problem people choose.

![List of categories](images/categories.png)

### Add or edit a category

![Form for a new category](images/add_category.png)

![A category with its subcategories](images/edit_category.png)

Type a name and select **Save category**. **Sort order** sets its place in lists. Add subcategories on
the edit page. A category in use cannot be deleted. Clear **Active** instead.

## Priorities

Select **Settings**, **General**, then **Priorities**.

![List of priorities](images/priorities.png)

### Add or edit a priority

![Form for a new priority](images/add_priority.png)

![Form for changing a priority](images/edit_priority.png)

Type a name and a color. The sort order says how urgent it is: 1 is the most urgent. A priority in use
cannot be deleted. Clear **Active** instead.

## Response targets

Select **Settings**, **General**, then **Response targets**. They say
how fast each priority should be handled. Reports and alerts call this SLA, short for service level
agreement.

![List of priorities and their targets](images/sla_rules.png)

### Set a target

Select the pencil beside a priority.

![Form for the targets of one priority](images/edit_sla_rule.png)

1. **Response target:** hours until work starts.
2. **Resolution target:** hours until the work is completed.
3. Keep **Active** ticked and select **Save target**.

Both count from when the work order was created, including nights and weekends. Priorities without a
target are not measured.

## Announcements

Select **Settings**, **General**, then **Announcements**.

![List of announcements with one active at the top of the page](images/notifications.png)

An active announcement is shown at the top of every page for everyone. Only one can be active. The
switch turns one on, and turns the others off. The bin deletes it.

### Add an announcement

Select **Add announcement**.

![Form for a new announcement](images/add_notification.png)

Type a name for the list and the message people will read. Select **Save announcement**. It is
off at first; use the switch in the list to show it.

### Edit an announcement

![Form for changing an announcement](images/edit_notification.png)

Change the text, tick or clear **Active**, and save.

## Other settings

- [Asset types](09-places-and-assets.md#asset-types)
- [Maintenance plans](07-preventive-maintenance.md#plan-list)
- [School breaks](06-calendar-and-workload.md#school-breaks)
- [Inspection templates](08-inspections-and-audits.md#inspection-templates) and
  [cycles](08-inspections-and-audits.md#inspection-cycles)
- [CSV import, bulk upload and audit log](14-import-and-audit-log.md)

---

[All guides](README.md)
