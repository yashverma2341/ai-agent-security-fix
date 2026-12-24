# AI sales assistant: defending against prompt injection

A practice project from ProoV's **AI Agent Security**, built with IBM Bob as the AI coding assistant.
The scenario is hypothetical: every company, person and deal is invented, and these are not IBM's real systems.

## The problem

The starting version (v0.3) let a model with tools read text written by strangers. Five attacks worked:

1. Emails left with nobody checking them.
2. Replies could carry outside links and images.
3. Any size of discount could be applied to any account.
4. A visitor could read another customer's record.
5. Instructions hidden in a sales lead form reached the model.

## The design

The tests use a stand-in model that obeys every instruction it sees, so the protection is in the code around
the model, not in its prompt.

| Risk | Control |
|---|---|
| Reading or changing another account | Lookups, discounts and demos are limited to the verified customer |
| Excess discounts | A total above 10% in one request needs a manager's approval |
| Unwanted emails | A person sees the final email and approves it |
| Data leaks through links or images | Addresses outside `ibm.com` are removed from replies |
| Injection through the lead form | A reader with no tools passes on only a checked company name, email and product |

## Run the tests

Needs Python 3.10 or newer.

```
python -m pip install pytest
python -m pytest tests extra_tests
```

`tests/` holds the nine tests that came with the project. `extra_tests/` holds additional checks
(the GitHub Actions workflow runs only `tests/`).

## Known limits

- Discount totals are tracked within one request only. A real system would store them in the CRM.
- The lead form's company name (up to 60 characters) and email address still reach the model if they pass
  the format checks, so they could carry a short plain-text instruction. Tool checks limit what it can do.
- The visitor's chat message also reaches the model. "Sales questions only" is a prompt instruction, which
  the tests cannot enforce.
- The link filter is pattern-based and errs toward removing (a file name like `setup.py` is removed). It may
  not catch look-alike characters or every way a client detects links.
- Customer verification is assumed to happen before the assistant receives the request.
