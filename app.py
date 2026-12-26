from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request
import urllib.parse
import re
import ssl
import os
import json
import subprocess

subprocess.call(["pip", "install", "-q", "-U", "yt-dlp"])

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8'
}

SPEED_DIAL = [
    ("YouTube Lite", "/yt"),
    ("Википедия RU", "https://wikipedia.org"),
    ("Поиск DDG", "https://duckduckgo.com"),
    ("Хабр", "https://habr.com"),
    ("Trashbox", "https://trashbox.ru"),
    ("GitHub", "https://github.com"),
    ("Погода", "https://wttr.in"),
    ("Новости", "https://lenta.ru"),
    ("Проверка IP", "https://httpbin.org"),
]

PIPED_HOSTS = [
    "pipedapi.kavin.rocks",
    "pipedapi.tokhmi.xyz",
    "pipedapi.moomoo.me",
    "api.piped.yt"
]

def render_nav(curr_url="", no_img="0"):
    toggle_img = '0' if no_img == '1' else '1'
    enc_curr = urllib.parse.quote(curr_url, safe='')
    extra_btn = f'<a href="/?url={enc_curr}&noimg={toggle_img}" style="color:#fff; text-decoration:none; background:#333; padding:3px 6px; border-radius:3px; margin-left:4px;">{"Вкл. фото" if no_img=="1" else "Без фото"}</a>' if curr_url else ''
    return f"""
    <div translate="no" style="background:#cc0000; color:#fff; padding:6px; font-family:sans-serif; font-size:12px; border-bottom:2px solid #880000;">
        <a href="/?noimg={no_img}" style="color:#fff; text-decoration:none; font-weight:bold; background:#880000; padding:3px 6px; border-radius:3px;">[Меню]</a>
        <a href="/yt" style="color:#fff; text-decoration:none; font-weight:bold; background:#222; padding:3px 6px; border-radius:3px; margin-left:4px;">[YouTube]</a>
        {extra_btn}
        <form action="/" method="get" style="margin-top:5px;">
            <input type="text" name="url" value="{curr_url}" placeholder="Адрес сайта или запрос..." style="width:75%; padding:4px; font-size:12px;">
            <input type="hidden" name="noimg" value="{no_img}">
            <input type="submit" value="Go" style="width:18%; padding:4px; background:#222; color:#fff; border:none;">
        </form>
    </div>
    """

def get_yt_stream_url(vid):
    # 1. Пробуем через рабочие API-серверы Piped
    for host in PIPED_HOSTS:
        try:
            api_url = "https://" + host + "/streams/" + vid
            req = urllib.request.Request(api_url, headers={'User-Agent': 'Mozilla/5.0'})
            raw = urllib.request.urlopen(req, timeout=8, context=ctx).read().decode('utf-8')
            data = json.loads(raw)
            for st in data.get('videoStreams', []):
                if not st.get('videoOnly') and st.get('url'):
                    return st['url']
        except Exception:
            continue

    # 2. Резервный вариант через yt-dlp с актуальными клиентами обхода
    yt_url = "https://youtube.com" + "/watch?v=" + vid
    for cl in ["tv", "web_embedded", "mediaconnect", "ios", "mweb"]:
        try:
            cmd = [
                "yt-dlp",
                "--no-check-certificates",
                "--extractor-args", f"youtube:player_client={cl}",
                "-f", "18/best[ext=mp4]/best",
                "-g", yt_url
            ]
            out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=14).decode('utf-8').strip()
            if out and out.startswith("http"):
                return out.split('\n')[0]
        except Exception:
            continue
    return None

class OperaMiniEngine(BaseHTTPRequestHandler):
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

        if parsed.path == '/yt':
            q = params.get('q', [''])[0].strip()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()

            results_html = ""
            if q:
                try:
                    yt_host = "https://youtube.com"
                    yt_path = "/results?search_query=" + urllib.parse.quote_plus(q)
                    req = urllib.request.Request(yt_host + yt_path, headers=HEADERS)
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
                        img_raw = "https://ytimg.com" + "/vi/" + vid + "/mqdefault.jpg"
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
                results_html = "<p style='color:#555;'>Введите запрос сверху — поиск и видео работают через облачный прокси без VPN.</p>"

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

            proxy_stream = "/yt_stream?v=" + vid
            dl_stream = "/yt_stream?v=" + vid + "&dl=1"
            img_raw = "https://ytimg.com" + "/vi/" + vid + "/hqdefault.jpg"
            thumb = "/img?url=" + urllib.parse.quote(img_raw, safe='')
            html = f"""<!DOCTYPE html>
            <html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>YouTube Player</title></head>
            <body translate="no" style="margin:0; font-family:sans-serif; background:#fff; color:#111;">
                {render_nav()}
                <div style="padding:8px;">
                    <video controls poster="{thumb}" width="100%" preload="none" style="background:#000; max-height:240px;">
                        <source src="{proxy_stream}" type="video/mp4">
                    </video>
                    <div style="margin:10px 0;">
                        <a href="{dl_stream}" style="display:inline-block; background:#cc0000; color:#fff; padding:10px 14px; text-decoration:none; font-weight:bold; border-radius:4px;">Скачать MP4 (через сервер)</a>
                    </div>
                    <a href="/yt" style="color:#cc0000;">&larr; Назад к поиску</a>
                </div>
            </body></html>"""
            self.wfile.write(html.encode('utf-8'))
            return

        if parsed.path == '/yt_stream':
            vid = params.get('v', [''])[0].strip()
            is_dl = params.get('dl', ['0'])[0] == '1'
            stream_url = get_yt_stream_url(vid)
            if not stream_url:
                self.send_response(502)
                self.send_header('Content-Type', 'text/plain; charset=utf-8')
                self.end_headers()
                self.wfile.write("YouTube отклонил запрос с этого сервера. Попробуйте ещё раз или другой ролик.".encode('utf-8'))
                return
            try:
                req_headers = {'User-Agent': 'Mozilla/5.0'}
                if 'Range' in self.headers:
                    req_headers['Range'] = self.headers['Range']
                req = urllib.request.Request(stream_url, headers=req_headers)
                with urllib.request.urlopen(req, timeout=25, context=ctx) as resp:
                    self.send_response(resp.status)
                    for h in ('Content-Type', 'Content-Length', 'Content-Range', 'Accept-Ranges'):
                        if h in resp.headers:
                            self.send_header(h, resp.headers[h])
                    if is_dl:
                        self.send_header('Content-Disposition', f'attachment; filename="video_{vid}.mp4"')
                    self.end_headers()
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
            except Exception:
                pass
            return

        target_url = params.get('url', [''])[0].strip()
        no_img = params.get('noimg', ['0'])[0]

        if not target_url and 'form_action' in params:
            action = params.get('form_action', [''])[0]
            extra = {k: v[0] for k, v in params.items() if k not in ('form_action', 'noimg')}
            sep = '&' if '?' in action else '?'
            target_url = action + (sep + urllib.parse.urlencode(extra) if extra else '')

        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()

        if not target_url:
            tiles = ""
            for idx, (title, link) in enumerate(SPEED_DIAL):
                href = link if link.startswith('/') else f"/?url={urllib.parse.quote(link, safe='')}&noimg={no_img}"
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
                        <input type="text" name="url" placeholder="Введите адрес или запрос..." style="width:72%; padding:5px; border:1px solid #660000; border-radius:3px;">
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

        if 'youtube.com' in target_url or 'youtu.be/' in target_url:
            m = re.search(r'(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})', target_url)
            if m:
                self.wfile.write(f"<meta http-equiv='refresh' content='0;url=/yt_watch?v={m.group(1)}'>".encode('utf-8'))
                return

        if '.' not in target_url or ' ' in target_url:
            q = urllib.parse.quote(target_url)
            target_url = "https://duckduckgo.com" + "/html/?q=" + q
        elif not target_url.startswith('http'):
            target_url = 'https://' + target_url

        try:
            req = urllib.request.Request(target_url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
                final_url = resp.geturl()
                ctype = resp.headers.get('Content-Type', '')

                if 'text/html' not in ctype and 'xhtml' not in ctype:
                    file_data = resp.read()
                    self.send_response(200)
                    self.send_header('Content-Type', ctype)
                    self.send_header('Content-Length', str(len(file_data)))
                    self.end_headers()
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
                raw_act = act_m.group(1) if act_m else ''
                full_act = urllib.parse.urljoin(final_url, raw_act)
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
