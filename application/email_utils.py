from flask import current_app
from flask_mail import Message
from main import mail, db

def _is_mail_configured():
    """Return True only if the Organization has SMTP credentials saved."""
    from application.models import Organization
    org = db.session.get(Organization, 1)
    return bool(org and org.mail_server and org.mail_username)


def _work_order_messages(event, work_order, **kwargs):
    """
    The emails one work order event causes: [(address, first name, subject, body)].

    Events:
        'created'  - the requester gets a receipt; the assignee, if one was set, is told
        'assigned' - (kwargs: new_assignee) the new assignee and the requester
        'status'   - (kwargs: old_status, new_status) the requester
        'comment'  - (kwargs: commenter, comment_text, internal) requester + assignee, not the
                     commenter. An internal comment never goes to the requester, and to the
                     assignee only if they are maintenance staff.
    Work orders with no requester (PM / Inspection / Manual) simply have fewer recipients.
    """
    requester = work_order.requester
    assignee = work_order.assigned_to
    number = work_order.wo_number
    label = f"{number} – {work_order.title}"
    location = work_order.location_label

    messages = []
    if event in ('created', 'assigned'):
        target = kwargs.get('new_assignee') if event == 'assigned' else assignee
        if target and target.email:
            messages.append((target.email, target.first_name,
                f"Work Order Assigned to You: {number}",
                f"A work order has been assigned to you.\n\nWork Order: {label}\nLocation: {location}\n"
                f"Priority: {work_order.priority.name}\nStatus: {work_order.status}"))
        if requester and requester.email and requester is not target:
            if event == 'created':
                messages.append((requester.email, requester.first_name, f"We Got Your Request: {number}",
                    f"Your request was received. We will email you when it is assigned and when its status changes."
                    f"\n\nWork Order: {label}\nLocation: {location}"))
            elif target:
                messages.append((requester.email, requester.first_name, f"Your Request {number} Was Assigned",
                    f"{' '.join(target.get_full_name().split())} will take care of your request.\n\nWork Order: {label}\n"
                    f"Location: {location}\nStatus: {work_order.status}"))
    elif event == 'status':
        if requester and requester.email:
            messages.append((requester.email, requester.first_name,
                f"Your Work Order {number} Status Changed",
                f"The status of your request has been updated.\n\nWork Order: {label}\n"
                f"Status: {kwargs.get('old_status')} → {kwargs.get('new_status')}"))
    elif event == 'comment':
        commenter = kwargs.get('commenter')
        internal = kwargs.get('internal')
        people = (requester, assignee)
        if internal:
            people = (assignee,) if assignee and assignee.role_id in (1, 2, 3) else ()
        commenter_name = commenter.get_full_name() if commenter else 'Someone'
        text = (kwargs.get('comment_text') or '').strip()
        for person in people:
            if person and person.email and (not commenter or person.id != commenter.id) \
                    and person.email not in [m[0] for m in messages]:
                messages.append((person.email, person.first_name,
                    f"New {'Internal ' if internal else ''}Comment on Work Order {number}",
                    f"{commenter_name} added {'an internal comment' if internal else 'a comment'} to {label}.\n\nComment:\n{text}"))
    return messages


def send_work_order_notifications(events):
    """Email about several events, [(event, work_order, details), ...], over one
    mail connection. A problem with email is logged and never stops the caller."""
    if not events or not _is_mail_configured():
        return
    footer = "\n\nPlease log in to Maintaink12 to view the work order.\n\n— Maintaink12"
    try:
        messages = [m for event, work_order, details in events for m in _work_order_messages(event, work_order, **details)]
        if not messages:
            return
        with mail.connect() as connection:
            for address, first_name, subject, body in messages:
                try:
                    connection.send(Message(subject=subject, recipients=[address], body=f"Hi {first_name},\n\n{body}{footer}"))
                except Exception as e:
                    current_app.logger.error(f"Failed to send work order email: {type(e).__name__}: {e}")
        current_app.logger.info(f"Work order notifications: {len(messages)} for {len(events)} event(s)")
    except Exception as e:
        current_app.logger.error(f"Failed to send work order notifications: {type(e).__name__}: {e}", exc_info=True)


def send_work_order_notification(event, work_order, **kwargs):
    """One event; see _work_order_messages for the events and their details."""
    send_work_order_notifications([(event, work_order, kwargs)])


def send_temp_password_email(user, temp_password):
    """Email a temporary password. Returns False if no mail server is set up."""
    if not _is_mail_configured():
        current_app.logger.info("Temp password email skipped — no SMTP configuration saved.")
        return False
    try:
        msg = Message(
            subject="Your Temporary Password — Maintaink12",
            recipients=[user.email],
            body=(
                f"Hi {user.first_name},\n\n"
                f"An administrator has reset your password. Use the temporary password below to log in.\n\n"
                f"Temporary Password: {temp_password}\n\n"
                f"You will be required to change your password immediately after logging in.\n\n"
                f"— Maintaink12 System"
            )
        )
        mail.send(msg)
        current_app.logger.info(f"Temporary password email sent to {user.email}")
        return True
    except Exception as e:
        current_app.logger.error(f"Failed to send temp password email to {user.email}: {type(e).__name__}: {e}", exc_info=True)
        raise


def send_password_updated_email(user):
    """Notify a user that their password was manually updated by an administrator."""
    if not _is_mail_configured():
        return
    try:
        msg = Message(
            subject="Your Password Has Been Updated — Maintaink12",
            recipients=[user.email],
            body=(
                f"Hi {user.first_name},\n\n"
                f"This is a confirmation that your password has been updated by an administrator.\n\n"
                f"If you did not expect this change, please contact your system administrator immediately.\n\n"
                f"— Maintaink12 System"
            )
        )
        mail.send(msg)
        current_app.logger.info(f"Password updated notification sent to {user.email}")
    except Exception as e:
        current_app.logger.error(f"Failed to send password updated email to {user.email}: {type(e).__name__}: {e}", exc_info=True)


def send_generic_notification(user, subject, body):
    """
    One reusable sender for application/notifications.py's eight alert
    categories (PM/inspection/vendor/asset/SLA) — mirrors the gate/log/catch
    shape of every function above rather than duplicating it eight times.
    """
    if not _is_mail_configured():
        return
    try:
        mail.send(Message(subject=subject, recipients=[user.email],
                          body=f"Hi {user.first_name},\n\n{body}\n\n— Maintaink12"))
        current_app.logger.info(f"Notification email sent to {user.email}: {subject}")
    except Exception as e:
        current_app.logger.error(f"Failed to send notification email to {user.email}: {type(e).__name__}: {e}", exc_info=True)
