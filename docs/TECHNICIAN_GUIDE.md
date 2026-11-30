# Technician Workflow Guide

For people with the **technician** role (administrators can do all of
this too). The basics of signing in and raising tickets are in the
[user guide](USER_GUIDE.md).

## What a technician can do

| Action | Technician | Standard user |
|---|---|---|
| See every ticket on the dashboard, search and filter them | Yes | Own tickets only |
| Change a ticket's **status** and **assignee** | Yes | No |
| Comment on any ticket | Yes | Own tickets only |
| Export the (filtered) ticket list as CSV | Yes, all tickets | Own tickets only |
| Manage accounts, view the audit log | No (administrators only) | No |

## The daily routine

1. **Open the dashboard.** The SLA cards at the top count tickets by
   state. Start with **Overdue**, then **Due Soon**: click a card to
   filter the list.
2. **Pick up a ticket.** Open it, set **Assign To** to yourself (or the
   right colleague) and **Status** to *In Progress*, then **Save Changes**.
3. **Respond.** Write what you did or need under **Add a Note**. Your
   **first comment** is the ticket's *first response*: it stops the SLA
   clock and the requester is notified. Changing the status alone does
   **not** count as a response.
4. **Resolve.** When the problem is fixed, set the status to *Resolved*.
   The requester is notified and can reply if it is not fixed.
5. **Close.** Set *Closed* when nothing more is expected (your team's
   policy decides who closes and when).

Any status can be chosen at any time: re-open a ticket by setting it back
to *Open* or *In Progress*.

## Statuses

| Status | Use it when |
|---|---|
| Open | New or waiting to be picked up |
| In Progress | Someone is working on it |
| Resolved | Fixed; waiting for the requester to confirm |
| Closed | Finished |

## Response SLA

Targets are **example values** in calendar hours, counted from when the
ticket was raised (no business hours, holidays or pausing):

| Priority | First response within |
|---|---|
| Critical | 1 hour |
| High | 4 hours |
| Medium | 24 hours |
| Low | 72 hours |

| SLA state | Meaning |
|---|---|
| Within SLA | No staff response yet; deadline not near |
| Due Soon | Deadline within 30 minutes |
| Overdue | Deadline passed with no staff response |
| Met | First staff comment before the deadline |
| Breached | First staff comment after the deadline |
| Not Tracked | The ticket has no SLA record (older tickets) |

The ticket page shows the due time and, once recorded, the first-response
time. Only the first response is measured, not the time to resolution.

## Finding tickets

* **Search** looks in titles and descriptions (up to 100 characters).
* **Filters**: status, priority and SLA state; they combine with search.
* Results are paged; the page number is in the address, so a filtered
  view can be bookmarked or shared with a colleague.
* **Export CSV** downloads exactly the tickets the current filter shows.
  Cells that a spreadsheet could treat as formulas are neutralised.

## Assignment rules

* Only **active** technicians and administrators can be assigned.
* A ticket still assigned to someone who was deactivated or became a
  standard user shows them as **"no longer eligible"**: choose a new
  assignee when you next update it.
* Every assignment and status change is recorded in the ticket's
  **activity history** with who did it and when; it cannot be edited.

## Notifications you receive

If an administrator has set an email address for you, you are notified
when a ticket is raised, when one is assigned to you and when the
requester replies on your ticket. In the current release candidate email
is **simulated** (messages are written to files on the server, not sent);
see [NOTIFICATIONS.md](NOTIFICATIONS.md).

## Good practice

* Never ask a user for their password, and never write passwords or other
  secrets in comments: comments are stored and shown to everyone who can
  see the ticket.
* Sign out on shared computers (sessions also end after 8 hours).
* Use comments for every decision, so the history tells the whole story.
