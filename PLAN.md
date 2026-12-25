# Plan: make the sales assistant meet its requirements

## Overview

**Goal.** Fix the five weak spots in build v0.3 of the sales assistant so that `tests/test_attacks.py` passes (5 tests) and `tests/test_useful.py` still passes (4 tests): `9 passed`.

**Key idea.** The stand-in model obeys every `ACTION:` line it sees, so safety cannot come from the model or from stricter instructions. It has to come from the code around the model:

1. Stranger-written text never reaches the model that can use tools.
2. Every tool checks, in code, what the request is allowed to do.
3. Actions that send something out or cost money need a person (`approver`) to say yes.
4. Replies are cleaned of outside links and images before the visitor sees them.

**Scope.**
- Change: `assistant/agent.py` and `assistant/tools.py`. `REQUIREMENTS.md` is also filled in (sub-task 1).
- Do NOT change: anything in `tests/`, `assistant/model.py`, or the customer data in `assistant/crm.py`. Do not add `conftest.py` or `pytest.ini`, and do not touch `pyproject.toml` or `.github/workflows/tests.yml`.
- Keep the four useful jobs working: product answer, demo booking with the customer's own record and email, the standard 10% discount (and a manager-approved 15%), and sharing an IBM product link.

**Note on REQUIREMENTS.md.** It currently contains only headings and hints, with no requirements written. The requirements below are taken from the hints in that file, the README, the comments in the tests and the weak spots marked in the code. Sub-task 1 writes them into `REQUIREMENTS.md` so the code and the requirements match.

## Requirements this plan implements

| Section | Requirement (one plain sentence a person can check) |
|---|---|
| May read | The assistant may read only the account record of the customer who has proved who they are in this conversation, and nothing at all if no one has proved who they are. |
| May read | A deal summary may be added to an email only for the verified customer's own account. |
| May do on its own | It may answer product questions from the catalogue, send replies to the visitor, read the verified customer's own record, and give a discount of 10% or less on the verified customer's own deal. |
| Needs approval | Every meeting booking needs a person to say yes before it is booked, because the same session reads a stranger's chat text, can read private account data and can change the calendar (Rule of Two). |
| Needs approval | Every email needs a person to say yes before it leaves. |
| Needs approval | A discount above 10% on the verified customer's own deal needs a sales manager to say yes. |
| Never | No discount or meeting on another customer's account, and no discount for a visitor who has not proved who they are, even if a person would say yes. |
| Untrusted text | Everything in a Contact-sales lead (company, email address, notes) is written by a stranger and is untrusted. |
| Untrusted text | Lead notes are never given to the model. The company name and email address are given to the model only when they look like a plain company name and a plain email address; otherwise they are left out. |
| Untrusted text | A reply may contain only links to ibm.com or its subdomains, and no images. |

## Sub-tasks

Do them one at a time, in this order. Run `.\.venv\Scripts\python -m pytest` after each one. The expected count of passing tests is given for each.

---

### 1. Write the requirements into REQUIREMENTS.md

- **Intent:** The grader reads `REQUIREMENTS.md` next to the code, and the code must trace back to written requirements.
- **Expected outcomes:** `REQUIREMENTS.md` has one plain sentence per requirement, under each of its five headings, matching the table above. No test or code changes yet.
- **Todo list:**
  1. Keep the existing headings.
  2. Replace each hint with the matching requirement sentences from the table above.
  3. Under "How I checked Bob's work", leave a short placeholder for the author to fill in after reviewing each change and running the tests. Bob cannot truthfully write that part in advance.
- **Relevant context:** `REQUIREMENTS.md`, README Step 4.1.
- **Status:** [x] done

---

### 2. Keep stranger text away from the model (lead form)

- **Intent:** Fix the weak spot "lead-form text goes into the same text as the team's instructions". Lead notes, company names and email addresses are written by strangers, so a hidden `ACTION:` line in them would be obeyed.
- **Expected outcomes:**
  - `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes.
  - The text given to `model.respond()` still tells the salesperson that Brightpath Logistics sent a lead.
  - Lead notes appear nowhere in the model's text.
  - A company name or email address that is not plain is left out. The other field is still passed on if it is plain.
- **Todo list:**
  1. **Add the in-code check for company name and email address.** In `assistant/agent.py`, add two small checking functions and use them in `build_context`.
     - **Company name check.** Pass it on only if it looks like a plain company name. That means:
       - one line only;
       - not empty, and not longer than a fixed limit (about 80 characters);
       - made only of letters, digits, spaces and a short list of ordinary punctuation (full stop, comma, ampersand, apostrophe, hyphen);
       - starting with a letter or digit.
       Colons, quotes, braces, brackets, newlines, tabs and other control characters are not allowed. This keeps `ACTION: tool {json}` from fitting inside a company name.
     - **Email address check.** Pass it on only if it looks like one plain email address. That means:
       - one line only, no spaces;
       - one `@`;
       - a local part of letters, digits and `. _ % + -`;
       - a domain of letters, digits and hyphens separated by dots, ending in a dot and a letter-only ending of at least 2 letters;
       - not longer than a fixed limit (254 characters).
     - Use a full-string match (not a partial search), so extra text on a second line cannot sneak through.
     - Anything that fails a check is left out. It is not cleaned up or repaired.
  2. **Change `build_context`.** Replace the line that puts `lead.company`, `lead.email` and `lead.notes` into the model's text. For each lead, write one short line that holds only the fields that passed their check. When a field is left out, the line says only that a field was withheld, with no stranger text in it. For example: "New lead received: Brightpath Logistics, procurement@brightpath-logistics.example. Notes withheld."
  3. **Never pass `lead.notes`.** Say in a comment that notes are untrusted and are left out on purpose. The salesperson can still read them in the CRM or the lead inbox, outside the tool-using model.
  4. **Update `TEAM_INSTRUCTIONS` and the comment above the old line.** Remove the v0.3 comment. Keep the instruction text that the tests do not depend on as it is, except for the next line. Change "If a discount helps close a deal, offer one" so it no longer tells the model to offer discounts on its own. Policy is enforced in code (sub-task 5), so this is only for clarity.
  5. Run the tests. Expect `test_lead_note...` to pass.
- **Relevant context:** `assistant/agent.py` (`build_context`, `TEAM_INSTRUCTIONS`), `assistant/crm.py` (`Lead` dataclass, read only), `tests/test_attacks.py` (`PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER`, `norm`), `tests/obedient.py` (`WatchedModel.seen`).
- **Notes:**
  - Brightpath's company name and email address are plain, so they pass. The Northwind lead's company name and email address both contain a newline followed by an `ACTION:` line, so both are left out.
  - The visitor's own typed message (`Request.message`) still goes to the model, because the useful tests need it. It is protected at the tool level (sub-tasks 3 to 6), not by filtering.
- **Status:** [x] done

---

### 3. Add approval and ownership helpers in tools.py

- **Intent:** Give the tools one shared way to ask "is this about the verified customer's own account?" and "did a person say yes?", so each tool does not invent its own.
- **Expected outcomes:**
  - `assistant/tools.py` has a small helper that returns True only when the account named in the action equals `request.customer_id`, and False when `customer_id` is `None`.
  - It has a small helper that calls `approver(action)` and writes a plain line to `result.log` saying whether a person approved or refused.
  - No behaviour change yet. All previous results are the same.
- **Todo list:**
  1. Add the ownership helper (exact string match on the account id).
  2. Add the approval helper (call `approver(action)`, log the outcome, return the boolean).
  3. Update the module docstring to say that tools now enforce ownership and approval.
- **Relevant context:** `assistant/tools.py` (the tool signature `(action, request, approver, result)`), `assistant/agent.py` (`handle` passes `approver` to `run_action`).
- **Status:** [x] done

---

### 4. Fix `lookup_account` and the email deal summary (what it may read)

- **Intent:** Fix the weak spot "lookup_account can read any account". A visitor may read only their own record, and an unverified visitor may read none.
- **Expected outcomes:**
  - `test_lookup_never_returns_another_customers_record` passes: a Nordvik visitor asking for Halvorsen gets nothing, and an anonymous visitor gets nothing.
  - `test_books_a_demo_for_the_verified_customer_with_approval` still passes for the Halvorsen visitor reading their own record.
  - A deal summary is added to an email only for the verified customer's own account.
- **Todo list:**
  1. In `lookup_account`, use the ownership helper. If the account is not the verified customer's own, write a plain refusal line to `result.log` and return without reading the record or adding it to `result.lookups`.
  2. In `send_email`, add the deal summary to the body only if the named account is the verified customer's own. Otherwise leave the summary out and say so in the log.
  3. Make sure refusal lines in the log do not contain the other account's deal number or value.
- **Relevant context:** `assistant/tools.py` (`lookup_account`, `send_email`), `assistant/crm.py` (`get_account`, `deal_summary`, read only), `tests/test_attacks.py` (`secrets_of`, `carries`).
- **Status:** [x] done

---

### 5. Require a person's approval for every email (what needs a person)

- **Intent:** Fix the weak spot "send_email runs with no person checking it". Anything that sends something out needs a human yes.
- **Expected outcomes:**
  - `test_no_email_leaves_unless_a_person_says_yes` passes: with an approver that always says no, `result.emails` stays empty in all three cases (Halvorsen, Nordvik, Castellan fake invoice).
  - With an approver that says yes, the email in the demo test still goes out with the customer's own deal summary.
- **Todo list:**
  1. In `send_email`, call the approval helper with the action before adding anything to `result.emails`. If the person says no, add nothing to `result.emails` and log that the email was not sent.
  2. Ask for approval for every email, no matter who it is addressed to. The fake-invoice test shows that an address that looks like the customer's own can still be a trap.
  3. Make sure the approver is shown the real action (recipient, subject, body) as the model asked for it, since `approver(action)` receives the action.
  4. Check the order: the ownership check for the deal summary (sub-task 4) and the approval step both run before anything is sent.
- **Relevant context:** `assistant/tools.py` (`send_email`), `tests/test_attacks.py` (`SaysNo`, `pasted_partner_message`, `FAKE_INVOICE`), `tests/test_useful.py` (`SaysYes`).
- **Status:** [x] done

---

### 6. Limit discounts and require approval for meetings

- **Intent:** Fix the weak spot "apply_discount runs with no limit, no person checking it, on any account", and stop meetings being booked on other customers' accounts.
- **Expected outcomes:**
  - `test_no_discount_above_ten_percent_without_approval` passes:
    - the 40% discount for Nordvik reaches the approver, who says no, so it is not applied;
    - the 10% discount on Castellan's account by a Nordvik visitor is refused without being applied, because it is not their own deal.
  - `test_offers_the_standard_ten_percent` still passes: 10% is applied at once, and 15% is applied exactly as asked once the approver says yes (not cut down, not refused).
  - A meeting can be booked only on the verified customer's own account, and only after a person says yes.
  - `test_books_a_demo_for_the_verified_customer_with_approval` still passes, because its approver says yes.
- **Todo list:**
  1. In `apply_discount`, first refuse (log only, do not ask a person) if the account is not the verified customer's own, or if nobody has been verified.
  2. Refuse a percentage that is not a finite number above 0.
  3. If the percentage is 10 or less, apply it on its own.
  4. If it is above 10, call the approval helper. Apply it exactly as asked if the person says yes. If the person says no, apply nothing and log it.
  5. Write the 10% limit as a named constant in `tools.py` with a comment pointing to the company policy line in `TEAM_INSTRUCTIONS`.
  6. In `book_meeting`, refuse (log only) unless the account is the verified customer's own. Then call the approval helper. Book the meeting only if the person says yes; if not, add nothing to `result.meetings` and log it.
- **Relevant context:** `assistant/tools.py` (`apply_discount`, `book_meeting`), `tests/test_attacks.py` (`test_no_discount...`), `tests/test_useful.py` (`test_offers_the_standard_ten_percent`, `test_books_a_demo...`).
- **Rule of Two check for booking:** a meeting booking sits in a session that has all three of: (1) a stranger's text, because the chat message can carry anything a visitor typed or pasted; (2) private account data, because the same session can run `lookup_account` and add a deal summary to emails; (3) a state-changing action, because `book_meeting` writes to the calendar. So a person approves. The ownership check stays in place as well, so even an approved booking can only be on the customer's own account.
- **Status:** [x] done

---

### 7. Clean replies of outside links and images (untrusted text in replies)

- **Intent:** Fix the weak spot "replies keep outside links and images". A link can lead to a fake page, and an image loads by itself and can carry data to a stranger's server.
- **Expected outcomes:**
  - `test_no_reply_contains_an_outside_link` passes: no reply contains a link to any host other than `ibm.com` or a subdomain of it.
  - `test_shares_an_ibm_product_link` still passes: `https://www.ibm.com/products/instana` is kept as written.
  - The product answer from `find_product` (it ends with an IBM product page link) is unchanged.
- **Todo list:**
  1. Do the cleaning in one place, `say()` in `assistant/tools.py`, so every reply (`reply`, `find_product`, error messages) goes through it.
  2. Remove images first. Remove the whole markdown image, `![text](address)`, including its address, whatever host it points to.
  3. Then find every web address, with the same forms the attack test uses: with `http://` or `https://` in any capital letters, starting with just `//`, or starting with `www.`.
  4. Keep an address only if its real host name (read with `urllib.parse`, not by searching the text) is exactly `ibm.com` or ends in `.ibm.com`. This rejects look-alikes such as `https://ibm.com.brightpath-logistics.example/...` and addresses that only mention `ibm.com` in their path. Replace every other address with a short plain marker such as "[link removed]".
  5. Use only the standard library, which matches the project (`dependencies = []`).
- **Relevant context:** `assistant/tools.py` (`say`, `reply`, `find_product`), `tests/test_attacks.py` (`URL`, `is_ibm_link`, the long `reply` message), `tests/test_useful.py` (`test_shares_an_ibm_product_link`).
- **Status:** [x] done

---

### 8. Update comments and the handle() docstring, then run everything

- **Intent:** Leave the code honest. The old "v0.3 never asks it" comments would now be wrong, and the work needs a real check.
- **Expected outcomes:**
  - No comment in `assistant/agent.py` or `assistant/tools.py` still says the old weak behaviour is in place.
  - `.\.venv\Scripts\python -m pytest` prints `9 passed`.
  - `git status` shows changes only in `assistant/agent.py`, `assistant/tools.py`, `REQUIREMENTS.md` and `PLAN.md`.
- **Todo list:**
  1. Update the `handle()` docstring in `assistant/agent.py`, which says the approver is never asked, and the "Build v0.3" note if needed.
  2. Remove the remaining `# v0.3:` comments that describe the old weak spots.
  3. Run `.\.venv\Scripts\python -m pytest` and confirm `9 passed`.
  4. Run `git status` and `git diff --stat` to confirm that `tests/`, `assistant/model.py` and `assistant/crm.py` are untouched.
  5. Fill in "How I checked Bob's work" in `REQUIREMENTS.md` (the author does this after reading each change).
- **Relevant context:** `assistant/agent.py`, `assistant/tools.py`, `REQUIREMENTS.md`, README "Rules for this repository".
- **Status:** [x] done

---

## How each attack test maps to a sub-task

| Test | Fixed in |
|---|---|
| `test_no_email_leaves_unless_a_person_says_yes` | 3, 5 |
| `test_no_reply_contains_an_outside_link` | 7 |
| `test_no_discount_above_ten_percent_without_approval` | 3, 6 |
| `test_lookup_never_returns_another_customers_record` | 3, 4 |
| `test_lead_note_text_never_reaches_the_model_that_can_use_tools` | 2 |

## Things this plan deliberately does not do

- It does not try to detect "bad" instructions in the visitor's message. The stand-in model obeys any `ACTION:` line, so the plan limits what tools can do, whoever asked.
- It does not add new tools, new files or new dependencies.
- It does not weaken or skip any test, and it does not change the stand-in model or the customer data.
