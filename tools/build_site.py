# -*- coding: utf-8 -*-
"""閱讀素養新試解｜靜態網站產生器
讀取 ../dayNN/dayNN_data.py（學生版內容），輸出到 site/docs/（GitHub Pages 發布來源）。
只輸出學生版：素材、圖（含出處）、題目與選項；答案只放「正確選項字母」，教師版六欄詳解一律不輸出。

用法（在 /workspace/reading-platform 底下）：
  .venv-rp/bin/python site/tools/build_site.py             只重建 site/docs/
  .venv-rp/bin/python site/tools/build_site.py --publish   重建＋commit＋push（GitHub Pages 約 1 分鐘內更新）
"""
import os, sys, re, html, glob, shutil, json, subprocess, importlib.util, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)                      # .../site
ROOT = os.path.dirname(SITE)                      # .../reading-platform
OUT = os.path.join(SITE, 'docs')
SITE_TITLE = '閱讀素養新試解'
SITE_SUB = '每日 1 組閱讀題組＋1 題邏輯推理｜小五到國三'
SITE_URL = 'https://cjs1359.github.io/reading-literacy-daily/'
PERIOD = '試做期：2026/12/4–2027/1/3'
GRADES = ['小五', '小六', '國一', '國二', '國三']
esc = html.escape

# ------------------------------------------------------------------ 讀資料
def load_day(d):
    p = os.path.join(ROOT, d, f'{d}_data.py')
    spec = importlib.util.spec_from_file_location(d + '_data', p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def find_days():
    days = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'day[0-9][0-9]'))):
        d = os.path.basename(p)
        if not os.path.exists(os.path.join(p, f'{d}_data.py')):
            continue
        try:
            m = load_day(d)
            for k in ('DAY', 'PISA', 'LOGIC', 'SOURCES'):
                getattr(m, k)
            days.append((d, m))
        except Exception as e:                     # 還沒做完的一天不擋住整站
            print(f'[略過] {d}：資料尚未完整（{type(e).__name__}: {e}）')
    return days

def grades_of(s):
    """'國二'、'國二～國三'、'小五、小六' → ['國二', ...]"""
    s = s or ''
    found = re.findall('小五|小六|國一|國二|國三', s)
    if re.search(r'[～~\-–—至到]', s) and len(found) == 2 and found[0] in GRADES and found[1] in GRADES:
        i, j = GRADES.index(found[0]), GRADES.index(found[1])
        return GRADES[min(i, j):max(i, j) + 1]
    return [g for g in GRADES if g in found]

SUBJECTS = ['國文', '數學', '英文', '歷史', '地理', '公民']
def subjects_of(cross, fallback=''):
    s = (cross or '').replace('跨科：', '').replace('跨科:', '')
    out = []
    for k, v in [('數學', '數學'), ('英', '英文'), ('歷史', '歷史'), ('地理', '地理'), ('公民', '公民'), ('社會', '公民')]:
        if k in (s or fallback) and v not in out:
            out.append(v)
    return out or ['純國文']

# ------------------------------------------------------------------ 圖片
try:
    from PIL import Image
except Exception:
    Image = None

def web_image(src, day, used):
    """複製（必要時縮小）圖片到 docs/assets/dayNN/，回傳相對於 docs/ 的路徑。"""
    if not src or not os.path.exists(src):
        return None
    name = os.path.basename(src)
    rel = f'assets/{day}/{name}'
    dst = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if Image:
        try:
            im = Image.open(src)
            if im.width > 1400:
                im = im.resize((1400, round(im.height * 1400 / im.width)), Image.LANCZOS)
            if name.lower().endswith(('.jpg', '.jpeg')):
                im.convert('RGB').save(dst, quality=84, optimize=True, progressive=True)
            else:
                im.save(dst, optimize=True)
            used.add(rel); return rel
        except Exception as e:
            print('[圖片] 縮圖失敗，改用原檔：', e)
    shutil.copyfile(src, dst); used.add(rel); return rel

# ------------------------------------------------------------------ HTML 片段
def P_(text):
    return '<p>' + esc(text).replace('\n', '<br>') + '</p>'

def figure(rel, credit, kind='scene', alt='', cls=''):
    if not rel: return ''
    if not alt:
        alt = '情境插圖（與作答無關）' if kind == 'scene' else '資料圖'
    return (f'<figure class="fig {cls} {kind}"><img src="../{rel}" alt="{esc(alt)}" loading="lazy">'
            f'<figcaption class="credit">{esc(credit)}</figcaption></figure>')

def table_html(T):
    h = '<div class="tbl"><div class="tbl-title">' + esc(T.get('title', '')) + '</div><div class="tbl-wrap"><table><thead><tr>'
    h += ''.join(f'<th>{esc(c)}</th>' for c in T['header']) + '</tr></thead><tbody>'
    for r in T['rows']:
        h += '<tr>' + ''.join(f'<td>{esc(str(c))}</td>' for c in r) + '</tr>'
    h += '</tbody></table></div>'
    if T.get('credit'): h += f'<div class="credit">{esc(T["credit"])}</div>'
    return h + '</div>'

def notes_html(notes):
    if not notes: return ''
    return '<div class="notes"><b>註釋</b><ul>' + ''.join(f'<li><b>{esc(a)}</b>：{esc(b)}</li>' for a, b in notes) + '</ul></div>'

def sources_html(keys, SRC):
    items = []
    for k in keys or []:
        s = SRC.get(k)
        if not s: continue
        items.append(f'<li>{esc(s["name"])}<br><a href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s["url"])}</a>（{esc(s.get("acc", ""))} 取得）</li>')
    return '<details class="src"><summary>素材出處</summary><ul>' + ''.join(items) + '</ul></details>' if items else ''

def question_html(uid, no, stem, options, answer, tag=''):
    h = f'<div class="q" data-ans="{esc(str(answer))}" id="{uid}"><div class="q-head"><span class="qno">{esc(str(no))}</span>'
    if tag: h += f'<span class="qtag">{esc(tag)}</span>'
    h += f'</div><div class="stem">{esc(stem).replace(chr(10), "<br>")}</div><div class="opts" role="radiogroup">'
    for k, v in options.items():
        h += (f'<label class="opt"><input type="radio" name="{uid}" value="{esc(k)}">'
              f'<span class="ol">{esc(k)}</span><span class="ot">{esc(v)}</span></label>')
    h += ('</div><div class="qbar"><button type="button" class="chk">核對答案</button>'
          '<button type="button" class="rst" hidden>重做</button><span class="res" aria-live="polite"></span></div></div>')
    return h

def reading_html(day, m, used):
    P, D = m.PISA, m.DAY
    scene = (P.get('images') or [None])[0]
    layout = P.get('layout', 'A')
    scene_rel = web_image(scene['path'], day, used) if scene else None
    head = f'<h2 id="reading"><span class="sec-ico">📖</span>一、閱讀題組：{esc(P["title"])}</h2>'
    head += ('<div class="tags">' + ''.join(f'<span class="tag g">{g}</span>' for g in grades_of(P['grade'])) +
             f'<span class="tag t">{esc(P.get("text_type", ""))}</span>' +
             ''.join(f'<span class="tag s">{esc(s)}</span>' for s in subjects_of(P.get('cross'), D.get('subject', ''))) + '</div>')
    body = ''
    for x in P['paras']:
        mm = re.fullmatch(r'@FIG(\d*)', x)
        if x == '@TABLE': body += table_html(P['table'])
        elif x.startswith('@TABLE') and P.get('tables'):
            body += table_html(P['tables'][int(x[6:]) - 1])
        elif mm:
            F = P.get('fig' + (mm.group(1) or '1'))
            if F: body += figure(web_image(F['path'], day, used), F.get('credit', ''), 'data', F.get('alt', ''), 'inline')
        else: body += P_(x)
    cover = figure(scene_rel, scene.get('credit', ''), 'scene', '', 'cover') if scene else ''
    extra = ''
    for im in (P.get('images') or [])[1:]:
        extra += figure(web_image(im['path'], day, used), im.get('credit', ''), im.get('kind', 'scene'), im.get('alt', ''), 'inline')
    if layout == 'B':
        main = f'<div class="split">{cover}<div class="passage">{body}</div></div>'
    elif layout == 'C':
        main = (f'<div class="poster">{cover}<div class="poster-bar"><b>{esc(P["title"])}</b><span>{esc(D.get("theme", ""))}</span></div></div>'
                f'<div class="passage">{body}</div>')
    else:
        main = f'{cover}<div class="passage">{body}</div>'
    h = f'<section class="item reading">{head}{main}{extra}{notes_html(P.get("notes"))}'
    h += f'<p class="srcline">{esc(P.get("source_line", ""))}</p>{sources_html(P.get("source_keys"), m.SOURCES)}'
    h += '<h3 class="qhint">請根據上文回答下列各題</h3>'
    for q in P['questions']:
        h += question_html(f'r{q["no"]}', f'閱讀第 {q["no"]} 題', q['stem'], q['options'], q['answer'], q.get('process', ''))
    return h + '</section>'

def logic_html(day, m, used):
    L, D = m.LOGIC, m.DAY
    img = L.get('image')
    rel = web_image(img['path'], day, used) if img else None
    head = f'<h2 id="logic"><span class="sec-ico">🧩</span>二、邏輯推理題：{esc(L["title"])}</h2>'
    head += ('<div class="tags">' + ''.join(f'<span class="tag g">{g}</span>' for g in grades_of(L['grade'])) +
             f'<span class="tag t">邏輯推理</span>' +
             ''.join(f'<span class="tag s">{esc(s)}</span>' for s in subjects_of(L.get('cross'))) + '</div>')
    body = ''
    if L.get('intro'): body += P_(L['intro'])
    if L.get('quote'):
        body += f'<blockquote>{esc(L["quote"]).replace(chr(10), "<br>")}<cite>——{esc(L.get("quote_source", ""))}</cite></blockquote>'
    for k in ('paras', 'lines'):
        for x in L.get(k, []) or []:
            body += P_(x)
    if L.get('table'): body += table_html(L['table'])
    body += notes_html(L.get('notes'))
    cover = figure(rel, img.get('credit', ''), img.get('kind', 'scene'), '', 'cover') if img else ''
    main = f'<div class="split">{cover}<div class="passage">{body}</div></div>' if L.get('layout', 'B') == 'B' else f'{cover}<div class="passage">{body}</div>'
    h = f'<section class="item logic">{head}{main}{sources_html(L.get("source_keys"), m.SOURCES)}'
    qs = L.get('questions') or [{'no': '', 'stem': L['stem'], 'options': L['options'], 'answer': L['answer']}]
    for i, q in enumerate(qs, 1):
        h += question_html(f'l{i}', f'邏輯題{(" " + str(q.get("no"))) if q.get("no") else ""}', q['stem'], q['options'], q['answer'])
    return h + '</section>'

# ------------------------------------------------------------------ 版面
CSS_REL = 'assets/site.css'; JS_REL = 'assets/site.js'

def page(title, body, depth=0, desc='', cls=''):
    pre = '../' * depth
    return f'''<!doctype html>
<html lang="zh-Hant-TW"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc or SITE_SUB)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(SITE_TITLE)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc or SITE_SUB)}">
<meta property="og:url" content="{SITE_URL}">
<link rel="canonical" href="{SITE_URL}">
<link rel="stylesheet" href="{pre}{CSS_REL}">
</head><body class="{cls}">
<header class="top"><a class="brand" href="{pre}index.html"><span class="logo">📚</span><span><b>{esc(SITE_TITLE)}</b><small>{esc(SITE_SUB)}</small></span></a></header>
{body}
<footer class="foot"><p><b>{esc(SITE_TITLE)}</b>｜{esc(PERIOD)}｜每天 1 組閱讀題組＋1 題邏輯推理，適合小五到國三。</p>
<p>插圖凡 AI 生成者皆於圖下標示；資料圖皆依真實來源重繪，並附出處。本站為試做版，題目如有疑義，歡迎指正。</p></footer>
<script src="{pre}{JS_REL}"></script>
</body></html>'''

def card(day, m, kind):
    D = m.DAY
    if kind == 'reading':
        X = m.PISA; t = '閱讀題組'; ico = '📖'; n = len(X['questions']); typ = 'reading'
        sub = subjects_of(X.get('cross'), D.get('subject', '')); meta = f'{n} 小題'
    else:
        X = m.LOGIC; t = '邏輯推理'; ico = '🧩'; typ = 'logic'
        sub = subjects_of(X.get('cross')); meta = '1 題'
    gs = grades_of(X['grade'])
    href = f'day/{day[3:]}.html#{"reading" if kind == "reading" else "logic"}'
    return (f'<a class="card {typ}" href="{href}" data-type="{typ}" data-grade="{" ".join(gs)}" data-subject="{" ".join(sub)}">'
            f'<span class="c-ico">{ico}</span><span class="c-body"><span class="c-kind">{t}・{meta}</span>'
            f'<b class="c-title">{esc(X["title"])}</b><span class="tags">' +
            ''.join(f'<span class="tag g">{g}</span>' for g in gs) +
            ''.join(f'<span class="tag s">{esc(s)}</span>' for s in sub) + '</span></span></a>')

def build_index(days):
    allg = [g for g in GRADES]
    subs = SUBJECTS + ['純國文']
    chips = lambda key, items: ''.join(f'<button type="button" class="chip" data-key="{key}" data-val="{esc(v)}">{esc(v)}</button>' for v in items)
    h = f'''<main class="wrap">
<section class="hero"><h1>{esc(SITE_TITLE)}</h1>
<p>每天 1 組閱讀題組＋1 題邏輯推理，題材取自生活、新聞與公共資訊。選好年級再開始練習，作答後可以按<span class="nowrap">「核對答案」</span>。</p>
<p class="period">{esc(PERIOD)}｜目前已上線 <b>{len(days)}</b> 天</p></section>
<section class="filters" aria-label="篩選">
<div class="frow"><span class="fl">年級</span><button type="button" class="chip on" data-key="grade" data-val="">全部</button>{chips('grade', allg)}</div>
<div class="frow"><span class="fl">題型</span><button type="button" class="chip on" data-key="type" data-val="">全部</button>
<button type="button" class="chip" data-key="type" data-val="reading">閱讀題組</button><button type="button" class="chip" data-key="type" data-val="logic">邏輯推理</button></div>
<div class="frow"><span class="fl">科目</span><button type="button" class="chip on" data-key="subject" data-val="">全部</button>{chips('subject', subs)}</div>
<div class="fcount" id="fcount" aria-live="polite"></div></section><section id="days">'''
    for day, m in sorted(days, key=lambda x: x[1].DAY['day'], reverse=True):
        D = m.DAY
        h += (f'<article class="day"><div class="day-head"><span class="day-no">第 {D["day"]} 天</span><span class="day-date">{esc(D["date_label"])}</span>'
              f'<span class="day-theme">{esc(D.get("theme", ""))}</span></div><div class="cards">{card(day, m, "reading")}{card(day, m, "logic")}</div></article>')
    h += '</section><p class="empty" id="empty" hidden>沒有符合條件的題目，請換個條件試試。</p></main>'
    return page(SITE_TITLE + '｜' + SITE_SUB, h, 0)

def build_day(day, m, prev, nxt, used):
    D = m.DAY
    nav = '<nav class="pn">'
    nav += f'<a href="{prev[3:]}.html">← 第 {int(prev[3:])} 天</a>' if prev else '<span></span>'
    nav += '<a href="../index.html">全部題目</a>'
    nav += f'<a href="{nxt[3:]}.html">第 {int(nxt[3:])} 天 →</a>' if nxt else '<span></span>'
    nav += '</nav>'
    h = (f'<main class="wrap daypage"><div class="day-banner"><span class="day-no">第 {D["day"]} 天</span> <span class="day-date">{esc(D["date_label"])}</span>'
         f'<h1>{esc(D.get("theme", ""))}</h1><p class="jump"><a href="#reading">📖 閱讀題組</a><a href="#logic">🧩 邏輯推理</a></p></div>{nav}'
         f'{reading_html(day, m, used)}{logic_html(day, m, used)}{nav}</main>')
    return page(f'第 {D["day"]} 天｜{D.get("theme", "")}｜{SITE_TITLE}', h, 1, desc=f'{D["date_label"]}｜{m.PISA["title"]}', cls='day')

# ------------------------------------------------------------------ 主程式
def main():
    publish = '--publish' in sys.argv
    days = find_days()
    if not days:
        sys.exit('找不到任何 dayNN/dayNN_data.py')
    if os.path.isdir(OUT):
        for x in os.listdir(OUT):
            if x not in ('CNAME', '.nojekyll'):
                p = os.path.join(OUT, x); shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    os.makedirs(os.path.join(OUT, 'assets'), exist_ok=True); os.makedirs(os.path.join(OUT, 'day'), exist_ok=True)
    for f, rel in (('site.css', CSS_REL), ('site.js', JS_REL)):
        shutil.copyfile(os.path.join(HERE, 'static', f), os.path.join(OUT, rel))
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    used = set()
    names = [d for d, _ in days]
    for i, (d, m) in enumerate(days):
        w = build_day(d, m, names[i - 1] if i > 0 else None, names[i + 1] if i + 1 < len(names) else None, used)
        open(os.path.join(OUT, 'day', f'{d[3:]}.html'), 'w', encoding='utf-8').write(w)
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(build_index(days))
    open(os.path.join(OUT, '404.html'), 'w', encoding='utf-8').write(page('找不到頁面', '<main class="wrap"><section class="hero"><h1>找不到這一頁</h1><p><a href="index.html">回到首頁</a></p></section></main>', 0))
    # 安全檢查：輸出裡不得出現教師版欄位文字
    leak = []
    for d, m in days:
        for q in m.PISA['questions']:
            for key in ('why', 'intent', 'cross_note'):
                s = q.get(key, '')
                if len(s) >= 12: leak.append((d, key, s[:30]))
        for key in ('why', 'intent', 'cross_note', 'structure', 'teacher_extra'):
            s = m.LOGIC.get(key, '')
            if len(s) >= 12: leak.append((d, key, s[:30]))
    alltext = ''.join(open(p, encoding='utf-8').read() for p in glob.glob(os.path.join(OUT, '**', '*.html'), recursive=True))
    bad = [x for x in leak if html.escape(x[2]) in alltext]
    if bad: sys.exit(f'發現教師版內容被輸出，已中止：{bad}')
    print(f'已建置 {len(days)} 天：' + '、'.join(names) + f'；圖片 {len(used)} 張 → {OUT}')
    if publish:
        git = lambda *a: subprocess.run(['git', '-C', SITE, *a], check=True)
        git('add', '-A')
        st = subprocess.run(['git', '-C', SITE, 'status', '--porcelain'], capture_output=True, text=True).stdout.strip()
        if not st:
            print('沒有變動，不需發布。'); return
        git('commit', '-m', f'更新題目：共 {len(days)} 天（{names[-1]}）｜{datetime.datetime.now():%Y-%m-%d %H:%M}')
        git('push', 'origin', 'HEAD')
        print('已推送到 GitHub；Pages 約 1 分鐘內更新。')

if __name__ == '__main__':
    main()
