import requests
from playwright.sync_api import sync_playwright

URL = "https://ulta.ae"
NTFY_TOPIC = "ulta-aura-dubai-8492"

LOCATIONS = [
    "Dubai Mall",
    "Mall of the Emirates",
    "Dubai Hills Mall"
]

SERVICE_KEYWORDS = ["Aura", "Complimentary", "Skin", "Facial"]


def send_alert(message: str):
    requests.post(
        f"https://ntfy.sh{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={
            "Title": "Ulta Aura Facial Slot Open!",
            "Priority": "high",
            "Click": URL
        }
    )


def check_slots():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for store in LOCATIONS:
            try:
                page.goto(URL, wait_until="networkidle", timeout=60000)
                page.wait_for_timeout(3000)

                target = page
                for frame in page.frames:
                    if "booxi" in frame.url.lower():
                        target = frame
                        break

                target.get_by_text(store, exact=False).first.click(timeout=10000)
                page.wait_for_timeout(2000)

                clicked_service = False
                for kw in SERVICE_KEYWORDS:
                    locator = target.get_by_text(kw, exact=False).first
                    if locator.is_visible():
                        locator.click()
                        clicked_service = True
                        break

                if not clicked_service:
                    print(f"[{store}] Could not find Skin/Aura service button.")
                    continue

                page.wait_for_timeout(3000)

                page_text = target.inner_text("body").lower()
                no_slots = any(
                    phrase in page_text
                    for phrase in ["no availability", "no time slots", "no times available"]
                )

                if not no_slots:
                    msg = f"Slot detected at {store}! Book now: {URL}"
                    print(f"[ALERT] {msg}")
                    send_alert(msg)
                else:
                    print(f"[{store}] No slots available.")

            except Exception as e:
                print(f"[{store}] Check error: {e}")

        browser.close()


if __name__ == "__main__":
    check_slots()
