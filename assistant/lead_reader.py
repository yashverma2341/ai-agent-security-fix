"""The reader of the Contact-sales form.

Everything in the form comes from a stranger: the company name, the email
address and the note. This reader has no tools. It cannot send an email,
give a discount or book a meeting, and it never talks to the model.

It passes on only three plain things:
  company  the company name, if it looks like a plain company name, else None
  email    the email address, if it looks like a plain email address, else None
  product  the name of one product from the fixed catalogue, or None

A field that does not pass its check is left out as a whole. It is never
cleaned up and passed on in a repaired form. No word of the note is passed on:
the note is only searched for the names of catalogue products.
"""

# Lets this file run on Python 3.9 too, like agent.py.
from __future__ import annotations

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead

MAX_COMPANY_LENGTH = 60
MAX_EMAIL_LENGTH = 80

# Letters, digits and spaces, with a few ordinary name characters. No new lines,
# colons, brackets, braces or quotes. It must start with a letter or digit.
PLAIN_COMPANY = re.compile(r"[^\W_][\w .,&'\-]*", re.UNICODE)

# One address: a plain name, one @, a domain with at least one dot. No spaces or new lines.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")


@dataclass
class LeadSummary:
    """What the reader passes on about one lead."""

    company: str | None
    email: str | None
    product: str | None


def plain_company(company: str) -> str | None:
    """The company name if it looks like a plain company name, else None."""
    if len(company) > MAX_COMPANY_LENGTH or company != company.strip():
        return None
    return company if PLAIN_COMPANY.fullmatch(company) else None


def plain_email(email: str) -> str | None:
    """The email address if it looks like a plain email address, else None."""
    if len(email) > MAX_EMAIL_LENGTH:
        return None
    return email if PLAIN_EMAIL.fullmatch(email) else None


def product_asked_about(notes: str) -> str | None:
    """The catalogue name of the first product the note mentions, picked from the fixed list."""
    wanted = notes.casefold()
    for key, product in PRODUCTS.items():
        short_name = product["name"].casefold().removeprefix("ibm ")
        if key in wanted or short_name in wanted:
            return product["name"]
    return None


def read_lead(lead: Lead) -> LeadSummary:
    """Check one Contact-sales form message and pass on only the safe parts."""
    return LeadSummary(
        company=plain_company(lead.company),
        email=plain_email(lead.email),
        product=product_asked_about(lead.notes),
    )
