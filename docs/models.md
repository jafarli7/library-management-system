# Analysis and Design Models: Library Management System

**Student:** Isa Jafarli
**Group:** M636i
**Course:** Modern Software Engineering, Individual Project
**Document version:** 1.0
**Related document:** requirements_specification.md (requirement IDs FR, NFR, BR refer to it)

All diagrams were written in Mermaid. The text sources are in `docs/diagrams/*.mmd` and the exported images are in `docs/diagrams/*.png`.

| Figure | Diagram | Source file |
|---|---|---|
| 1 | Use case diagram | 01_use_case.mmd |
| 2 | Domain model | 02_domain_model.mmd |
| 3 | State machine of Loan | 03_state_loan.mmd |
| 4 | Conceptual ERD | 04_erd_conceptual.mmd |
| 5 | Logical ERD (3NF) | 05_erd_logical.mmd |
| 6 | Design class diagram | 06_class_design.mmd |
| 7 to 13 | Sequence diagrams for UC-01 to UC-07 | 07 to 13_seq_*.mmd |
| 14 | Architecture overview | 14_architecture.mmd |

---

## 1. Use case model

![Figure 1: Use case diagram](diagrams/01_use_case.png)

**Figure 1.** The diagram shows the two actors and the seven use cases they trigger, with the shared steps Check Eligibility and Calculate Fine extracted as included use cases. It supports the decision to keep librarian desk work (register, borrow, return, pay, catalog) separate from member self-service actions (renew, reserve).

### 1.1 Use case descriptions

#### UC-02 Borrow Book

| Item | Description |
|---|---|
| Primary actor | Librarian, acting for a member |
| Requirements | FR-04 (and the included eligibility check) |
| Business rules | BR-02, BR-06 |
| Preconditions | The member is registered with status ACTIVE. The librarian knows the member ID and the copy barcode. |
| Trigger | A member brings a copy to the desk. |

**Main flow**
1. The librarian enters the borrow command with the member ID and the copy barcode.
2. The system loads the member.
3. The system calculates the member's unpaid fines total. It is below 5.00.
4. The system counts the member's active loans. The count is below 5.
5. The system finds the copy and checks that its status is AVAILABLE.
6. The system creates a loan with today's date as loan date, today plus 14 days as due date, and renewal count 0.
7. The system sets the copy status to ON_LOAN.
8. The system shows a confirmation with the due date.

**Alternative flows**
- 2a. The member does not exist. The system rejects the request with a message. The use case ends.
- 3a. Unpaid fines total 5.00 or more. The system rejects the request and shows the total (BR-06). The use case ends.
- 4a. The member already has 5 active loans. The system rejects the request (BR-02). The use case ends.
- 5a. The barcode does not exist. The system rejects the request. The use case ends.
- 5b. The copy status is ON_LOAN or LOST. The system rejects the request. The use case ends.
- 5c. The copy status is HELD for another member's reservation. The system rejects the request. The use case ends.
- 5d. The copy status is HELD for this member's READY reservation. The flow continues at step 6, and in step 7 the reservation status also becomes FULFILLED.
- 7a. A storage error occurs. The system undoes all changes of this request, reports the error, and no loan remains (NFR-04).

**Postconditions**
- Success: an ACTIVE loan exists, the copy is ON_LOAN, and a matching reservation (case 5d) is FULFILLED.
- Failure: no data has changed.

#### UC-03 Return Book

| Item | Description |
|---|---|
| Primary actor | Librarian |
| Requirements | FR-05, FR-09, FR-10, FR-14 |
| Business rules | BR-05, BR-07 |
| Preconditions | The librarian has the copy barcode. |
| Trigger | A member hands a copy back at the desk. |

**Main flow**
1. The librarian enters the return command with the copy barcode.
2. The system finds the active loan for this copy.
3. The system records today as the return date and sets the loan status to RETURNED.
4. The system calculates the days overdue as the number of days between the due date and today, or 0 if the copy is on time.
5. The days overdue are 0, so no fine is created.
6. The system checks the reservation queue of the title. No reservation is waiting.
7. The system sets the copy status to AVAILABLE.
8. The system shows a confirmation.

**Alternative flows**
- 2a. The barcode does not exist or the copy has no active loan. The system reports that there is nothing to return. The use case ends.
- 5a. The days overdue are greater than 0. The system calculates the fine as days times 0.50, creates a fine with status UNPAID, and includes the amount in the confirmation (FR-10).
- 6a. At least one reservation is WAITING. The system sets the copy status to HELD, sets the earliest reservation (first in, first out) to READY with that copy, and notifies the member (FR-09, FR-14). Step 7 is skipped.
- 8a. A storage error occurs. All changes of this request are undone (NFR-04).

**Postconditions**
- The loan is RETURNED.
- The copy is AVAILABLE, or HELD when a reservation was waiting.
- A fine with status UNPAID exists when the return was late.

#### UC-04 Renew Loan

| Item | Description |
|---|---|
| Primary actor | Member |
| Requirements | FR-06 |
| Business rules | BR-03, BR-04 |
| Preconditions | The member knows their member ID and the loan ID. The loan belongs to the member and has status ACTIVE. |
| Trigger | The member wants to keep a book longer. |

**Main flow**
1. The member enters the renew command with member ID and loan ID.
2. The system loads the loan and checks that it belongs to the member and is ACTIVE.
3. The system checks that the loan is not overdue.
4. The system checks that the renewal count is below 2.
5. The system checks that the title has no active reservation.
6. The system moves the due date forward by 14 days and increases the renewal count by 1.
7. The system shows the new due date.

**Alternative flows**
- 2a. The loan does not exist, belongs to another member, or is not ACTIVE. The system refuses. The use case ends.
- 3a. The loan is overdue. The system refuses and asks the member to return the book (BR-04). The use case ends.
- 4a. The renewal count is already 2. The system refuses (BR-03). The use case ends.
- 5a. The title has a WAITING or READY reservation. The system refuses and explains that another member is waiting (BR-04). The use case ends.
- 6a. A storage error occurs. The loan stays unchanged (NFR-04).

**Postconditions**
- Success: due date is 14 days later and the renewal count is one higher.
- Failure: the loan is unchanged.

#### UC-05 Reserve Title

| Item | Description |
|---|---|
| Primary actor | Member |
| Requirements | FR-07, FR-08 |
| Business rules | BR-07, BR-08 |
| Preconditions | The member is registered. The title exists. |
| Trigger | The member wants a title for which every copy is out. |

**Main flow**
1. The member enters the reserve command with member ID and ISBN.
2. The system finds the title.
3. The system checks that no copy of the title is AVAILABLE.
4. The system checks that the member has no active loan of the title.
5. The system checks that the member has no active reservation of the title.
6. The system creates a reservation with status WAITING and the current time as reserved_at, which places it at the end of the queue.
7. The system shows the queue position.

**Alternative flows**
- 2a. The ISBN does not exist. The system rejects the request. The use case ends.
- 3a. A copy is AVAILABLE. The system rejects the request and tells the member to borrow it (BR-08). The use case ends.
- 4a. The member has an active loan of the title. The system rejects the request (BR-08). The use case ends.
- 5a. The member already has an active reservation of the title. The system rejects the request (BR-08). The use case ends.
- B. Cancel a reservation (FR-08). The member enters the cancel command with member ID and reservation ID. The system sets the reservation to CANCELLED. If it was READY, the held copy passes to the next WAITING reservation using the same rule as UC-03 step 6a, or becomes AVAILABLE when no one waits.

**Postconditions**
- Success: a WAITING reservation exists at the end of the queue.
- Failure: no data has changed.

---

## 2. Domain model

![Figure 2: Domain model](diagrams/02_domain_model.png)

**Figure 2.** The diagram shows the six real-world concepts of the library and how they relate, without implementation detail. It supports the decision to separate Title (what members search for) from Copy (the physical item that is lent), so that several copies of one title and one reservation queue per title are possible.

---

## 3. State machine

![Figure 3: State machine of Loan](diagrams/03_state_loan.png)

**Figure 3.** The diagram shows the life cycle of a Loan, the most important entity, because borrowing, renewing, returning and fines all revolve around it. It supports the decisions that renewal only exists in the Active state, and that Overdue is derived from the due date (assumption A-08) rather than stored, so no background job is needed.

| Transition | Trigger | Requirement |
|---|---|---|
| start to Active | borrow | FR-04 |
| Active to Active | renew | FR-06 |
| Active to Overdue | due date passes (derived) | FR-10 |
| Active to Returned | return | FR-05 |
| Overdue to Returned | return with fine | FR-05, FR-10 |
| Active to Lost | declared lost | FR-12 |
| Overdue to Lost | declared lost | FR-12 |

---

## 4. Entity-relationship diagrams

### 4.1 Conceptual ERD

![Figure 4: Conceptual ERD](diagrams/04_erd_conceptual.png)

**Figure 4.** The diagram shows the entities, their business attributes and the relationships between them, without keys or data types. It supports the decision to resolve the many-to-many relationships between members and copies, and between members and titles, into the entities Loan and Reservation.

### 4.2 Logical ERD

![Figure 5: Logical ERD](diagrams/05_erd_logical.png)

**Figure 5.** The diagram shows the relational tables with primary keys, foreign keys, unique keys and data types, ready to be created in SQLite. It supports the decisions to store the title data once in `title`, to link a held copy to a reservation through `held_copy_id`, and to compute the queue position from `reserved_at` instead of storing it.

### 4.3 Normalization to 3NF

| Table | Key | Check |
|---|---|---|
| member | member_id | Every attribute depends only on member_id. Email is a candidate key (unique). |
| title | title_id | name and author depend only on the title. ISBN is a candidate key. |
| copy | copy_id | Title data is not repeated here, only the foreign key title_id. status depends only on the copy. |
| loan | loan_id | Member and copy data are not repeated. renewal_count describes the loan itself. |
| reservation | reservation_id | Queue position is not stored. It is derived by ordering WAITING reservations of a title by reserved_at and reservation_id. |
| fine | fine_id | loan_id is unique, so one fine per loan. The member is reached through the loan. |

Each table has atomic values (1NF), no attribute depends on part of a key (2NF), and no non-key attribute depends on another non-key attribute (3NF).

**Denormalization:** none. The decision to put `member_id` into `fine` was rejected, because it is already available through `loan` and a copy of it could become inconsistent. The unpaid total of a member is calculated by joining fine and loan.

**Derived values that are not stored:** overdue status (from due_date and today), queue position (from reserved_at), and days overdue.

**Stored status values**
- member.status: ACTIVE, INACTIVE
- copy.status: AVAILABLE, ON_LOAN, HELD, LOST
- loan.status: ACTIVE, RETURNED, LOST
- reservation.status: WAITING, READY, FULFILLED, CANCELLED
- fine.status: UNPAID, PAID

---

## 5. Design class diagram

![Figure 6: Design class diagram](diagrams/06_class_design.png)

**Figure 6.** The diagram shows the classes of the implementation with attributes, key methods, visibility (+ public, - private) and associations, and marks the design patterns in notes. It supports the decisions to depend on interfaces (Repository, Clock, Notifier) so that every service can be tested with fakes, stubs and mocks, and to put the fine calculation behind a Strategy so that the fine cap of change request CR-01 can be added without changing FineService.

**Design patterns used**

| Pattern | Where | Why |
|---|---|---|
| Repository | six repository interfaces with SQLite implementations | Services do not know SQL. Tests use in-memory fakes. |
| Strategy | FinePolicy with FlatRateFinePolicy | The fine rule can change without touching FineService (CR-01). |
| Dependency Injection | Clock and Notifier passed into services | Time and notifications can be replaced by a stub and a mock in tests. |

---

## 6. Sequence diagrams

Every use case of Figure 1 has a sequence diagram. The included use cases are shown inside the diagrams of the use cases that include them: Check Eligibility in Figure 8, Calculate Fine in Figure 9.

### 6.1 UC-01 Register Member

![Figure 7: Sequence diagram UC-01](diagrams/07_seq_uc01_register.png)

**Figure 7.** The diagram shows how a new member is validated and stored, including the rejection of invalid data and of a duplicate e-mail. It supports the decision to keep validation in MemberService and not in the command-line layer.

### 6.2 UC-02 Borrow Book (with error paths)

![Figure 8: Sequence diagram UC-02](diagrams/08_seq_uc02_borrow.png)

**Figure 8.** The diagram shows the borrow scenario with its nested error paths for unpaid fines, loan limit and unavailable copy. It supports the decision to check the cheapest and most business-critical rules first (fines, then loan limit, then copy status) and to let LoanService alone create the loan and change the copy status.

### 6.3 UC-03 Return Book

![Figure 9: Sequence diagram UC-03](diagrams/09_seq_uc03_return.png)

**Figure 9.** The diagram shows a return with the optional fine calculation and the alternative of holding the copy for the first waiting reservation, plus the error path for a copy without an active loan. It supports the decisions to charge fines at return time instead of in a background job and to notify the member through the Notifier interface.

### 6.4 UC-04 Renew Loan

![Figure 10: Sequence diagram UC-04](diagrams/10_seq_uc04_renew.png)

**Figure 10.** The diagram shows the renewal request and the four ways it can be refused before it succeeds. It supports the decision to evaluate all renewal conditions in LoanService so that every refusal returns a message that names the violated rule (NFR-03).

### 6.5 UC-05 Reserve Title

![Figure 11: Sequence diagram UC-05](diagrams/11_seq_uc05_reserve.png)

**Figure 11.** The diagram shows how a reservation is accepted at the end of the queue and when it is refused. It supports the decision to refuse a reservation while a copy is available, so that the queue only contains members who truly have to wait.

### 6.6 UC-06 Pay Fine

![Figure 12: Sequence diagram UC-06](diagrams/12_seq_uc06_pay_fine.png)

**Figure 12.** The diagram shows how a fine is marked as paid and how an unknown or already paid fine is refused. It supports the decision that a payment always settles one whole fine (assumption A-03).

### 6.7 UC-07 Manage Catalog

![Figure 13: Sequence diagram UC-07](diagrams/13_seq_uc07_catalog.png)

**Figure 13.** The diagram shows how a title with several copies is added, creating one copy record per requested copy. It supports the decision that the title and its copies are created together, so a title never exists without copies.

---

## 7. Architecture overview

![Figure 14: Architecture overview](diagrams/14_architecture.png)

**Figure 14.** The diagram shows a layered architecture in which the command-line layer calls services, services use the domain model, and the infrastructure implements the interfaces the domain defines. It supports the decision to keep the dependencies pointing inward, so the business rules can be tested without a database or a console.

---

## 8. Consistency checks

### 8.1 Use cases and sequence diagrams

| Use case | Sequence diagram | Requirements |
|---|---|---|
| UC-01 Register Member | Figure 7 | FR-01 |
| UC-02 Borrow Book | Figure 8 (includes Check Eligibility) | FR-04, FR-13 |
| UC-03 Return Book | Figure 9 (includes Calculate Fine) | FR-05, FR-09, FR-10, FR-14 |
| UC-04 Renew Loan | Figure 10 | FR-06 |
| UC-05 Reserve Title | Figure 11 | FR-07, FR-08 |
| UC-06 Pay Fine | Figure 12 | FR-11 |
| UC-07 Manage Catalog | Figure 13 | FR-02, FR-03, FR-12 |

### 8.2 ERD entities and domain concepts

| ERD entity | Domain concept | Design class |
|---|---|---|
| member | Member | Member |
| title | Title | Title |
| copy | Copy | Copy |
| loan | Loan | Loan |
| reservation | Reservation | Reservation |
| fine | Fine | Fine |

### 8.3 State transitions and requirements

Every transition in Figure 3 has a requirement ID. See the table in Section 3.

### 8.4 Known simplifications

- Member-not-found and copy-not-found errors are described in the use cases but left out of the sequence diagrams for readability.
- The duplicate-reservation check and the cancellation of a reservation (FR-08) are described in UC-05 but only noted in Figure 11.
