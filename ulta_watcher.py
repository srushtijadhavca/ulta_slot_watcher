import requests
from playwright.sync_api import sync_playwright

URL = "https://www.ulta.ae/en/beautyservices"
NTFY_TOPIC = "ulta-aura-dubai-8492"  # Replace with your exact ntfy topic name

LOCATIONS = [
    "Dubai Mall",
    "Mall of the Emirates",
    "Dubai Hills Mall"
]

SERVICE_KEYWORDS = ["Skin", "Aura", "Complimentary", "Facial"]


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


def find_and_click(page, text_list):
    """Searches the main page and all iframes for the first visible matching text and clicks it."""
    contexts = [page] + list(page.frames)
    for ctx in contexts:
        for text in text_list:
            try:
                loc = ctx.get_by_text(text, exact=False).first
                if loc.is_visible(timeout=1500):
                    loc.click(timeout=5000)
                    return ctx, text
            except Exception:
                continue
    return None, None


def check_slots():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 900}
        )
        page = context.new_page()

        for store in LOCATIONS:
            try:
                page.goto(URL, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(5000)

                # If store names aren't visible yet, try clicking a "Book" button to open the Booxi widget
                ctx, clicked_store = find_and_click(page, [store])
                if not clicked_store:
                    find_and_click(page, ["Book Now", "Book your service", "Book"])
                    page.wait_for_timeout(4000)
                    ctx, clicked_store = find_and_click(page, [store])

                if not clicked_store:
                    # Print visible text snippet so we can see what the page rendered
                    sample_text = " | ".join(page.inner_text("body").split()[:40])
                    print(f"[{store}] Store not found on page. Page preview: {sample_text}")
                    continue

                print(f"[{store}] Selected store.")
                page.wait_for_timeout(3000)

                # Click Skin / Aura service
                ctx, clicked_service = find_and_click(page, SERVICE_KEYWORDS)
                if not clicked_service:
                    sample_text = " | ".join(ctx.inner_text("body").split()[:40])
                    print(f"[{store}] Service not found. Widget preview: {sample_text}")
                    continue

                print(f"[{store}] Selected service: {clicked_service}")
                page.wait_for_timeout(4000)

                # Check availability text across page and iframes
                combined_text = page.inner_text("body").lower()
                for frame in page.frames:
                    try:
                        combined_text += " " + frame.inner_text("body").lower()
                    except Exception:
                        pass

                no_slots = any(
                    phrase in combined_text
                    for phrase in ["no availability", "no time slots", "no times available", "no dates available"]
                )

                if not no_slots:
                    msg = f"Skin/Aura slot detected at {store}! Book now: {URL}"
                    print(f"[ALERT] {msg}")
                    send_alert(msg)
                else:
                    print(f"[{store}] No slots available.")

            except Exception as e:
                print(f"[{store}] Check error: {e}")

        browser.close()


if __name__ == "__main__":
    check_slots()
