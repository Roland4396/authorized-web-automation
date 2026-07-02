# Authorized Email and OTP Verification

Use these patterns only for owned inboxes, test tenants, staging systems, or integrations where automation is explicitly allowed.

## Polling pattern

- Create or select a known test mailbox.
- Trigger the workflow.
- Poll the mailbox API with a deadline.
- Match by recipient, sender, subject, and timestamp when possible.
- Decode the body before extracting OTPs or links.

```python
async def poll_until(fetch_messages, predicate, timeout_sec=120, interval_sec=5):
    import asyncio, time
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        for message in await fetch_messages():
            if predicate(message):
                return message
        await asyncio.sleep(interval_sec)
    raise TimeoutError("verification message not received")
```

## Decode before regex

Email bodies may be HTML, quoted-printable, or soft-wrapped.

```python
import quopri, re


def normalize_email_body(raw: str) -> str:
    raw = raw or ""
    collapsed = raw.replace("=\r\n", "").replace("=\n", "")
    decoded = quopri.decodestring(collapsed.encode()).decode("utf-8", errors="replace")
    return decoded


def extract_otp(text: str, digits: int = 6) -> str | None:
    match = re.search(rf"(?<!\d)(\d{{{digits}}})(?!\d)", text or "")
    return match.group(1) if match else None
```

## Magic-link pattern

If the email contains a link that reveals an OTP or completes a test flow:

1. Extract only allowlisted domains.
2. Open the link in the same browser context when the test requires shared cookies.
3. Capture a screenshot and text snapshot.
4. Extract the code from visible text.

Never publish real magic links or production tokens in logs.
