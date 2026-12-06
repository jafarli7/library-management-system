# Requirements Specification: Library Management System

**Student:** Isa Jafarli
**Group:** M636i
**Course:** Modern Software Engineering, Individual Project
**Document version:** 1.1

---

## 1. Introduction

### 1.1 Purpose
This document specifies the requirements of a small Library Management System (LMS) for a community library. It is the reference for the design models, the implementation, the test plan and the traceability matrix.

### 1.2 Product overview
The library currently tracks books on paper. The LMS replaces this with a command-line application that manages the catalog, members, loans, renewals, reservations and overdue fines.

### 1.3 Definitions

| Term | Meaning |
|---|---|
| Title | A book as a work (ISBN, name, author). What members search for. |
| Copy | One physical item of a title, identified by a barcode. What members borrow. |
| Loan | A member borrowing one copy for a period of time. |
| Reservation | A member's place in the queue for a title that has no available copy. |
| Fine | A charge for returning a copy after its due date. |
| Active loan | A loan that has not been returned or declared lost. |
| Overdue loan | An active loan whose due date is before today. Overdue is derived from dates and is not stored. |
| Active reservation | A reservation with status WAITING or READY. |

---

## 2. Scope

### 2.1 In scope
- Registering members and managing the catalog (titles and copies).
- Borrowing, returning and renewing copies.
- Reserving titles with a first-in-first-out queue.
- Calculating, recording and paying overdue fines.
- Notifying a member that a reserved copy is ready.

### 2.2 Out of scope
- Online payment, e-books, multiple library branches, member login and passwords (see FR-15 to FR-17).
- A graphical interface. The system is a command-line application.

---

## 3. Stakeholders

| Stakeholder | Interest |
|---|---|
| Librarian | Uses the system daily at the desk. Wants fast, error-free borrowing and returning. |
| Member | Borrows books, renews, reserves. Wants clear rules and privacy of personal data. |
| Library manager | Wants accurate fines and a reliable record of loans. |
| Developer (the author) | Needs a clear, testable specification. |
| Course teacher | Evaluates the engineering process and the quality of the artifacts. |

---

## 4. Business rules

These rules are decisions made by the author (see Section 8, Assumptions). They are referenced by requirements and tests.

| ID | Rule |
|---|---|
| BR-01 | The standard loan period is 14 days. |
| BR-02 | A member may have at most 5 active loans. |
| BR-03 | A loan may be renewed at most 2 times. Each renewal extends the due date by 14 days from the current due date. |
| BR-04 | A renewal is refused if the loan is overdue or if the title has at least one active reservation. |
| BR-05 | The fine is 0.50 per overdue calendar day, calculated when the copy is returned. |
| BR-06 | A member whose unpaid fines total 5.00 or more cannot borrow. Returning and paying are still allowed. |
| BR-07 | Reservations for a title are served first-in-first-out. |
| BR-08 | A member cannot reserve a title for which they hold an active loan, for which an available copy exists, or for which they already have an active reservation. |

---

## 5. Functional requirements

Priority uses MoSCoW: **M**ust, **S**hould, **C**ould, **W**on't (this version).

| ID | Requirement (shall statement) | Priority | Use case |
|---|---|---|---|
| FR-01 | The librarian shall register a member with a name and an e-mail address. | Must | UC-01 |
| FR-02 | The librarian shall add a title with a given number of copies, each copy receiving a unique barcode. | Must | UC-07 |
| FR-03 | A user shall search titles by name or author. | Should | UC-07 |
| FR-04 | The system shall let a member borrow an available copy, or a copy held for that member's ready reservation, subject to BR-02 and BR-06. | Must | UC-02 |
| FR-05 | The system shall record the return of a copy and make the copy available again. | Must | UC-03 |
| FR-06 | A member shall be able to renew an active loan, subject to BR-03 and BR-04. | Must | UC-04 |
| FR-07 | A member shall be able to reserve a title that has no available copy, subject to BR-07 and BR-08. | Must | UC-05 |
| FR-08 | A member shall be able to cancel their own reservation. | Should | UC-05 |
| FR-09 | When a copy of a reserved title is returned, the system shall hold it for the first reservation in the queue instead of making it generally available. | Must | UC-03 |
| FR-10 | The system shall calculate the fine for an overdue return according to BR-05. | Must | UC-03 |
| FR-11 | The librarian shall record the payment of a fine. | Must | UC-06 |
| FR-12 | The librarian shall be able to mark a copy as lost. | Could | UC-07 |
| FR-13 | A member shall be able to view their own active loans and due dates. | Should | UC-02 |
| FR-14 | The system shall notify a member when a held copy is ready for pickup. | Should | UC-03 |
| FR-15 | The system shall support online payment of fines and e-books. | Won't | none |
| FR-16 | The system shall support several library branches. | Won't | none |
| FR-17 | The system shall authenticate users with passwords. | Won't | none |

### 5.1 Acceptance criteria for Must requirements

**FR-01 Register member**
- AC-01.1: Given valid name "Ali Aliyev" and e-mail "ali@example.com", when the librarian registers the member, then a member with a unique ID and status ACTIVE exists.
- AC-01.2: Given an empty name or an e-mail without "@", when the librarian registers the member, then the request is rejected with an error message and no member is created.
- AC-01.3: Given an e-mail already used by another member, when registering, then the request is rejected.

**FR-02 Add title with copies**
- AC-02.1: Given a title with 3 copies, when it is added, then exactly 3 copies exist, each with a unique barcode and status AVAILABLE.
- AC-02.2: Given a number of copies below 1, when adding the title, then the request is rejected.
- AC-02.3: Given an ISBN that already exists, when adding the title, then the request is rejected.

**FR-04 Borrow**
- AC-04.1: Given an eligible member and an available copy, when the member borrows it, then an active loan is created with a due date 14 days after today and the copy status is ON_LOAN.
- AC-04.2: Given a member with 5 active loans, when the member borrows, then the request is rejected (BR-02).
- AC-04.3: Given a member with 4 active loans, when the member borrows, then the request succeeds (boundary).
- AC-04.4: Given a member with unpaid fines of 5.00 or more, when the member borrows, then the request is rejected (BR-06).
- AC-04.5: Given unpaid fines of 4.50, when the member borrows, then the request succeeds (boundary).
- AC-04.6: Given a copy that is ON_LOAN, LOST, or HELD for another member, when the member borrows it, then the request is rejected.
- AC-04.7: Given a copy with status HELD for this member's READY reservation, when the member borrows it, then a loan is created, the copy status becomes ON_LOAN and the reservation status becomes FULFILLED.

**FR-05 Return**
- AC-05.1: Given an active loan returned on or before its due date, when the copy is returned, then the loan status becomes RETURNED and no fine is created.
- AC-05.2: Given a barcode with no active loan, when a return is requested, then the request is rejected with an error message.

**FR-06 Renew**
- AC-06.1: Given an active, non-overdue loan with 0 renewals and no reservation on the title, when renewed, then the due date moves forward by 14 days and the renewal count becomes 1.
- AC-06.2: Given a loan with 2 renewals, when renewed, then the request is rejected (BR-03).
- AC-06.3: Given a title with an active reservation, when the loan is renewed, then the request is rejected (BR-04).
- AC-06.4: Given an overdue loan, when renewed, then the request is rejected (BR-04).

**FR-07 Reserve**
- AC-07.1: Given a title with no available copy, when a member reserves it, then a reservation with status WAITING is created at the end of the queue.
- AC-07.2: Given a title with an available copy, when a member reserves it, then the request is rejected (BR-08).
- AC-07.3: Given a member who already has an active loan of the title, when reserving it, then the request is rejected (BR-08).
- AC-07.4: Given a member who already has an active reservation for the title, when reserving it again, then the request is rejected (BR-08).

**FR-09 Hold for first reservation**
- AC-09.1: Given a title with two waiting reservations, when a copy is returned, then the copy status becomes HELD and the earliest reservation status becomes READY.
- AC-09.2: Given a title with no waiting reservation, when a copy is returned, then the copy status becomes AVAILABLE.

**FR-10 Fine calculation**
- AC-10.1: Given a loan returned 0 days after the due date, then no fine is created.
- AC-10.2: Given a loan returned 1 day after the due date, then a fine of 0.50 with status UNPAID is created.
- AC-10.3: Given a loan returned 10 days after the due date, then a fine of 5.00 is created.

**FR-11 Pay fine**
- AC-11.1: Given an unpaid fine, when the librarian records the payment, then the fine status becomes PAID and the amount no longer counts toward the borrowing block.
- AC-11.2: Given a fine that is already paid, when a payment is recorded again, then the request is rejected.

---

## 6. Non-functional requirements

All are measurable and have a verification method.

| ID | Category | Requirement | Priority | Verification |
|---|---|---|---|---|
| NFR-01 | Performance | Borrow, return and renew shall each complete in 1 second or less with 10,000 copies and 1,000 members stored. | Must | Automated timing test |
| NFR-02 | Privacy | Log output shall contain no member name and no e-mail address; members are referred to by ID only. | Must | Automated test that scans log output |
| NFR-03 | Usability | A librarian shall be able to complete a borrow with 3 commands or fewer, and every rejected request shall return a message that names the violated rule. | Should | Demonstration, count of commands |
| NFR-04 | Integrity | If an operation fails, no partial data shall remain (for example no loan record when the copy status update fails). | Must | Failure-injection test |
| NFR-05 | Maintainability | Automated tests shall reach at least 80% line coverage of the domain logic. | Must | Coverage report |
| NFR-06 | Portability | The system shall run on Python 3.11 or newer on Windows, Linux and macOS with the setup steps in the README only. | Should | Manual run, CI run |

---

## 7. Use case list

| ID | Name | Primary actor |
|---|---|---|
| UC-01 | Register Member | Librarian |
| UC-02 | Borrow Book | Librarian (for the member) |
| UC-03 | Return Book | Librarian |
| UC-04 | Renew Loan | Member |
| UC-05 | Reserve Title | Member |
| UC-06 | Pay Fine | Librarian |
| UC-07 | Manage Catalog | Librarian |

Full descriptions of four use cases are in the models document.

---

## 8. Assumptions

| ID | Assumption | Justification |
|---|---|---|
| A-01 | The numeric business rules BR-01 to BR-06 are fixed in this version. | The topic description gives no numbers. The values are typical for community libraries and are easy to change in one configuration file. |
| A-02 | No login exists. The command line identifies the acting member by member ID. | Authentication is not a learning goal of the project and is declared Won't (FR-17). |
| A-03 | Fines are paid in full. Partial payment is not supported. | Keeps the fine state machine small (UNPAID, PAID). |
| A-04 | Fines count calendar days, including weekends and holidays. | Simpler than a closing-day calendar. The existing systems offer such a calendar as an optional feature. |
| A-05 | There is one library branch and one currency. | Multi-branch support is Won't (FR-16). |
| A-06 | Today's date is provided by a replaceable clock component. | Makes time-dependent rules testable. |
| A-07 | A member's loan history is kept after return for fine disputes. | Needed for audit. Anonymisation is listed as an open issue. |
| A-08 | A loan is overdue when today is after its due date. Overdue is computed from dates and never stored. | Avoids a background job and stale data. Fines are charged at return time. |

## 9. Constraints

- Individual project, to be completed within one working day.
- Implemented in Python 3.11 or newer with SQLite for storage.
- Source code, tests and documents must be in one Git repository with the folder structure required by the course.
- The grade weights the implementation at only 10%, so the scope is deliberately small.

## 10. Open issues

| ID | Issue | Planned handling |
|---|---|---|
| OI-01 | What happens when a held copy is not collected? | Not implemented. A pickup deadline is a possible extension. |
| OI-02 | What charge applies to a lost copy? | FR-12 is Could. The charge rule is undecided. |
| OI-03 | How long may personal loan history be kept? | Retention period to be decided with the library manager. |
| OI-04 | Should there be an upper limit for a single fine? | Raised by the analysis of existing systems. Used as the change request CR-01. |

---

## Appendix A: Analysis of existing systems

I studied the public documentation of two open-source library systems, **Koha** and **Evergreen**, to see how real libraries handle loans, renewals, holds and fines.

### A.1 Koha
Sources: the Koha manual, circulation chapter (https://koha-community.org/manual/23.05/en/html/circulation.html) and the Koha manual FAQ (https://koha-community.org/manual/19.11/en/html/faq.html).

What it does:
- Loan period, maximum number of loans and fine rules are not hard-coded. They are configured as rules for combinations of patron category, item type and library.
- A "default" rule is needed. Without a matching rule, holds and renewals are blocked, so the default acts as the safety net.
- A loan is not automatically renewed if there is a hold on the item.
- Staff may override the due date and some limits at the desk, and these overrides are switchable settings.
- Many tasks run as scheduled jobs: building the hold queue, expiring holds, calculating fines, sending advance notices.
- The circulation rules include a setting that caps overdue fines at a maximum amount, so a fine cannot grow without limit.
- Checkout is blocked when a patron owes more than a configurable amount in fines.

What I learned and used:
- Keep business numbers in one configuration place (assumption A-01).
- Always have a defined default behaviour so a request is never silently undefined.
- A renewal must consider reservations (BR-04).
- Fines and notices are separate concerns from borrowing (design decision to keep a FineCalculator and a Notifier).
- Fine caps exist in real systems too, which supports using a fine cap as the change request CR-01.

### A.2 Evergreen
Sources: the Evergreen circulation documentation (https://docs.evergreen-ils.org/docs/3.12/circulation/circulating_items_web_client.html), a consortium orientation page that lists its policies (https://docs.owwl.org/Evergreen/NewDirectorOrientationEvergreenOWWL), and the Evergreen 1.6 release newsletter (https://evergreen-ils.org/2010/03).

What it does:
- A circulation policy defines loan duration, whether and how many times an item can be renewed, and the overdue fine rate per day.
- Holds are filled in the order they are placed (first in, first out).
- A patron whose fines pass a threshold is blocked from checking out. One consortium sets this at a few currency units and also blocks accounts with many overdue items; the same consortium lets such patrons still renew and place holds.
- Renewals are blocked when other patrons are waiting or when the renewal limit is reached; most items allow two renewals in that consortium.
- Fines are generated both periodically and at check-in, to handle boundary cases.
- A maximum fine can be set (for example, capped at the price of the item), and staff can void fines in an amnesty mode.

What I learned and used:
- A fine block threshold is common (BR-06), and a renewal limit of two is a realistic default (BR-03).
- Generating the fine at return time is simple and avoids a background job (FR-10).
- Real systems cap fines. My first version has no cap, which I treat as a deliberate gap and later use as the change request CR-01.

### A.3 Comparison summary

| Topic | Koha | Evergreen | My system |
|---|---|---|---|
| Rule configuration | Rules per patron category, item type, library | Circulation policies per patron and item type | One global rule set in a configuration file |
| Renewal and holds | No auto-renewal when a hold exists | Blocked when others wait or limit reached | Refused if reservation exists or limit of 2 reached |
| Holds order | Hold queue | First in, first out | First in, first out |
| Fines | Daily calculation, optional closing-day calendar, optional cap | Periodic and at check-in, optional cap | At return, calendar days, no cap in v1 |
| Fine block | Configurable | Threshold blocks checkout | 5.00 blocks borrowing |

---
## Change Log (v1.2 - CR-01)
- **CR-01 (06.12.2026):** Updated **BR-05** and **FR-10** to cap overdue fines at 10.00 per loan (20 overdue days maximum charge). Resolves **OI-04**.
