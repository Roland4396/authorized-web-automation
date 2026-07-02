---
name: authorized-web-automation
description: Build and debug authorized web workflow automation for owned applications, QA environments, internal tools, and consented third-party integrations. Use when Codex must inspect a browser workflow, map DOM/network/data flow, choose resilient selectors, scaffold Playwright automation, handle authorized email or OTP verification in test systems, add observability, or convert a manually verified process into a reliable script. Do not use to bypass anti-bot systems, mass-register third-party accounts, evade rate limits, or automate sites without authorization.
---

# Authorized Web Automation

Use this skill to turn a manually verified, authorized web workflow into robust browser automation.

## Core rule

Work only on systems the user owns, administers, tests, or is explicitly authorized to automate. If the request involves bypassing anti-bot checks, CAPTCHA solving, proxy rotation for evasion, mass account creation on third-party services, or disposable-email abuse, do not provide bypass logic; redirect to official APIs, test/staging environments, allowlisting, or manual/approved workflows.

## Workflow

1. **Recon first, no assumptions**
   - Manually or programmatically observe the flow before coding the final script.
   - Capture: URL transitions, visible text, inputs, buttons, iframes, form states, cookies needed for success, and network requests that explain data flow.
   - Prefer browser snapshots and screenshots over guessing selectors.

2. **Classify the automation surface**
   - Static/no-JS: use HTTP client + parser.
   - JS-rendered UI: use Playwright.
   - Internal app with anti-bot-like middleware: use an allowlisted test environment or official test bypass, not stealth/evasion.
   - Existing API: call the API directly if authorized and stable.

3. **Run one success path before batching**
   - Build a stepwise script with a screenshot and structured state dump after every action.
   - Validate each transition before moving to the next step.
   - Only add concurrency/retries after one complete run succeeds.

4. **Use resilient selectors**
   - Prefer `get_by_role`, `get_by_label`, stable `id`, `name`, and accessible labels.
   - Use text selectors when copy is stable.
   - Avoid generated CSS classes and deep DOM paths unless there is no alternative.

5. **Handle verification data explicitly**
   - For owned/test email or OTP systems, document where the verification data comes from and how it is parsed.
   - Poll with timeout and clear diagnostics.
   - Decode HTML, quoted-printable, and soft-wrapped mail before regex extraction.

6. **Make failures inspectable**
   - Save screenshots, HTML/text snapshots, request metadata, and the last visible inputs/buttons on failure.
   - Return structured result objects: `success`, `elapsed_sec`, `final_url`, `artifacts`, and `error`.

7. **Only then optimize**
   - Add idempotency, retry policies, concurrency, rate limits, and persistent output.
   - Keep concurrency conservative and configurable.

## Bundled resources

- Use `scripts/scaffold_authorized_web_automation.py` to create a small Playwright project with recon, step verification, and optional owned-email parsing helpers.
- Read `references/workflow.md` for the detailed phase checklist and implementation patterns.
- Read `references/observability.md` when debugging flaky workflows or adding logs/artifacts.
- Read `references/email-verification.md` for authorized email/OTP parsing patterns.

## Output expectations

When building automation, produce:

- a short flow map;
- selector choices and fallback selectors;
- a stepwise implementation;
- test commands;
- artifacts location;
- explicit assumptions and authorization boundaries.
