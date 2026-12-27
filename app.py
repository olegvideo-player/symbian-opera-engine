from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request
import urllib.parse
import urllib.error
import re
import os
import json
from helpers import (
    opener, HEADERS, SYMBIAN_UA, HISTORY_LIST, add_history,
    LANGS, SPEED_DIAL_URLS, SPEED_DIAL_ICONS, get_cfg, cfg_qs,
    build_url, is_domain, yt_thumb, theme_css, hidden_inputs,
    render_nav, render_search_header, fetch_search_results,
    fetch_image_results, fetch_yt_comments
)

class OperaMiniEngine(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(length)
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        cfg = get_cfg(params)
        target_url = params.get('url', [''])[0].strip()
        ref_url = params.get('ref', [''])[0].strip()
        if not target_url:
            self.send_response(302)
            self.send_header('Location', f'/?{cfg_qs(cfg)}')
            self.end_headers()
            return
        self.process_page(target_url, cfg, post_data=post_data, ref_url=ref_url)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        cfg = get_cfg(params)
        t = LANGS[cfg['lang']]
        kb_attr = 'inputmode="none"' if cfg['kb'] == '0' else ''

        if parsed.path == '/img':
            self.handle_img(params)
            return
        if parsed.path == '/history':
            self.handle_history(params, cfg, t)
            return
        if parsed.path == '/images':
            self.handle_images(params, cfg)
            return
        if parsed.path == '/search_home':
            self.handle_search_home(cfg, t, kb_attr)
            return
        if parsed.path == '/settings':
            self.handle_settings(params, cfg, t)
            return
        if parsed.path == '/yt':
            self.handle_yt(params, cfg, t, kb_attr)
            return
        if parsed.path == '/yt_channel':
            self.handle_yt_channel(params, cfg)
            return
        if parsed.path == '/yt_watch':
            self.handle_yt_watch(params, cfg, t)
            return

        target_url = params.get('url', [''])[0].strip()
        ref_url = params.get('ref', [''])[0].strip()
        if not target_url and 'form_action' in params:
            action = params.get('form_action', [''])[0]
            extra = {k: v[0] for k, v in params.items() if k not in ('form_action', 'ref', 'lang', 'se', 'theme', 'mute', 'noimg', 'kb', 'font')}
            sep = '&' if '?' in action else '?'
            target_url = action + (sep + urllib.parse.urlencode(extra) if extra else '')

        if not target_url:
            self.handle_home(cfg, t, kb_attr)
            return
        self.process_page(target_url, cfg, ref_url=ref_url)

    def send_html(self, html_str):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html_str.encode('utf-8'))

    def handle_img(self, params):
        img_url = params.get('url', [''])[0].strip()
        ref_url = params.get('ref', [''])[0].strip()
        if not img_url:
            self.send_response(404)
            self.end_headers()
            return
        try:
            img_headers = dict(HEADERS)
            if "wikimedia.org" in img_url or "wikipedia.org" in img_url:
                img_headers['User-Agent'] = 'SymbianOperaEngine/1.0 (https://onrender.com; contact@example.com)'
            if ref_url:
                img_headers['Referer'] = ref_url
            with opener.open(urllib.request.Request(img_url, headers=img_headers), timeout=10) as resp:
                ctype = resp.headers.get('Content-Type', 'image/jpeg')
                img_data = resp.read()
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(img_data)))
            self.end_headers()
            self.wfile.write(img_data)
        except Exception:
            self.send_response(404)
            self.end_headers()

    def handle_history(self, params, cfg, t):
        if params.get('clear', ['0'])[0] == '1':
            HISTORY_LIST.clear()
        items_html = ""
        for item in HISTORY_LIST:
            badge = "&#128269;" if item['kind'] == 'search' else ("&#9654;" if item['kind'] == 'yt' else "&#127760;")
            items_html += (
                f'<div style="border-bottom:1px solid #888; padding:8px 0;">'
                f'<span style="font-size:11px; opacity:0.6;">[{item["time"]}] {badge}</span> '
                f'<a href="{item["url"]}" style="font-weight:bold; text-decoration:none;">{item["title"]}</a></div>'
            )
        if not items_html:
            items_html = f'<p style="opacity:0.7;">{t["hist_empty"]}</p>'
        clear_btn = ""
        if HISTORY_LIST:
            clear_btn = (
                f'<a href="/history?clear=1&{cfg_qs(cfg)}" style="display:inline-block; background:#333; '
                f'color:#fff; padding:6px 10px; text-decoration:none; border-radius:4px; font-size:12px; margin-bottom:8px;">'
                f'{t["hist_clear"]}</a>'
            )
        self.send_html(
            f'<!DOCTYPE html><html lang="{cfg["lang"]}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1.0">'
            f'<title>{t["hist_title"]}</title>{theme_css(cfg)}</head>'
            f'<body translate="no" style="margin:0; font-family:sans-serif;">{render_nav(cfg)}'
            f'<div class="page-box" style="padding:10px;">'
            f'<h3 style="margin:0 0 8px 0; color:#cc0000; font-size:16px;">&#128339; {t["hist_title"]}</h3>'
            f'{clear_btn}{items_html}</div></body></html>'
        )

    def handle_images(self, params, cfg):
        q = params.get('q', [''])[0].strip()
        sel_img = params.get('view', [''])[0].strip()
        sel_title = params.get('t', [''])[0].strip()
        sel_src = params.get('src', [''])[0].strip()
        imgs = fetch_image_results(q, cfg) if q else []
        viewer_html = ""
        if sel_img:
            prox_big = "/img?url=" + urllib.parse.quote(sel_img, safe='')
            enc_q = urllib.parse.quote(q, safe='')
            enc_src = urllib.parse.quote(sel_src or sel_img, safe='')
            viewer_html = (
                f'<div class="card" style="background:#000!important;color:#fff!important;padding:8px;border-bottom:2px solid #ffcc00;">'
                f'<div style="text-align:right;margin-bottom:4px;"><a href="/images?q={enc_q}&{cfg_qs(cfg)}" '
                f'style="color:#fff;background:#333;padding:3px 8px;border-radius:50%;text-decoration:none;font-weight:bold;">X</a></div>'
                f'<div style="text-align:center;"><img src="{prox_big}" style="max-width:100%;max-height:280px;border-radius:6px;"></div>'
                f'<div style="font-weight:bold;font-size:14px;margin-top:8px;">{sel_title or q}</div>'
                f'<div style="margin-top:8px;"><a href="{prox_big}" target="_blank" '
                f'style="display:inline-block;background:#ffcc00;color:#000;padding:6px 12px;border-radius:4px;text-decoration:none;font-weight:bold;font-size:12px;">Скачать фото</a>'
                f'<a href="/?url={enc_src}&{cfg_qs(cfg)}" style="display:inline-block;background:#333;color:#fff;padding:6px 12px;border-radius:4px;text-decoration:none;font-size:12px;margin-left:6px;">Источник</a></div></div>'
            )
        grid_html = ""
        enc_q = urllib.parse.quote(q, safe='')
        for title, thumb, full, page_u in imgs:
            prox_th = "/img?url=" + urllib.parse.quote(thumb, safe='')
            enc_full = urllib.parse.quote(full, safe='')
            enc_ti = urllib.parse.quote(title[:60], safe='')
            enc_pu = urllib.parse.quote(page_u, safe='')
            grid_html += (
                f'<a href="/images?q={enc_q}&view={enc_full}&t={enc_ti}&src={enc_pu}&{cfg_qs(cfg)}" '
                f'style="display:inline-block;width:47%;margin:1%;vertical-align:top;text-decoration:none;">'
                f'<img src="{prox_th}" style="width:100%;height:115px;object-fit:cover;border-radius:6px;border:1px solid #666;"></a>'
            )
        self.send_html(
            f'<!DOCTYPE html><html lang="{cfg["lang"]}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1.0">'
            f'<title>{q}</title>{theme_css(cfg)}</head>'
            f'<body translate="no" style="margin:0; font-family:sans-serif;">'
            f'{render_nav(cfg, q)}{render_search_header(cfg["se"], q, cfg, "img")}{viewer_html}'
            f'<div class="page-box" style="padding:6px;">{grid_html or "<p>Картинки не найдены.</p>"}</div></body></html>'
        )

    def handle_search_home(self, cfg, t, kb_attr):
        self.send_html(
            f'<!DOCTYPE html><html lang="{cfg["lang"]}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1.0">'
            f'<title>{t["find"]}</title>{theme_css(cfg)}</head>'
            f'<body translate="no" style="margin:0; font-family:sans-serif;">{render_nav(cfg)}'
            f'<div style="padding:12px;"><div class="card" style="border:2px solid #ccc; border-radius:6px; padding:12px;">'
            f'<h3 style="margin:0 0 10px 0; color:#cc0000; font-size:15px;">{t["find"]}</h3>'
            f'<form action="/" method="get">'
            f'<input type="text" name="url" {kb_attr} placeholder="{t["url_ph"]}" style="width:94%; padding:7px; margin-bottom:8px; font-size:14px;">'
            f'<div style="margin-bottom:10px; font-size:13px;">{t["search_lbl"]}:'
            f'<select name="se" style="padding:5px; width:100%; margin-top:4px;">'
            f'<option value="yandex" {"selected" if cfg["se"]=="yandex" else ""}>Яндекс (Рунет)</option>'
            f'<option value="google" {"selected" if cfg["se"]=="google" else ""}>Google Lite</option>'
            f'<option value="ddg" {"selected" if cfg["se"]=="ddg" else ""}>DuckDuckGo Lite</option>'
            f'<option value="wiki" {"selected" if cfg["se"]=="wiki" else ""}>Википедия RU</option>'
            f'</select></div>{hidden_inputs(cfg)}'
            f'<input type="submit" value="{t["find"]}" style="width:100%; padding:8px; background:#cc0000; color:#fff; border:none; border-radius:4px; font-weight:bold; font-size:14px;">'
            f'</form></div></div></body></html>'
        )

    def handle_settings(self, params, cfg, t):
        back_url = params.get('back', [''])[0].strip()
        def sel(k, val):
            return 'selected' if cfg[k] == val else ''
        self.send_html(
            f'<!DOCTYPE html><html lang="{cfg["lang"]}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1.0">'
            f'<title>{t["set_title"]}</title>{theme_css(cfg)}</head>'
            f'<body translate="no" style="margin:0; font-family:sans-serif;">{render_nav(cfg, back_url)}'
            f'<div style="padding:10px;"><div class="card" style="border:2px solid #ccc; border-radius:6px; padding:12px;">'
            f'<h3 style="margin:0 0 12px 0; color:#cc0000; font-size:16px;">&#9881; {t["set_title"]}</h3>'
            f'<form action="/" method="get"><input type="hidden" name="url" value="{back_url}">'
            f'<div style="margin-bottom:10px;"><b>{t["search_lbl"]}:</b><select name="se" style="width:100%; padding:7px;">'
            f'<option value="yandex" {sel("se","yandex")}>Яндекс (Yandex)</option>'
            f'<option value="google" {sel("se","google")}>Google Lite</option>'
            f'<option value="ddg" {sel("se","ddg")}>DuckDuckGo Lite</option>'
            f'<option value="wiki" {sel("se","wiki")}>Википедия (Wikipedia)</option></select></div>'
            f'<div style="margin-bottom:10px;"><b>{t["lang_lbl"]}:</b><select name="lang" style="width:100%; padding:7px;">'
            f'<option value="ru" {sel("lang","ru")}>Русский</option>'
            f'<option value="en" {sel("lang","en")}>English</option>'
            f'<option value="es" {sel("lang","es")}>Español</option></select></div>'
            f'<div style="margin-bottom:10px;"><b>{t["theme_lbl"]}:</b><select name="theme" style="width:100%; padding:7px;">'
            f'<option value="auto" {sel("theme","auto")}>{t["theme_auto"]}</option>'
            f'<option value="light" {sel("theme","light")}>{t["theme_light"]}</option>'
            f'<option value="dark" {sel("theme","dark")}>{t["theme_dark"]}</option></select></div>'
            f'<div style="margin-bottom:10px;"><b>{t["sound_lbl"]}:</b><select name="mute" style="width:100%; padding:7px;">'
            f'<option value="0" {sel("mute","0")}>{t["sound_on"]}</option>'
            f'<option value="1" {sel("mute","1")}>{t["sound_off"]}</option></select></div>'
            f'<div style="margin-bottom:10px;"><b>{t["img_lbl"]}:</b><select name="noimg" style="width:100%; padding:7px;">'
            f'<option value="0" {sel("noimg","0")}>{t["img_yes"]}</option>'
            f'<option value="1" {sel("noimg","1")}>{t["img_no"]}</option></select></div>'
            f'<div style="margin-bottom:10px;"><b>{t["kb_lbl"]}:</b><select name="kb" style="width:100%; padding:7px;">'
            f'<option value="1" {sel("kb","1")}>{t["kb_yes"]}</option>'
            f'<option value="0" {sel("kb","0")}>{t["kb_no"]}</option></select></div>'
            f'<div style="margin-bottom:14px;"><b>{t["font_lbl"]}:</b><select name="font" style="width:100%; padding:7px;">'
            f'<option value="norm" {sel("font","norm")}>{t["font_norm"]}</option>'
            f'<option value="big" {sel("font","big")}>{t["font_big"]}</option></select></div>'
            f'<input type="submit" value="{t["save"]}" style="width:100%; padding:10px; background:#cc0000; color:#fff; border:none; border-radius:4px; font-weight:bold;">'
            f'</form></div></div></body></html>'
        )

    def handle_yt(self, params, cfg, t, kb_attr):
        q = params.get('q', [''])[0].strip()
        results_html = ""
        if q:
            add_history(f"YouTube: {q}", f"/yt?q={urllib.parse.quote_plus(q)}&{cfg_qs(cfg)}", "yt")
            try:
                search_url = build_url("https", "www." + "youtube.com", "/results", {"search_query": q})
                raw_html = opener.open(urllib.request.Request(search_url, headers=HEADERS), timeout=10).read().decode('utf-8', errors='ignore')
                seen = set()
                for blk in raw_html.split('"videoRenderer":')[1:]:
                    m_vid = re.search(r'\{"videoId":"([a-zA-Z0-9_-]{11})"', blk)
                    m_title = re.search(r'"title":\{"runs":\[\{"text":"([^"]+)"\}', blk)
                    m_ch = re.search(r'"ownerText":\{"runs":\[\{"text":"([^"]+)","navigationEndpoint":\{.*?"browseId":"(UC[a-zA-Z0-9_-]+)"', blk)
                    if not m_vid or not m_title or m_vid.group(1) in seen:
                        continue
                    vid = m_vid.group(1)
                    seen.add(vid)
                    try:
                        title = json.loads('"' + m_title.group(1).replace('"', '\\"') + '"')
                    except Exception:
                        title = m_title.group(1)
                    ch_html = ""
                    if m_ch:
                        try:
                            ch_name = json.loads('"' + m_ch.group(1).replace('"', '\\"') + '"')
                        except Exception:
                            ch_name = m_ch.group(1)
                        ch_html = f'<div style="font-size:11px; margin-top:4px;">{t["channel"]}: <a href="/yt_channel?id={m_ch.group(2)}&{cfg_qs(cfg)}" style="font-weight:bold;">{ch_name}</a></div>'
                    results_html += (
                        f'<div style="border-bottom:1px solid #888; padding:8px 0; overflow:hidden;">'
                        f'<a href="/yt_watch?v={vid}&{cfg_qs(cfg)}" style="text-decoration:none; color:inherit;">'
                        f'<img src="{yt_thumb(vid)}" width="120" align="left" style="margin-right:8px; border:1px solid #888;">'
                        f'<div style="font-weight:bold; font-size:13px; color:#cc0000;">{title}</div></a>{ch_html}</div>'
                    )
                    if len(seen) >= 12:
                        break
            except Exception as e:
                results_html = f"<p style='color:red;'>Error: {e}</p>"
        if not results_html:
            results_html = f'<p style="opacity:0.7;">{t["yt_hint"]}</p>'
        self.send_html(
            f'<!DOCTYPE html><html lang="{cfg["lang"]}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1.0">'
            f'<title>{t["yt_title"]}</title>{theme_css(cfg)}</head>'
            f'<body translate="no" style="margin:0; font-family:sans-serif;">{render_nav(cfg)}'
            f'<div class="sub-bar" style="padding:8px; border-bottom:1px solid #aaa;"><b style="color:#cc0000;">{t["yt_title"]}</b>'
            f'<form action="/yt" method="get" style="margin-top:5px;">'
            f'<input type="text" name="q" value="{q}" {kb_attr} placeholder="{t["yt_ph"]}" style="width:72%; padding:5px;">'
            f'{hidden_inputs(cfg)}<input type="submit" value="{t["find"]}" style="width:22%; padding:5px; background:#cc0000; color:#fff; border:none; font-weight:bold;">'
            f'</form></div><div class="page-box" style="padding:8px;">{results_html}</div></body></html>'
        )

    def handle_yt_channel(self, params, cfg):
        cid = params.get('id', [''])[0].strip()
        if not cid:
            self.send_html("No ID")
            return
        author_name, subs_text, desc_text, avatar_proxy = cid, "", "", ""
        yt_host = "www." + "youtube.com"
        try:
            ch_html = opener.open(urllib.request.Request(build_url("https", yt_host, f"/channel/{cid}"), headers=HEADERS), timeout=10).read().decode('utf-8', errors='ignore')
            m_n = re.search(r'<meta property="og:title" content="([^"]+)"', ch_html)
            if m_n:
                author_name = m_n.group(1)
            m_a = re.search(r'<meta property="og:image" content="([^"]+)"', ch_html)
            if m_a:
                avatar_proxy = "/img?url=" + urllib.parse.quote(m_a.group(1), safe='')
            m_d = re.search(r'<meta property="og:description" content="([^"]*)"', ch_html)
            if m_d:
                desc_text = m_d.group(1)
            m_s = re.search(r'"subscriberCountText":\{"simpleText":"([^"]+)"\}', ch_html)
            if m_s:
                subs_text = m_s.group(1)
        except Exception:
            pass
        add_history(f"Канал: {author_name}", f"/yt_channel?id={cid}&{cfg_qs(cfg)}", "yt")
        try:
            xml_data = opener.open(build_url("https", yt_host, "/feeds/videos.xml", {"channel_id": cid}), timeout=10).read().decode('utf-8', errors='ignore')
            entries = re.findall(r'<entry>.*?<yt:videoId>([^<]+)</yt:videoId>.*?<title>([^<]+)</title>', xml_data, flags=re.DOTALL)
            vids_html = "".join(
                f'<div style="border-bottom:1px solid #888; padding:8px 0; overflow:hidden;">'
                f'<a href="/yt_watch?v={v}&{cfg_qs(cfg)}" style="text-decoration:none; color:inherit;">'
                f'<img src="{yt_thumb(v)}" width="120" align="left" style="margin-right:8px; border:1px solid #888;">'
                f'<div style="font-weight:bold; font-size:13px; color:#cc0000;">{ti}</div></a></div>'
                for v, ti in entries
            )
            ava_img = f'<img src="{avatar_proxy}" width="54" height="54" align="left" style="margin-right:10px; border-radius:50%; border:2px solid #fff;">' if avatar_proxy else ''
            self.send_html(
                f'<!DOCTYPE html><html lang="{cfg["lang"]}"><head><meta charset="utf-8">'
                f'<meta name="viewport" content="width=device-width, initial-scale=1.0">'
                f'<title>{author_name}</title>{theme_css(cfg)}</head>'
                f'<body translate="no" style="margin:0; font-family:sans-serif;">{render_nav(cfg)}'
                f'<div style="padding:10px; background:#222; color:#fff; overflow:hidden;">{ava_img}'
                f'<div style="font-weight:bold; font-size:15px; padding-top:4px;">{author_name}</div>'
                f'<div style="font-size:12px; color:#ccc;">{subs_text}</div></div>'
                f'<div class="sub-bar" style="padding:8px; font-size:12px;">{desc_text}</div>'
                f'<div class="page-box" style="padding:8px;">{vids_html}</div></body></html>'
            )
        except Exception as e:
            self.send_html(f"{render_nav(cfg)}<p>Error: {e}</p>")

    def handle_yt_watch(self, params, cfg, t):
        vid = params.get('v', [''])[0].strip()
        if not vid:
            self.send_html("No ID")
            return
        title, views, ch_id, ch_name, desc, comments_html = f"Video {vid}", "", "", "", "", ""
        yt_host = "www." + "youtube.com"
        try:
            page_html = opener.open(urllib.request.Request(build_url("https", yt_host, "/watch", {"v": vid}), headers=HEADERS), timeout=10).read().decode('utf-8', errors='ignore')
            m_t = re.search(r'<meta name="title" content="([^"]+)"', page_html)
            if m_t:
                title = m_t.group(1)
            m_v = re.search(r'"viewCount":"(\d+)"', page_html)
            if m_v:
                views = f"{t['views']}: {int(m_v.group(1)):,}".replace(",", " ")
            m_cid = re.search(r'"channelId":"(UC[a-zA-Z0-9_-]{20,})"', page_html)
            if m_cid:
                ch_id = m_cid.group(1)
            m_cn = re.search(r'<link itemprop="name" content="([^"]+)"', page_html) or re.search(r'"ownerChannelName":"([^"]+)"', page_html)
            if m_cn:
                ch_name = m_cn.group(1)
            m_d = re.search(r'"shortDescription":"([^"]*)"', page_html)
            if m_d:
                desc = json.loads('"' + m_d.group(1).replace('"', '\\"') + '"')[:400].replace("\n", "<br>")
            for ca, ct, cl in fetch_yt_comments(page_html):
                like_str = f" (+{cl})" if cl else ""
                comments_html += (
                    f'<div style="border-bottom:1px solid #888; padding:6px 0; font-size:12px;">'
                    f'<div style="font-weight:bold; color:#cc0000;">{ca}{like_str}</div>'
                    f'<div style="margin-top:2px;">{ct}</div></div>'
                )
        except Exception:
            pass
        add_history(title, f"/yt_watch?v={vid}&{cfg_qs(cfg)}", "yt")
        ch_link = f'<a href="/yt_channel?id={ch_id}&{cfg_qs(cfg)}" style="font-weight:bold; text-decoration:underline;">{ch_name or t["channel"]}</a>' if ch_id else (ch_name or '—')
        embed_url = "https://www." + "youtube-nocookie.com" + "/embed/" + vid + ("?mute=1" if cfg['mute'] == '1' else "")
        yt_direct = build_url("https", yt_host, "/watch", {"v": vid})
        self.send_html(
            f'<!DOCTYPE html><html lang="{cfg["lang"]}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1.0">'
            f'<title>{title}</title>{theme_css(cfg)}</head>'
            f'<body translate="no" style="margin:0; font-family:sans-serif;">{render_nav(cfg)}'
            f'<div class="page-box" style="padding:8px;">'
            f'<iframe width="100%" height="220" src="{embed_url}" frameborder="0" allowfullscreen style="background:#000;"></iframe>'
            f'<h3 style="margin:8px 0 4px 0; font-size:15px;">{title}</h3>'
            f'<div style="font-size:12px; opacity:0.8; margin-bottom:6px;">{t["author"]}: {ch_link} | {views}</div>'
            f'<div style="margin:8px 0;"><a href="{yt_direct}" target="_blank" style="display:inline-block; background:#cc0000; color:#fff; padding:8px 12px; text-decoration:none; font-weight:bold; border-radius:4px; font-size:12px;">{t["open_yt"]}</a></div>'
            f'<div style="font-size:12px; border-top:1px solid #888; padding-top:8px; margin-top:8px;">{desc}</div>'
            f'<div style="margin-top:14px; border-top:2px solid #cc0000; padding-top:8px;">'
            f'<b style="font-size:13px; color:#cc0000;">{t["comments_lbl"]}</b>'
            f'<div style="margin-top:6px;">{comments_html or t["no_comments"]}</div></div></div></body></html>'
        )

    def handle_home(self, cfg, t, kb_attr):
        tiles = ""
        for idx, link in enumerate(SPEED_DIAL_URLS):
            if link.startswith('/'):
                href = f"{link}?{cfg_qs(cfg)}"
            else:
                enc = urllib.parse.quote(link, safe='')
                href = f"/?url={enc}&{cfg_qs(cfg)}"
            icon = SPEED_DIAL_ICONS[idx]
            name = t["sd"][idx]
            tiles += (
                f'<td width="33%" align="center" style="padding:4px;">'
                f'<a href="{href}" class="card" style="display:block; border:2px solid #ccc; border-radius:6px; '
                f'padding:10px 4px; text-decoration:none; font-weight:bold; font-size:12px;">{icon}{name}</a></td>'
            )
            if (idx + 1) % 3 == 0:
                tiles += "</tr><tr>"
        top_bar = (
            f'<div style="background:#cc0000; color:#fff; padding:8px; border-bottom:2px solid #880000;">'
            f'<div style="font-weight:bold; font-size:14px; margin-bottom:6px;">Opera Mini Web Engine (Cloud)'
            f'<a href="/history?{cfg_qs(cfg)}" style="float:right; color:#fff; text-decoration:none; font-size:11px; background:#880000; padding:2px 6px; border-radius:3px;">&#128339; {t["hist"]}</a></div>'
            f'<form action="/" method="get" style="margin:0;">'
            f'<input type="text" name="url" {kb_attr} placeholder="{t["url_ph"]}" style="width:72%; padding:5px; border:1px solid #660000; border-radius:3px;">'
            f'{hidden_inputs(cfg)}<input type="submit" value="Go" style="width:20%; padding:5px; background:#333; color:#fff; border:none; border-radius:3px; font-weight:bold;"></form></div>'
        )
        bot_bar = (
            f'<div style="padding:4px; margin-top:4px;">'
            f'<form action="/" method="get" class="card" style="margin:0; border:2px solid #ccc; border-radius:6px; padding:6px;">'
            f'<table width="100%" cellspacing="0" cellpadding="0"><tr>'
            f'<td style="padding-right:6px;"><input type="text" name="url" {kb_attr} placeholder="{t["bottom_ph"]}" style="width:100%; box-sizing:border-box; padding:8px; border:1px solid #aaa; border-radius:4px; font-size:13px;"></td>'
            f'<td width="70">{hidden_inputs(cfg)}<input type="submit" value="{t["find"]}" style="width:100%; padding:8px 0; background:#cc0000; color:#fff; border:none; border-radius:4px; font-weight:bold; font-size:13px;"></td>'
            f'</tr></table></form></div>'
        )
        fab_btn = (
            f'<div style="position:fixed; right:10px; bottom:10px; z-index:99;">'
            f'<a href="/settings?{cfg_qs(cfg)}" style="display:inline-block; background:#cc0000; color:#fff; text-decoration:none; font-weight:bold; font-size:14px; padding:9px 13px; border-radius:20px; border:2px solid #fff; box-shadow:0 2px 6px rgba(0,0,0,0.4);">&#9881; {t["settings"]}</a></div>'
        )
        page_html = (
            f'<!DOCTYPE html><html lang="{cfg["lang"]}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1.0">'
            f'<title>Opera Mini Symbian Cloud</title>{theme_css(cfg)}</head>'
            f'<body translate="no" style="margin:0; padding:0; font-family:sans-serif;">'
            f'{top_bar}<div style="padding:6px; padding-bottom:55px;">'
            f'<table width="100%" cellspacing="0" cellpadding="0"><tr>{tiles}</tr></table>'
            f'{bot_bar}</div>{fab_btn}</body></html>'
        )
        self.send_html(page_html)

    def fetch_with_fallback(self, target_url, post_data, req_headers):
        try:
            req = urllib.request.Request(target_url, data=post_data, headers=req_headers)
            return opener.open(req, timeout=15)
        except urllib.error.HTTPError as e:
            if e.code in (403, 451) and not post_data:
                arch_host = "archive." + "org"
                arch_api = f"https://{arch_host}/wayback/available?url=" + urllib.parse.quote(target_url, safe='')
                raw = opener.open(urllib.request.Request(arch_api, headers={'User-Agent': 'SymbianOperaEngine/1.0'}), timeout=8).read().decode('utf-8', errors='ignore')
                snap = json.loads(raw).get("archived_snapshots", {}).get("closest", {})
                if snap.get("available") and snap.get("url"):
                    arch_url = snap["url"].replace("http://", "https://")
                    return opener.open(urllib.request.Request(arch_url, headers=req_headers), timeout=15)
            raise

    def process_page(self, target_url, cfg, post_data=None, ref_url=""):
        t = LANGS[cfg['lang']]
        if 'youtube.com' in target_url or 'youtu.be/' in target_url:
            m = re.search(r'(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})', target_url)
            if m:
                self.send_html(f"<meta http-equiv='refresh' content='0;url=/yt_watch?v={m.group(1)}&{cfg_qs(cfg)}'>")
                return

        if not is_domain(target_url):
            add_history(target_url, f"/?url={urllib.parse.quote(target_url)}&{cfg_qs(cfg)}", "search")
            engine_name, res_list = fetch_search_results(target_url, cfg['se'], cfg)
            search_hdr = render_search_header(cfg['se'], target_url, cfg, "web")
            items_html = "".join(
                f'<div style="border-bottom:1px solid #888; padding:8px 0;">'
                f'<a href="/?url={urllib.parse.quote(u, safe="")}&{cfg_qs(cfg)}" style="font-weight:bold; font-size:14px; text-decoration:none;">{ti}</a>'
                f'<div style="font-size:11px; color:#2e7d32; word-break:break-all;">{u}</div>'
                f'<div style="font-size:12px; margin-top:3px; opacity:0.85;">{sn}</div></div>'
                for ti, u, sn in res_list
            )
            self.send_html(
                f'<!DOCTYPE html><html lang="{cfg["lang"]}"><head><meta charset="utf-8">'
                f'<meta name="viewport" content="width=device-width, initial-scale=1.0">'
                f'<title>{target_url}</title>{theme_css(cfg)}</head>'
                f'<body translate="no" style="margin:0; font-family:sans-serif;">'
                f'{render_nav(cfg, target_url)}{search_hdr}'
                f'<div class="page-box" style="padding:8px;">{items_html or "<p>Ничего не найдено.</p>"}</div></body></html>'
            )
            return

        if not target_url.startswith(('http://', 'https://')):
            target_url = 'https://' + target_url

        req_headers = dict(HEADERS)
        req_headers['Accept-Language'] = f"{cfg['lang']},en;q=0.8"
        if ref_url:
            req_headers['Referer'] = ref_url
        if "google." in target_url:
            req_headers['User-Agent'] = SYMBIAN_UA
        if "wikipedia.org" in target_url or "wikimedia.org" in target_url:
            req_headers['User-Agent'] = 'SymbianOperaEngine/1.0 (https://onrender.com; contact@example.com)'

        try:
            with self.fetch_with_fallback(target_url, post_data, req_headers) as resp:
                final_url = resp.geturl()
                ctype = resp.headers.get('Content-Type', '')
                if 'text/html' not in ctype and 'xhtml' not in ctype:
                    self.send_response(200)
                    self.send_header('Content-Type', ctype or 'application/octet-stream')
                    self.end_headers()
                    self.wfile.write(resp.read())
                    return
                raw_bytes = resp.read()
                m_cs = re.search(r'charset=([a-zA-Z0-9_-]+)', ctype, re.IGNORECASE)
                content = raw_bytes.decode(m_cs.group(1) if m_cs else 'utf-8', errors='ignore')

            m_pt = re.search(r'<title[^>]*>(.*?)</title>', content, flags=re.DOTALL | re.IGNORECASE)
            add_history(re.sub(r'<[^>]+>', '', m_pt.group(1)).strip() if m_pt else final_url, f"/?url={urllib.parse.quote(final_url, safe='')}&{cfg_qs(cfg)}", "web")

            for tag in ('script', 'style', 'svg', 'iframe'):
                content = re.sub(rf'<{tag}.*?>.*?</{tag}>', '', content, flags=re.DOTALL | re.IGNORECASE)
            content = re.sub(r'<link[^>]+rel=["\']stylesheet["\'][^>]*>', '', content, flags=re.IGNORECASE)
            if cfg['mute'] == '1':
                content = re.sub(r'<(video|audio)([^>]*)>', r'<\1 muted\2>', content, flags=re.IGNORECASE)
            if cfg['noimg'] == '1':
                content = re.sub(r'<img[^>]*>', '[IMG]', content, flags=re.IGNORECASE)
            else:
                enc_ref = urllib.parse.quote(final_url, safe='')
                content = re.sub(r'src=["\']([^"\']+)["\']', lambda m: f'src="{m.group(1)}" style="max-width:100%;height:auto;"' if m.group(1).startswith('data:') else f'src="/img?url={urllib.parse.quote(urllib.parse.urljoin(final_url, m.group(1)), safe="")}&ref={enc_ref}" style="max-width:100%;height:auto;"', content, flags=re.IGNORECASE)

            enc_crf = urllib.parse.quote(final_url, safe='')
            content = re.sub(r'href=["\']([^"\']+)["\']', lambda m: f'href="{m.group(1)}"' if m.group(1).startswith(('javascript:', 'mailto:', 'tel:', '#')) else f'href="/?url={urllib.parse.quote(urllib.parse.urljoin(final_url, m.group(1)), safe="")}&{cfg_qs(cfg)}&ref={enc_crf}"', content, flags=re.IGNORECASE)

            def fix_form(m):
                attrs = m.group(1)
                act_m = re.search(r'action=["\']([^"\']*)["\']', attrs, flags=re.IGNORECASE)
                meth_m = re.search(r'method=["\']([^"\']*)["\']', attrs, flags=re.IGNORECASE)
                full_act = urllib.parse.urljoin(final_url, act_m.group(1) if act_m else '')
                if (meth_m.group(1) if meth_m else 'get').lower() == 'post':
                    return f'<form action="/?url={urllib.parse.quote(full_act, safe="")}&{cfg_qs(cfg)}&ref={enc_crf}" method="post">'
                return f'<form action="/" method="get"><input type="hidden" name="form_action" value="{full_act}">{hidden_inputs(cfg)}'
            content = re.sub(r'<form([^>]*)>', fix_form, content, flags=re.IGNORECASE)

            self.send_html(
                f'<!DOCTYPE html><html lang="{cfg["lang"]}"><head><meta charset="utf-8">'
                f'<meta name="viewport" content="width=device-width, initial-scale=1.0">{theme_css(cfg)}</head>'
                f'<body translate="no" style="margin:0; font-family:sans-serif;">'
                f'{render_nav(cfg, final_url)}<div class="page-box" style="line-height:1.4; padding:6px;">{content}</div></body></html>'
            )
        except Exception as e:
            self.send_html(
                f'<!DOCTYPE html><html lang="{cfg["lang"]}"><head><meta charset="utf-8">{theme_css(cfg)}</head>'
                f'<body style="margin:0; font-family:sans-serif;">{render_nav(cfg)}'
                f'<div style="padding:15px;"><h3 style="color:#cc0000;">{t["err_page"]}</h3><p>{e}</p></div></body></html>'
            )

if __name__ == '__main__':
    ThreadingHTTPServer(('0.0.0.0', int(os.environ.get('PORT', 8080))), OperaMiniEngine).serve_forever()
