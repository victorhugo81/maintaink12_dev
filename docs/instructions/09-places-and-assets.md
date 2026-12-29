# Places, assets and QR labels

A **facility** is a building at a site. It has **rooms**. An **asset** is equipment, such as a boiler.
Everyone can look these up. Only administrators can add, change or remove them.

The bin button turns a facility, room or asset off. Its history stays, and you can find it again with
the **Inactive** filter.

## Facilities

Select **Places and assets**, then **Facilities**.

![Cards for each building with audit progress](images/facilities.png)

Each card shows how much of the current audit is done, and the open and critical issues. Filter by site
or status at the top.

School staff see the same page for their own site, without buttons to change anything:

![Facilities as school staff see them](images/staff_facilities.png)

### Add a facility

![Form for a new facility](images/add_facility.png)

Choose the site, type the name and fill in what you know. Select **Save facility**.

### Facility page

![One facility with audit progress, details, floors and health score](images/edit_facility.png)

- **Facilities audit progress:** select **Start / continue audit** to go on with it.
- **Facility details:** change them and select **Save facility**.
- **Attachments:** add a photo or document.
- **Floors:** type a name and select **Add floor**. A floor with rooms cannot be deleted.
- **Health score:** from 0 to 100, higher is better. The table shows what it is based on.
- **Print label** and **Open work here** are at the top.

## Rooms

Select **Places and assets**, then **Rooms**.

![List of rooms](images/rooms.png)

### Add a room

![Form for a new room](images/add_room.png)

Choose the facility, then the floor if there is one. Type the room number and select **Save room**.

### Room page

![One room with its details](images/edit_room.png)

Change the details, add photos or documents, print a label, or see the open work.

## Assets

Select **Places and assets**, then **Assets**.

![List of assets with their condition](images/assets.png)

Search by tag, serial number or name, or filter by site, building, type, condition or status.

### Add an asset

![Form for a new asset](images/add_asset.png)

1. Type a unique **Asset tag** and a name, and choose the type.
2. Choose the facility and room.
3. Add dates, cost and warranty if you know them. They improve the risk score.
4. Select **Save asset**.

### Asset page

![One asset with details and condition history](images/edit_asset.png)

Use the list on the left to jump to a section.

- **Condition history:** technicians can use this too. Give a score from 0 to 100, say why, and select
  **Record assessment**. Older scores are kept.
- **QR code:** download it as a picture, or select **Print label** at the top.

### Meter readings

![Meter readings and QR code on an asset page](images/asset_meters.png)

1. Choose the meter, such as run hours.
2. Type the number it shows and select **Save reading**.

If a maintenance plan is due at that number, a work order is created at once. A meter only counts up. If
the meter was replaced, tick **The meter was replaced or started over**. Administrators can remove the
latest reading.

### Risk score

![Factors behind the risk score of an asset](images/asset_risk.png)

A higher score means the asset needs attention sooner. The table shows every factor. Factors without
data are left out. Administrators can set the safety and importance factors and select **Save risk
factors**.

## Asset types

For administrators. Select **Settings**, then **Asset types**.

![List of asset types](images/asset_types.png)

### Add or edit an asset type

![Form for a new asset type](images/add_asset_type.png)

![Form for changing an asset type](images/edit_asset_type.png)

Type a name and the expected life in years, and select **Save asset type**. A type that is in use cannot
be deleted. Clear **Active** instead.

## QR labels

Select **Places and assets**, then **QR labels**. School staff cannot open this page.

![Sheet of QR labels for rooms](images/labels.png)

1. Choose **Rooms**, **Buildings** or **Assets**.
2. Choose a site, a building and a label size.
3. Select **Print**.

Check the web address shown above the labels before printing many. Phones must be able to reach it, so
print from the address everyone uses, not from a test copy. If there are many labels, choose a building
first.

## Page opened by a label

![Page for a room opened by its QR label](images/scan_admin.png)

On a phone:

<img src="images/scan_phone.png" alt="The same page on a phone" width="300">

People must sign in to see it. It shows the open work, recently finished work and a button to report a
problem. School staff see only their own requests. For assets, technicians can also enter a meter
reading here.

---

[All guides](README.md)
