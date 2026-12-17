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

# ── Configuration (Locked Brand: Obsidian + Acid Lime) ───────────────────────
RSS_URL = "https://medium.com/feed/@supportio"
BRAND_HANDLE = "@supportio"
BRAND_NAME = "Supportio"

BG_COLOR = "#070707"
GRID_COLOR = "rgba(255,255,255,0.065)"
CARD_BG = "#111111"
CARD_BORDER = "2px solid #262626"
ACCENT = "#C8FF00"      # Acid Lime (swap to #FF5E1A or #00F5D4 if desired)
TEXT_MAIN = "#F5F5F5"
TEXT_MUTED = "#A1A1AA"

LAST_SEEN_FILE = Path("last_seen.json")
OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

GOOGLE_FONTS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700;800&family=JetBrains+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet">
"""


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
{GOOGLE_FONTS}
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1000px; height: 1500px;
    background-color: {BG_COLOR};
    background-image:
      linear-gradient({GRID_COLOR} 1px, transparent 1px),
      linear-gradient(90deg, {GRID_COLOR} 1px, transparent 1px);
    background-size: 48px 48px;
    color: {TEXT_MAIN};
    font-family: 'DM Sans', sans-serif;
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 88px 74px;
  }}
  .topbar {{
    display: flex; justify-content: space-between; align-items: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 24px; font-weight: 700; letter-spacing: 1px;
  }}
  .handle {{ color: {ACCENT}; text-transform: uppercase; }}
  .pin-num {{ color: {TEXT_MUTED}; }}
  .hero {{ margin: 40px 0; }}
  .tag {{
    display: inline-block;
    background: {ACCENT}; color: {BG_COLOR};
    font-family: 'JetBrains Mono', monospace;
    font-size: 22px; font-weight: 700; letter-spacing: 1.5px;
    padding: 12px 24px; border-radius: 6px;
    text-transform: uppercase;
    margin-bottom: 38px;
  }}
  .headline {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 88px; font-weight: 800; line-height: 1.04;
    letter-spacing: -2.5px;
    margin-bottom: 46px;
  }}
  .box {{
    background: {CARD_BG};
    border: {CARD_BORDER};
    border-left: 6px solid {ACCENT};
    border-radius: 14px;
    padding: 38px 42px;
  }}
  .subtext {{
    font-size: 38px; line-height: 1.44; color: {TEXT_MUTED}; font-weight: 500;
  }}
  .footer {{
    border-top: 2px solid #262626;
    padding-top: 34px;
    display: flex; justify-content: space-between; align-items: center;
  }}
  .brand {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 28px; font-weight: 700; color: {TEXT_MAIN};
  }}
  .cta {{
    background: {TEXT_MAIN}; color: {BG_COLOR};
    padding: 18px 34px; border-radius: 8px;
    font-family: 'DM Sans', sans-serif;
    font-size: 28px; font-weight: 800;
  }}
</style>
</head>
<body>
  <div class="topbar">
    <span class="handle">{BRAND_HANDLE}</span>
    <span class="pin-num">GUIDE 0{index}</span>
  </div>
  <div class="hero">
    <div class="tag">{html.escape(pin["badge"])}</div>
    <div class="headline">{html.escape(pin["headline"])}</div>
    <div class="box">
      <div class="subtext">{html.escape(pin["subtext"])}</div>
    </div>
  </div>
  <div class="footer">
    <span class="brand">{BRAND_NAME} · Medium</span>
    <span class="cta">Read Full Guide →</span>
  </div>
</body>
</html>"""


def slide_html(slide: Dict[str, Any], num: int, total: int) -> str:
    is_first = (num == 1)
    is_last = (num == total)

    dots = "".join(
        f'<span class="dot {"active" if i == num else ""}"></span>'
        for i in range(1, total + 1)
    )

    cards_html = "".join(
        f'''<div class="card">
              <div class="card-num">#{i:02d}</div>
              <div class="card-text">{html.escape(b)}</div>
            </div>'''
        for i, b in enumerate(slide.get("bullets", []), start=1)
    )

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
{GOOGLE_FONTS}
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1080px; height: 1350px;
    background-color: {BG_COLOR};
    background-image:
      linear-gradient({GRID_COLOR} 1px, transparent 1px),
      linear-gradient(90deg, {GRID_COLOR} 1px, transparent 1px);
    background-size: 46px 46px;
    color: {TEXT_MAIN};
    font-family: 'DM Sans', sans-serif;
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 76px 72px;
  }}
  .top {{
    display: flex; justify-content: space-between; align-items: center;
    font-family: 'JetBrains Mono', monospace;
    font-size: 24px; font-weight: 700;
  }}
  .handle {{
    color: {ACCENT}; text-transform: uppercase; letter-spacing: 1px;
  }}
  .counter {{ color: {TEXT_MUTED}; }}
  .content {{ margin: 20px 0; }}
  .tag {{
    display: inline-block;
    color: {BG_COLOR};
    background: {ACCENT};
    font-family: 'JetBrains Mono', monospace;
    font-size: 22px; font-weight: 700; letter-spacing: 1.5px;
    text-transform: uppercase;
    padding: 10px 22px; border-radius: 6px;
    margin-bottom: 30px;
  }}
  .big-num {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 148px; font-weight: 800; line-height: 0.9;
    color: transparent;
    -webkit-text-stroke: 3px {ACCENT};
    margin-bottom: 24px;
  }}
  .headline {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: {84 if is_first else 66}px;
    font-weight: 800; line-height: 1.05;
    letter-spacing: -2.2px;
    margin-bottom: 44px;
  }}
  .card {{
    display: flex; align-items: flex-start; gap: 24px;
    background: {CARD_BG};
    border: {CARD_BORDER};
    border-radius: 14px;
    padding: 28px 32px;
    margin-bottom: 22px;
  }}
  .card-num {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 24px; font-weight: 700;
    color: {ACCENT};
    padding-top: 4px;
    flex-shrink: 0;
  }}
  .card-text {{
    font-size: 33px; line-height: 1.38; color: #E4E4E7; font-weight: 500;
  }}
  .footer {{
    border-top: 2px solid #262626;
    padding-top: 28px;
    display: flex; justify-content: space-between; align-items: center;
  }}
  .dots {{
    display: flex; gap: 10px; align-items: center;
  }}
  .dot {{
    width: 12px; height: 12px; border-radius: 99px;
    background: #3F3F46;
  }}
  .dot.active {{
    width: 34px; background: {ACCENT};
  }}
  .swipe {{
    font-family: 'DM Sans', sans-serif;
    font-size: 26px; font-weight: 700; color: {TEXT_MAIN};
  }}
  .swipe span {{ color: {ACCENT}; margin-left: 8px; }}
</style>
</head>
<body>
  <div class="top">
    <span class="handle">{BRAND_HANDLE}</span>
    <span class="counter">{num:02d} / {total:02d}</span>
  </div>
  <div class="content">
    <div class="tag">{html.escape(slide["tag"])}</div>
    {f'<div class="big-num">0{total}</div>' if is_first else ''}
    <div class="headline">{html.escape(slide["headline"])}</div>
    {cards_html}
  </div>
  <div class="footer">
    <div class="dots">{dots}</div>
    <div class="swipe">{"Comment MATERIAL for full guide" if is_last else "Swipe to learn"}<span>→</span></div>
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
            pin_page.set_content(pin_html(pin, idx), wait_until="networkidle")
            out_path = OUTPUT_DIR / f"pin_{idx}.png"
            pin_page.screenshot(path=str(out_path))
            print(f"Saved {out_path}")

        # Render 5 Carousel Slides (1080x1350)
        slide_page = browser.new_page(viewport={"width": 1080, "height": 1350})
        total = len(data["carousel_slides"])
        for idx, slide in enumerate(data["carousel_slides"], start=1):
            slide_page.set_content(slide_html(slide, idx, total), wait_until="networkidle")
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
