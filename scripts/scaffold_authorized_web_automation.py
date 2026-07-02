#!/usr/bin/env python3
"""Scaffold an authorized Playwright web-automation project.

The generated project is intentionally generic and safe-by-default: it records
DOM state and screenshots, supports stepwise development, and includes optional
owned/test email parsing helpers. It does not include anti-bot bypass logic.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from textwrap import dedent


REQUIREMENTS = """playwright>=1.45
python-dotenv>=1.0
"""

ENV_EXAMPLE = """# Target must be owned, administered, or explicitly authorized for automation.
TARGET_URL=https://example.test/login
ARTIFACTS_DIR=artifacts
HEADLESS=true
"""

RECON = r'''#!/usr/bin/env python3
import asyncio
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from playwright.async_api import async_playwright


def env_bool(name: str, default: bool = True) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off"}


async def page_state(page):
    return await page.evaluate("""
    () => ({
      url: location.href,
      title: document.title,
      text: document.body?.innerText?.slice(0, 3000) || '',
      inputs: [...document.querySelectorAll('input,textarea,select')].map(e => ({
        tag: e.tagName.toLowerCase(), type: e.type || '', id: e.id || '', name: e.name || '',
        placeholder: e.getAttribute('placeholder') || '', aria: e.getAttribute('aria-label') || '',
        visible: !!e.offsetParent
      })),
      buttons: [...document.querySelectorAll('button,a,[role="button"]')].slice(0, 120).map(e => ({
        tag: e.tagName.toLowerCase(), role: e.getAttribute('role') || '',
        text: (e.innerText || e.textContent || '').trim().slice(0, 120),
        href: e.href || '', id: e.id || '', visible: !!e.offsetParent
      })),
      iframes: [...document.querySelectorAll('iframe')].map(e => ({
        src: (e.src || '').slice(0, 200), id: e.id || '', title: e.title || ''
      }))
    })
    """)


async def main():
    load_dotenv()
    target = os.getenv("TARGET_URL")
    if not target:
        raise SystemExit("Set TARGET_URL in .env or environment")

    artifacts = Path(os.getenv("ARTIFACTS_DIR", "artifacts")) / time.strftime("recon-%Y%m%d-%H%M%S")
    artifacts.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=env_bool("HEADLESS", True))
        page = await browser.new_page()
        await page.goto(target, wait_until="domcontentloaded")
        await page.screenshot(path=artifacts / "00-open.png", full_page=True)
        state = await page_state(page)
        (artifacts / "state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"artifacts_dir": str(artifacts), "url": state["url"], "title": state["title"]}, ensure_ascii=False))
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
'''

RUNNER = r'''#!/usr/bin/env python3
import asyncio
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError


def env_bool(name: str, default: bool = True) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() not in {"0", "false", "no", "off"}


async def dump_step(page, artifacts: Path, step: str):
    await page.screenshot(path=artifacts / f"{step}.png", full_page=True)
    state = await page.evaluate("""
    () => ({
      url: location.href,
      title: document.title,
      text: document.body?.innerText?.slice(0, 2000) || '',
      inputs: [...document.querySelectorAll('input,textarea,select')].map(e => ({
        type: e.type || '', id: e.id || '', name: e.name || '',
        placeholder: e.getAttribute('placeholder') || '', visible: !!e.offsetParent
      })),
      buttons: [...document.querySelectorAll('button,a,[role="button"]')].slice(0, 80).map(e => ({
        text: (e.innerText || e.textContent || '').trim().slice(0, 100),
        href: e.href || '', visible: !!e.offsetParent
      }))
    })
    """)
    (artifacts / f"{step}.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    return state


async def first_visible(page, selectors, timeout=5000):
    last_error = None
    for selector in selectors:
        loc = page.locator(selector).first()
        try:
            await loc.wait_for(state="visible", timeout=timeout)
            return loc
        except Exception as exc:
            last_error = exc
    raise RuntimeError(f"No selector became visible: {selectors}; last_error={last_error}")


async def run_once():
    load_dotenv()
    target = os.getenv("TARGET_URL")
    if not target:
        raise RuntimeError("Set TARGET_URL")

    started = time.monotonic()
    artifacts = Path(os.getenv("ARTIFACTS_DIR", "artifacts")) / time.strftime("run-%Y%m%d-%H%M%S")
    artifacts.mkdir(parents=True, exist_ok=True)

    result = {"success": False, "artifacts_dir": str(artifacts), "error": None}
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=env_bool("HEADLESS", True))
        page = await browser.new_page()
        try:
            await page.goto(target, wait_until="domcontentloaded")
            await dump_step(page, artifacts, "00-open")

            # TODO: Replace this section with the verified workflow.
            # Example:
            # email = await first_visible(page, ["#email", "input[name='email']"])
            # await email.fill(os.environ["TEST_EMAIL"])
            # await page.get_by_role("button", name="Continue").click()
            # await dump_step(page, artifacts, "01-after-submit")

            result.update({"success": True, "final_url": page.url})
        except Exception as exc:
            result.update({"success": False, "error": f"{type(exc).__name__}: {exc}", "final_url": page.url})
            try:
                await dump_step(page, artifacts, "error")
            except Exception:
                pass
        finally:
            await browser.close()
            result["elapsed_sec"] = round(time.monotonic() - started, 3)
            (artifacts / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            return result


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run_once()), ensure_ascii=False, indent=2))
'''

EMAIL_HELPERS = r'''import quopri
import re
from typing import Iterable


def normalize_email_body(raw: str) -> str:
    """Decode common test-email body encodings before extraction."""
    raw = raw or ""
    collapsed = raw.replace("=\r\n", "").replace("=\n", "")
    return quopri.decodestring(collapsed.encode()).decode("utf-8", errors="replace")


def extract_otp(text: str, digits: int = 6) -> str | None:
    match = re.search(rf"(?<!\d)(\d{{{digits}}})(?!\d)", text or "")
    return match.group(1) if match else None


def extract_allowlisted_links(text: str, allowed_hosts: Iterable[str]) -> list[str]:
    hosts = tuple(h.lower() for h in allowed_hosts)
    links = re.findall(r"https?://[^\s'\"<>]+", text or "")
    return [link for link in links if any(host in link.lower() for host in hosts)]
'''

GITIGNORE = """.env
artifacts/
__pycache__/
*.pyc
"""


def write(path: Path, text: str, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dedent(text).lstrip(), encoding="utf-8")
    if executable:
        path.chmod(0o755)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("output_dir", help="Project directory to create")
    ap.add_argument("--with-email-helpers", action="store_true", help="Add owned/test email parsing helpers")
    args = ap.parse_args()

    out = Path(args.output_dir).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    write(out / "requirements.txt", REQUIREMENTS)
    write(out / ".env.example", ENV_EXAMPLE)
    write(out / ".gitignore", GITIGNORE)
    write(out / "recon.py", RECON, executable=True)
    write(out / "workflow_runner.py", RUNNER, executable=True)
    if args.with_email_helpers:
        write(out / "email_helpers.py", EMAIL_HELPERS)
    print(f"Created authorized web automation scaffold at {out}")
    print("Next: copy .env.example to .env, set TARGET_URL, install requirements, run python recon.py")


if __name__ == "__main__":
    main()
