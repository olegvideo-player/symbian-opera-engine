from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request
import urllib.parse
import http.cookiejar
import re
import ssl
import os
import json

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(
    urllib.request.HTTPSHandler(context=ctx),
    urllib.request.HTTPCookieProcessor(cj)
)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8'
}

SYMBIAN_UA = 'Mozilla/5.0 (SymbianOS/9.4; U; Series60/5.0 Nokia5800d-1/60.0.003; Profile/MIDP-2.1 Configuration/CLDC-1.1 ) AppleWebKit/525 (KHTML, like Gecko) Version/3.0 BrowserNG/7.2.5.2'

SPEED_DIAL = [
    ("YouTube Lite", "/yt"),
    ("Google Lite", "https://google.com"),
    ("Википедия RU", "https://wikipedia.org"),
    ("Trashbox", "https://trashbox.ru"),
    ("4PDA Форум", "https://4pda.to"),
    ("GitHub", "https://github.com"),
    ("Хабр", "https://habr.com"),
    ("Новости", "https://lenta.ru"),
    ("Погода", "https://wttr.in"),
]

def build_url(scheme, netloc, path, query_dict=None):
    q = urllib.parse.urlencode(query_dict) if query_dict else ""
    return urllib.parse.urlunparse((scheme, netloc, path, "", q, ""))

def is_domain(text):
    t = text.strip().lower()
    if ' ' in t:
        return False
    if t.startswith(('http://', 'https://')):
        return True
    return bool(re.match(r'^[a-z0-9-]+(\.[a-z0-9-]+)+(/.*)?$', t))

def yt_thumb(vid, quality="mqdefault.jpg"):
    host = "i." + "ytimg.com"
    raw = build_url("https", host, f"/vi/{vid}/{quality}")
    return "/img?url=" + urllib.parse.quote(raw, safe='')

def render_nav(curr_url="", no_img="0", kb="1"):
    toggle_img = '0' if no_img == '1' else '1'
    enc_curr = urllib.parse.quote(curr_url, safe='')
    extra_btn = f'<a href="/?url={enc_curr}&noimg={toggle_img}&kb={kb}" style="color:#fff; text-decoration:none; background:#333; padding:3px 6px; border-radius:3px; margin-left:4px;">{"Вкл. фото" if no_img=="1" else "Без фото"}</a>' if curr_url else ''
    kb_attr = 'inputmode="none"' if kb == '0' else ''
    return f"""
    <div translate="no" style="background:#cc0000; color:#fff; padding:6px; font-family:sans-serif; font-size:12px; border-bottom:2px solid #880000;">
        <a href="/?noimg={no_img}&kb={kb}" style="color:#fff; text-decoration:none; font-weight:bold; background:#880000; padding:3px 6px; border-radius:3px;">[Меню]</a>
        <a href="/yt?kb={kb}" style="color:#fff; text-decoration:none; font-weight:bold; background:#222; padding:3px 6px; border-radius:3px; margin-left:4px;">[YouTube]</a>
        {extra_btn}
        <form action="/" method="get" style="margin-top:5px;">
            <input type="text" name="url" value="{curr_url}" {kb_attr} placeholder="Введите URL (google.com) или запрос..." style="width:75%; padding:4px; font-size:12px;">
            <input type="hidden" name="noimg" value="{no_img}">
            <input type="hidden" name="kb" value="{kb}">
            <input type="submit" value="Go" style="width:18%; padding:4px; background:#222; color:#fff; border:none;">
        </form>
    </div>
    """

class OperaMiniEngine(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(length)
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        target_url = params.get('url', [''])[0].strip()
        no_img = params.get('noimg', ['0'])[0]
        kb = params.get('kb', ['1'])[0]
        ref_url = params.get('ref', [''])[0].strip()

        if not target_url:
            self.send_response(302)
            self.send_header('Location', f'/?noimg={no_img}&kb={kb}')
            self.end_headers()
            return

        self.process_page(target_url, no_img, kb, post_data=post_data, ref_url=ref_url)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        kb = params.get('kb', ['1'])[0]
        kb_attr = 'inputmode="none"' if kb == '0' else ''

        if parsed.path == '/img':
            img_url = params.get('url', [''])[0].strip()
            ref_url = params.get('ref', [''])[0].strip()
            if not img_url:
                self.send_response(404)
                self.end_headers()
                return
            try:
                img_headers = dict(HEADERS)
                if ref_url:
                    img_headers['Referer'] = ref_url
                req = urllib.request.Request(img_url, headers=img_headers)
                with opener.open(req, timeout=10) as resp:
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
            return

        if parsed.path == '/yt':
            q = params.get('q', [''])[0].strip()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()

            results_html = ""
            if q:
                try:
                    search_url = build_url("https", "youtube.com", "/results", {"search_query": q})
                    req = urllib.request.Request(search_url, headers=HEADERS)
                    raw_html = opener.open(req, timeout=10).read().decode('utf-8', errors='ignore')
                    
                    blocks = raw_html.split('"videoRenderer":')[1:]
                    seen = set()
                    for blk in blocks:
                        m_vid = re.search(r'\{"videoId":"([a-zA-Z0-9_-]{11})"', blk)
                        m_title = re.search(r'"title":\{"runs":\[\{"text":"([^"]+)"\}', blk)
                        m_ch = re.search(r'"ownerText":\{"runs":\[\{"text":"([^"]+)","navigationEndpoint":\{.*?"browseId":"(UC[a-zA-Z0-9_-]+)"', blk)
                        if not m_vid or not m_title:
                            continue
                        vid = m_vid.group(1)
                        if vid in seen:
                            continue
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
                            ch_id = m_ch.group(2)
                            ch_html = f'<div style="font-size:11px; margin-top:4px;">Канал: <a href="/yt_channel?id={ch_id}&kb={kb}" style="color:#0055cc; font-weight:bold;">{ch_name}</a></div>'

                        thumb = yt_thumb(vid, "mqdefault.jpg")
                        results_html += f"""
                        <div style="border-bottom:1px solid #ccc; padding:8px 0; overflow:hidden;">
                            <a href="/yt_watch?v={vid}&kb={kb}" style="text-decoration:none; color:#111;">
                                <img src="{thumb}" width="120" align="left" style="margin-right:8px; border:1px solid #999;">
                                <div style="font-weight:bold; font-size:13px; color:#cc0000;">{title}</div>
                            </a>
                            {ch_html}
                        </div>
                        """
                        if len(seen) >= 12:
                            break
                    if not results_html:
                        results_html = "<p>Видео не найдены. Попробуй другой запрос.</p>"
                except Exception as e:
                    results_html = f"<p style='color:red;'>Ошибка поиска YouTube: {e}</p>"
            else:
                results_html = "<p style='color:#555;'>Введите запрос сверху для поиска роликов и каналов.</p>"

            html = f"""<!DOCTYPE html>
            <html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>YouTube Symbian Lite</title></head>
            <body translate="no" style="margin:0; font-family:sans-serif; background:#fff; color:#111;">
                {render_nav("", "0", kb)}
                <div style="padding:8px; background:#f2f2f2; border-bottom:1px solid #ccc;">
                    <b style="color:#cc0000;">YouTube Lite (Видео и Каналы)</b>
                    <form action="/yt" method="get" style="margin-top:5px;">
                        <input type="text" name="q" value="{q}" {kb_attr} placeholder="Поиск видео или канала..." style="width:72%; padding:5px;">
                        <input type="hidden" name="kb" value="{kb}">
                        <input type="submit" value="Найти" style="width:22%; padding:5px; background:#cc0000; color:#fff; border:none; font-weight:bold;">
                    </form>
                </div>
                <div style="padding:8px;">{results_html}</div>
            </body></html>"""
            self.wfile.write(html.encode('utf-8'))
            return

        if parsed.path == '/yt_channel':
            cid = params.get('id', [''])[0].strip()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()

            if not cid:
                self.wfile.write(b"No channel ID")
                return

            author_name = cid
            subs_text = ""
            desc_text = ""
            avatar_proxy = ""

            try:
                ch_url = build_url("https", "youtube.com", f"/channel/{cid}")
                ch_html = opener.open(urllib.request.Request(ch_url, headers=HEADERS), timeout=10).read().decode('utf-8', errors='ignore')
                
                m_name = re.search(r'<meta property="og:title" content="([^"]+)"', ch_html)
                if m_name:
                    author_name = m_name.group(1)

                m_ava = re.search(r'<meta property="og:image" content="([^"]+)"', ch_html)
                if m_ava:
                    avatar_proxy = "/img?url=" + urllib.parse.quote(m_ava.group(1), safe='')

                m_desc = re.search(r'<meta property="og:description" content="([^"]*)"', ch_html)
                if m_desc:
                    desc_text = m_desc.group(1)

                m_subs = re.search(r'"subscriberCountText":\{"simpleText":"([^"]+)"\}', ch_html)
                if not m_subs:
                    m_subs = re.search(r'"content":"([^"]*(?:подписчик|subscriber)[^"]*)"', ch_html, re.IGNORECASE)
                if m_subs:
                    try:
                        subs_text = json.loads('"' + m_subs.group(1).replace('"', '\\"') + '"')
                    except Exception:
                        subs_text = m_subs.group(1)
            except Exception:
                pass

            try:
                rss_url = build_url("https", "youtube.com", "/feeds/videos.xml", {"channel_id": cid})
                xml_data = opener.open(rss_url, timeout=10).read().decode('utf-8', errors='ignore')
                if author_name == cid:
                    m_author = re.search(r'<author>\s*<name>([^<]+)</name>', xml_data)
                    if m_author:
                        author_name = m_author.group(1)
                entries = re.findall(r'<entry>.*?<yt:videoId>([^<]+)</yt:videoId>.*?<title>([^<]+)</title>', xml_data, flags=re.DOTALL)

                vids_html = ""
                for vid, title in entries:
                    thumb = yt_thumb(vid, "mqdefault.jpg")
                    vids_html += f"""
                    <div style="border-bottom:1px solid #ccc; padding:8px 0; overflow:hidden;">
                        <a href="/yt_watch?v={vid}&kb={kb}" style="text-decoration:none; color:#111;">
                            <img src="{thumb}" width="120" align="left" style="margin-right:8px; border:1px solid #999;">
                            <div style="font-weight:bold; font-size:13px; color:#cc0000;">{title}</div>
                        </a>
                    </div>
                    """

                ava_img = f'<img src="{avatar_proxy}" width="54" height="54" align="left" style="margin-right:10px; border-radius:50%; border:2px solid #fff;">' if avatar_proxy else ''
                subs_html = f'<div style="font-size:12px; color:#ccc; margin-top:2px;">{subs_text}</div>' if subs_text else ''
                desc_html = f'<div style="padding:8px; background:#f4f4f4; border-bottom:1px solid #ccc; font-size:12px; color:#333;">{desc_text}</div>' if desc_text else ''

                html = f"""<!DOCTYPE html>
                <html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{author_name}</title></head>
                <body translate="no" style="margin:0; font-family:sans-serif; background:#fff; color:#111;">
                    {render_nav("", "0", kb)}
                    <div style="padding:10px; background:#222; color:#fff; overflow:hidden;">
                        {ava_img}
                        <div style="font-weight:bold; font-size:15px; padding-top:4px;">{author_name}</div>
                        {subs_html}
                    </div>
                    {desc_html}
                    <div style="padding:8px;">{vids_html or '<p>Видео не найдены</p>'}</div>
                </body></html>"""
                self.wfile.write(html.encode('utf-8'))
            except Exception as e:
                self.wfile.write(f"{render_nav('', '0', kb)}<p>Ошибка загрузки канала: {e}</p>".encode('utf-8'))
            return

        if parsed.path == '/yt_watch':
            vid = params.get('v', [''])[0].strip()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()

            if not vid:
                self.wfile.write(b"No video ID")
                return

            title = f"Видео {vid}"
            views = ""
            ch_id = ""
            ch_name = ""
            desc = ""
            try:
                watch_url = build_url("https", "youtube.com", "/watch", {"v": vid})
                page_html = opener.open(urllib.request.Request(watch_url, headers=HEADERS), timeout=10).read().decode('utf-8', errors='ignore')
                
                m_t = re.search(r'<meta name="title" content="([^"]+)"', page_html)
                if not m_t:
                    m_t = re.search(r'"title":"([^"]+)","lengthSeconds"', page_html)
                if m_t:
                    try:
                        title = json.loads('"' + m_t.group(1).replace('"', '\\"') + '"')
                    except Exception:
                        title = m_t.group(1)

                m_v = re.search(r'"viewCount":"(\d+)"', page_html)
                if m_v:
                    views = f"Просмотров: {int(m_v.group(1)):,}".replace(",", " ")

                # Ищем ID канала и имя автора раздельно, чтобы всегда находились
                m_cid = re.search(r'"channelId":"(UC[a-zA-Z0-9_-]{20,})"', page_html)
                if m_cid:
                    ch_id = m_cid.group(1)

                m_cname = re.search(r'<link itemprop="name" content="([^"]+)"', page_html)
                if not m_cname:
                    m_cname = re.search(r'"ownerChannelName":"([^"]+)"', page_html)
                if not m_cname:
                    m_cname = re.search(r'"author":"([^"]+)"', page_html)
                if m_cname:
                    try:
                        ch_name = json.loads('"' + m_cname.group(1).replace('"', '\\"') + '"')
                    except Exception:
                        ch_name = m_cname.group(1)

                m_d = re.search(r'"shortDescription":"([^"]*)"', page_html)
                if m_d:
                    desc = json.loads('"' + m_d.group(1).replace('"', '\\"') + '"')[:400].replace("\n", "<br>")
            except Exception:
                pass

            if ch_id and ch_name:
                ch_link = f'<a href="/yt_channel?id={ch_id}&kb={kb}" style="color:#0055cc; font-weight:bold; text-decoration:underline;">{ch_name}</a>'
            elif ch_id:
                ch_link = f'<a href="/yt_channel?id={ch_id}&kb={kb}" style="color:#0055cc; font-weight:bold; text-decoration:underline;">Перейти на канал</a>'
            elif ch_name:
                ch_link = f'<span style="color:#0055cc; font-weight:bold;">{ch_name}</span>'
            else:
                ch_link = 'Неизвестен'

            embed_url = build_url("https", "youtube-nocookie.com", f"/embed/{vid}")
            yt_direct = build_url("https", "youtube.com", "/watch", {"v": vid})
            html = f"""<!DOCTYPE html>
            <html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{title}</title></head>
            <body translate="no" style="margin:0; font-family:sans-serif; background:#fff; color:#111;">
                {render_nav("", "0", kb)}
                <div style="padding:8px;">
                    <iframe width="100%" height="220" src="{embed_url}" frameborder="0" allowfullscreen style="background:#000;"></iframe>
                    <h3 style="margin:8px 0 4px 0; font-size:15px;">{title}</h3>
                    <div style="font-size:12px; color:#555; margin-bottom:6px;">
                        Автор: {ch_link} | {views}
                    </div>
                    <div style="margin:8px 0;">
                        <a href="{yt_direct}" target="_blank" style="display:inline-block; background:#cc0000; color:#fff; padding:8px 12px; text-decoration:none; font-weight:bold; border-radius:4px; font-size:12px;">Открыть в приложении YouTube</a>
                    </div>
                    <div style="font-size:12px; color:#222; border-top:1px solid #ccc; padding-top:8px; margin-top:8px;">
                        {desc}
                    </div>
                    <div style="margin-top:12px;"><a href="/yt?kb={kb}" style="color:#cc0000;">&larr; Назад к поиску</a></div>
                </div>
            </body></html>"""
            self.wfile.write(html.encode('utf-8'))
            return

        target_url = params.get('url', [''])[0].strip()
        no_img = params.get('noimg', ['0'])[0]
        ref_url = params.get('ref', [''])[0].strip()

        if not target_url and 'form_action' in params:
            action = params.get('form_action', [''])[0]
            extra = {k: v[0] for k, v in params.items() if k not in ('form_action', 'noimg', 'kb', 'ref')}
            sep = '&' if '?' in action else '?'
            target_url = action + (sep + urllib.parse.urlencode(extra) if extra else '')

        if not target_url:
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()

            tiles = ""
            for idx, (title, link) in enumerate(SPEED_DIAL):
                href = f"{link}?noimg={no_img}&kb={kb}" if link.startswith('/') else f"/?url={urllib.parse.quote(link, safe='')}&noimg={no_img}&kb={kb}"
                tiles += f'''
                <td width="33%" align="center" style="padding:4px;">
                    <a href="{href}" style="display:block; background:#fff; border:2px solid #ccc; border-radius:6px; padding:12px 4px; text-decoration:none; color:#222; font-weight:bold; font-size:12px;">
                        <div style="color:#cc0000; font-size:16px; margin-bottom:4px;">[O]</div>
                        {title}
                    </a>
                </td>'''
                if (idx + 1) % 3 == 0:
                    tiles += "</tr><tr>"

            toggle_kb = '0' if kb == '1' else '1'
            kb_label = 'Включена (Отключить для кнопочных)' if kb == '1' else 'Отключена (Кнопочный режим)'

            html = f"""<!DOCTYPE html>
            <html lang="ru">
            <head>
                <meta charset="utf-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>Opera Mini Symbian Cloud</title>
            </head>
            <body translate="no" style="margin:0; padding:0; font-family:sans-serif; background:#e5e5e5; color:#111;">
                <div style="background:#cc0000; color:#fff; padding:8px; border-bottom:2px solid #880000;">
                    <div style="font-weight:bold; font-size:14px; margin-bottom:6px;">Opera Mini Web Engine (Cloud)</div>
                    <form action="/" method="get" style="margin:0;">
                        <input type="text" name="url" {kb_attr} placeholder="Введите URL (google.com) или запрос..." style="width:72%; padding:5px; border:1px solid #660000; border-radius:3px;">
                        <input type="hidden" name="noimg" value="{no_img}">
                        <input type="hidden" name="kb" value="{kb}">
                        <input type="submit" value="Go" style="width:20%; padding:5px; background:#333; color:#fff; border:none; border-radius:3px; font-weight:bold;">
                    </form>
                </div>
                <div style="padding:6px; background:#d0d0d0; font-size:11px; border-bottom:1px solid #aaa; line-height:1.5;">
                    Картинки: <a href="/?noimg={'0' if no_img=='1' else '1'}&kb={kb}" style="color:#cc0000; font-weight:bold;">
                        {'Выкл (Вкл)' if no_img=='1' else 'Вкл (Выкл)'}
                    </a> | 
                    Экранная клав.: <a href="/?noimg={no_img}&kb={toggle_kb}" style="color:#cc0000; font-weight:bold;">
                        {kb_label}
                    </a>
                </div>
                <div style="padding:6px;">
                    <table width="100%" cellspacing="0" cellpadding="0">
                        <tr>{tiles}</tr>
                    </table>
                    <div style="padding:4px; margin-top:4px;">
                        <form action="/" method="get" style="margin:0; background:#fff; border:2px solid #ccc; border-radius:6px; padding:6px;">
                            <table width="100%" cellspacing="0" cellpadding="0">
                                <tr>
                                    <td style="padding-right:6px;">
                                        <input type="text" name="url" {kb_attr} placeholder="Нажмите для ввода адреса или поиска..." style="width:100%; box-sizing:border-box; padding:8px; border:1px solid #aaa; border-radius:4px; font-size:13px;">
                                    </td>
                                    <td width="65">
                                        <input type="hidden" name="noimg" value="{no_img}">
                                        <input type="hidden" name="kb" value="{kb}">
                                        <input type="submit" value="Найти" style="width:100%; padding:8px 0; background:#cc0000; color:#fff; border:none; border-radius:4px; font-weight:bold; font-size:13px;">
                                    </td>
                                </tr>
                            </table>
                        </form>
                    </div>
                </div>
            </body>
            </html>"""
            self.wfile.write(html.encode('utf-8'))
            return

        self.process_page(target_url, no_img, kb, ref_url=ref_url)

    def process_page(self, target_url, no_img="0", kb="1", post_data=None, ref_url=""):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()

        if 'youtube.com' in target_url or 'youtu.be/' in target_url:
            m = re.search(r'(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})', target_url)
            if m:
                self.wfile.write(f"<meta http-equiv='refresh' content='0;url=/yt_watch?v={m.group(1)}&kb={kb}'>".encode('utf-8'))
                return

        if not is_domain(target_url):
            target_url = build_url("https", "www.google.com", "/search", {"q": target_url, "gbv": "1"})
        elif not target_url.startswith(('http://', 'https://')):
            target_url = 'https://' + target_url

        req_headers = dict(HEADERS)
        if ref_url:
            req_headers['Referer'] = ref_url
        if "google." in target_url:
            req_headers['User-Agent'] = SYMBIAN_UA
            if "/search" in target_url and "gbv=" not in target_url:
                target_url += ("&" if "?" in target_url else "?") + "gbv=1"

        try:
            req = urllib.request.Request(target_url, data=post_data, headers=req_headers)
            with opener.open(req, timeout=15) as resp:
                final_url = resp.geturl()
                ctype = resp.headers.get('Content-Type', '')

                if 'text/html' not in ctype and 'xhtml' not in ctype:
                    file_data = resp.read()
                    self.wfile.write(file_data)
                    return

                raw_bytes = resp.read()
                charset = 'utf-8'
                m_cs = re.search(r'charset=([a-zA-Z0-9_-]+)', ctype, re.IGNORECASE)
                if m_cs:
                    charset = m_cs.group(1)
                content = raw_bytes.decode(charset, errors='ignore')

            content = re.sub(r'<script.*?>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)
            content = re.sub(r'<style.*?>.*?</style>', '', content, flags=re.DOTALL | re.IGNORECASE)
            content = re.sub(r'<svg.*?>.*?</svg>', '', content, flags=re.DOTALL | re.IGNORECASE)
            content = re.sub(r'<iframe.*?>.*?</iframe>', '', content, flags=re.DOTALL | re.IGNORECASE)
            content = re.sub(r'<link[^>]+rel=["\']stylesheet["\'][^>]*>', '', content, flags=re.IGNORECASE)

            if no_img == '1':
                content = re.sub(r'<img[^>]*>', '[ФОТО]', content, flags=re.IGNORECASE)
            else:
                enc_ref = urllib.parse.quote(final_url, safe='')
                def proxy_img(m):
                    src = m.group(1).strip()
                    if src.startswith('data:'):
                        return f'src="{src}" style="max-width:100%; height:auto;"'
                    full_src = urllib.parse.urljoin(final_url, src)
                    enc_src = urllib.parse.quote(full_src, safe='')
                    return f'src="/img?url={enc_src}&ref={enc_ref}" style="max-width:100%; height:auto;"'
                content = re.sub(r'src=["\']([^"\']+)["\']', proxy_img, content, flags=re.IGNORECASE)

            enc_curr_ref = urllib.parse.quote(final_url, safe='')
            def fix_link(m):
                href = m.group(1).strip()
                if href.startswith(('javascript:', 'mailto:', 'tel:', '#')):
                    return f'href="{href}"'
                full_url = urllib.parse.urljoin(final_url, href)
                enc = urllib.parse.quote(full_url, safe='')
                return f'href="/?url={enc}&noimg={no_img}&kb={kb}&ref={enc_curr_ref}"'
            content = re.sub(r'href=["\']([^"\']+)["\']', fix_link, content, flags=re.IGNORECASE)

            def fix_form(m):
                attrs = m.group(1)
                act_m = re.search(r'action=["\']([^"\']*)["\']', attrs, flags=re.IGNORECASE)
                meth_m = re.search(r'method=["\']([^"\']*)["\']', attrs, flags=re.IGNORECASE)
                raw_act = act_m.group(1) if act_m else ''
                method = (meth_m.group(1) if meth_m else 'get').lower()
                full_act = urllib.parse.urljoin(final_url, raw_act)
                if method == 'post':
                    enc_act = urllib.parse.quote(full_act, safe='')
                    return f'<form action="/?url={enc_act}&noimg={no_img}&kb={kb}&ref={enc_curr_ref}" method="post">'
                return f'<form action="/" method="get"><input type="hidden" name="form_action" value="{full_act}"><input type="hidden" name="noimg" value="{no_img}"><input type="hidden" name="kb" value="{kb}">'
            content = re.sub(r'<form([^>]*)>', fix_form, content, flags=re.IGNORECASE)

            content = render_nav(final_url, no_img, kb) + f'<div style="font-family:sans-serif; font-size:14px; line-height:1.4; padding:6px; background:#fff; color:#111;">{content}</div>'
            self.wfile.write(content.encode('utf-8'))

        except Exception as e:
            err = f"""{render_nav('', '0', kb)}<div style="font-family:sans-serif; padding:15px;"><h3 style="color:#cc0000;">Не удалось открыть страницу</h3><p>{e}</p></div>"""
            self.wfile.write(err.encode('utf-8'))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    print(f"Cloud Engine запущен на порту {port}")
    ThreadingHTTPServer(('0.0.0.0', port), OperaMiniEngine).serve_forever()
