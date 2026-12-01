"""
The fictional data every public-demo visitor starts with.

Used only by the public demonstration (helpdesk/demo.py). Nothing here
is real: the people, usernames, email addresses (example.com, reserved
for documentation by RFC 2606), client addresses (the RFC 5737
documentation ranges) and tickets are all made up.

populate() fills one freshly migrated, empty sandbox database. Every
timestamp is relative to `now`, so each visitor sees the same picture
whenever they arrive: tickets on track, due soon, overdue, answered in
time, answered late, resolved and closed.

The rows are written with explicit timestamps (the application's own
functions always stamp "now"), but the rules are the application's:
SLA deadlines and first responses go through sla_storage and
sla.is_qualifying_response, and notifications are queued by the real
notification hooks, so every row looks exactly like one the
application would have written itself.
"""

import functools
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import timedelta

from werkzeug.security import generate_password_hash

import accounts
import sla_storage
from notifications import events as notification_events
from notifications import timeutil
from sla import is_qualifying_response

# The fictional accounts a visitor is signed in as, by chosen role
ADMIN = "demo.admin"
TECHNICIAN = "sam.tech"
REQUESTER = "jordan.lee"

EMAIL_DOMAIN = "example.com"

# username, role, active
ACCOUNTS = (
    (ADMIN, "admin", True),
    (TECHNICIAN, "technician", True),
    ("riley.tech", "technician", True),
    (REQUESTER, "user", True),
    ("priya.patel", "user", True),
    ("mateo.garcia", "user", True),
    ("aroha.ngata", "user", True),
    ("kim.contractor", "technician", False),
)

# Recorded as the actor of the setup events, like setup_accounts.py does
SETUP_ACTOR = "setup_accounts.py"


def minutes(value):
    return timedelta(minutes=value)


def hours(value):
    return timedelta(hours=value)


def days(value):
    return timedelta(days=value)


@dataclass(frozen=True)
class Event:
    """Something that happened `after` the ticket was created."""

    after: timedelta
    actor: str
    kind: str      # "assign", "status" or "comment"
    value: str     # the assignee, the new status or the comment text


def assign(after, actor, assignee):
    return Event(after, actor, "assign", assignee)


def status(after, actor, new_status):
    return Event(after, actor, "status", new_status)


def comment(after, actor, text):
    return Event(after, actor, "comment", text)


@dataclass(frozen=True)
class Story:
    """One fictional ticket and everything that happened to it."""

    title: str
    description: str
    priority: str
    requester: str
    age: timedelta              # how long before `now` it was created
    events: tuple = ()


TICKETS = (
    Story(
        "VPN disconnects every 20 minutes when working from home",
        "Since Monday my VPN connection drops roughly every 20 minutes "
        "and I have to sign in again. It happens on my home Wi-Fi and on "
        "my phone's hotspot. Laptop asset tag: KX-0412.",
        "High", REQUESTER, hours(3),
        (
            assign(minutes(10), ADMIN, TECHNICIAN),
            status(minutes(25), TECHNICIAN, "In Progress"),
            comment(minutes(26), TECHNICIAN,
                    "Thanks Jordan. I can see the session time-outs on the "
                    "VPN gateway. Which VPN client version do you have "
                    "(Help > About)?"),
            comment(minutes(70), REQUESTER, "It says 5.2.1."),
            comment(minutes(100), TECHNICIAN,
                    "That version has a known keep-alive problem. I have "
                    "pushed 5.3.0 to your laptop. Please restart when "
                    "convenient and tell me if it still drops."),
        ),
    ),
    Story(
        "Laptop will not start after last night's update",
        "My laptop shows a blue screen saying INACCESSIBLE_BOOT_DEVICE and "
        "restarts. I have a client presentation at 2 pm and my slides "
        "are on it.",
        "Critical", "mateo.garcia", minutes(40),
    ),
    Story(
        "Access to the Finance shared drive",
        "I have moved to the budgeting project and need read access to "
        "the Finance shared drive. My manager Priya has approved it.",
        "Low", REQUESTER, days(6),
        (
            assign(hours(3), ADMIN, "riley.tech"),
            status(hours(3) + minutes(5), "riley.tech", "In Progress"),
            comment(hours(3) + minutes(6), "riley.tech",
                    "Approval confirmed. I have added you to the "
                    "Finance-Read group; it can take up to an hour to "
                    "appear."),
            comment(hours(5), "riley.tech",
                    "Checked with you by phone: the F: drive is visible "
                    "and opens correctly."),
            status(hours(5) + minutes(1), "riley.tech", "Resolved"),
        ),
    ),
    Story(
        "Level 2 printer shows as offline",
        "The printer near the level 2 kitchen shows 'Offline' for "
        "everyone. Turning it off and on again did not help.",
        "Medium", "priya.patel", hours(30),
    ),
    Story(
        "Laptop set-up for a new starter in the Design team",
        "We have a new designer starting next Monday. They need a laptop "
        "with Outlook, Teams and the design software.",
        "Medium", "priya.patel", days(2),
        (
            assign(hours(2), ADMIN, TECHNICIAN),
            status(hours(2) + minutes(2), TECHNICIAN, "In Progress"),
            comment(hours(2) + minutes(3), TECHNICIAN,
                    "Laptop imaged and enrolled. Could you confirm the "
                    "start time so the accounts are ready on the day?"),
            comment(hours(5), "priya.patel", "Monday, 9 am. Thank you!"),
        ),
    ),
    Story(
        "Outlook keeps asking for my password",
        "Every few minutes Outlook pops up a sign-in window. I type my "
        "password and it comes back again.",
        "High", "mateo.garcia", hours(6),
        (
            assign(hours(1), ADMIN, "riley.tech"),
        ),
    ),
    Story(
        "Suspicious email asking me to confirm payroll details",
        "I received an email that looks like it is from Payroll asking "
        "me to 'confirm my bank details' through a link. It does not "
        "look right.",
        "Critical", "aroha.ngata", hours(26),
        (
            assign(minutes(8), TECHNICIAN, TECHNICIAN),
            status(minutes(8), TECHNICIAN, "In Progress"),
            comment(minutes(12), TECHNICIAN,
                    "Thank you for reporting this. It is a phishing email; "
                    "please do not click the link. Did you enter any "
                    "details?"),
            comment(minutes(20), "aroha.ngata",
                    "No, I only opened the email."),
            comment(minutes(45), TECHNICIAN,
                    "Good. I have blocked the sender's domain and removed "
                    "the email from every mailbox. Nothing else to do."),
            status(minutes(46), TECHNICIAN, "Resolved"),
        ),
    ),
    Story(
        "Teams does not detect my camera",
        "In Teams meetings the camera button is greyed out and says no "
        "camera was found.",
        "Low", REQUESTER, days(12),
        (
            assign(hours(4), ADMIN, "riley.tech"),
            comment(hours(4) + minutes(10), "riley.tech",
                    "The camera privacy switch (F8 on this model) was on. "
                    "After turning it off, Teams finds the camera."),
            status(hours(4) + minutes(11), "riley.tech", "Resolved"),
            status(days(3), ADMIN, "Closed"),
        ),
    ),
    Story(
        "Wi-Fi very slow in Meeting Room B",
        "Video calls in Meeting Room B keep freezing. Other rooms are "
        "fine.",
        "Medium", "aroha.ngata", hours(8),
        (
            assign(hours(1), ADMIN, "riley.tech"),
            status(hours(1) + minutes(5), "riley.tech", "In Progress"),
            comment(hours(1) + minutes(6), "riley.tech",
                    "A survey shows the Room B access point is overloaded "
                    "and on old firmware. Update booked for tonight, after "
                    "hours."),
        ),
    ),
    Story(
        "Please install Adobe Acrobat Pro",
        "I need to edit and sign PDF contracts. My manager has approved "
        "the licence.",
        "Low", "mateo.garcia", hours(20),
    ),
    Story(
        "Second monitor flickering",
        "My second monitor flickers every few seconds, which gives me a "
        "headache by the afternoon.",
        "Medium", REQUESTER, days(3),
        (
            assign(hours(30), ADMIN, TECHNICIAN),
            comment(hours(30) + minutes(5), TECHNICIAN,
                    "Sorry for the wait. I replaced the DisplayPort cable "
                    "at your desk and the flickering has stopped."),
            status(hours(30) + minutes(6), TECHNICIAN, "Resolved"),
        ),
    ),
    Story(
        "Server room temperature alarm",
        "The temperature sensor in the server room reported 31 degrees "
        "at 7:40 am. Raising this so it is tracked.",
        "High", TECHNICIAN, hours(2),
        (
            assign(minutes(5), TECHNICIAN, ADMIN),
            status(minutes(15), ADMIN, "In Progress"),
            comment(minutes(16), ADMIN,
                    "Facilities confirmed the air-conditioning unit "
                    "tripped. Portable cooling is in place and the "
                    "contractor is booked for 3 pm."),
        ),
    ),
    Story(
        "Locked out of the expenses system",
        "I typed the wrong password too many times and now the expenses "
        "system says my account is locked.",
        "High", "priya.patel", days(20),
        (
            assign(minutes(10), ADMIN, "kim.contractor"),
            assign(minutes(40), ADMIN, TECHNICIAN),
            comment(minutes(42), TECHNICIAN,
                    "Your account is unlocked. You will be asked to choose "
                    "a new password the next time you sign in."),
            status(minutes(43), TECHNICIAN, "Resolved"),
            status(days(2), ADMIN, "Closed"),
        ),
    ),
    Story(
        "Docking station does not charge my laptop",
        "Since this morning the laptop runs on battery when it is in the "
        "docking station at hot desk 14.",
        "Low", "aroha.ngata", minutes(50),
    ),
)

# (age, actor, action, target, old value, new value, client address).
# The audit log page reads these exactly as it reads real events.
AUDIT_EVENTS = (
    (days(30), SETUP_ACTOR, accounts.ACCOUNT_CREATED, ADMIN, None,
     "admin", None),
    (days(29), ADMIN, accounts.ACCOUNT_CREATED, TECHNICIAN, None,
     "technician", "203.0.113.10"),
    (days(29), ADMIN, accounts.ACCOUNT_CREATED, "riley.tech", None,
     "user", "203.0.113.10"),
    (days(29), ADMIN, accounts.ACCOUNT_CREATED, REQUESTER, None, "user",
     "203.0.113.10"),
    (days(29), ADMIN, accounts.ACCOUNT_CREATED, "priya.patel", None,
     "user", "203.0.113.10"),
    (days(28), ADMIN, accounts.ACCOUNT_CREATED, "mateo.garcia", None,
     "user", "203.0.113.10"),
    (days(28), ADMIN, accounts.ACCOUNT_CREATED, "aroha.ngata", None,
     "user", "203.0.113.10"),
    (days(25), ADMIN, accounts.ACCOUNT_CREATED, "kim.contractor", None,
     "technician", "203.0.113.10"),
    (days(14), ADMIN, accounts.ROLE_CHANGED, "riley.tech", "user",
     "technician", "203.0.113.10"),
    (days(5), ADMIN, accounts.ACCOUNT_DEACTIVATED, "kim.contractor",
     None, None, "203.0.113.10"),
    (hours(5), "anonymous", accounts.LOGIN_FAILED, REQUESTER, None,
     accounts.LOGIN_WRONG_PASSWORD, "198.51.100.23"),
    (hours(5) - minutes(1), REQUESTER, accounts.LOGIN_SUCCEEDED,
     REQUESTER, None, None, "198.51.100.23"),
    (hours(4), TECHNICIAN, accounts.LOGIN_SUCCEEDED, TECHNICIAN, None,
     None, "203.0.113.25"),
    (hours(3), ADMIN, accounts.LOGIN_SUCCEEDED, ADMIN, None, None,
     "203.0.113.10"),
)


@functools.lru_cache(maxsize=1)
def unusable_password_hash():
    """
    A real hash of a random password nobody ever sees.

    Made once per process. The demo also turns password sign-in off, so
    the fictional accounts can only be entered through "Explore the demo".
    """

    return generate_password_hash(secrets.token_urlsafe(32))


def stamp(moment):
    """The text SQLite's CURRENT_TIMESTAMP would have stored (UTC)."""

    return moment.strftime("%Y-%m-%d %H:%M:%S")


def populate(path, now):
    """
    Fill the empty, migrated database at `path` with the fictional data.

    now: timezone-aware datetime every timestamp is relative to.
    Returns {username: {"id": ..., "session_version": ...}}.
    """

    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        with conn:
            ids = _add_accounts(conn)
            _add_audit_events(conn, now, ids)

            for story in sorted(TICKETS, key=lambda item: -item.age):
                _add_ticket(conn, now, story)

            rows = conn.execute(
                "SELECT id, username, session_version FROM users"
            ).fetchall()

        return {
            row["username"]: {
                "id": row["id"],
                "session_version": row["session_version"],
            }
            for row in rows
        }

    finally:
        conn.close()


def _add_accounts(conn):
    ids = {}

    for username, role, active in ACCOUNTS:
        cursor = conn.execute(
            """
            INSERT INTO users
            (username, password_hash, role, is_active, email)
            VALUES (?, ?, ?, ?, ?)
            """,
            (username, unusable_password_hash(), role, 1 if active else 0,
             f"{username}@{EMAIL_DOMAIN}")
        )
        ids[username] = cursor.lastrowid

    return ids


def _add_audit_events(conn, now, ids):
    for age, actor, action, target, old, new, address in sorted(
        AUDIT_EVENTS, key=lambda item: -item[0]
    ):
        conn.execute(
            """
            INSERT INTO audit_events
            (created_at, actor_user_id, actor, action, target_user_id,
             target_username, old_value, new_value, source_address)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (stamp(now - age), ids.get(actor), actor, action, ids.get(target),
             target, old, new, address)
        )


def _history(conn, ticket_id, actor, action, at, field=None, old=None,
             new=None):
    cursor = conn.execute(
        """
        INSERT INTO ticket_history
        (ticket_id, actor, action, field_name, old_value, new_value,
         created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (ticket_id, actor, action, field, old, new, stamp(at))
    )
    return cursor.lastrowid


def _last_notification_id(conn):
    return conn.execute(
        "SELECT COALESCE(MAX(id), 0) FROM notifications"
    ).fetchone()[0]


def _date_notifications(conn, after_id, at):
    """Give notifications queued just now the time of their event."""

    text = timeutil.format_utc(at)

    conn.execute(
        """
        UPDATE notifications
        SET created_at = ?, updated_at = ?, next_attempt_at = ?
        WHERE id > ?
        """,
        (text, text, text, after_id)
    )


def _add_ticket(conn, now, story):
    created = now - story.age

    cursor = conn.execute(
        """
        INSERT INTO tickets
        (title, description, priority, status, created_by, created_at,
         updated_at)
        VALUES (?, ?, ?, 'Open', ?, ?, ?)
        """,
        (story.title, story.description, story.priority, story.requester,
         stamp(created), stamp(created))
    )
    ticket_id = cursor.lastrowid

    sla_storage.create_ticket_sla(conn, ticket_id, story.priority, created)

    before = _last_notification_id(conn)
    history_id = _history(conn, ticket_id, story.requester, "created",
                          created)
    notification_events.ticket_created(conn, ticket_id=ticket_id,
                                       history_id=history_id)
    _date_notifications(conn, before, created)

    roles = dict(
        (username, role) for username, role, _active in ACCOUNTS
    )
    state = {"status": "Open", "assigned_to": None}

    for event in sorted(story.events, key=lambda item: item.after):
        at = created + event.after

        if at > now:
            raise ValueError(f"demo event after 'now' on {story.title!r}")

        before = _last_notification_id(conn)

        if event.kind == "comment":
            conn.execute(
                """
                INSERT INTO comments (ticket_id, author, content, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (ticket_id, event.actor, event.value, stamp(at))
            )
            history_id = _history(conn, ticket_id, event.actor, "commented",
                                  at)

            if is_qualifying_response(event.actor, roles.get(event.actor),
                                      story.requester):
                sla_storage.record_first_response(conn, ticket_id, at)

            notification_events.comment_added(
                conn, ticket_id=ticket_id, history_id=history_id,
                author=event.actor
            )

        else:
            if event.kind == "assign":
                old = state["assigned_to"]
                action = "assigned" if old is None else "reassigned"
                field = "assigned_to"
                state["assigned_to"] = event.value
            elif event.kind == "status":
                old = state["status"]
                action = "status_changed"
                field = "status"
                state["status"] = event.value
            else:
                raise ValueError(f"unknown demo event {event.kind!r}")

            conn.execute(
                "UPDATE tickets SET status = ?, assigned_to = ? WHERE id = ?",
                (state["status"], state["assigned_to"], ticket_id)
            )
            history_id = _history(conn, ticket_id, event.actor, action, at,
                                  field, old, event.value)
            notification_events.ticket_changed(
                conn, ticket_id=ticket_id, actor=event.actor,
                changes=[(history_id, action, field, old, event.value)]
            )

        conn.execute(
            "UPDATE tickets SET updated_at = ? WHERE id = ?",
            (stamp(at), ticket_id)
        )
        _date_notifications(conn, before, at)
