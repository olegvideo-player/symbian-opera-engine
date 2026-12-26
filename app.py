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

LANGS = {
    'ru': {
        'menu': 'Меню', 'yt': 'YouTube', 'settings': 'Настройки',
        'url_ph': 'Введите URL (google.com) или запрос...',
        'bottom_ph': 'Нажмите для ввода адреса или поиска...',
        'find': 'Найти', 'img_on': 'Вкл. фото', 'img_off': 'Без фото',
        'set_title': 'Настройки браузера', 'lang_lbl': 'Язык интерфейса',
        'theme_lbl': 'Тема оформления', 'theme_auto': 'Системная',
        'theme_light': 'Белая (Светлая)', 'theme_dark': 'Тёмная',
        'sound_lbl': 'Звук на страницах', 'sound_on': 'Включён', 'sound_off': 'Выключен (Без звука)',
        'img_lbl': 'Загрузка картинок', 'img_yes': 'Включена', 'img_no': 'Отключена (Экономия)',
        'kb_lbl': 'Экранная клавиатура', 'kb_yes': 'Включена (Сенсорный)', 'kb_no': 'Отключена (Кнопочный)',
        'font_lbl': 'Размер текста', 'font_norm': 'Обычный', 'font_big': 'Крупный',
        'save': 'Сохранить и вернуться', 'yt_title': 'YouTube Lite (Видео и Каналы)',
        'yt_ph': 'Поиск видео или канала...', 'yt_hint': 'Введите запрос сверху для поиска роликов и каналов.',
        'author': 'Автор', 'views': 'Просмотров', 'open_yt': 'Открыть в приложении YouTube',
        'back_search': 'Назад к поиску', 'channel': 'Канал', 'err_page': 'Не удалось открыть страницу',
        'sd': ["YouTube Lite", "Google Lite", "Википедия", "Trashbox", "4PDA Форум", "GitHub", "Хабр", "Новости", "Погода"]
    },
    'en': {
        'menu': 'Menu', 'yt': 'YouTube', 'settings': 'Settings',
        'url_ph': 'Enter URL (google.com) or search...',
        'bottom_ph': 'Tap to enter URL or search...',
        'find': 'Search', 'img_on': 'Images ON', 'img_off': 'No Images',
        'set_title': 'Browser Settings', 'lang_lbl': 'Interface Language',
        'theme_lbl': 'Color Theme', 'theme_auto': 'System Default',
        'theme_light': 'White (Light)', 'theme_dark': 'Dark Mode',
        'sound_lbl': 'Page Audio / Sound', 'sound_on': 'Enabled', 'sound_off': 'Muted (Off)',
        'img_lbl': 'Load Images', 'img_yes': 'Enabled', 'img_no': 'Disabled (Data Saver)',
        'kb_lbl': 'On-Screen Keyboard', 'kb_yes': 'Enabled (Touch)', 'kb_no': 'Disabled (Keypad Mode)',
        'font_lbl': 'Text Size', 'font_norm': 'Normal', 'font_big': 'Large',
        'save': 'Save & Return', 'yt_title': 'YouTube Lite (Videos & Channels)',
        'yt_ph': 'Search videos or channels...', 'yt_hint': 'Enter a query above to search videos and channels.',
        'author': 'Author', 'views': 'Views', 'open_yt': 'Open in YouTube App',
        'back_search': 'Back to search', 'channel': 'Channel', 'err_page': 'Failed to load page',
        'sd': ["YouTube Lite", "Google Lite", "Wikipedia", "Trashbox", "4PDA Forum", "GitHub", "Habr", "News", "Weather"]
    },
    'es': {
        'menu': 'Menú', 'yt': 'YouTube', 'settings': 'Ajustes',
        'url_ph': 'Introduce URL (google.com) o busca...',
        'bottom_ph': 'Toca para escribir URL o buscar...',
        'find': 'Buscar', 'img_on': 'Con fotos', 'img_off': 'Sin fotos',
        'set_title': 'Ajustes del navegador', 'lang_lbl': 'Idioma de interfaz',
        'theme_lbl': 'Tema de color', 'theme_auto': 'Del sistema',
        'theme_light': 'Blanco (Claro)', 'theme_dark': 'Oscuro',
        'sound_lbl': 'Sonido en páginas', 'sound_on': 'Activado', 'sound_off': 'Silenciado (Off)',
        'img_lbl': 'Cargar imágenes', 'img_yes': 'Activado', 'img_no': 'Desactivado (Ahorro)',
        'kb_lbl': 'Teclado en pantalla', 'kb_yes': 'Activado (Táctil)', 'kb_no': 'Desactivado (Teclas)',
        'font_lbl': 'Tamaño de texto', 'font_norm': 'Normal', 'font_big': 'Grande',
        'save': 'Guardar y volver', 'yt_title': 'YouTube Lite (Vídeos y Canales)',
        'yt_ph': 'Buscar vídeos o canales...', 'yt_hint': 'Escribe arriba para buscar vídeos y canales.',
        'author': 'Autor', 'views': 'Vistas', 'open_yt': 'Abrir en app YouTube',
        'back_search': 'Volver a buscar', 'channel': 'Canal', 'err_page': 'No se pudo cargar la página',
        'sd': ["YouTube Lite", "Google Lite", "Wikipedia", "Trashbox", "Foro 4PDA", "GitHub", "Habr", "Noticias", "Clima"]
    }
}

SPEED_DIAL_URLS = [
    "/yt", "https://google.com", "https://wikipedia.org",
    "https://trashbox.ru", "https://4pda.to", "https://github.com",
    "https://habr.com", "https://lenta.ru", "https://wttr.in"
]

# Фирменные логотипы для каждой из 9 плиток экспресс-панели
SPEED_DIAL_ICONS = [
    # 0. YouTube Lite: красная иконка с белым треугольником Play
    '<div style="width:42px; height:30px; background:#ff0000; border-radius:7px; margin:0 auto 6px auto; line-height:30px; text-align:center;"><span style="color:#ffffff; font-size:15px; margin-left:2px;">&#9654;</span></div>',
    # 1. Google Lite: цветная иконка G
    '<div style="width:32px; height:32px; background:#ffffff; border:2px solid #4285F4; border-radius:50%; margin:0 auto 5px auto; line-height:32px; text-align:center; font-weight:bold; font-size:19px; color:#4285F4;">G</div>',
    # 2. Википедия: классическая антиква W
    '<div style="width:32px; height:32px; background:#f8f9fa; border:2px solid #a2a9b1; border-radius:6px; margin:0 auto 5px auto; line-height:32px; text-align:center; font-family:Georgia,serif; font-weight:bold; font-size:18px; color:#111111;">W</div>',
    # 3. Trashbox: синий квадрат с белой T
    '<div style="width:32px; height:32px; background:#1e88e5; border-radius:7px; margin:0 auto 5px auto; line-height:32px; text-align:center; font-weight:bold; font-size:18px; color:#ffffff;">T</div>',
    # 4. 4PDA Форум: фирменный синий значок 4PDA
    '<div style="width:42px; height:30px; background:#0072bc; border-radius:6px; margin:0 auto 6px auto; line-height:30px; text-align:center; font-weight:bold; font-size:13px; color:#ffffff; letter-spacing:-0.5px;">4PDA</div>',
    # 5. GitHub: тёмный круг с белым кодом/октокотом
    '<div style="width:32px; height:32px; background:#24292e; border:2px solid #6e7681; border-radius:50%; margin:0 auto 5px auto; line-height:30px; text-align:center; font-weight:bold; font-size:14px; color:#ffffff;">&lt;/&gt;</div>',
    # 6. Хабр: фирменный серо-голубой квадрат H
    '<div style="width:32px; height:32px; background:#65a3be; border-radius:7px; margin:0 auto 5px auto; line-height:32px; text-align:center; font-weight:bold; font-size:18px; color:#ffffff;">H</div>',
    # 7. Новости: красный новостной значок N
    '<div style="width:32px; height:32px; background:#d32f2f; border-radius:7px; margin:0 auto 5px auto; line-height:32px; text-align:center; font-weight:bold; font-size:17px; color:#ffffff;">&#9776;</div>',
    # 8. Погода: жёлтое солнце на голубом фоне
    '<div style="width:32px; height:32px; background:#29b6f6; border-radius:7px; margin:0 auto 5px auto; line-height:32px; text-align:center; font-size:19px; color:#ffee58;">&#9728;</div>',
]

def get_cfg(params):
    lang = params.get('lang', ['ru'])[0]
    if lang not in LANGS:
        lang = 'ru'
    return {
        'lang': lang,
        'theme': params.get('theme', ['auto'])[0],
        'mute': params.get('mute', ['0'])[0],
        'noimg': params.get('noimg', ['0'])[0],
        'kb': params.get('kb', ['1'])[0],
        'font': params.get('font', ['norm'])[0]
    }

def cfg_qs(cfg, **overrides):
    c = dict(cfg)
    c.update(overrides)
    return urllib.parse.urlencode(c)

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

def theme_css(cfg):
    fsize = "17px" if cfg['font'] == 'big' else "14px"
    if cfg['theme'] == 'dark':
        return f"""
        <style>
            body {{ background:#121212 !important; color:#e5e5e5 !important; font-size:{fsize}; }}
            .card, .page-box {{ background:#1e1e1e !important; color:#e5e5e5 !important; border-color:#3a3a3a !important; }}
            .sub-bar {{ background:#252525 !important; color:#ccc !important; border-color:#3a3a3a !important; }}
            input[type=text], select {{ background:#2a2a2a !important; color:#fff !important; border:1px solid #555 !important; }}
            a {{ color:#5ea8ff; }}
        </style>"""
    elif cfg['theme'] == 'light':
        return f"""
        <style>
            body {{ background:#e5e5e5 !important; color:#111 !important; font-size:{fsize}; }}
            .card, .page-box {{ background:#fff !important; color:#111 !important; border-color:#ccc !important; }}
            .sub-bar {{ background:#d0d0d0 !important; color:#111 !important; border-color:#aaa !important; }}
        </style>"""
    else:
        return f"""
        <style>
            body {{ background:#e5e5e5; color:#111; font-size:{fsize}; }}
            .card, .page-box {{ background:#fff; color:#111; border-color:#ccc; }}
            .sub-bar {{ background:#d0d0d0; color:#111; border-color:#aaa; }}
            @media (prefers-color-scheme: dark) {{
                body {{ background:#121212 !important; color:#e5e5e5 !important; }}
                .card, .page-box {{ background:#1e1e1e !important; color:#e5e5e5 !important; border-color:#3a3a3a !important; }}
                .sub-bar {{ background:#252525 !important; color:#ccc !important; border-color:#3a3a3a !important; }}
                input[type=text], select {{ background:#2a2a2a !important; color:#fff !important; border:1px solid #555 !important; }}
                a {{ color:#5ea8ff; }}
            }}
        </style>"""

def hidden_inputs(cfg):
    return "".join(f'<input type="hidden" name="{k}" value="{v}">' for k, v in cfg.items())

def render_nav(cfg, curr_url=""):
    t = LANGS[cfg['lang']]
    kb_attr = 'inputmode="none"' if cfg['kb'] == '0' else ''
    toggle_img = '0' if cfg['noimg'] == '1' else '1'
    enc_curr = urllib.parse.quote(curr_url, safe='')
    extra_btn = f'<a href="/?url={enc_curr}&{cfg_qs(cfg, noimg=toggle_img)}" style="color:#fff; text-decoration:none; background:#333; padding:3px 6px; border-radius:3px; margin-left:4px;">{t["img_on"] if cfg["noimg"]=="1" else t["img_off"]}</a>' if curr_url else ''
    return f"""
    <div translate="no" style="background:#cc0000; color:#fff; padding:6px; font-family:sans-serif; font-size:12px; border-bottom:2px solid #880000;">
        <a href="/?{cfg_qs(cfg)}" style="color:#fff; text-decoration:none; font-weight:bold; background:#880000; padding:3px 6px; border-radius:3px;">[{t['menu']}]</a>
        <a href="/yt?{cfg_qs(cfg)}" style="color:#fff; text-decoration:none; font-weight:bold; background:#222; padding:3px 6px; border-radius:3px; margin-left:4px;">[{t['yt']}]</a>
        <a href="/settings?{cfg_qs(cfg)}&back={enc_curr}" style="color:#fff; text-decoration:none; font-weight:bold; background:#222; padding:3px 6px; border-radius:3px; margin-left:4px;">[⚙ {t['settings']}]</a>
        {extra_btn}
        <form action="/" method="get" style="margin-top:5px;">
            <input type="text" name="url" value="{curr_url}" {kb_attr} placeholder="{t['url_ph']}" style="width:75%; padding:4px; font-size:12px;">
            {hidden_inputs(cfg)}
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

        if parsed.path == '/settings':
            back_url = params.get('back', [''])[0].strip()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()

            def sel(k, val):
                return 'selected' if cfg[k] == val else ''

            html = f"""<!DOCTYPE html>
            <html lang="{cfg['lang']}">
            <head>
                <meta charset="utf-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>{t['set_title']}</title>
                {theme_css(cfg)}
            </head>
            <body translate="no" style="margin:0; font-family:sans-serif;">
                {render_nav(cfg, back_url)}
                <div style="padding:10px;">
                    <div class="card" style="border:2px solid #ccc; border-radius:6px; padding:12px;">
                        <h3 style="margin:0 0 12px 0; color:#cc0000; font-size:16px;">⚙ {t['set_title']}</h3>
                        <form action="/" method="get">
                            <input type="hidden" name="url" value="{back_url}">

                            <div style="margin-bottom:10px;">
                                <div style="font-weight:bold; font-size:13px; margin-bottom:4px;">{t['lang_lbl']}:</div>
                                <select name="lang" style="width:100%; padding:7px; font-size:14px;">
                                    <option value="ru" {sel('lang', 'ru')}>Русский (Russian)</option>
                                    <option value="en" {sel('lang', 'en')}>English (Английский)</option>
                                    <option value="es" {sel('lang', 'es')}>Español (Испанский)</option>
                                </select>
                            </div>

                            <div style="margin-bottom:10px;">
                                <div style="font-weight:bold; font-size:13px; margin-bottom:4px;">{t['theme_lbl']}:</div>
                                <select name="theme" style="width:100%; padding:7px; font-size:14px;">
                                    <option value="auto" {sel('theme', 'auto')}>{t['theme_auto']}</option>
                                    <option value="light" {sel('theme', 'light')}>{t['theme_light']}</option>
                                    <option value="dark" {sel('theme', 'dark')}>{t['theme_dark']}</option>
                                </select>
                            </div>

                            <div style="margin-bottom:10px;">
                                <div style="font-weight:bold; font-size:13px; margin-bottom:4px;">{t['sound_lbl']}:</div>
                                <select name="mute" style="width:100%; padding:7px; font-size:14px;">
                                    <option value="0" {sel('mute', '0')}>{t['sound_on']}</option>
                                    <option value="1" {sel('mute', '1')}>{t['sound_off']}</option>
                                </select>
                            </div>

                            <div style="margin-bottom:10px;">
                                <div style="font-weight:bold; font-size:13px; margin-bottom:4px;">{t['img_lbl']}:</div>
                                <select name="noimg" style="width:100%; padding:7px; font-size:14px;">
                                    <option value="0" {sel('noimg', '0')}>{t['img_yes']}</option>
                                    <option value="1" {sel('noimg', '1')}>{t['img_no']}</option>
                                </select>
                            </div>

                            <div style="margin-bottom:10px;">
                                <div style="font-weight:bold; font-size:13px; margin-bottom:4px;">{t['kb_lbl']}:</div>
                                <select name="kb" style="width:100%; padding:7px; font-size:14px;">
                                    <option value="1" {sel('kb', '1')}>{t['kb_yes']}</option>
                                    <option value="0" {sel('kb', '0')}>{t['kb_no']}</option>
                                </select>
                            </div>

                            <div style="margin-bottom:14px;">
                                <div style="font-weight:bold; font-size:13px; margin-bottom:4px;">{t['font_lbl']}:</div>
                                <select name="font" style="width:100%; padding:7px; font-size:14px;">
                                    <option value="norm" {sel('font', 'norm')}>{t['font_norm']}</option>
                                    <option value="big" {sel('font', 'big')}>{t['font_big']}</option>
                                </select>
                            </div>

                            <input type="submit" value="{t['save']}" style="width:100%; padding:10px; background:#cc0000; color:#fff; border:none; border-radius:4px; font-weight:bold; font-size:14px;">
                        </form>
                    </div>
                </div>
            </body>
            </html>"""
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
                            ch_html = f'<div style="font-size:11px; margin-top:4px;">{t["channel"]}: <a href="/yt_channel?id={ch_id}&{cfg_qs(cfg)}" style="font-weight:bold;">{ch_name}</a></div>'

                        thumb = yt_thumb(vid, "mqdefault.jpg")
                        results_html += f"""
                        <div style="border-bottom:1px solid #888; padding:8px 0; overflow:hidden;">
                            <a href="/yt_watch?v={vid}&{cfg_qs(cfg)}" style="text-decoration:none; color:inherit;">
                                <img src="{thumb}" width="120" align="left" style="margin-right:8px; border:1px solid #888;">
                                <div style="font-weight:bold; font-size:13px; color:#cc0000;">{title}</div>
                            </a>
                            {ch_html}
                        </div>
                        """
                        if len(seen) >= 12:
                            break
                    if not results_html:
                        results_html = "<p>No results.</p>"
                except Exception as e:
                    results_html = f"<p style='color:red;'>Error: {e}</p>"
            else:
                results_html = f"<p style='opacity:0.7;'>{t['yt_hint']}</p>"

            html = f"""<!DOCTYPE html>
            <html lang="{cfg['lang']}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{t['yt_title']}</title>{theme_css(cfg)}</head>
            <body translate="no" style="margin:0; font-family:sans-serif;">
                {render_nav(cfg)}
                <div class="sub-bar" style="padding:8px; border-bottom:1px solid #aaa;">
                    <b style="color:#cc0000;">{t['yt_title']}</b>
                    <form action="/yt" method="get" style="margin-top:5px;">
                        <input type="text" name="q" value="{q}" {kb_attr} placeholder="{t['yt_ph']}" style="width:72%; padding:5px;">
                        {hidden_inputs(cfg)}
                        <input type="submit" value="{t['find']}" style="width:22%; padding:5px; background:#cc0000; color:#fff; border:none; font-weight:bold;">
                    </form>
                </div>
                <div class="page-box" style="padding:8px;">{results_html}</div>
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
                    m_subs = re.search(r'"content":"([^"]*(?:подписчик|subscriber|suscriptor)[^"]*)"', ch_html, re.IGNORECASE)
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
                    <div style="border-bottom:1px solid #888; padding:8px 0; overflow:hidden;">
                        <a href="/yt_watch?v={vid}&{cfg_qs(cfg)}" style="text-decoration:none; color:inherit;">
                            <img src="{thumb}" width="120" align="left" style="margin-right:8px; border:1px solid #888;">
                            <div style="font-weight:bold; font-size:13px; color:#cc0000;">{title}</div>
                        </a>
                    </div>
                    """

                ava_img = f'<img src="{avatar_proxy}" width="54" height="54" align="left" style="margin-right:10px; border-radius:50%; border:2px solid #fff;">' if avatar_proxy else ''
                subs_html = f'<div style="font-size:12px; color:#ccc; margin-top:2px;">{subs_text}</div>' if subs_text else ''
                desc_html = f'<div class="sub-bar" style="padding:8px; border-bottom:1px solid #888; font-size:12px;">{desc_text}</div>' if desc_text else ''

                html = f"""<!DOCTYPE html>
                <html lang="{cfg['lang']}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{author_name}</title>{theme_css(cfg)}</head>
                <body translate="no" style="margin:0; font-family:sans-serif;">
                    {render_nav(cfg)}
                    <div style="padding:10px; background:#222; color:#fff; overflow:hidden;">
                        {ava_img}
                        <div style="font-weight:bold; font-size:15px; padding-top:4px;">{author_name}</div>
                        {subs_html}
                    </div>
                    {desc_html}
                    <div class="page-box" style="padding:8px;">{vids_html}</div>
                </body></html>"""
                self.wfile.write(html.encode('utf-8'))
            except Exception as e:
                self.wfile.write(f"{render_nav(cfg)}<p>Error: {e}</p>".encode('utf-8'))
            return

        if parsed.path == '/yt_watch':
            vid = params.get('v', [''])[0].strip()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()

            if not vid:
                self.wfile.write(b"No video ID")
                return

            title = f"Video {vid}"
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
                    views = f"{t['views']}: {int(m_v.group(1)):,}".replace(",", " ")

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
                ch_link = f'<a href="/yt_channel?id={ch_id}&{cfg_qs(cfg)}" style="font-weight:bold; text-decoration:underline;">{ch_name}</a>'
            elif ch_id:
                ch_link = f'<a href="/yt_channel?id={ch_id}&{cfg_qs(cfg)}" style="font-weight:bold; text-decoration:underline;">{t["channel"]}</a>'
            elif ch_name:
                ch_link = f'<b>{ch_name}</b>'
            else:
                ch_link = '—'

            mute_q = {"mute": "1"} if cfg['mute'] == '1' else {}
            embed_url = "https://www." + "youtube-nocookie.com" + "/embed/" + vid + ("?mute=1" if cfg['mute'] == '1' else "")
 
            yt_direct = build_url("https", "youtube.com", "/watch", {"v": vid})
            html = f"""<!DOCTYPE html>
            <html lang="{cfg['lang']}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{title}</title>{theme_css(cfg)}</head>
            <body translate="no" style="margin:0; font-family:sans-serif;">
                {render_nav(cfg)}
                <div class="page-box" style="padding:8px;">
                    <iframe width="100%" height="220" src="{embed_url}" frameborder="0" allowfullscreen style="background:#000;"></iframe>
                    <h3 style="margin:8px 0 4px 0; font-size:15px;">{title}</h3>
                    <div style="font-size:12px; opacity:0.8; margin-bottom:6px;">
                        {t['author']}: {ch_link} | {views}
                    </div>
                    <div style="margin:8px 0;">
                        <a href="{yt_direct}" target="_blank" style="display:inline-block; background:#cc0000; color:#fff; padding:8px 12px; text-decoration:none; font-weight:bold; border-radius:4px; font-size:12px;">{t['open_yt']}</a>
                    </div>
                    <div style="font-size:12px; border-top:1px solid #888; padding-top:8px; margin-top:8px;">
                        {desc}
                    </div>
                    <div style="margin-top:12px;"><a href="/yt?{cfg_qs(cfg)}" style="color:#cc0000;">&larr; {t['back_search']}</a></div>
                </div>
            </body></html>"""
            self.wfile.write(html.encode('utf-8'))
            return

        target_url = params.get('url', [''])[0].strip()
        ref_url = params.get('ref', [''])[0].strip()

        if not target_url and 'form_action' in params:
            action = params.get('form_action', [''])[0]
            extra = {k: v[0] for k, v in params.items() if k not in ('form_action', 'ref', 'lang', 'theme', 'mute', 'noimg', 'kb', 'font')}
            sep = '&' if '?' in action else '?'
            target_url = action + (sep + urllib.parse.urlencode(extra) if extra else '')

        # Главная страница с фирменными логотипами сайтов
        if not target_url:
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()

            tiles = ""
            for idx, link in enumerate(SPEED_DIAL_URLS):
                title = t['sd'][idx]
                icon_html = SPEED_DIAL_ICONS[idx]
                href = f"{link}?{cfg_qs(cfg)}" if link.startswith('/') else f"/?url={urllib.parse.quote(link, safe='')}&{cfg_qs(cfg)}"
                tiles += f'''
                <td width="33%" align="center" style="padding:4px;">
                    <a href="{href}" class="card" style="display:block; border:2px solid #ccc; border-radius:6px; padding:10px 4px; text-decoration:none; font-weight:bold; font-size:12px;">
                        {icon_html}
                        {title}
                    </a>
                </td>'''
                if (idx + 1) % 3 == 0:
                    tiles += "</tr><tr>"

            html = f"""<!DOCTYPE html>
            <html lang="{cfg['lang']}">
            <head>
                <meta charset="utf-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>Opera Mini Symbian Cloud</title>
                {theme_css(cfg)}
            </head>
            <body translate="no" style="margin:0; padding:0; font-family:sans-serif;">
                <div style="background:#cc0000; color:#fff; padding:8px; border-bottom:2px solid #880000;">
                    <div style="font-weight:bold; font-size:14px; margin-bottom:6px;">Opera Mini Web Engine (Cloud)</div>
                    <form action="/" method="get" style="margin:0;">
                        <input type="text" name="url" {kb_attr} placeholder="{t['url_ph']}" style="width:72%; padding:5px; border:1px solid #660000; border-radius:3px;">
                        {hidden_inputs(cfg)}
                        <input type="submit" value="Go" style="width:20%; padding:5px; background:#333; color:#fff; border:none; border-radius:3px; font-weight:bold;">
                    </form>
                </div>

                <div style="padding:6px; padding-bottom:55px;">
                    <table width="100%" cellspacing="0" cellpadding="0">
                        <tr>{tiles}</tr>
                    </table>

                    <div style="padding:4px; margin-top:4px;">
                        <form action="/" method="get" class="card" style="margin:0; border:2px solid #ccc; border-radius:6px; padding:6px;">
                            <table width="100%" cellspacing="0" cellpadding="0">
                                <tr>
                                    <td style="padding-right:6px;">
                                        <input type="text" name="url" {kb_attr} placeholder="{t['bottom_ph']}" style="width:100%; box-sizing:border-box; padding:8px; border:1px solid #aaa; border-radius:4px; font-size:13px;">
                                    </td>
                                    <td width="70">
                                        {hidden_inputs(cfg)}
                                        <input type="submit" value="{t['find']}" style="width:100%; padding:8px 0; background:#cc0000; color:#fff; border:none; border-radius:4px; font-weight:bold; font-size:13px;">
                                    </td>
                                </tr>
                            </table>
                        </form>
                    </div>
                </div>

                <div style="position:fixed; right:10px; bottom:10px; z-index:99;">
                    <a href="/settings?{cfg_qs(cfg)}" style="display:inline-block; background:#cc0000; color:#fff; text-decoration:none; font-weight:bold; font-size:14px; padding:9px 13px; border-radius:20px; border:2px solid #fff; box-shadow:0 2px 6px rgba(0,0,0,0.4);">
                        ⚙ {t['settings']}
                    </a>
                </div>
            </body>
            </html>"""
            self.wfile.write(html.encode('utf-8'))
            return

        self.process_page(target_url, cfg, ref_url=ref_url)

    def process_page(self, target_url, cfg, post_data=None, ref_url=""):
        t = LANGS[cfg['lang']]
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()

        if 'youtube.com' in target_url or 'youtu.be/' in target_url:
            m = re.search(r'(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})', target_url)
            if m:
                self.wfile.write(f"<meta http-equiv='refresh' content='0;url=/yt_watch?v={m.group(1)}&{cfg_qs(cfg)}'>".encode('utf-8'))
                return

        if not is_domain(target_url):
            target_url = build_url("https", "www.google.com", "/search", {"q": target_url, "gbv": "1", "hl": cfg['lang']})
        elif not target_url.startswith(('http://', 'https://')):
            target_url = 'https://' + target_url

        req_headers = dict(HEADERS)
        req_headers['Accept-Language'] = f"{cfg['lang']},en;q=0.8"
        if ref_url:
            req_headers['Referer'] = ref_url
        if "google." in target_url:
            req_headers['User-Agent'] = SYMBIAN_UA
            if "/search" in target_url and "gbv=" not in target_url:
                target_url += ("&" if "?" in target_url else "?") + f"gbv=1&hl={cfg['lang']}"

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

            if cfg['mute'] == '1':
                content = re.sub(r'<(video|audio)([^>]*)>', r'<\1 muted\2>', content, flags=re.IGNORECASE)

            if cfg['noimg'] == '1':
                content = re.sub(r'<img[^>]*>', '[IMG]', content, flags=re.IGNORECASE)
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
                return f'href="/?url={enc}&{cfg_qs(cfg)}&ref={enc_curr_ref}"'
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
                    return f'<form action="/?url={enc_act}&{cfg_qs(cfg)}&ref={enc_curr_ref}" method="post">'
                return f'<form action="/" method="get"><input type="hidden" name="form_action" value="{full_act}">{hidden_inputs(cfg)}'
            content = re.sub(r'<form([^>]*)>', fix_form, content, flags=re.IGNORECASE)

            page = f"""<!DOCTYPE html>
            <html lang="{cfg['lang']}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">{theme_css(cfg)}</head>
            <body translate="no" style="margin:0; font-family:sans-serif;">
                {render_nav(cfg, final_url)}
                <div class="page-box" style="line-height:1.4; padding:6px;">{content}</div>
            </body></html>"""
            self.wfile.write(page.encode('utf-8'))

        except Exception as e:
            err = f"""<!DOCTYPE html><html lang="{cfg['lang']}"><head><meta charset="utf-8">{theme_css(cfg)}</head><body style="margin:0; font-family:sans-serif;">{render_nav(cfg)}<div style="padding:15px;"><h3 style="color:#cc0000;">{t['err_page']}</h3><p>{e}</p></div></body></html>"""
            self.wfile.write(err.encode('utf-8'))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    print(f"Cloud Engine запущен на порту {port}")
    ThreadingHTTPServer(('0.0.0.0', port), OperaMiniEngine).serve_forever()
