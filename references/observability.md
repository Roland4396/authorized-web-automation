# Observability Patterns

## Required artifacts

For each run, create a timestamped artifacts directory containing:

- `recon.json` or per-step `state.json` files;
- `*.png` screenshots after major transitions;
- `result.json` with success/failure metadata;
- optional sanitized network summaries.

Do not store passwords, session cookies, API keys, or private user data in public artifacts.

## Result object

Return structured results instead of printing only human text:

```python
{
  "success": True,
  "elapsed_sec": 12.4,
  "final_url": "https://app.example.test/done",
  "artifacts_dir": "artifacts/run-20260703-120000",
  "error": None,
}
```

On failure:

```python
{
  "success": False,
  "error_type": "missing_selector",
  "error": "Email input did not appear within 10s",
  "last_step": "open_login",
  "artifacts_dir": "artifacts/run-...",
}
```

## Network summaries

If network inspection is needed, log only metadata by default:

- method;
- URL path, not full query strings when sensitive;
- status;
- duration;
- response content type.

Redact:

- authorization headers;
- cookies;
- email addresses unless they are test fixtures;
- OTPs, magic links, CSRF tokens, and session IDs.

## Flake controls

Prefer condition waits:

```python
await page.get_by_role("button", name="Submit").wait_for(state="visible")
await expect(page.get_by_text("Success")).to_be_visible(timeout=15000)
```

Avoid naked sleeps except short UI-settle waits after a verified transition.
