from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request
import urllib.parse
import re
import ssl
import os
import json

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8'
}

SPEED_DIAL = [
    ("Поиск Web", "/search"),
    ("YouTube Lite", "/yt"),
    ("Википедия RU", "https://wikipedia.org"),
    ("ВКонтакте", "https://vk.com"),

    ("Trashbox", "https://trashbox.ru"),
    ("GitHub", "https://github.com"),
    ("Хабр", "https://habr.com"),
    ("Новости", "https://lenta.ru"),
    ("Проверка IP", "https://httpbin.org"),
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

def render_nav(curr_url="", no_img="0"):
    toggle_img = '0' if no_img == '1' else '1'
    enc_curr = urllib.parse.quote(curr_url, safe='')
    extra_btn = f'<a href="/?url={enc_curr}&noimg={toggle_img}" style="color:#fff; text-decoration:none; background:#333; padding:3px 6px; border-radius:3px; margin-left:4px;">{"Вкл. фото" if no_img=="1" else "Без фото"}</a>' if curr_url else ''
    return f"""
    <div translate="no" style="background:#cc0000; color:#fff; padding:6px; font-family:sans-serif; font-size:12px; border-bottom:2px solid #880000;">
        <a href="/?noimg={no_img}" style="color:#fff; text-decoration:none; font-weight:bold; background:#880000; padding:3px 6px; border-radius:3px;">[Меню]</a>
        <a href="/search?noimg={no_img}" style="color:#fff; text-decoration:none; font-weight:bold; background:#222; padding:3px 6px; border-radius:3px; margin-left:4px;">[Поиск]</a>
        <a href="/yt" style="color:#fff; text-decoration:none; font-weight:bold; background:#222; padding:3px 6px; border-radius:3px; margin-left:4px;">[YouTube]</a>
        {extra_btn}
        <form action="/" method="get" style="margin-top:5px;">
            <input type="text" name="url" value="{curr_url}" placeholder="Введите URL (vk.com) или запрос..." style="width:75%; padding:4px; font-size:12px;">
            <input type="hidden" name="noimg" value="{no_img}">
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

        if not target_url:
            self.send_response(302)
            self.send_header('Location', '/')
            self.end_headers()
            return

        self.process_page(target_url, no_img, post_data=post_data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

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
                with urllib.request.urlopen(req, timeout=10, context=ctx) as resp:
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

        if parsed.path == '/search':
            q = params.get('q', [''])[0].strip()
            engine = params.get('eng', ['mojeek'])[0]
            no_img = params.get('noimg', ['0'])[0]

            if q:
                # Если в поиск ввели адрес сайта (например vk.com) — открываем сайт напрямую
                if is_domain(q):
                    self.process_page(q, no_img)
                    return

                if engine == 'wiki':
                    target = build_url("https", "ru.m.wikipedia.org", "/w/index.php", {"search": q})
                elif engine == 'yt':
                    self.send_response(302)
                    self.send_header('Location', '/yt?q=' + urllib.parse.quote_plus(q))
                    self.end_headers()
                    return
                else:
                    target = build_url("https", "mojeek.com", "/search", {"q": q})
                self.process_page(target, no_img)
                return

            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            html = f"""<!DOCTYPE html>
            <html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>Поиск - Opera Mini</title></head>
            <body translate="no" style="margin:0; font-family:sans-serif; background:#e5e5e5; color:#111;">
                {render_nav("", no_img)}
                <div style="padding:12px;">
                    <div style="background:#fff; border:2px solid #ccc; border-radius:6px; padding:12px;">
                        <h3 style="margin:0 0 10px 0; color:#cc0000; font-size:15px;">Ручной поиск / Переход по URL</h3>
                        <form action="/search" method="get">
                            <input type="text" name="q" placeholder="Введите запрос или адрес (vk.com)..." style="width:94%; padding:7px; margin-bottom:8px; border:1px solid #999; font-size:14px;">
                            <div style="margin-bottom:10px; font-size:13px;">
                                Поисковик:
                                <select name="eng" style="padding:4px;">
                                    <option value="mojeek">Mojeek Web (Весь интернет, без капчи)</option>
                                    <option value="wiki">Википедия RU (Статьи)</option>
                                    <option value="yt">YouTube Lite (Видео)</option>
                                </select>
                            </div>
                            <input type="hidden" name="noimg" value="{no_img}">
                            <input type="submit" value="Перейти / Найти" style="width:100%; padding:8px; background:#cc0000; color:#fff; border:none; border-radius:4px; font-weight:bold; font-size:14px;">
                        </form>
                    </div>
                </div>
            </body></html>"""
            self.wfile.write(html.encode('utf-8'))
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
                    raw_html = urllib.request.urlopen(req, timeout=10, context=ctx).read().decode('utf-8', errors='ignore')
                    
                    matches = re.findall(r'"videoRenderer":\{"videoId":"([a-zA-Z0-9_-]{11})".*?"title":\{"runs":\[\{"text":"([^"]+)"\}', raw_html)
                    seen = set()
                    for vid, title in matches:
                        if vid in seen:
                            continue
                        seen.add(vid)
                        try:
                            title = json.loads('"' + title.replace('"', '\\"') + '"')
                        except Exception:
                            pass
                        img_raw = build_url("https", "ytimg.com", f"/vi/{vid}/mqdefault.jpg")
                        thumb = "/img?url=" + urllib.parse.quote(img_raw, safe='')
                        results_html += f"""
                        <div style="border-bottom:1px solid #ccc; padding:8px 0; overflow:hidden;">
                            <a href="/yt_watch?v={vid}" style="text-decoration:none; color:#111;">
                                <img src="{thumb}" width="120" align="left" style="margin-right:8px; border:1px solid #999;">
                                <div style="font-weight:bold; font-size:13px; color:#cc0000;">{title}</div>
                            </a>
                        </div>
                        """
                        if len(seen) >= 12:
                            break
                    if not results_html:
                        results_html = "<p>Видео не найдены. Попробуй другой запрос.</p>"
                except Exception as e:
                    results_html = f"<p style='color:red;'>Ошибка поиска YouTube: {e}</p>"
            else:
                results_html = "<p style='color:#555;'>Введите запрос сверху для поиска видео на YouTube.</p>"

            html = f"""<!DOCTYPE html>
            <html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>YouTube Symbian Lite</title></head>
            <body translate="no" style="margin:0; font-family:sans-serif; background:#fff; color:#111;">
                {render_nav()}
                <div style="padding:8px; background:#f2f2f2; border-bottom:1px solid #ccc;">
                    <b style="color:#cc0000;">YouTube Lite (Cloud Proxy)</b>
                    <form action="/yt" method="get" style="margin-top:5px;">
                        <input type="text" name="q" value="{q}" placeholder="Поиск видео на YouTube..." style="width:72%; padding:5px;">
                        <input type="submit" value="Найти" style="width:22%; padding:5px; background:#cc0000; color:#fff; border:none; font-weight:bold;">
                    </form>
                </div>
                <div style="padding:8px;">{results_html}</div>
            </body></html>"""
            self.wfile.write(html.encode('utf-8'))
            return

        if parsed.path == '/yt_watch':
            vid = params.get('v', [''])[0].strip()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()

            if not vid:
                self.wfile.write(b"No video ID")
                return

            img_raw = build_url("https", "ytimg.com", f"/vi/{vid}/hqdefault.jpg")
            thumb = "/img?url=" + urllib.parse.quote(img_raw, safe='')
            yt_direct = build_url("https", "youtube.com", "/watch", {"v": vid})
            html = f"""<!DOCTYPE html>
            <html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>YouTube Player</title></head>
            <body translate="no" style="margin:0; font-family:sans-serif; background:#fff; color:#111;">
                {render_nav()}
                <div style="padding:8px;">
                    <div style="background:#000; text-align:center;">
                        <img src="{thumb}" style="width:100%; max-height:230px;">
                    </div>
                    <div style="margin:10px 0;">
                        <a href="{yt_direct}" target="_blank" style="display:inline-block; background:#cc0000; color:#fff; padding:10px 14px; text-decoration:none; font-weight:bold; border-radius:4px;">Открыть в YouTube</a>
                    </div>
                    <a href="/yt" style="color:#cc0000;">&larr; Назад к поиску</a>
                </div>
            </body></html>"""
            self.wfile.write(html.encode('utf-8'))
            return

        target_url = params.get('url', [''])[0].strip()
        no_img = params.get('noimg', ['0'])[0]

        if not target_url and 'form_action' in params:
            action = params.get('form_action', [''])[0]
            extra = {k: v[0] for k, v in params.items() if k not in ('form_action', 'noimg')}
            sep = '&' if '?' in action else '?'
            target_url = action + (sep + urllib.parse.urlencode(extra) if extra else '')

        if not target_url:
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()

            tiles = ""
            for idx, (title, link) in enumerate(SPEED_DIAL):
                href = f"{link}?noimg={no_img}" if link.startswith('/') else f"/?url={urllib.parse.quote(link, safe='')}&noimg={no_img}"
                tiles += f'''
                <td width="33%" align="center" style="padding:4px;">
                    <a href="{href}" style="display:block; background:#fff; border:2px solid #ccc; border-radius:6px; padding:12px 4px; text-decoration:none; color:#222; font-weight:bold; font-size:12px;">
                        <div style="color:#cc0000; font-size:16px; margin-bottom:4px;">[O]</div>
                        {title}
                    </a>
                </td>'''
                if (idx + 1) % 3 == 0:
                    tiles += "</tr><tr>"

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
                        <input type="text" name="url" placeholder="Введите URL (vk.com) или запрос..." style="width:72%; padding:5px; border:1px solid #660000; border-radius:3px;">
                        <input type="hidden" name="noimg" value="{no_img}">
                        <input type="submit" value="Go" style="width:20%; padding:5px; background:#333; color:#fff; border:none; border-radius:3px; font-weight:bold;">
                    </form>
                </div>
                <div style="padding:6px; background:#d0d0d0; font-size:11px; border-bottom:1px solid #aaa;">
                    Облачный режим: <b>ВКЛ</b> | 
                    Картинки: <a href="/?noimg={'0' if no_img=='1' else '1'}" style="color:#cc0000; font-weight:bold;">
                        {'Отключены (Включить)' if no_img=='1' else 'Включены (Отключить)'}
                    </a>
                </div>
                <div style="padding:6px;">
                    <table width="100%" cellspacing="0" cellpadding="0">
                        <tr>{tiles}</tr>
                    </table>
                </div>
            </body>
            </html>"""
            self.wfile.write(html.encode('utf-8'))
            return

        self.process_page(target_url, no_img)

    def process_page(self, target_url, no_img="0", post_data=None):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()

        if 'youtube.com' in target_url or 'youtu.be/' in target_url:
            m = re.search(r'(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})', target_url)
            if m:
                self.wfile.write(f"<meta http-equiv='refresh' content='0;url=/yt_watch?v={m.group(1)}'>".encode('utf-8'))
                return

        if not is_domain(target_url):
            target_url = build_url("https", "mojeek.com", "/search", {"q": target_url})
        elif not target_url.startswith(('http://', 'https://')):
            target_url = 'https://' + target_url        req_headers = dict(HEADERS)
     if "vk.com" in target_url:
         req_headers['User-Agent'] = 'Opera/9.80 (J2ME/MIDP; Opera Mini/7.1.32052/35.5706; U; ru) Presto/2.8.119 Version/11.10'

        target_url = target_url.replace("://vk.com", "://m." + "vk.com")

        try:
            req = urllib.request.Request(target_url, data=post_data, headers=req_headers)
            with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
                final_url = resp.geturl()
                ctype = resp.headers.get('Content-Type', '')

                if 'text/html' not in ctype and 'xhtml' not in ctype:
                    file_data = resp.read()
                    self.wfile.write(file_data)
                    return

                content = resp.read().decode('utf-8', errors='ignore')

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

            def fix_link(m):
                href = m.group(1).strip()
                if href.startswith(('javascript:', 'mailto:', 'tel:', '#')):
                    return f'href="{href}"'
                full_url = urllib.parse.urljoin(final_url, href)
                enc = urllib.parse.quote(full_url, safe='')
                return f'href="/?url={enc}&noimg={no_img}"'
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
                    return f'<form action="/?url={enc_act}&noimg={no_img}" method="post">'
                return f'<form action="/" method="get"><input type="hidden" name="form_action" value="{full_act}"><input type="hidden" name="noimg" value="{no_img}">'
            content = re.sub(r'<form([^>]*)>', fix_form, content, flags=re.IGNORECASE)

            content = render_nav(final_url, no_img) + f'<div style="font-family:sans-serif; font-size:14px; line-height:1.4; padding:6px; background:#fff; color:#111;">{content}</div>'
            self.wfile.write(content.encode('utf-8'))

        except Exception as e:
            err = f"""{render_nav()}<div style="font-family:sans-serif; padding:15px;"><h3 style="color:#cc0000;">Не удалось открыть страницу</h3><p>{e}</p></div>"""
            self.wfile.write(err.encode('utf-8'))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    print(f"Cloud Engine запущен на порту {port}")
    ThreadingHTTPServer(('0.0.0.0', port), OperaMiniEngine).serve_forever()
