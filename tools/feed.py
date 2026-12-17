# Builds feed.xml from podcast.json + episodes.json. usage: python3 tools/feed.py (run in repo root)
import json, os
from email.utils import formatdate
from xml.sax.saxutils import escape as e
P = json.load(open("podcast.json", encoding="utf-8"))
EPS = json.load(open("episodes.json", encoding="utf-8"))
base = P["base_url"].rstrip("/")
items = []
for ep in sorted(EPS, key=lambda x: x["number"], reverse=True):
    size = os.path.getsize(ep["file"])
    items.append(f"""  <item>
    <title>{e(ep['title'])}</title>
    <description>{e(ep['description'])}</description>
    <itunes:summary>{e(ep['description'])}</itunes:summary>
    <enclosure url="{base}/{ep['file']}" length="{size}" type="audio/mpeg"/>
    <guid isPermaLink="false">{e(ep['guid'])}</guid>
    <pubDate>{formatdate(ep['published'], usegmt=True)}</pubDate>
    <itunes:duration>{int(ep['duration'])}</itunes:duration>
    <itunes:episode>{ep['number']}</itunes:episode>
    <itunes:explicit>false</itunes:explicit>{f'{chr(10)}    <itunes:image href="{base}/{ep["image"]}"/>' if ep.get('image') else ''}
  </item>""")
owner = f"<itunes:owner><itunes:name>{e(P['author'])}</itunes:name><itunes:email>{e(P['email'])}</itunes:email></itunes:owner>" if P.get("email") else ""
xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>{e(P['title'])}</title>
  <link>{base}/</link>
  <atom:link href="{base}/feed.xml" rel="self" type="application/rss+xml"/>
  <language>de</language>
  <description>{e(P['description'])}</description>
  <itunes:summary>{e(P['description'])}</itunes:summary>
  <itunes:author>{e(P['author'])}</itunes:author>
  {owner}
  <itunes:image href="{base}/cover.jpg"/>
  <image><url>{base}/cover.jpg</url><title>{e(P['title'])}</title><link>{base}/</link></image>
  <itunes:category text="Science"/>
  <itunes:explicit>false</itunes:explicit>
  <itunes:type>episodic</itunes:type>
{chr(10).join(items)}
</channel>
</rss>
"""
open("feed.xml", "w", encoding="utf-8").write(xml)
print("feed.xml with", len(items), "episodes")
