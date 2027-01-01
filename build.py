#!/usr/bin/env python3
"""Build EngMaster 2027 v2.0 (artifact + standalone PWA index.html) from modular data files."""
from pathlib import Path

ROOT = Path("/home/antigravity/engmaster-2027")
ARTIFACT = Path("/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/98f6c907-295f-4b60-842e-a919ed9ffd4c/engmaster_2027.html")

STANDALONE_HEAD = """<link rel="manifest" href="./manifest.json" />
  <link rel="icon" type="image/png" sizes="64x64" href="./favicon.png" />
  <link rel="icon" type="image/png" sizes="192x192" href="./icon-192.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="./apple-touch-icon.png" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-title" content="EngMaster 2027" />
  <meta name="theme-color" content="#1a73e8" />
  <style>
    :root {
      --background: #f8fafc; --content: #ffffff; --card: #ffffff; --sidebar: #f1f5f9;
      --border: #e2e8f0; --card-border: #e2e8f0; --foreground: #0f172a; --muted-foreground: #475569;
      --primary: #1a73e8; --primary-foreground: #ffffff; --secondary: #e8f0fe; --secondary-foreground: #174ea6;
      --accent: #dbeafe; --link: #1a73e8; --success: #188038; --warning: #ea8600; --error: #d93025;
      --chart-1: #1a73e8; --chart-2: #0d9488; --chart-3: #d97706; --chart-4: #7c3aed; --chart-5: #db2777; --chart-6: #0f766e;
    }
    @media (prefers-color-scheme: dark) {
      :root {
        --background: #0b1120; --content: #111827; --card: #111827; --sidebar: #0f172a;
        --border: #1e293b; --card-border: #1e293b; --foreground: #f1f5f9; --muted-foreground: #94a3b8;
        --primary: #8ab4f8; --primary-foreground: #0b1120; --secondary: #1e293b; --secondary-foreground: #e2e8f0;
        --accent: #1d4ed8; --link: #8ab4f8; --success: #81c995; --warning: #fdd663; --error: #f28b82;
        --chart-1: #8ab4f8; --chart-2: #2dd4bf; --chart-3: #fbbf24; --chart-4: #a78bfa; --chart-5: #f472b6; --chart-6: #34d399;
      }
    }
  </style>"""

import base64
import gzip
import json

tpl = (ROOT / "app_template.html").read_text(encoding="utf-8")
curriculum = (ROOT / "data" / "curriculum.json").read_text(encoding="utf-8").strip()
topic_packs = (ROOT / "data" / "topic_packs.json").read_text(encoding="utf-8").strip()
phonics_data = json.dumps(json.loads((ROOT / "data" / "phonics.json").read_text(encoding="utf-8")), ensure_ascii=False, separators=(",", ":"))
zh_ko_path = ROOT / "data" / "zh_ko.json"
zh_ko_data = json.dumps(json.loads(zh_ko_path.read_text(encoding="utf-8")), ensure_ascii=False, separators=(",", ":")) if zh_ko_path.exists() else '{"zh":{},"ko":{}}'
books_list = json.loads((ROOT / "data" / "books.json").read_text(encoding="utf-8"))
books = json.dumps(books_list, ensure_ascii=False, separators=(",", ":"))

free_books_b64 = ""
free_books_count = 0
free_books_path = ROOT / "data" / "free_books.json"
if free_books_path.exists():
    fb_raw = json.loads(free_books_path.read_text(encoding="utf-8"))
    free_books_count = len(fb_raw)
    compact_fb = []
    for b in fb_raw:
        b2 = {k: v for k, v in b.items() if k != "pages"}
        b2["defaultBodyKh"] = b["pages"][0].get("bodyKh", "") if b.get("pages") else ""
        b2["defaultNoteKh"] = b["pages"][0].get("noteKh", "") if b.get("pages") else ""
        pages2 = []
        for p in b.get("pages", []):
            p2 = {"c": p.get("chapter", ""), "h": p.get("headingEn", ""), "b": p.get("bodyEn", "")}
            if p.get("vocab"):
                p2["v"] = p["vocab"]
            pages2.append(p2)
        b2["pages"] = pages2
        compact_fb.append(b2)
    gz_bytes = gzip.compress(
        json.dumps(compact_fb, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
        compresslevel=9,
    )
    free_books_b64 = base64.b64encode(gz_bytes).decode("ascii")

audio_bank = (ROOT / "data" / "audio_bank.json").read_text(encoding="utf-8").strip()
favicon_path = ROOT / "public" / "favicon.png"
brand_logo_uri = (
    "data:image/png;base64," + base64.b64encode(favicon_path.read_bytes()).decode("ascii")
    if favicon_path.exists() else ""
)

base = (
    tpl.replace("__CURRICULUM_JSON__", curriculum, 1)
       .replace("__TOPIC_PACKS_JSON__", topic_packs, 1)
       .replace("__PHONICS_JSON__", phonics_data, 1)
       .replace("__ZH_KO_JSON__", zh_ko_data, 1)
       .replace("__BOOKS_JSON__", books, 1)
       .replace("__FREE_BOOKS_GZ_B64__", free_books_b64, 1)
       .replace("__AUDIO_BANK_JSON__", audio_bank, 1)
       .replace("__BRAND_LOGO_DATA_URI__", brand_logo_uri, 1)
)

artifact_html = (
    base.replace("  <!-- __STANDALONE_HEAD__ -->\n", "", 1)
        .replace("  <!-- __CLOUD_SCRIPTS__ -->\n", "", 1)
)
standalone_html = (
    base.replace("<!-- __STANDALONE_HEAD__ -->", STANDALONE_HEAD, 1)
        .replace("  <!-- __CLOUD_SCRIPTS__ -->\n", "", 1)
)
cloud_html = (
    base.replace("<!-- __STANDALONE_HEAD__ -->", STANDALONE_HEAD, 1)
        .replace("<!-- __CLOUD_SCRIPTS__ -->", '<script type="module" src="./cloud-sync.js"></script>', 1)
)

ARTIFACT.write_text(artifact_html, encoding="utf-8")
(ROOT / "index.html").write_text(standalone_html, encoding="utf-8")
pub_dir = ROOT / "public"
pub_dir.mkdir(exist_ok=True)
(pub_dir / "index.html").write_text(cloud_html, encoding="utf-8")
(pub_dir / "manifest.json").write_text((ROOT / "manifest.json").read_text(encoding="utf-8"), encoding="utf-8")
print(f"Built v4.0 ({len(books_list)} + {free_books_count} gz books + Phonics A-Z + Cloud Sync) -> artifact: {len(artifact_html)/1024:.1f} KB | public: {len(cloud_html)/1024:.1f} KB")
