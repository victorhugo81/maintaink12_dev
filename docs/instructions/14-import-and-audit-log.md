# Import and audit log

For administrators.

There are two ways to load data from files:

| | CSV import | Bulk upload |
|---|---|---|
| Use it for | Adding facilities, rooms, assets, vendors or users | Keeping all users and sites in step with another system |
| Existing records | Skipped | Updated |
| People missing from the file | Not touched | **Set to Inactive**, after you confirm |

If you only want to add some people, use **CSV import**.

## CSV import

Select **Settings**, then **CSV import**.

![CSV import page with one card per type](images/csv_import.png)

Load facilities before rooms, and rooms before assets, because each refers to the one before.

1. Select **Template** for the type you want.
2. Open the file in Excel or Google Sheets and fill in one row for each item. Keep the column names.
3. Save it as CSV.
4. Select **Import** on the same card.

### Upload the file

![Upload form for rooms](images/csv_import_rooms.png)

Choose your file and select **Validate & import**. The page lists the required and optional columns.
Names must match exactly, such as the site name.

### Import report

![Result with one imported row, one duplicate and one error](images/csv_import_report.png)

Every row gets a result. Good rows are saved even if others fail. Correct the rows marked as errors and
import the file again; rows already saved are skipped as duplicates.

Imported users cannot sign in yet, because nobody knows their password. Use **Send temporary password**
on each [user's page](13-administration.md#edit-a-user).

## Bulk upload

Select **Settings**, **General**, then **Bulk upload users and sites**.

![Bulk upload instructions and file area](images/bulk_upload.png)

> **Careful:** the users file must list everyone. Active users who are not in it are set to
> **Inactive** and can no longer sign in. Administrators are never changed this way.

1. Download the templates for `sites.csv` and `users.csv`.
2. Fill them in. The page explains each column. Save them as CSV (UTF-8).
3. Drop one or both files in the upload area and select **Upload**.
4. If people are missing from the file, nothing is changed and the app says how many. Correct the file,
   or tick **Set people who are not in the file to Inactive** and upload again.

New users get a random temporary password, which they must change when they first sign in. If they do not
have it, use **Send temporary password** on the [user's page](13-administration.md#edit-a-user).

### Automatic import by FTP

Select the **FTP** tab.

![FTP settings and schedule](images/bulk_ftp.png)

The app can fetch the same two files from a server. People missing from
the file are set to Inactive **without asking**, so check the file first.

1. Ask your IT team for the host, port, user name, password and folder.
2. Tick **Use FTPS** if the server supports it, so passwords and names are not sent in the open.
3. To run it by itself, tick **Enable automatic import** and choose the dates, time and weekdays.
4. Select **Save settings**. **Sync all now** runs it at once.

Past imports are listed at the bottom of the page.

## Audit log

Select **Settings**, then **Audit log**.

![List of changes with who, when, old and new value](images/audit_log.png)

Shows who changed what and when, with the old and new value. Filter by type of record, record number or
person, and select **Filter**. "System" means the app did it, for example a nightly job. Nobody can
change the log here.

---

[All guides](README.md)
