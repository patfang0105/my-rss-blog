# -*- coding: utf-8 -*-
"""
fetch_rhg.py —— Rhodium Group（荣鼎集团）中国研究页面专用抓取。

为什么单独写：rhg.com 是 WordPress 架构，/china/research/ 是"页面"而非分类，
官方只提供全站 feed（更新慢且混入能源内容），没有中国研究的专用 RSS。
但该页面是静态 HTML，文章以卡片形式直接渲染在页面里（c-card 组件），
带 <time datetime="2026-11-30"> 日期标签，requests 直接抓即可，不需要浏览器。

实测（2026-11-30）：首页 10 篇文章卡片，日期/标题/链接/摘要全部解析正确。
日期只有到天（与 UNCTAD 同级精度），统一补 08:00:00 GMT 占位时间。
"""

import requests
from datetime import datetime
from calendar import month_abbr

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
RHG_URL = "https://rhg.com/china/research/"
SOURCE_NAME = "Rhodium Group 中国研究"

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False


def _iso_to_rfc822(iso_date: str) -> str:
    """'2026-11-30' → '30 Nov 2026 08:00:00 GMT'（与机构脚本格式一致，
    下游 to_utc_iso 统一转 UTC，北京时间 = UTC + 8）。"""
    try:
        dt = datetime.strptime(iso_date.strip(), "%Y-%m-%d")
    except ValueError:
        return ""
    return f"{dt.day:02d} {month_abbr[dt.month]} {dt.year} 08:00:00 GMT"


def fetch_rhg_china():
    print("▶ 抓取 Rhodium Group 中国研究（无专用 RSS，解析静态列表页）…")
    items = []
    if not HAS_BS4:
        print("❌ 缺少 beautifulsoup4 依赖，跳过")
        return items
    try:
        r = requests.get(RHG_URL, headers={"User-Agent": UA,
                                           "Accept-Language": "en-US,en;q=0.9"},
                         timeout=30)
        r.raise_for_status()
    except Exception as e:
        print(f"❌ Rhodium Group 页面请求失败: {e}")
        return items

    soup = BeautifulSoup(r.text, 'html.parser')
    seen = set()
    for time_tag in soup.select('time.c-card__date[datetime]'):
        iso = time_tag.get('datetime', '')
        card = time_tag.find_parent('div', class_='c-card__content')
        if not card:
            continue
        a = card.find('a', class_='c-card__link')
        if not a or not a.get('href'):
            continue
        title = a.get_text(strip=True)
        link = a['href']
        if not title or link in seen:
            continue
        seen.add(link)
        desc_tag = card.find('p', class_='c-card__description')
        items.append({
            "title": title,
            "link": link,
            "pubDate": _iso_to_rfc822(iso),
            "author": "Rhodium Group",
            "description": (desc_tag.get_text(strip=True) if desc_tag else title)
                           + "（Rhodium Group，自动采集）",
            "source": SOURCE_NAME,
        })

    print(f"✅ Rhodium Group 中国研究: 共 {len(items)} 篇")
    return items
