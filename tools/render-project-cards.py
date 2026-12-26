"""Render the profile project list from the public catalog; optional legacy SVG cards."""
from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "projects"
CATALOG = ASSETS / "catalog.json"
README = ROOT / "README.md"
START, END = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"
OWNER = "xie480"

ICONS = {
    "agent": '<path d="M12 2.8 14.6 9.4 21.2 12 14.6 14.6 12 21.2 9.4 14.6 2.8 12 9.4 9.4Z"/><path d="M19 3.5v3.2m-1.6-1.6h3.2"/>',
    "web": '<rect x="2.5" y="4" width="19" height="16" rx="2.4"/><path d="M2.5 9H21.5M6.1 6.6h.1m3.1 0h.1M8 14l2.4 2.4L8 18.8M13 18h4"/>',
    "device": '<rect x="3" y="3.5" width="14" height="12" rx="2"/><path d="M10 15.5v3h-4m8 0h-4"/><rect x="15" y="10" width="6.5" height="11" rx="1.4"/><path d="M17.5 18.4h1.5"/>',
    "tools": '<path d="M5 3v18M12 3v18M19 3v18"/><rect x="2.5" y="6.5" width="5" height="4" rx="1" class="icon-fill"/><rect x="9.5" y="14.5" width="5" height="4" rx="1" class="icon-fill"/><rect x="16.5" y="9.5" width="5" height="4" rx="1" class="icon-fill"/>',
    "skill": '<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
    "blog": '<rect x="4.5" y="3" width="15" height="18" rx="2"/><path d="M8 7.5h8M8 11h8M8 14.5h6M8 18h3"/>',
    "fork": '<circle cx="7" cy="5" r="2.5"/><circle cx="17" cy="5" r="2.5"/><circle cx="7" cy="19" r="2.5"/><path d="M7 7.5v9m10-9V10c0 2.4-2 4-4.4 4H7"/>',
    "game": '<rect x="2.5" y="6.5" width="19" height="11" rx="4"/><path d="M8 9.5v5m-2.5-2.5h5m6-1.7h.1m2.4 3.4h.1"/>',
}

def escape(value):
    return html.escape(value, quote=True)

def card_name(name):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
        raise ValueError("Invalid repository name")
    return name + ".svg"

def render(name, description, icon):
    # Long repository names keep their full spelling and avoid the corner arrow.
    title_size = 16 if len(name) <= 29 else 13.2
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="420" height="88" viewBox="0 0 420 88" role="img" aria-labelledby="title desc">
  <title id="title">{escape(name)}</title>
  <desc id="desc">{escape(description)}</desc>
  <style>
    .card{{fill:#F6F2F0;stroke:#D8BFC4}}
    .title{{fill:#30252E}}
    .desc{{fill:#685763}}
    .mark{{fill:#F0DFE4;stroke:#E3C9D1}}
    .icon{{fill:none;stroke:#985168;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}}
    .icon-fill{{fill:#F0DFE4}}
    .accent{{stroke:#B9778B}}
    @media(prefers-color-scheme:dark){{
      .card{{fill:#24212B;stroke:#68515F}}
      .title{{fill:#F8EDF2}}
      .desc{{fill:#CDBBC7}}
      .mark{{fill:#392B38;stroke:#654857}}
      .icon{{stroke:#E2A9BC}}
      .icon-fill{{fill:#392B38}}
      .accent{{stroke:#C6869B}}
    }}
  </style>
  <rect class="card" x="3.5" y="3.5" width="413" height="81" rx="12" stroke-width="1.4"/>
  <path class="accent" d="M15 13H49" stroke-width="2" stroke-linecap="round"/>
  <rect class="mark" x="14" y="25" width="36" height="42" rx="8"/>
  <g class="icon" transform="translate(20 34)">{ICONS[icon]}</g>
  <text class="title" x="63" y="34" font-size="{title_size}" font-weight="600" font-family="Georgia, 'Segoe UI', 'Microsoft YaHei', sans-serif">{escape(name)}</text>
  <text class="desc" x="63" y="57" font-size="13" font-family="'Segoe UI', 'Microsoft YaHei', 'PingFang SC', sans-serif">{escape(description)}</text>
  <path class="icon" d="M391 22h11v11m0-11-11 11" stroke-width="1.5"/>
</svg>
'''

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--cards",action="store_true",help="use the optional legacy SVG card display")
    args=parser.parse_args()
    categories=json.loads(CATALOG.read_text(encoding="utf-8"))
    entries={}
    project_count=0
    sections=['## 作品集 · Projects']
    for category in categories:
        title=category["title"]
        sections.append(f"### {title}")
        links=[]
        bullets=[]
        external_bullets=[]
        for project in category["projects"]:
            name,desc,*extra=project
            project_count+=1
            if extra:
                meta=extra[0]
                label=f"[{name}]({meta['url']})" if meta.get("url") else name
                label+=meta.get("suffix","")
                share=f"微信小程序分享码：`{meta['share_code']}`。" if meta.get("share_code") else ""
                bullet=f"- **{label}**：{desc}{share}"
                bullets.append(bullet)
                external_bullets.append(bullet)
                continue
            path=card_name(name)
            if path in entries:raise ValueError("Duplicate repository")
            rendered=render(name,desc,category["icon"])
            ElementTree.fromstring(rendered)
            entries[path]=rendered
            bullets.append(f"- **[{name}](https://github.com/{OWNER}/{name})**：{desc}")
            links.append(f'  <a href="https://github.com/{OWNER}/{name}"><img src="./assets/projects/{path}" width="400" alt="{escape(name)}：{escape(desc)}" /></a>')
        # Each linked image remains independently clickable. Natural wrapping makes the cards single-column on narrow screens.
        if args.cards and links:
            sections.append('<p align="left">\n'+"\n".join(links)+'\n</p>')
            if external_bullets:
                sections.append("\n".join(external_bullets))
        else:
            sections.append("\n".join(bullets))
    if not project_count:raise ValueError("Empty project catalog")
    block=START+"\n\n"+"\n\n".join(sections)+"\n\n"+END
    original=README.read_text(encoding="utf-8")
    if START in original or END in original:
        if original.count(START)!=1 or original.count(END)!=1:raise ValueError("Project markers mismatch")
        before,rest=original.split(START,1)
        _,after=rest.split(END,1)
        updated=before+block+after
    else:
        marker="<!-- METRICS:START -->"
        if original.count(marker)!=1:raise ValueError("Expected portfolio insertion marker")
        updated=original.replace(marker,block+"\n\n<br />\n\n"+marker,1)
    if args.check:
        assert original==updated,"README showcase is stale"
        if args.cards:
            for name,content in entries.items():
                assert (ASSETS/name).read_text(encoding="utf-8")==content,name
        print(f"{project_count} project entries, README and catalog consistent")
        return
    if args.cards:
        for name,content in entries.items():
            (ASSETS/name).write_text(content,encoding="utf-8",newline="\n")
    README.write_text(updated,encoding="utf-8",newline="\n")
    print(f"Rendered {project_count} project entries")

if __name__=="__main__":main()
