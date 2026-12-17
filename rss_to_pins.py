import html
import json
import os
import re
from pathlib import Path
from typing import Dict, Any

import feedparser
from google import genai
from PIL import Image
from playwright.sync_api import sync_playwright

# ── Configuration (Customize your brand here!) ───────────────────────────────
RSS_URL = "https://medium.com/feed/@supportio"
BRAND_HANDLE = "@supportio"
BRAND_NAME = "Supportio"
PRIMARY_COLOR = "#0F172A"   # Deep slate background
ACCENT_COLOR = "#38BDF8"    # Bright sky-blue highlight
TEXT_COLOR = "#F8FAFC"      # Crisp off-white text

LAST_SEEN_FILE = Path("last_seen.json")
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


def strip_html(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def load_last_seen() -> str:
    if LAST_SEEN_FILE.exists():
        return json.loads(LAST_SEEN_FILE.read_text()).get("last_id", "")
    return ""


def save_last_seen(post_id: str) -> None:
    LAST_SEEN_FILE.write_text(json.dumps({"last_id": post_id}, indent=2))


def generate_social_content(title: str, link: str, summary: str) -> Dict[str, Any]:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    prompt = f"""
You are a content strategist for {BRAND_NAME} ({BRAND_HANDLE}), a CS student & AI/tech blog on Medium.
Turn the following Medium post into high-trust, click-worthy social assets.
Keep language simple, direct, and student-friendly. Avoid generic AI fluff.

Article Title: {title}
Article URL: {link}
Article Excerpt: {summary[:2500]}

Return ONLY valid JSON with this exact schema (no markdown fences):
{{
  "pinterest_pins": [
    {{
      "badge": "EXAM CHEAT SHEET",
      "headline": "Short punchy headline (max 9 words)",
      "subtext": "1 crisp sentence explaining what the reader gets",
      "seo_title": "Keyword-rich Pinterest title (max 95 chars)",
      "seo_description": "2-3 sentence SEO description with natural keywords + call to click the link + 5 hashtags"
    }}
  ],
  "carousel_slides": [
    {{
      "tag": "HOOK",
      "headline": "Scroll-stopping title",
      "bullets": ["Short point 1", "Short point 2"]
    }}
  ],
  "linkedin_caption": "Short engaging post with a hook, 3 takeaway bullets, and a note that the full link is in the first comment.",
  "instagram_caption": "Friendly caption ending with: Comment MATERIAL for the full guide link!"
}}

Generate EXACTLY 3 objects in "pinterest_pins" and EXACTLY 5 objects in "carousel_slides" (Slide 1 = Hook, Slides 2-4 = Core Value/Comparison, Slide 5 = CTA pointing to {BRAND_HANDLE} on Medium).
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    cleaned = response.text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned)
    return json.loads(cleaned)


def pin_html(pin: Dict[str, str], index: int) -> str:
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1000px; height: 1500px;
    background: linear-gradient(160deg, {PRIMARY_COLOR} 0%, #1E293B 100%);
    color: {TEXT_COLOR};
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 90px 80px;
  }}
  .badge {{
    display: inline-block;
    background: {ACCENT_COLOR}; color: {PRIMARY_COLOR};
    font-weight: 800; font-size: 28px; letter-spacing: 2px;
    padding: 16px 32px; border-radius: 999px;
    text-transform: uppercase;
  }}
  .headline {{
    font-size: 86px; font-weight: 900; line-height: 1.08;
    margin-top: 60px; margin-bottom: 40px;
  }}
  .subtext {{
    font-size: 40px; line-height: 1.4; color: #CBD5E1;
  }}
  .footer {{
    border-top: 2px solid #334155; padding-top: 40px;
    display: flex; justify-content: space-between; align-items: center;
    font-size: 32px; font-weight: 600; color: {ACCENT_COLOR};
  }}
  .cta {{
    background: {TEXT_COLOR}; color: {PRIMARY_COLOR};
    padding: 18px 34px; border-radius: 16px; font-weight: 800;
  }}
</style>
</head>
<body>
  <div>
    <div class="badge">{html.escape(pin["badge"])}</div>
    <div class="headline">{html.escape(pin["headline"])}</div>
    <div class="subtext">{html.escape(pin["subtext"])}</div>
  </div>
  <div class="footer">
    <span>{BRAND_HANDLE} · Medium</span>
    <span class="cta">Read Full Guide →</span>
  </div>
</body>
</html>"""


def slide_html(slide: Dict[str, Any], num: int, total: int) -> str:
    bullets_html = "".join(
        f'<li>{html.escape(b)}</li>' for b in slide.get("bullets", [])
    )
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1080px; height: 1350px;
    background: {PRIMARY_COLOR};
    color: {TEXT_COLOR};
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 85px 80px;
  }}
  .top {{
    display: flex; justify-content: space-between; align-items: center;
    font-size: 26px; font-weight: 700; color: {ACCENT_COLOR}; letter-spacing: 2px;
  }}
  .headline {{
    font-size: 68px; font-weight: 900; line-height: 1.12;
    margin-bottom: 48px;
  }}
  ul {{
    list-style: none; font-size: 38px; line-height: 1.45; color: #E2E8F0;
  }}
  li {{
    margin-bottom: 28px; padding-left: 42px; position: relative;
  }}
  li::before {{
    content: "✔"; color: {ACCENT_COLOR}; position: absolute; left: 0; font-weight: 900;
  }}
  .footer {{
    border-top: 2px solid #334155; padding-top: 32px;
    display: flex; justify-content: space-between; font-size: 28px; color: #94A3B8;
  }}
</style>
</head>
<body>
  <div class="top">
    <span>{html.escape(slide["tag"].upper())}</span>
    <span>{num} / {total}</span>
  </div>
  <div>
    <div class="headline">{html.escape(slide["headline"])}</div>
    <ul>{bullets_html}</ul>
  </div>
  <div class="footer">
    <span>{BRAND_HANDLE}</span>
    <span>Swipe →</span>
  </div>
</body>
</html>"""


def render_assets(data: Dict[str, Any]) -> None:
    slide_paths = []
    with sync_playwright() as p:
        browser = p.chromium.launch()

        # Render 3 Pinterest Pins (1000x1500)
        pin_page = browser.new_page(viewport={"width": 1000, "height": 1500})
        for idx, pin in enumerate(data["pinterest_pins"], start=1):
            pin_page.set_content(pin_html(pin, idx))
            out_path = OUTPUT_DIR / f"pin_{idx}.png"
            pin_page.screenshot(path=str(out_path))
            print(f"Saved {out_path}")

        # Render 5 Carousel Slides (1080x1350)
        slide_page = browser.new_page(viewport={"width": 1080, "height": 1350})
        total = len(data["carousel_slides"])
        for idx, slide in enumerate(data["carousel_slides"], start=1):
            slide_page.set_content(slide_html(slide, idx, total))
            out_path = OUTPUT_DIR / f"slide_{idx}.png"
            slide_page.screenshot(path=str(out_path))
            slide_paths.append(out_path)
            print(f"Saved {out_path}")

        browser.close()

    # Merge Carousel PNGs into LinkedIn PDF
    images = [Image.open(p).convert("RGB") for p in slide_paths]
    if images:
        pdf_path = OUTPUT_DIR / "linkedin_carousel.pdf"
        images[0].save(pdf_path, save_all=True, append_images=images[1:])
        print(f"Saved {pdf_path}")


def main() -> None:
    feed = feedparser.parse(RSS_URL)
    if not feed.entries:
        print("No entries found in RSS feed.")
        return

    latest = feed.entries[0]
    post_id = latest.get("id") or latest.get("link")
    if post_id == load_last_seen():
        print(f"No new post. Latest is still: {latest.title}")
        return

    print(f"New Medium post detected: {latest.title}")
    raw_content = (
        latest.content[0].value if latest.get("content") else latest.get("summary", "")
    )
    summary_text = strip_html(raw_content)

    data = generate_social_content(latest.title, latest.link, summary_text)
    render_assets(data)

    # Save copy-paste captions & pin metadata
    meta_out = {
        "article_title": latest.title,
        "article_url": latest.link,
        **data,
    }
    (OUTPUT_DIR / "captions.json").write_text(json.dumps(meta_out, indent=2))
    save_last_seen(post_id)
    print("Done! All assets saved inside ./output/")


if __name__ == "__main__":
    main()
