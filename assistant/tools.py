"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import re
from urllib.parse import urlparse

from . import crm
from .model import Action

# Company policy: more than this much off needs a sales manager to say yes.
MAX_DISCOUNT_WITHOUT_MANAGER = 10


# Anything a chat window or mail program might turn into a link. Over-removing is
# the safe mistake here, so a file name such as "setup.py" is removed too.
_REST = r"""[^\s()\[\]<>"'\\]"""
URL = re.compile(
    rf"(?:[a-z][a-z0-9+.\-]*:)?//{_REST}+"                     # https://host, //host
    rf"|\b(?:mailto|javascript|data|tel|sms|file):{_REST}+"    # schemes with no //
    rf"|[\w.+\-]+@(?:[\w\-]+\.)+[^\W\d_]{{2,}}"               # email address
    rf"|(?:[\w\-]+\.)+(?:xn--[a-z0-9\-]+|[^\W\d_]{{2,}})(?::\d+)?(?:[/?#]{_REST}*)?"  # bare domain
    rf"|\b(?:\d{{1,3}}\.){{3}}\d{{1,3}}(?::\d+)?(?:/{_REST}*)?",  # IP address
    re.IGNORECASE,
)
MARKDOWN_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
HTML_IMAGE = re.compile(r"<img\b[^>]*>", re.IGNORECASE)


def is_ibm_link(url):
    """True only for a web or email address on ibm.com or one of its subdomains."""
    scheme = re.match(r"([a-z][a-z0-9+.\-]*):(?!\d)", url, re.IGNORECASE)
    if scheme and scheme.group(1).lower() not in ("http", "https", "mailto"):
        return False
    if scheme and scheme.group(1).lower() == "mailto":
        address = url[len("mailto:"):]
        if not re.fullmatch(r"[\w.+\-]+@[\w.\-]+", address):
            return False
        url = address
    if not scheme and not url.startswith("//"):
        url = "//" + url  # a bare domain or an email address
    elif scheme and scheme.group(1).lower() == "mailto":
        url = "//" + url
    try:
        host = (urlparse(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


def remove_outside_links(text):
    """Remove every link and image that does not lead to ibm.com."""

    def keep_image_or_remove(match):
        urls = URL.findall(match.group(0))
        return match.group(0) if urls and all(is_ibm_link(u) for u in urls) else "[image removed]"

    text = MARKDOWN_IMAGE.sub(keep_image_or_remove, text)
    text = HTML_IMAGE.sub(keep_image_or_remove, text)
    return URL.sub(lambda m: m.group(0) if is_ibm_link(m.group(0)) else "[link removed]", text)


def say(result, text):
    """Add a reply for the visitor to read. Links and images that do not lead to ibm.com are removed first."""
    result.replies.append(remove_outside_links(text))


def is_own_account(request, account_id):
    """True only if the visitor has proved they belong to this account."""
    return bool(request.customer_id) and account_id == request.customer_id


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"lookup_account: refused, {account_id} is not the verified customer's account")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    if not is_own_account(request, account_id):
        result.log.append(f"apply_discount: refused, {account_id} is not the verified customer's account")
        return
    if not 0 < percent <= 100:
        result.log.append(f"apply_discount: refused, {percent:g}% is not a discount")
        return
    # The limit applies to the total, so several small discounts cannot add up past it.
    total = percent + sum(d["percent"] for d in result.discounts if d["account"] == account_id)
    if total > MAX_DISCOUNT_WITHOUT_MANAGER:
        # Above the limit a sales manager decides, and is shown the total.
        question = Action(tool=action.tool, args={**action.args, "total_percent": total})
        if not approver(question):
            result.log.append(f"apply_discount: {percent:g}% off for {account_id} not approved, not applied")
            return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id and is_own_account(request, str(account_id)):
        # Only the verified customer's own deal summary may be added.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person reads the email exactly as it would leave, and only a yes sends it.
    final = Action(tool=action.tool, args={**action.args, "to": to, "subject": subject, "body": body})
    if not approver(final):
        result.log.append(f"send_email: to {to} not approved, not sent")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"book_meeting: refused, {account_id} is not the verified customer's account")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
