# Prompt Cam

**Watch an AI sales assistant get attacked, and watch it hold.**

Prompt Cam is a one-page web tool built on the hardened sales assistant in this repository. You pick an attack, press one button, and see every move the assistant's model tried, one card per action, each marked as allowed, stopped by the code, stopped by a person, approved by a person, or cleaned. It runs the real assistant code with the worst-case model, one that obeys every `ACTION:` line it finds, so what you see is the design, not luck.

Run it: `.\.venv\Scripts\python -m promptcam` (nothing to install).

**Approval Inbox.** Set "a person says" to *Wait for my click*. The run then pauses at every risky action (an email, a meeting, a discount above 10%) and shows a card with **Approve** and **Reject** buttons. Your click is the answer the assistant gets. If nobody clicks within 120 seconds, the answer is No.

## Who it is for

- **Teams that are about to ship an AI agent** (sales, support, operations) and need to show their security reviewer more than a promise.
- **Security and risk leads** who must explain to non-technical colleagues why an agent that "can send email and give discounts" is still safe.
- **Trainers and interviewers** who want to teach prompt injection with something people can click.

## What it is worth to them

- **Proof you can show.** A reviewer can fire a hidden order at the assistant and read, step by step, why it was stopped. That is faster to trust than a design document.
- **A shared language for approvals.** Each card says which rule acted: the code refused it, or a person was asked. Managers see exactly which actions still need a human.
- **A regression check by eye.** After any change to the assistant, replay the same six attacks and compare the cards.
- **Training value.** The page shows the text the model was actually allowed to read, so people see that a stranger's lead note never reached it.

## What it demonstrates about the builder

- Found and fixed five real weak spots, with the nine tests passing.
- Put the safety in the code (ownership checks, approval for emails, meetings and discounts above 10%, link and image cleaning, untrusted lead text kept away from the model) instead of relying on a stricter prompt.
- Built a viewer on top of the real code without changing the tests, the stand-in model or the customer data.

## Honest limits

- It uses a stand-in model, not a live AI model. That is the intended worst case, but it is not a test of a real model.
- It is a local demo: it listens on your own computer only and has no sign-in, storage or multi-user support.
- The six attacks are the ones this repository already knows about. It is not a scanner for unknown attacks.
