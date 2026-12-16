# -*- coding: utf-8 -*-
import json, html, base64, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from _content import REPOS
from _sections import S, RISKS, MODELS, EXTRA
E = html.escape
BT = chr(96)
C = dict(paper="#e8efea", paper2="#d6e1da", ink="#1f2d3d", green="#24384d", green2="#3d5a73", red="#b42318", muted="#4f5d6b", rule="#b9c8bf", ok="#1f6f5c", yellow="#f2e64b")

repos = []
for i, r in enumerate(REPOS):
    name, sha, date, stars, lic, fit, collab, track, maint, status, mech, borrow, where, ev, cmd, ctrl = r
    repos.append(dict(name=name, sha=sha, date=date, stars=stars, lic=lic, fit=fit, collab=collab, track=track, maint=maint,
                      score=fit+collab+track+maint, status=status, mech=mech, borrow=borrow, where=where, ev=ev, cmd=cmd, ctrl=ctrl))
repos.sort(key=lambda x: (-x["score"], -x["stars"]))
for i, r in enumerate(repos, 1): r["rank"] = i
(ROOT/"samples"/"ranked-repos.json").write_text(json.dumps(repos, ensure_ascii=False, indent=1), encoding="utf-8")

def wrap(t, n):
    import re
    toks = re.findall(r'[A-Za-z0-9_.\-/+:()]+ ?|.', t)
    out, cur, w = [], "", 0.0
    for tk in toks:
        tw = sum(0.56 if ord(c) < 128 else 1 for c in tk)
        if w + tw > n and cur:
            out.append(cur.rstrip()); cur, w = "", 0.0
        cur += tk; w += tw
    if cur: out.append(cur.rstrip())
    return out

def repo_svg(r):
    lanes = [x.split("：", 1)[-1] for x in r["where"].split(" / ")]
    heads = ["客户端", "推理", "交接", "存储"]
    st_col = C["ok"] if r["status"] == "实测通过" else (C["red"] if r["status"] == "实测受限" else C["muted"])
    g = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 300" role="img" aria-label="{E(r["name"])} 结构图" font-family="PingFang SC,Noto Sans SC,Microsoft YaHei,sans-serif">',
         f'<rect width="720" height="300" fill="{C["paper"]}"/>',
         f'<rect x="0" y="0" width="720" height="44" fill="{C["green"]}"/>',
         f'<text x="18" y="28" fill="#e8efea" font-size="15" font-weight="600">#{r["rank"]:02d}  {E(r["name"])}</text>',
         f'<text x="702" y="28" fill="#c9d6ce" font-size="12" text-anchor="end" font-family="IBM Plex Mono,ui-monospace,monospace">{r["sha"]} · {r["date"]}</text>']
    for k in range(4):
        x = 18 + k * 176
        g.append(f'<rect x="{x}" y="62" width="156" height="104" fill="#f5f8f5" stroke="{C["rule"]}"/>')
        g.append(f'<text x="{x+10}" y="82" fill="{C["green"]}" font-size="12" font-weight="700">{heads[k]}</text>')
        for j, ln in enumerate(wrap(lanes[k] if k < len(lanes) else "—", 11)[:4]):
            g.append(f'<text x="{x+10}" y="{102+j*17}" fill="{C["ink"]}" font-size="12">{E(ln)}</text>')
        if k < 3:
            g.append(f'<path d="M{x+158} 114 l14 0 m-5 -5 l5 5 l-5 5" stroke="{C["ink"]}" fill="none" stroke-width="1.4"/>')
    cx = 18
    for c in r["ctrl"]:
        w = 14 + len(c) * 7.2
        g.append(f'<rect x="{cx}" y="182" width="{w:.0f}" height="22" fill="none" stroke="{C["green2"]}"/>')
        g.append(f'<text x="{cx+7}" y="197" fill="{C["green2"]}" font-size="12" font-family="IBM Plex Mono,ui-monospace,monospace">{E(c)}</text>')
        cx += w + 8
    bars = [("适配", r["fit"], 40), ("协同", r["collab"], 30), ("追踪", r["track"], 20), ("维护", r["maint"], 10)]
    bx = 18
    for lab, v, mx in bars:
        g.append(f'<text x="{bx}" y="232" fill="{C["muted"]}" font-size="11">{lab} {v}/{mx}</text>')
        g.append(f'<rect x="{bx}" y="240" width="120" height="8" fill="{C["paper2"]}"/><rect x="{bx}" y="240" width="{120*v/mx:.0f}" height="8" fill="{C["green"]}"/>')
        bx += 140
    g.append(f'<text x="590" y="250" fill="{C["ink"]}" font-size="26" font-weight="700" font-family="IBM Plex Mono,ui-monospace,monospace">{r["score"]}</text>')
    g.append(f'<rect x="560" y="262" width="142" height="26" fill="none" stroke="{st_col}" stroke-width="2" transform="rotate(-3 631 275)"/>')
    g.append(f'<text x="631" y="280" fill="{st_col}" font-size="13" font-weight="700" text-anchor="middle" transform="rotate(-3 631 275)">{E(r["status"])}</text>')
    g.append(f'<text x="18" y="282" fill="{C["muted"]}" font-size="11">★{r["stars"]} · {E(r["lic"])}</text>')
    g.append('</svg>')
    return "\n".join(g)

for r in repos:
    (ROOT/"diagrams"/f"repo-{r['rank']:02d}.svg").write_text(repo_svg(r), encoding="utf-8")

NODES = {"in":(20,150,"页面清单|AI 速成应用"),"parse":(170,150,"crawl|Playwright 采集"),"gen":(320,150,"judge|远程 VL 模型判读"),
         "val":(500,150,"rules|状态机规则检查"),"gate":(660,150,"interrupt|顾问复核"),"out":(820,150,"体检单|修复清单"),
         "local":(320,40,"fallback|本地 VL 模型"),"regen":(500,270,"只重判被退回页|P3")}
EDGES = [("in","parse","n t r"),("parse","gen","n t r"),("gen","val","n r"),("val","gate","n t r"),("gate","out","n t r"),
         ("gen","local","t"),("local","val","t"),("gate","regen","r"),("regen","val","r")]
def branch_svg(inline=False):
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 340" role="img" aria-label="正常执行/模型超时/人工退回 三分支总图" class="branch-svg" font-family="PingFang SC,Noto Sans SC,sans-serif">',
         f'<rect width="960" height="340" fill="{C["paper"]}"/>']
    for a, b, cls in EDGES:
        x1, y1, _ = NODES[a]; x2, y2, _ = NODES[b]
        o.append(f'<line class="e {cls}" data-a="{a}" data-b="{b}" x1="{x1+120 if x2>x1 else x1+60}" y1="{y1+20 if x2>x1 else (y1 if y2<y1 else y1+40)}" x2="{x2 if x2>x1 else x2+60}" y2="{y2+20 if x2>x1 else (y2+40 if y2<y1 else y2)}" stroke="{C["rule"]}" stroke-width="2.5"/>')
    for k, (x, y, t) in NODES.items():
        o.append(f'<g class="nd" data-n="{k}"><rect x="{x}" y="{y}" width="120" height="40" fill="#f5f8f5" stroke="{C["ink"]}"/>')
        for j, ln in enumerate((t.split("|") if "|" in t else wrap(t, 9))[:2]):
            o.append(f'<text x="{x+60}" y="{y+17+j*15}" text-anchor="middle" font-size="12" fill="{C["ink"]}">{E(ln)}</text>')
        o.append('</g>')
    o.append(f'<text x="20" y="325" font-size="12" fill="{C["muted"]}">绿＝正常执行 · 朱砂＝模型超时 · 墨绿虚线＝人工退回 ｜ 依据：Playwright/XState 实测 + LangGraph 机制（方向 06 已实测）</text></svg>')
    return "\n".join(o)
(ROOT/"diagrams"/"branch-flows.svg").write_text(branch_svg(), encoding="utf-8")

def score_chart():
    h = 26 * len(repos) + 30
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" role="img" aria-label="20 个项目加权得分" font-family="PingFang SC,Noto Sans SC,sans-serif">']
    cols = [C["green"], C["green2"], "#7f9a8c", "#c9b92e"]
    for i, r in enumerate(repos):
        y = 10 + i * 26
        o.append(f'<text x="250" y="{y+14}" text-anchor="end" font-size="12" fill="{C["ink"]}" font-family="IBM Plex Mono,ui-monospace,monospace">{r["rank"]:02d} {E(r["name"])}</text>')
        x = 260
        for v, col in zip([r["fit"], r["collab"], r["track"], r["maint"]], cols):
            w = v * 5.6
            o.append(f'<rect x="{x:.1f}" y="{y+2}" width="{w:.1f}" height="16" fill="{col}"/>'); x += w
        o.append(f'<text x="{x+8:.1f}" y="{y+15}" font-size="12" fill="{C["ink"]}" font-weight="700">{r["score"]}</text>')
        sc = C["red"] if r["status"]=="实测受限" else (C["green"] if r["status"]=="实测通过" else C["muted"])
        o.append(f'<text x="890" y="{y+15}" text-anchor="end" font-size="11" fill="{sc}">{E(r["status"])}</text>')
    y = 10 + len(repos) * 26
    for j, (lab, col) in enumerate(zip(["业务适配", "本地远程协同", "运行追踪恢复", "维护许可"], cols)):
        o.append(f'<rect x="{260+j*120}" y="{y+4}" width="10" height="10" fill="{col}"/><text x="{274+j*120}" y="{y+13}" font-size="11" fill="{C["muted"]}">{lab}</text>')
    o.append('</svg>')
    return "\n".join(o)

def render_blocks(blocks, md=False):
    out = []
    for b in blocks:
        t = b[0]
        if t == "h3": out.append(f"### {b[1]}" if md else f"<h3>{E(b[1])}</h3>")
        elif t == "p": out.append(b[1] if md else f"<p>{E(b[1])}</p>")
        elif t == "note": out.append(f"> {b[1]}" if md else f'<p class="note">{E(b[1])}</p>')
        elif t in ("ul", "ol"):
            if md: out.append("\n".join((f"{i+1}. " if t == "ol" else "- ") + x for i, x in enumerate(b[1])))
            else: out.append(f"<{t}>" + "".join(f"<li>{E(x)}</li>" for x in b[1]) + f"</{t}>")
        elif t == "table":
            hd, rows = b[1], b[2]
            if md:
                out.append("| " + " | ".join(hd) + " |\n|" + "---|" * len(hd) + "\n" + "\n".join("| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows))
            else:
                out.append('<div class="tw"><table class="ledger"><thead><tr><th class="n">#</th>' + "".join(f"<th>{E(h)}</th>" for h in hd) + "</tr></thead><tbody>" +
                           "".join(f'<tr><td class="n">{i+1:02d}</td>' + "".join(f"<td>{E(str(c))}</td>" for c in r) + "</tr>" for i, r in enumerate(rows)) + "</tbody></table></div>")
        md and out.append("")
    return "\n".join(out)


PRESETS = {
 "signup": {"label": "AI 速成报名页（本站 demo）", "dsl": "@initial form\nform -SUBMIT-> loading\nform -OPEN_TERMS-> modal\nloading -RESOLVE-> done"},
 "login": {"label": "登录 + 找回密码", "dsl": "@initial login\n@final home\nlogin -SUBMIT-> authing\nauthing -OK-> home\nauthing -FAIL-> login_error\nlogin_error -RETRY-> login\nlogin -FORGOT-> reset_sheet\nreset_sheet -SEND-> sending\nsending -OK-> reset_sent"},
 "game": {"label": "小游戏结算", "dsl": "@initial playing\n@final menu\nplaying -WIN-> settle_loading\nplaying -PAUSE-> pause_modal\npause_modal -RESUME-> playing\npause_modal -QUIT-> menu\nsettle_loading -OK-> result\nsettle_loading -TIMEOUT-> settle_error\nresult -AGAIN-> playing\nresult -HOME-> menu"},
 "list": {"label": "SaaS 列表页", "dsl": "@initial list_loading\nlist_loading -OK-> list\nlist_loading -EMPTY-> empty\nlist -OPEN-> detail_drawer\ndetail_drawer -CLOSE-> list\nlist -DELETE-> confirm_dialog\nconfirm_dialog -CONFIRM-> deleting\ndeleting -OK-> list"}
}
(ROOT/"data.js").write_text("window.D7=" + json.dumps(dict(presets=PRESETS), ensure_ascii=False) + ";", encoding="utf-8")
for key, fn in [("hero", "hero-diagnosis.jpg"), ("desk", "walkthrough-desk-sm.jpg"), ("cards", "state-cards-sm.jpg")]:
    b = base64.b64encode((ROOT/"assets"/fn).read_bytes()).decode()
    (ROOT/f"assets-data-{key}.js").write_text("window.IMG=window.IMG||{};window.IMG['" + key + "']='data:image/jpeg;base64," + b + "';", encoding="utf-8")

UNIFIED = dict(
  task="输入：一个用 AI 快速做出的 Web 应用和它的核心流程页面清单。样题是本站 samples/demo-app，一个故意留了缺陷的报名页。处理：本地 Playwright 负责采集和注入异常，远程视觉模型写初判，本地模型兜底，规则检查和顾问复核分开进行。输出：现状状态机、分级问题清单、修复后状态机。",
  deliver=["现状状态机与修复后状态机（XState JSON / Mermaid）","分级问题清单（P0/P1/P2，含复现步骤与截图）","可访问性结果（axe 规则 ID）","体检分数与修复清单（Markdown，可下载）"],
  passc=["脚本必须检出 demo 的 4 个已知缺陷：加载无超时、接口错误无错误态、须知浮层关不掉、成功页无出口","状态机检查：修复后状态机中所有非终态出度 ≥1，问题数为 0","远程模型超时 → 切本地模型继续判读，流程不中断","顾问退回某页结论 → 只重判该页，其他页结论保持不变"])

rounds_path = ROOT/"iterations"/"rounds.json"
ROUNDS = json.loads(rounds_path.read_text(encoding="utf-8")) if rounds_path.exists() else []

VERIFY = [
 ("h3","这个网站的价值"),
 ("ul",["把方向 07 从「帮人看看交互」改写成「用状态机和异常注入出具有证据的体检单」，并给出 7 天验证方法。",
        "提供能直接跑的脚本（XState 图检查、Playwright 异常注入 + axe）和一个在线体检工具，可以当作服务页的样例。",
        "为 HMI 作品集提供「状态机 + 异常流闭合」的完整案例方法。"]),
 ("h3","有效性怎么验证"),
 ("table",["要验证什么","指标","数据从哪里来","当前状态"],[
  ["规则能否检出已知缺陷","demo 的 4 个已知缺陷全部检出","trials/t2_out.json","已实测"],
  ["状态机检查是否正确","现状机 6 个问题，修复机 0 个","trials/t1_out.json","已实测"],
  ["脚本与人工是否一致","10 个真实产品上，P0 检出的重合率","本人走查 + 脚本对照","未开始"],
  ["客户是否愿意付费","7 天询盘数 / 付费数","服务页后台（本人查看）","未发布"],
  ["报告是否看得懂、会去修","问题被采纳修复的比例、复检通过率","客户反馈与复检记录","未开始"],
  ["修复是否改善用户行为","「提交→成功」漏斗转化前后对比","客户授权的分析数据","未开始"]]),
 ("h3","必要性怎么判断"),
 ("ul",["现有证据是邻近外推：AI 编程与建站订单同比 +1732%（闲鱼平台口径）、网站定制店全店 10,797 / 1 年、小红书交互设计服务 399 元 / 41（第三方榜单累计）。都不能直接证明体检需求。",
        "止损线（建议值）：7 天询盘 <2，或询盘方都只要免费看看。",
        "成功线（建议值）：7 天询盘 ≥5 且付费 ≥1。以上都是建议值，不是已验证的市场数据。"]),
 ("h3","证据口径"),
 ("ul",["GitHub 数据取自 2026-12-17 04:00–04:05（上海时间）的查询，Stars 会变化。",
        "demo 应用是为演示自制的、故意留了缺陷的页面，不代表任何真实产品。",
        "页面中的照片是 AI 生成的示意图；本站没有视频。",
        "定价、工时、倍数都是建议值或推断，已在原处标注。"])
]

def H(s):
    return f'<header class="sh"><span class="no">{s["no"]}</span><div><h2>{E(s["title"])}</h2><p class="lead">{E(s["lead"])}</p></div></header>'
def stcls(s): return {"实测通过": "ok", "实测受限": "lim"}.get(s, "doc")

def page():
    sec = {s["id"]: s for s in S}
    gh = sec["github"]
    axe_rank = [r["rank"] for r in repos if r["name"].startswith("dequelabs")][0]
    rows = "".join(f'<tr class="{"hot" if r["rank"]<=3 else ""}"><td class="n">{r["rank"]:02d}</td><td><a href="#r{r["rank"]:02d}">{E(r["name"])}</a><br><span class="small">★{r["stars"]} · {E(r["lic"])}</span></td><td class="mono">{r["sha"]}<br><span class="small">{r["date"]}</span></td><td class="mono b">{r["score"]}</td><td><span class="st st-{stcls(r["status"])}">{E(r["status"])}</span></td><td>{E(r["mech"])}</td></tr>' for r in repos)
    cards = "".join(f'<article class="card" id="r{r["rank"]:02d}"><object data="diagrams/repo-{r["rank"]:02d}.svg" type="image/svg+xml" aria-label="{E(r["name"])} 结构图"></object><dl><dt>仓库</dt><dd><a href="https://github.com/{r["name"]}">github.com/{E(r["name"])}</a> · <a href="https://github.com/{r["name"]}/commit/{r["sha"]}">commit {r["sha"]}</a></dd><dt>核心机制</dt><dd>{E(r["mech"])}</dd><dt>可借用</dt><dd>{E(r["borrow"])}</dd><dt>位置与调度</dt><dd>{E(r["where"])}</dd><dt>证据</dt><dd>{E(r["ev"])}</dd><dt>试跑指令</dt><dd><code>{E(r["cmd"])}</code></dd></dl></article>' for r in repos)
    gh_html = H(gh) + f'''
<div class="unified"><h3>统一样题</h3><p>{E(UNIFIED["task"])}</p>
<div class="two"><div><h4>交付物</h4><ul>{"".join(f"<li>{E(x)}</li>" for x in UNIFIED["deliver"])}</ul></div>
<div><h4>通过标准</h4><ol>{"".join(f"<li>{E(x)}</li>" for x in UNIFIED["passc"])}</ol></div></div>
<p class="small">查询词：xstate statecharts、model-based testing、playwright、accessibility testing、AI browser agent、visual regression、session replay、screen parsing 等，再用 repo: 精确核验。候选 24 个，排除 ollama、litellm（通用模型层，与体检链路关系弱）、openreplay（与 rrweb/PostHog 重叠）、reg-suit（与 BackstopJS 重叠，最近提交 2026-03-16）。评分：业务适配 40 + 本地与远程协同 30 + 运行追踪与恢复 20 + 维护与许可 10，Stars 只在同分时参考。实纳 20 个。</p></div>
<h3>加权得分</h3><div class="chart">{score_chart()}</div>
<h3>排名总表</h3>
<div class="tw"><table class="ledger dense"><thead><tr><th class="n">#</th><th>项目</th><th>commit</th><th>得分</th><th>状态</th><th>核心机制</th></tr></thead><tbody>{rows}</tbody></table></div>
<h3>三分支总图</h3>
<div class="branch" id="branch"><div class="tabs" role="tablist">
<button class="on" data-b="n" role="tab">正常执行</button><button data-b="t" role="tab">模型超时</button><button data-b="r" role="tab">人工退回</button>
<button class="step" id="stepBtn">逐步播放 ▸</button></div>
<div class="svgwrap">{branch_svg(True)}</div>
<p id="branchNote" class="note"></p></div>
<h3>Top 3 试跑结果</h3>
<div class="tw"><table class="ledger"><thead><tr><th class="n">#</th><th>项目</th><th>做了什么</th><th>结果</th></tr></thead><tbody>
<tr><td class="n">01</td><td>midscene（@midscene/web 1.20.1）</td><td>确认 npm 包版本；准备了 aiAssert 写法</td><td><span class="st st-lim">实测受限</span> 需要视觉模型 Key 或本地 VL 服务，本机没有，未运行；复现命令见卡片 #01</td></tr>
<tr><td class="n">02</td><td>playwright-core 1.66.0 + 本机 Chrome</td><td>route 注入挂起与 500，走正常/超时/错误/浮层 4 个分支并截图</td><td><span class="st st-ok">实测通过</span> 8.99 s；检出 P0 加载无超时、P0 接口 500 停在加载态、P1 浮层 Esc/遮罩都关不掉、P1 成功页 0 个出口</td></tr>
<tr><td class="n">03</td><td>xstate 5.33.5 + @xstate/graph 3.0.4</td><td>建现状机与修复机，跑 getShortestPaths / getSimplePaths 与出度规则</td><td><span class="st st-ok">实测通过</span> 现状机 4 状态 → 6 个问题；修复机 7 状态 → 0 个问题</td></tr>
<tr><td class="n">+</td><td>axe-core 4.14.1（#{axe_rank:02d}）</td><td>在 demo 页注入 axe.run</td><td><span class="st st-ok">实测通过</span> color-contrast（serious）、landmark-one-main、region 3 项</td></tr>
</tbody></table></div>
<p class="note">最值得移植的一项机制：<b>XState 状态机 + 图遍历</b>。把被体检产品写成现状状态机，死路和缺出口就是图上「出度为 0 的非终态」，结果确定、可复现；修复后的状态机本身就是交给开发者（或 AI 编程工具）的修复规格。</p>
<h3>逐项图解与试跑指令</h3><div class="cards">{cards}</div>
'''
    risks_html = H(dict(no="07", title="20 项风险：方向 07 × HMI 主线", lead="每一项给出在本方向上的具体做法和可检测信号。")) + '<div class="tw"><table class="ledger dense"><thead><tr><th class="n">#</th><th>风险</th><th>本方向做法</th><th>检测信号</th></tr></thead><tbody>' + "".join(f'<tr><td class="n">{i+1:02d}</td><td class="b">{E(a)}</td><td>{E(b)}</td><td>{E(c)}</td></tr>' for i, (a, b, c) in enumerate(RISKS)) + "</tbody></table></div>"
    models_html = H(dict(no="08", title="20 个思维模型核对", lead="逐项对照网站内容；原清单缺少交互评估专用的模型，补充 6 个。")) + '<div class="tw"><table class="ledger dense"><thead><tr><th class="n">#</th><th>模型</th><th>在方向 07 的落点</th><th>核对</th></tr></thead><tbody>' + "".join(f'<tr><td class="n">{i+1:02d}</td><td class="b">{E(a)}</td><td>{E(b)}</td><td class="mono">{E(c)}</td></tr>' for i, (a, b, c) in enumerate(MODELS)) + '</tbody></table></div><h3>补充模型</h3><div class="tw"><table class="ledger"><thead><tr><th class="n">+</th><th>模型</th><th>怎么用</th></tr></thead><tbody>' + "".join(f'<tr><td class="n">+{i+1}</td><td class="b">{E(a)}</td><td>{E(b)}</td></tr>' for i, (a, b) in enumerate(EXTRA)) + "</tbody></table></div>"
    rounds_html = H(dict(no="09", title="去 AI 味：5 轮迭代记录", lead="每轮写发现、改动和检查结果。检查由脚本或截图完成，原始记录见 iterations/ROUND_LOG.md。")) + '<ol class="rounds">' + "".join(f'<li><b>R{x["r"]} · {E(x["title"])}</b><p>发现：{E(x["found"])}</p><p>改动：{E(x["change"])}</p><p class="mono small">检查：{E(x["check"])} → {E(x["result"])}</p></li>' for x in ROUNDS) + "</ol>"
    tool_html = '''<header class="sh"><span class="no">05</span><div><h2>状态机体检台</h2><p class="lead">粘贴或选择一个流程的状态与转移（每行「状态 -事件-> 状态」），取消勾选某条转移可以看它缺失时的后果。右侧给出分数、问题和修复清单，可下载体检单。</p></div></header>
<div class="tool"><div class="tabs" id="presetTabs"></div>
<div class="tool-grid"><div><label class="lbl" for="dsl">状态与转移（@initial 起点，@final 终点）</label><textarea id="dsl" spellcheck="false" rows="9"></textarea>
<div class="lbl" style="margin-top:10px">转移清单（可勾选）</div><ul id="edges" class="edges"></ul></div>
<aside class="meter"><div class="lbl">体检分数</div><div class="big" id="score">--</div><div class="lbl" id="scoreTxt"></div>
<div id="dims" class="dims"></div>
<div class="svgwrap mini" id="graph"></div>
<div class="lbl" style="margin-top:12px">问题与修复清单</div><ol id="issues" class="issues"></ol>
<button id="dl" class="btn">下载体检单（Markdown）</button></aside></div></div>'''
    toc = "".join(f'<a href="#{a}">{b}</a>' for a, b in [("tool","05 体检台"),("brief","01 需求"),("salary","02 年薪"),("github","03 GitHub"),("principles","04 七问"),("scale","06 百倍"),("risks","07 风险"),("models","08 模型"),("rounds","09 迭代"),("verify","10 验证")])
    body = [f'''<section id="top" class="hero"><div class="hero-txt"><p class="kicker">SIDEBIZ · 07 · 交互状态体检</p>
<h1>功能能跑通，<br><mark>用户却卡在第三步。</mark></h1>
<p>AI 编程让产品一天就能做出来，但生成的代码通常只写了正常路径：加载不会超时、报错没有提示、弹窗关不掉、成功页没有下一步。这里研究的是：怎样用状态机和异常注入，给这类产品出一张<b>有证据的体检单</b>，再用 7 天验证有没有人买单。</p>
<ul class="facts"><li><b>4/4</b><span>demo 已知缺陷<br>被脚本检出</span></li><li><b>20</b><span>个 GitHub 项目<br>逐个核验 commit</span></li><li><b>8.99s</b><span>4 个分支<br>自动走查用时</span></li></ul>
<nav class="toc">{toc}</nav></div>
<figure class="hero-img"><img data-img="hero" alt="浅灰绿网格纸上的状态机草图，几个节点被荧光黄标出" width="1280" height="720"><figcaption>示意图（AI 生成）</figcaption></figure></section>''']
    body.append(f'<section id="tool">{tool_html}</section>')
    body.append(f'<section id="brief">{H(sec["brief"])}{render_blocks(sec["brief"]["blocks"])}<figure class="inline-img"><img data-img="desk" alt="走查桌面：笔记本上的报错弹窗，墙上贴着荧光黄圈注的截图" width="640" height="480"><figcaption>走查现场：截图排成流程，缺口用荧光笔圈出（示意图，AI 生成）</figcaption></figure></section>')
    body.append(f'<section id="salary">{H(sec["salary"])}{render_blocks(sec["salary"]["blocks"])}</section>')
    body.append(f'<section id="github">{gh_html}</section>')
    body.append(f'<section id="principles">{H(sec["principles"])}{render_blocks(sec["principles"]["blocks"])}<figure class="inline-img"><img data-img="cards" alt="网格桌面上用蓝线连起来的状态卡片，一处缺口贴着黄色便签" width="640" height="480"><figcaption>问题的单位是状态与转移：缺的那根线就是卡点（示意图，AI 生成）</figcaption></figure></section>')
    body.append(f'<section id="scale">{H(sec["scale"])}{render_blocks(sec["scale"]["blocks"])}</section>')
    body.append(f'<section id="risks">{risks_html}</section>')
    body.append(f'<section id="models">{models_html}</section>')
    body.append(f'<section id="rounds">{rounds_html}</section>')
    body.append(f'<section id="verify" class="verify">{H(dict(no="10", title="价值、有效性与数据验证", lead="本页是全站唯一的验证说明页。"))}{render_blocks(VERIFY)}<p class="small">长文：<a href="report.md">report.md</a> · 数据：<a href="samples/ranked-repos.json">ranked-repos.json</a> · 试跑输出：<a href="trials/t1_out.json">t1 XState</a> / <a href="trials/t2_out.json">t2 Playwright+axe</a> · demo：<a href="samples/demo-app/">demo-app</a> · 迭代：<a href="iterations/ROUND_LOG.md">ROUND_LOG.md</a></p></section>')
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>07 · 交互走查 + 状态机与异常流体检</title>
<meta name="description" content="给 AI 速成产品做状态机与异常流体检：在线体检台、20 个 GitHub 项目核验、XState/Playwright/axe 实测、7 天验证方案。">
<link rel="stylesheet" href="styles.css"></head><body>
{"".join(body)}
<footer><span>方向 07 · 2026-12-17 · 证据口径见 #verify</span><a href="#top">回到顶部 ↑</a></footer>
<script src="data.js"></script><script src="assets-data-hero.js"></script><script src="assets-data-desk.js"></script><script src="assets-data-cards.js"></script><script src="app.js"></script></body></html>'''
(ROOT/"index.html").write_text(page(), encoding="utf-8")

md = ["# 方向 07｜交互走查 + 状态机与异常流体验体检轻顾问 — 完整报告", "", "在线：https://wulinjun007.github.io/sidebiz-07-interaction-state-audit/", ""]
for s in S:
    md.append(f"## {s['no']} {s['title']}"); md.append(s["lead"]); md.append("")
    if s["id"] == "github":
        md.append("### 统一样题"); md.append(UNIFIED["task"]); md.append(""); md.append("**交付物**"); md += [f"- {x}" for x in UNIFIED["deliver"]]
        md.append(""); md.append("**通过标准**"); md += [f"{i+1}. {x}" for i, x in enumerate(UNIFIED["passc"])]
        md.append("\n候选 24 个，排除 ollama、litellm、openreplay、reg-suit。实纳 20 个。\n")
        md.append("| # | 项目 | commit | 日期 | ★ | 许可 | 适配/协同/追踪/维护 | 总分 | 状态 |\n|---|---|---|---|---|---|---|---|---|")
        md += [f"| {r['rank']} | [{r['name']}](https://github.com/{r['name']}) | {r['sha']} | {r['date']} | {r['stars']} | {r['lic']} | {r['fit']}/{r['collab']}/{r['track']}/{r['maint']} | {r['score']} | {r['status']} |" for r in repos]
        md.append("\n### Top 3 试跑\n- midscene：实测受限（缺视觉模型 Key / 本地 VL 服务）\n- playwright：实测通过（trials/t2_out.json，4 分支 8.99 s，P0×2 P1×2）\n- xstate：实测通过（trials/t1_out.json，现状机 6 问题，修复机 0）\n- 附：axe-core 实测通过（3 项违规）\n")
        for r in repos:
            md += ["", f"#### #{r['rank']:02d} {r['name']}", f"- 核心机制：{r['mech']}", f"- 可借用：{r['borrow']}", f"- 位置与调度：{r['where']}", f"- 证据：{r['ev']}", f"- 图：diagrams/repo-{r['rank']:02d}.svg", f"- 试跑：{BT}{r['cmd']}{BT}"]
        md.append("\n最值得移植：XState 状态机 + 图遍历（死路＝出度为 0 的非终态；修复机即修复规格）。三分支总图：diagrams/branch-flows.svg。\n")
    else:
        md.append(render_blocks(s["blocks"], md=True)); md.append("")
    if s["id"] == "principles":
        md.append("## 05 网站与体检台"); md.append("在线状态机体检台：4 个预设流程、粘贴「状态 -事件-> 状态」、勾选转移、自动检出死路/无出口/缺超时/缺错误态/缺返回/不可达，输出分数、修复清单并可下载 Markdown 体检单。视觉：浅灰绿检验纸 + 深石板蓝 + 荧光黄标记 + 细网格。部署：gh-pages 分支，无自定义 Actions。\n")
md.append("## 07 20 项风险\n\n| # | 风险 | 做法 | 检测信号 |\n|---|---|---|---|"); md += [f"| {i+1} | {a} | {b} | {c} |" for i, (a, b, c) in enumerate(RISKS)]
md.append("\n## 08 思维模型\n\n| # | 模型 | 落点 | 核对 |\n|---|---|---|---|"); md += [f"| {i+1} | {a} | {b} | {c} |" for i, (a, b, c) in enumerate(MODELS)]
md.append("\n补充："); md += [f"- {a}：{b}" for a, b in EXTRA]
md.append("\n## 09 五轮迭代"); md += [f"- R{x['r']} {x['title']}：{x['change']}（检查：{x['check']} → {x['result']}）" for x in ROUNDS]
md.append("\n## 10 价值、有效性与数据验证\n"); md.append(render_blocks(VERIFY, md=True))
(ROOT/"report.md").write_text("\n".join(md), encoding="utf-8")
print("built", len(repos), (ROOT/"index.html").stat().st_size, (ROOT/"report.md").stat().st_size)
