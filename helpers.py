import urllib.request
import urllib.parse
import http.cookiejar
import re
import ssl
import json
import time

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
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
    'Upgrade-Insecure-Requests': '1',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'none'
}

SYMBIAN_UA = 'Mozilla/5.0 (SymbianOS/9.4; U; Series60/5.0 Nokia5800d-1/60.0.003; Profile/MIDP-2.1 Configuration/CLDC-1.1 ) AppleWebKit/525 (KHTML, like Gecko) Version/3.0 BrowserNG/7.2.5.2'

HISTORY_LIST = []

def add_history(title, url, kind="web"):
    if not url or "/settings" in url or "/history" in url or "/img" in url:
        return
    clean_t = (title or url).strip()[:70]
    for item in list(HISTORY_LIST):
        if item['url'] == url:
            HISTORY_LIST.remove(item)
    HISTORY_LIST.insert(0, {'title': clean_t, 'url': url, 'kind': kind, 'time': time.strftime("%H:%M")})
    if len(HISTORY_LIST) > 30:
        HISTORY_LIST.pop()

LANGS = {
    'ru': {
        'menu': 'Меню', 'yt': 'YouTube', 'hist': 'История', 'settings': 'Настройки',
        'url_ph': 'Введите URL (4pda.to) или запрос...', 'bottom_ph': 'Нажмите для ввода адреса или поиска...',
        'find': 'Найти', 'img_on': 'Вкл. фото', 'img_off': 'Без фото',
        'set_title': 'Настройки браузера', 'lang_lbl': 'Язык интерфейса', 'search_lbl': 'Поисковая система',
        'theme_lbl': 'Тема оформления', 'theme_auto': 'Системная', 'theme_light': 'Белая (Светлая)', 'theme_dark': 'Тёмная',
        'sound_lbl': 'Звук на страницах', 'sound_on': 'Включён', 'sound_off': 'Выключен (Без звука)',
        'img_lbl': 'Загрузка картинок', 'img_yes': 'Включена', 'img_no': 'Отключена (Экономия)',
        'kb_lbl': 'Экранная клавиатура', 'kb_yes': 'Включена (Сенсорный)', 'kb_no': 'Отключена (Кнопочный)',
        'font_lbl': 'Размер текста', 'font_norm': 'Обычный', 'font_big': 'Крупный',
        'save': 'Сохранить и вернуться', 'yt_title': 'YouTube Lite (Видео и Каналы)',
        'yt_ph': 'Поиск или ссылка на видео/канал...', 'yt_hint': 'Введите название или ссылку на видео/канал.',
        'author': 'Автор', 'views': 'Просмотров', 'open_yt': 'Открыть в приложении YouTube',
        'back_search': 'Назад к поиску', 'channel': 'Канал', 'err_page': 'Не удалось открыть страницу',
        'comments_lbl': 'Комментарии к видео', 'no_comments': 'Комментарии скрыты или недоступны.',
        'hist_title': 'История поиска и посещений', 'hist_empty': 'История пока пуста.', 'hist_clear': 'Очистить историю',
        'sd': ["YouTube Lite", "Поиск Web", "Википедия", "Trashbox", "4PDA Форум", "GitHub", "Хабр", "Новости", "Погода"]
    },
    'en': {
        'menu': 'Menu', 'yt': 'YouTube', 'hist': 'History', 'settings': 'Settings',
        'url_ph': 'Enter URL (4pda.to) or search...', 'bottom_ph': 'Tap to enter URL or search...',
        'find': 'Search', 'img_on': 'Images ON', 'img_off': 'No Images',
        'set_title': 'Browser Settings', 'lang_lbl': 'Interface Language', 'search_lbl': 'Search Engine',
        'theme_lbl': 'Color Theme', 'theme_auto': 'System Default', 'theme_light': 'White (Light)', 'theme_dark': 'Dark Mode',
        'sound_lbl': 'Page Audio / Sound', 'sound_on': 'Enabled', 'sound_off': 'Muted (Off)',
        'img_lbl': 'Load Images', 'img_yes': 'Enabled', 'img_no': 'Disabled (Data Saver)',
        'kb_lbl': 'On-Screen Keyboard', 'kb_yes': 'Enabled (Touch)', 'kb_no': 'Disabled (Keypad Mode)',
        'font_lbl': 'Text Size', 'font_norm': 'Normal', 'font_big': 'Large',
        'save': 'Save & Return', 'yt_title': 'YouTube Lite (Videos & Channels)',
        'yt_ph': 'Search or paste video/channel link...', 'yt_hint': 'Enter a query or video/channel link.',
        'author': 'Author', 'views': 'Views', 'open_yt': 'Open in YouTube App',
        'back_search': 'Back to search', 'channel': 'Channel', 'err_page': 'Failed to load page',
        'comments_lbl': 'Video Comments', 'no_comments': 'Comments disabled or unavailable.',
        'hist_title': 'Search & Browsing History', 'hist_empty': 'History is empty.', 'hist_clear': 'Clear History',
        'sd': ["YouTube Lite", "Web Search", "Wikipedia", "Trashbox", "4PDA Forum", "GitHub", "Habr", "News", "Weather"]
    },
    'es': {
        'menu': 'Menú', 'yt': 'YouTube', 'hist': 'Historial', 'settings': 'Ajustes',
        'url_ph': 'Introduce URL (4pda.to) o busca...', 'bottom_ph': 'Toca para escribir URL o buscar...',
        'find': 'Buscar', 'img_on': 'Con fotos', 'img_off': 'Sin fotos',
        'set_title': 'Ajustes del navegador', 'lang_lbl': 'Idioma de interfaz', 'search_lbl': 'Buscador',
        'theme_lbl': 'Tema de color', 'theme_auto': 'Del sistema', 'theme_light': 'Blanco (Claro)', 'theme_dark': 'Oscuro',
        'sound_lbl': 'Sonido en páginas', 'sound_on': 'Activado', 'sound_off': 'Silenciado (Off)',
        'img_lbl': 'Cargar imágenes', 'img_yes': 'Activado', 'img_no': 'Desactivado (Ahorro)',
        'kb_lbl': 'Teclado en pantalla', 'kb_yes': 'Activado (Táctil)', 'kb_no': 'Desactivado (Teclas)',
        'font_lbl': 'Tamaño de texto', 'font_norm': 'Normal', 'font_big': 'Grande',
        'save': 'Guardar y volver', 'yt_title': 'YouTube Lite (Vídeos y Canales)',
        'yt_ph': 'Buscar o pegar enlace...', 'yt_hint': 'Escribe arriba para buscar vídeos y canales.',
        'author': 'Autor', 'views': 'Vistas', 'open_yt': 'Abrir en app YouTube',
        'back_search': 'Volver a buscar', 'channel': 'Canal', 'err_page': 'No se pudo cargar la página',
        'comments_lbl': 'Comentarios del vídeo', 'no_comments': 'Comentarios no disponibles.',
        'hist_title': 'Historial de búsqueda', 'hist_empty': 'El historial está vacío.', 'hist_clear': 'Borrar historial',
        'sd': ["YouTube Lite", "Buscar Web", "Wikipedia", "Trashbox", "Foro 4PDA", "GitHub", "Habr", "Noticias", "Clima"]
    }
}

SPEED_DIAL_URLS = [
    "/yt", "/search_home", "https://ru.m." + "wikipedia.org",
    "https://trashbox.ru", "https://4pda.to", "https://github.com",
    "https://habr.com", "https://lenta.ru", "https://wttr.in"
]

SPEED_DIAL_ICONS = [
    '<div style="width:42px; height:30px; background:#ff0000; border-radius:7px; margin:0 auto 6px auto; line-height:30px; text-align:center;"><span style="color:#ffffff; font-size:15px; margin-left:2px;">&#9654;</span></div>',
    '<div style="width:32px; height:32px; background:#ffffff; border:2px solid #4285F4; border-radius:50%; margin:0 auto 5px auto; line-height:32px; text-align:center; font-weight:bold; font-size:18px; color:#4285F4;">&#128269;</div>',
    '<div style="width:32px; height:32px; background:#f8f9fa; border:2px solid #a2a9b1; border-radius:6px; margin:0 auto 5px auto; line-height:32px; text-align:center; font-family:Georgia,serif; font-weight:bold; font-size:18px; color:#111111;">W</div>',
    '<div style="width:32px; height:32px; background:#1e88e5; border-radius:7px; margin:0 auto 5px auto; line-height:32px; text-align:center; font-weight:bold; font-size:18px; color:#ffffff;">T</div>',
    '<div style="width:42px; height:30px; background:#0072bc; border-radius:6px; margin:0 auto 6px auto; line-height:30px; text-align:center; font-weight:bold; font-size:13px; color:#ffffff; letter-spacing:-0.5px;">4PDA</div>',
    '<div style="width:32px; height:32px; background:#24292e; border:2px solid #6e7681; border-radius:50%; margin:0 auto 5px auto; line-height:30px; text-align:center; font-weight:bold; font-size:14px; color:#ffffff;">&lt;/&gt;</div>',
    '<div style="width:32px; height:32px; background:#65a3be; border-radius:7px; margin:0 auto 5px auto; line-height:32px; text-align:center; font-weight:bold; font-size:18px; color:#ffffff;">H</div>',
    '<div style="width:32px; height:32px; background:#d32f2f; border-radius:7px; margin:0 auto 5px auto; line-height:32px; text-align:center; font-weight:bold; font-size:17px; color:#ffffff;">&#9776;</div>',
    '<div style="width:32px; height:32px; background:#29b6f6; border-radius:7px; margin:0 auto 5px auto; line-height:32px; text-align:center; font-size:19px; color:#ffee58;">&#9728;</div>',
]

def get_cfg(params):
    lang = params.get('lang', ['ru'])[0]
    if lang not in LANGS:
        lang = 'ru'
    se = params.get('se', ['yandex'])[0]
    if se not in ('ddg', 'google', 'yandex', 'wiki'):
        se = 'yandex'
    return {
        'lang': lang, 'se': se,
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
    raw = "https://i." + "ytimg.com" + f"/vi/{vid}/{quality}"
    return "/img?url=" + urllib.parse.quote(raw, safe='')

def theme_css(cfg):
    fsize = "17px" if cfg['font'] == 'big' else "14px"
    if cfg['theme'] == 'dark':
        return f"<style>body{{background:#121212!important;color:#e5e5e5!important;font-size:{fsize};}}.card,.page-box{{background:#1e1e1e!important;color:#e5e5e5!important;border-color:#3a3a3a!important;}}.sub-bar{{background:#252525!important;color:#ccc!important;border-color:#3a3a3a!important;}}input[type=text],select{{background:#2a2a2a!important;color:#fff!important;border:1px solid #555!important;}}a{{color:#5ea8ff;}}</style>"
    if cfg['theme'] == 'light':
        return f"<style>body{{background:#e5e5e5!important;color:#111!important;font-size:{fsize};}}.card,.page-box{{background:#fff!important;color:#111!important;border-color:#ccc!important;}}.sub-bar{{background:#d0d0d0!important;color:#111!important;border-color:#aaa!important;}}</style>"
    return f"<style>body{{background:#e5e5e5;color:#111;font-size:{fsize};}}.card,.page-box{{background:#fff;color:#111;border-color:#ccc;}}.sub-bar{{background:#d0d0d0;color:#111;border-color:#aaa;}}@media(prefers-color-scheme:dark){{body{{background:#121212!important;color:#e5e5e5!important;}}.card,.page-box{{background:#1e1e1e!important;color:#e5e5e5!important;border-color:#3a3a3a!important;}}.sub-bar{{background:#252525!important;color:#ccc!important;border-color:#3a3a3a!important;}}input[type=text],select{{background:#2a2a2a!important;color:#fff!important;border:1px solid #555!important;}}a{{color:#5ea8ff;}}}}</style>"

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
        <a href="/history?{cfg_qs(cfg)}" style="color:#fff; text-decoration:none; font-weight:bold; background:#222; padding:3px 6px; border-radius:3px; margin-left:4px;">[{t['hist']}]</a>
        <a href="/settings?{cfg_qs(cfg)}&back={enc_curr}" style="color:#fff; text-decoration:none; font-weight:bold; background:#222; padding:3px 6px; border-radius:3px; margin-left:4px;">[&#9881;]</a>
        {extra_btn}
        <form action="/" method="get" style="margin-top:5px;">
            <input type="text" name="url" value="{curr_url}" {kb_attr} placeholder="{t['url_ph']}" style="width:75%; padding:4px; font-size:12px;">
            {hidden_inputs(cfg)}
            <input type="submit" value="Go" style="width:18%; padding:4px; background:#222; color:#fff; border:none;">
        </form>
    </div>"""

def render_search_header(engine, query, cfg, active_tab="web"):
    t = LANGS[cfg['lang']]
    kb_attr = 'inputmode="none"' if cfg['kb'] == '0' else ''
    enc_q = urllib.parse.quote(query, safe='')

    if engine == 'yandex':
        logo = '<span style="font-size:20px; font-weight:bold;"><span style="color:#ff0000;">Я</span>ндекс</span>'
        btn_style = 'background:#ffcc00; color:#000; border:1px solid #d4a800; font-weight:bold;'
        accent = '#ffcc00'
    elif engine == 'google':
        logo = '<span style="font-size:19px; font-weight:bold;"><span style="color:#4285F4;">G</span><span style="color:#EA4335;">o</span><span style="color:#FBBC05;">o</span><span style="color:#4285F4;">g</span><span style="color:#34A853;">l</span><span style="color:#EA4335;">e</span></span>'
        btn_style = 'background:#4285F4; color:#fff; border:none; font-weight:bold;'
        accent = '#4285F4'
    elif engine == 'wiki':
        logo = '<span style="font-size:18px; font-family:Georgia,serif; font-weight:bold;">W Википедия</span>'
        btn_style = 'background:#3366cc; color:#fff; border:none; font-weight:bold;'
        accent = '#3366cc'
    else:
        logo = '<span style="font-size:18px; font-weight:bold;"><span style="background:#de5833; color:#fff; padding:1px 6px; border-radius:50%; margin-right:5px;">D</span>DuckDuckGo</span>'
        btn_style = 'background:#de5833; color:#fff; border:none; font-weight:bold;'
        accent = '#de5833'

    web_style = f'border-bottom:3px solid {accent}; font-weight:bold;' if active_tab == 'web' else 'opacity:0.75;'
    img_style = f'border-bottom:3px solid {accent}; font-weight:bold;' if active_tab == 'img' else 'opacity:0.75;'

    return f"""
    <div class="sub-bar" style="padding:8px; border-bottom:1px solid #888;">
        <div style="overflow:hidden; margin-bottom:6px;">
            <span style="float:left;">{logo}</span>
            <span style="float:right; padding-top:3px; font-size:13px;">
                <a href="/?url={enc_q}&{cfg_qs(cfg)}" style="text-decoration:none; padding:3px 6px; {web_style}">Поиск</a>
                <a href="/images?q={enc_q}&{cfg_qs(cfg)}" style="text-decoration:none; padding:3px 6px; margin-left:6px; {img_style}">Картинки</a>
            </span>
        </div>
        <form action="{'/images' if active_tab=='img' else '/'}" method="get" style="margin:0;">
            <input type="text" name="{'q' if active_tab=='img' else 'url'}" value="{query}" {kb_attr} style="width:72%; padding:5px; font-size:13px;">
            {hidden_inputs(cfg)}
            <input type="submit" value="{t['find']}" style="width:23%; padding:5px; {btn_style} font-size:13px;">
        </form>
    </div>"""

def fetch_search_results(query, engine, cfg):
    results = []
    used_name = {"ddg": "DuckDuckGo", "google": "Google Lite", "yandex": "Яндекс", "wiki": "Википедия"}.get(engine, "Поиск")

    if engine == 'wiki':
        try:
            wiki_host = cfg['lang'] + "." + "wikipedia.org"
            api_url = build_url("https", wiki_host, "/w/api.php", {
                "action": "query", "list": "search", "srsearch": query, "srlimit": "12", "format": "json"
            })
            req = urllib.request.Request(api_url, headers={'User-Agent': 'SymbianOperaEngine/1.0'})
            raw = opener.open(req, timeout=6).read().decode('utf-8', errors='ignore')
            data = json.loads(raw)
            for item in data.get("query", {}).get("search", []):
                title = item.get("title", "")
                snip = re.sub(r'<[^>]+>', '', item.get("snippet", ""))
                link = "https://" + cfg['lang'] + ".m." + "wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
                results.append((title, link, snip))
        except Exception:
            pass
        return used_name, results

    try:
        m_host = "go." + "mail.ru"
        m_url = build_url("https", m_host, "/search", {"q": query, "fm": "1"})
        req = urllib.request.Request(m_url, headers=HEADERS)
        html = opener.open(req, timeout=8).read().decode('utf-8', errors='ignore')
        blocks = re.findall(r'<li[^>]+class="[^"]*result__li[^"]*"[^>]*>(.*?)</li>', html, flags=re.DOTALL | re.IGNORECASE)
        for blk in blocks:
            m_a = re.search(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', blk, flags=re.DOTALL | re.IGNORECASE)
            if not m_a:
                continue
            href = m_a.group(1)
            if "go.mail.ru" in href:
                continue
            title = re.sub(r'<[^>]+>', '', m_a.group(2)).strip()
            m_s = re.search(r'<div[^>]+class="[^"]*result__snp[^"]*"[^>]*>(.*?)</div>', blk, flags=re.DOTALL | re.IGNORECASE)
            snip = re.sub(r'<[^>]+>', '', m_s.group(1)).strip() if m_s else ""
            if title and len(title) > 2:
                results.append((title, href, snip))
            if len(results) >= 15:
                break
    except Exception:
        pass

    if len(results) < 4:
        try:
            g_host = "www." + "google.com"
            g_url = build_url("https", g_host, "/search", {"q": query, "gbv": "1", "hl": cfg['lang']})
            req = urllib.request.Request(g_url, headers={'User-Agent': SYMBIAN_UA})
            html = opener.open(req, timeout=8).read().decode('utf-8', errors='ignore')
            for m_u, m_t in re.findall(r'<a[^>]+href="/url\?q=(https?://[^&"]+)[^"]*"[^>]*>(.*?)</a>', html, flags=re.DOTALL | re.IGNORECASE):
                real_u = urllib.parse.unquote(m_u)
                if "google.com" in real_u or "accounts.google" in real_u:
                    continue
                clean_t = re.sub(r'<[^>]+>', '', m_t).strip()
                if clean_t and len(clean_t) > 2:
                    results.append((clean_t, real_u, ""))
                if len(results) >= 15:
                    break
        except Exception:
            pass

    if not results:
        try:
            wiki_host = cfg['lang'] + "." + "wikipedia.org"
            api_url = build_url("https", wiki_host, "/w/api.php", {
                "action": "query", "list": "search", "srsearch": query, "srlimit": "10", "format": "json"
            })
            req = urllib.request.Request(api_url, headers={'User-Agent': 'SymbianOperaEngine/1.0'})
            raw = opener.open(req, timeout=6).read().decode('utf-8', errors='ignore')
            data = json.loads(raw)
            for item in data.get("query", {}).get("search", []):
                title = item.get("title", "")
                snip = re.sub(r'<[^>]+>', '', item.get("snippet", ""))
                link = "https://" + cfg['lang'] + ".m." + "wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
                results.append((title, link, snip))
        except Exception:
            pass

    return used_name, results

def fetch_image_results(query, cfg):
    images = []
    try:
        b_host = "www." + "bing.com"
        b_url = build_url("https", b_host, "/images/async", {"q": query, "first": "1", "count": "20", "adlt": "off"})
        req = urllib.request.Request(b_url, headers=HEADERS)
        html = opener.open(req, timeout=8).read().decode('utf-8', errors='ignore')
        for m_raw in re.findall(r'm="(\{[^"]+\})"', html):
            try:
                unesc = m_raw.replace('&quot;', '"').replace('&amp;', '&')
                meta = json.loads(unesc)
                full = meta.get("murl", "")
                thumb = meta.get("turl", full)
                title = meta.get("t", query)
                page_u = meta.get("purl", full)
                if full.startswith("http"):
                    images.append((title, thumb, full, page_u))
                if len(images) >= 18:
                    break
            except Exception:
                continue
    except Exception:
        pass

    if not images:
        try:
            cm_host = "commons." + "wikimedia.org"
            api_url = build_url("https", cm_host, "/w/api.php", {
                "action": "query", "generator": "search", "gsrsearch": f"filetype:bitmap {query}",
                "gsrnamespace": "6", "gsrlimit": "18", "prop": "imageinfo",
                "iiprop": "url|size", "iiurlwidth": "320", "format": "json"
            })
            req = urllib.request.Request(api_url, headers={'User-Agent': 'SymbianOperaEngine/1.0'})
            raw = opener.open(req, timeout=6).read().decode('utf-8', errors='ignore')
            data = json.loads(raw)
            pages = data.get("query", {}).get("pages", {})
            for pid, pinfo in pages.items():
                ii = pinfo.get("imageinfo", [{}])[0]
                thumb = ii.get("thumburl") or ii.get("url", "")
                full = ii.get("url", thumb)
                desc_url = ii.get("descriptionurl", full)
                title = pinfo.get("title", "").replace("File:", "")
                if thumb.startswith("http"):
                    images.append((title, thumb, full, desc_url))
        except Exception:
            pass

    return images

def resolve_yt_channel_id(url_or_handle):
    s = url_or_handle.strip()
    m_uc = re.search(r'(UC[a-zA-Z0-9_-]{20,})', s)
    if m_uc:
        return m_uc.group(1)
    try:
        if not s.startswith('http'):
            handle = s if s.startswith('@') else '@' + s.lstrip('/')
            target = "https://www." + "youtube.com" + urllib.parse.quote(handle, safe='@')
        else:
            target = s
        html = opener.open(urllib.request.Request(target, headers=HEADERS), timeout=8).read().decode('utf-8', errors='ignore')
        m = re.search(r'"channelId":"(UC[a-zA-Z0-9_-]{20,})"', html)
        if m:
            return m.group(1)
    except Exception:
        pass
    return ""

def fetch_yt_comments(page_html):
    comments = []
    try:
        m_key = re.search(r'"INNERTUBE_API_KEY":"([^"]+)"', page_html)
        toks = re.findall(r'"continuationCommand":\{"token":"([^"]+)"', page_html)
        if not m_key or not toks:
            return comments
        api_key = m_key.group(1)
        yt_host = "www." + "youtube.com"
        api_url = f"https://{yt_host}/youtubei/v1/next?key={api_key}"
        ctx_obj = {"client": {"clientName": "WEB", "clientVersion": "2.20240501.00.00", "hl": "ru"}}

        resp_raw = ""
        for tok in toks[:3]:
            try:
                payload = json.dumps({"context": ctx_obj, "continuation": tok}).encode('utf-8')
                req = urllib.request.Request(api_url, data=payload, headers={'Content-Type': 'application/json', 'User-Agent': HEADERS['User-Agent']})
                r_txt = opener.open(req, timeout=8).read().decode('utf-8', errors='ignore')
                if "commentEntityPayload" in r_txt or "commentRenderer" in r_txt:
                    resp_raw = r_txt
                    break
            except Exception:
                continue

        if not resp_raw:
            return comments

        # Связываем каждый commentId с точным токеном его ветки ответов из commentThreadRenderer
        reply_tok_map = {}
        for th_blk in resp_raw.split('"commentThreadRenderer":')[1:]:
            m_cid = re.search(r'"commentId":"([^"]+)"', th_blk)
            if m_cid and '"replies":' in th_blk:
                rep_part = th_blk.split('"replies":', 1)[1][:1500]
                m_rt = re.search(r'"token":"([^"]+)"', rep_part)
                if m_rt:
                    reply_tok_map[m_cid.group(1)] = m_rt.group(1)

        data = json.loads(resp_raw)
        for mut in data.get("frameworkUpdates", {}).get("entityBatchUpdate", {}).get("mutations", []):
            ce = mut.get("payload", {}).get("commentEntityPayload")
            if ce:
                c_id = ce.get("properties", {}).get("commentId", "")
                a_obj = ce.get("author", {})
                author = a_obj.get("displayName", "User")
                ch_id = a_obj.get("channelId", "")
                text = ce.get("properties", {}).get("content", {}).get("content", "")
                likes = ce.get("toolbar", {}).get("likeCountNotliked", "").strip()
                rep_cnt = ce.get("toolbar", {}).get("replyCount", "").strip()
                if text:
                    comments.append({
                        'id': c_id, 'author': author, 'ch_id': ch_id,
                        'text': text[:400], 'likes': likes, 'rep_cnt': rep_cnt, 'replies': []
                    })
                if len(comments) >= 15:
                    break

        if not comments:
            for blk in resp_raw.split('"commentRenderer":')[1:]:
                m_a = re.search(r'"authorText":\{"simpleText":"([^"]+)"\}', blk)
                m_c = re.search(r'"browseId":"(UC[a-zA-Z0-9_-]{20,})"', blk)
                m_t = re.search(r'"contentText":\{"runs":\[\{"text":"([^"]+)"\}', blk)
                if m_a and m_t:
                    try:
                        txt = json.loads('"' + m_t.group(1).replace('"', '\\"') + '"')
                    except Exception:
                        txt = m_t.group(1)
                    comments.append({
                        'id': '', 'author': m_a.group(1),
                        'ch_id': m_c.group(1) if m_c else "",
                        'text': txt[:400], 'likes': "", 'rep_cnt': "", 'replies': []
                    })
                if len(comments) >= 15:
                    break

        # Загружаем реальные тексты ответов по точному токену каждого комментария
        loaded_threads = 0
        for c_item in comments:
            r_tok = reply_tok_map.get(c_item.get('id', ''))
            if r_tok and loaded_threads < 6:
                loaded_threads += 1
                try:
                    r_pay = json.dumps({"context": ctx_obj, "continuation": r_tok}).encode('utf-8')
                    r_req = urllib.request.Request(api_url, data=r_pay, headers={'Content-Type': 'application/json', 'User-Agent': HEADERS['User-Agent']})
                    r_raw = opener.open(r_req, timeout=5).read().decode('utf-8', errors='ignore')
                    r_data = json.loads(r_raw)
                    for r_mut in r_data.get("frameworkUpdates", {}).get("entityBatchUpdate", {}).get("mutations", []):
                        r_ce = r_mut.get("payload", {}).get("commentEntityPayload")
                        if r_ce:
                            ra = r_ce.get("author", {})
                            r_txt = r_ce.get("properties", {}).get("content", {}).get("content", "")
                            if r_txt:
                                c_item['replies'].append({
                                    'author': ra.get("displayName", "User"),
                                    'ch_id': ra.get("channelId", ""),
                                    'text': r_txt[:300]
                                })
                            if len(c_item['replies']) >= 5:
                                break
                    if not c_item['replies']:
                        for r_blk in r_raw.split('"commentRenderer":')[1:]:
                            ma = re.search(r'"authorText":\{"simpleText":"([^"]+)"\}', r_blk)
                            mc = re.search(r'"browseId":"(UC[a-zA-Z0-9_-]{20,})"', r_blk)
                            mt = re.search(r'"contentText":\{"runs":\[\{"text":"([^"]+)"\}', r_blk)
                            if ma and mt:
                                try:
                                    rtx = json.loads('"' + mt.group(1).replace('"', '\\"') + '"')
                                except Exception:
                                    rtx = mt.group(1)
                                c_item['replies'].append({
                                    'author': ma.group(1),
                                    'ch_id': mc.group(1) if mc else "",
                                    'text': rtx[:300]
                                })
                            if len(c_item['replies']) >= 5:
                                break
                except Exception:
                    pass
    except Exception:
        pass
    return comments


class FakeResp:
    def __init__(self, url, html_text):
        self._url = url
        self._data = html_text.encode('utf-8')
        self.headers = {'Content-Type': 'text/html; charset=utf-8'}
    def geturl(self):
        return self._url
    def read(self):
        return self._data
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass

def smart_open(target_url, post_data, req_headers):
    try:
        req = urllib.request.Request(target_url, data=post_data, headers=req_headers)
        return opener.open(req, timeout=10)
    except Exception:
        if not post_data:
            base_u = target_url.rstrip("/")
            for feed_u in (base_u + "/feed/", base_u + "/rss/"):
                try:
                    raw_b = opener.open(urllib.request.Request(feed_u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=8).read()
                    enc = 'windows-1251' if b'windows-1251' in raw_b[:250].lower() else 'utf-8'
                    xml_raw = raw_b.decode(enc, errors='ignore')
                    if "<item>" in xml_raw:
                        items = re.findall(r'<item>(.*?)</item>', xml_raw, flags=re.DOTALL)
                        cards = []
                        for it in items[:25]:
                            m_t = re.search(r'<title><!\[CDATA\[(.*?)\]\]></title>|<title>(.*?)</title>', it, flags=re.DOTALL)
                            m_l = re.search(r'<link>(.*?)</link>', it, flags=re.DOTALL)
                            m_d = re.search(r'<description><!\[CDATA\[(.*?)\]\]></description>|<description>(.*?)</description>', it, flags=re.DOTALL)
                            title = (m_t.group(1) or m_t.group(2) or "").strip() if m_t else ""
                            link = (m_l.group(1) or "").strip() if m_l else ""
                            desc = (m_d.group(1) or m_d.group(2) or "").strip() if m_d else ""
                            if title and link:
                                cards.append(f'<div style="border-bottom:1px solid #888; padding:10px 0;"><a href="{link}" style="font-size:15px; font-weight:bold; color:#cc0000; text-decoration:none;">{title}</a><div style="margin-top:6px; font-size:13px;">{desc}</div></div>')
                        if cards:
                            return FakeResp(target_url, f"<html><head><title>{target_url}</title></head><body><h2>Лента {base_u}</h2>{''.join(cards)}</body></html>")
                except Exception:
                    pass
            try:
                clean_u = target_url.replace("https://", "").replace("http://", "")
                jina_url = "https://r." + "jina.ai/http://" + clean_u
                raw_md = opener.open(urllib.request.Request(jina_url, headers={'User-Agent': HEADERS['User-Agent'], 'Accept': 'text/plain'}), timeout=12).read().decode('utf-8', errors='ignore')
                if raw_md and "403 Forbidden" not in raw_md[:200] and "blocked" not in raw_md[:200].lower():
                    html_body = re.sub(r'!\[([^\]]*)\]\((https?://[^\)]+)\)', r'<br><img src="\2" style="max-width:100%;"><br>', raw_md)
                    html_body = re.sub(r'\[([^\]]+)\]\((https?://[^\)]+)\)', r'<a href="\2" style="font-weight:bold;">\1</a>', html_body)
                    html_body = re.sub(r'^#{1,3}\s+(.+)$', r'<h3 style="color:#cc0000; margin:10px 0 4px 0;">\1</h3>', html_body, flags=re.MULTILINE)
                    html_body = html_body.replace("\n\n", "<br><br>").replace("\n", "<br>")
                    return FakeResp(target_url, f"<html><head><title>{target_url}</title></head><body>{html_body}</body></html>")
            except Exception:
                pass
        raise
