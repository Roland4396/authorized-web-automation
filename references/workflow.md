# Authorized Web Automation Workflow

## Table of contents

1. Recon checklist
2. Selector strategy
3. Stepwise runner pattern
4. Data-flow mapping
5. Batching and concurrency
6. Troubleshooting loop

## 1. Recon checklist

Before writing the final automation:

- Open the target in a normal browser or approved test browser.
- Record the user-visible flow step by step.
- In DevTools Network, identify API calls, redirects, cookies, CSRF tokens, and validation endpoints.
- Save a screenshot of every distinct state.
- Extract DOM facts with a small recon script:
  - visible inputs: `type`, `id`, `name`, `placeholder`, `aria-label`;
  - buttons/links: role text, href, type, visibility;
  - iframes: src, title, id;
  - page text excerpt;
  - current URL and title.

Decision after recon:

- If there is a documented API, prefer it.
- If UI is required, use Playwright and stable accessibility selectors.
- If a protection blocks automation on a third-party production site, stop and ask for an approved test path or official API.

## 2. Selector strategy

Prefer selectors in this order:

1. `page.get_by_role("button", name="Continue")`
2. `page.get_by_label("Email")`
3. stable `#id`
4. stable `[name="field"]`
5. stable placeholder text
6. stable visible text
7. CSS structure only as a last resort

Always add a fallback when the target is business-critical:

```python
async def first_visible(page, selectors, timeout=5000):
    for selector in selectors:
        loc = page.locator(selector).first()
        try:
            await loc.wait_for(state="visible", timeout=timeout)
            return loc
        except Exception:
            continue
    raise RuntimeError(f"No selector became visible: {selectors}")
```

## 3. Stepwise runner pattern

Do not build the full workflow in one pass. Implement step functions:

```python
async def verify_step(page, name, artifacts_dir):
    await page.screenshot(path=f"{artifacts_dir}/{name}.png", full_page=True)
    state = await page.evaluate("""
    () => ({
      url: location.href,
      title: document.title,
      text: document.body?.innerText?.slice(0, 2000) || '',
      inputs: [...document.querySelectorAll('input,textarea,select')].map(e => ({
        tag: e.tagName.toLowerCase(), type: e.type, id: e.id, name: e.name,
        placeholder: e.getAttribute('placeholder'), visible: !!e.offsetParent
      })),
      buttons: [...document.querySelectorAll('button,a')].slice(0, 80).map(e => ({
        tag: e.tagName.toLowerCase(), text: (e.innerText || e.textContent || '').trim().slice(0, 80),
        href: e.href || '', visible: !!e.offsetParent
      }))
    })
    """)
    return state
```

After each action:

- wait for a condition, not a fixed sleep;
- dump state;
- fail with a message naming the missing condition.

## 4. Data-flow mapping

For every input value, document source and transformation:

| Data | Source | Transformation | Used at |
|---|---|---|---|
| email | test fixture / owned inbox | lowercased | signup form |
| OTP | owned mail API | decode + regex | verification field |
| CSRF | page DOM/cookie | pass through | POST request |

If the workflow can be completed through authorized API calls, use API calls for stable backend steps and browser automation only where UI behavior must be tested.

## 5. Batching and concurrency

Only after one complete success:

- add `--count`, `--concurrency`, `--timeout`, `--retries`;
- use a bounded semaphore;
- write JSONL results as each job finishes;
- keep per-job artifact directories;
- make retry decisions based on classified failures: transient network, validation error, missing selector, unavailable dependency.

Never use concurrency to evade site limits. In test environments, coordinate allowed limits with the system owner.

## 6. Troubleshooting loop

When a run fails:

1. Inspect the latest screenshot and state JSON.
2. Compare actual page state to expected page state.
3. If selector changed, update selector with a stable accessibility alternative.
4. If data missing, inspect the upstream data source before retrying.
5. If blocked by production protection, switch to official API, staging allowlist, or manual review.
6. Reproduce once with targeted logging, then patch.
