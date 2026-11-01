# -*- coding: utf-8 -*-
"""우아장례 정적 사이트 생성기 → _site/.  사용: python scripts/build_site.py"""
import sys, json, re, shutil, time, collections
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *

DATA = json.loads((ROOT / "data" / "funerals.json").read_text(encoding="utf-8"))
ASOF = "2026년 4월"

def table(heads, rows, num=()):
    th = "".join('<th%s>%s</th>' % (' class="num"' if i in num else "", h) for i, h in enumerate(heads))
    body = "".join("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="num"' if i in num else "", v) for i, v in enumerate(r)) for r in rows)
    return '<div class="tbl-wrap"><table class="tbl"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, body)

def chips(items): return '<div class="chips">%s</div>' % "".join('<a class="chip" href="%s">%s</a>' % (u, esc(t)) for t, u in items)
def sl(s): return re.sub(r"[^0-9A-Za-z가-힣]+", "-", s).strip("-") or "x"
def yn(b): return "있음" if b else "없음"

SHORT = {"서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천", "광주광역시": "광주", "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기", "강원특별자치도": "강원", "충청북도": "충북", "충청남도": "충남",
         "전북특별자치도": "전북", "전라남도": "전남", "경상북도": "경북", "경상남도": "경남", "제주특별자치도": "제주"}
for d in DATA:
    d["slug"] = sl(d["name"]); d["short"] = SHORT.get(d["sido"], d["sido"])
    d["path"] = "/funeral/%s/%s/%s/" % (d["sido"], d["sg"], d["slug"])
SIDOS = [s for s in SHORT if any(d["sido"] == s for d in DATA)]
BY_SG = collections.defaultdict(list)
BY_SIDO = collections.defaultdict(list)
for d in DATA: BY_SG[(d["sido"], d["sg"])].append(d); BY_SIDO[d["sido"]].append(d)
KIND = {"병원": ("병원 장례식장", "종합병원·대학병원·요양병원 등 병원 내에 있는 장례식장입니다. 병원에서 임종했을 때 바로 안치하기 편리합니다."), "전문": ("전문 장례식장", "병원과 별도로 운영되는 장례 전문 시설입니다. 빈소와 부대시설을 갖춘 곳이 많습니다."), "기타": ("기타 장례식장", "병원·전문 장례식장이 아닌 시설입니다.")}

LEGAL = "시설 현황은 보건복지부 공공데이터(%s 기준)를 정리한 것으로 실제와 다를 수 있습니다. 이용 전 장례식장에 전화로 빈소 현황과 이용 조건을 확인하세요." % ASOF

def feat_list(d):
    out = []
    if d["food"]: out.append("식당")
    if d["shop"]: out.append("매점")
    if d["wait"]: out.append("유족 대기실")
    if d["acc"]: out.append("장애인 편의시설")
    if d["lot"]: out.append("주차장")
    return out

def size_label(d):
    return "대형" if d["rooms"] >= 10 else ("중형" if d["rooms"] >= 5 else "소형")

def rows_for(lst):
    return [['<a href="%s">%s</a>' % (d["path"], esc(d["name"])), esc(d["sg"]), "%d개" % d["rooms"], "%d구" % d["morgue"], "%d대" % d["park"], "공설" if d["pub"] else "사설", KIND[d["kind"]][0].replace(" 장례식장", "")] for d in lst]
H = ["장례식장", "시군구", "빈소", "안치", "주차", "구분", "종류"]

# ───────────────────────── 장례식장 ─────────────────────────
# 다른 우아 사이트 연결: 상속세 계산(우아세금)·상속·사망 후 관할기관(우아민원)
XL_FUN = [("🧾 상속세 계산(상속재산별)", "https://wooatax.wooahouse.com/inheritance/"), ("🏢 사망 후 신고·변경 관할기관", "https://wooaminwon.wooahouse.com/")]


def page_place(d):
    sgl = [x for x in BY_SG[(d["sido"], d["sg"])] if x is not d]
    rank_sg = sorted(BY_SG[(d["sido"], d["sg"])], key=lambda x: (-x["rooms"], x["name"])).index(d) + 1
    rank_sido = sorted(BY_SIDO[d["sido"]], key=lambda x: (-x["rooms"], x["name"])).index(d) + 1
    fl = feat_list(d)
    lead = (f"<p class=\"lead\"><b>{esc(d['name'])}</b>은(는) {esc(d['sido'])} {esc(d['sg'])}에 있는 {'공설' if d['pub'] else '사설'} <b>{KIND[d['kind']][0]}</b>입니다. 빈소 <b>{d['rooms']}개</b>, 안치 가능 <b>{d['morgue']}구</b>, 주차 {d['park']}대 규모로 "
            f"{esc(d['sg'])}의 장례식장 {len(BY_SG[(d['sido'], d['sg'])])}곳 중 빈소 수 기준 {rank_sg}위입니다. 전화는 <b>{esc(d['tel'])}</b>입니다.</p>")
    rows = [["장례식장", esc(d["name"])], ["주소", esc(d["addr"])], ["전화", '<a href="tel:%s">%s</a>' % (re.sub(r"[^0-9]", "", d["tel"]), esc(d["tel"]))]]
    if d["fax"]: rows.append(["팩스", esc(d["fax"])])
    if d["home"]: rows.append(["홈페이지", '<a href="%s" rel="nofollow noopener" target="_blank">%s</a>' % (esc(d["home"] if d["home"].startswith("http") else "http://" + d["home"]), esc(d["home"]))])
    rows += [["종류", KIND[d["kind"]][0] + (" · 공설" if d["pub"] else " · 사설")], ["빈소 수", "%d개 (%s)" % (d["rooms"], size_label(d))], ["안치 가능", "%d구" % d["morgue"]], ["주차 가능", "%d대" % d["park"]],
             ["식당", yn(d["food"])], ["매점", yn(d["shop"])], ["유족 대기실", yn(d["wait"])], ["장애인 편의시설", yn(d["acc"])]]
    t1 = table(["항목", "내용"], rows)
    near = sorted(sgl, key=lambda x: -x["rooms"])[:8]
    nb = ('<h2 class="group-title">📍 %s의 다른 장례식장</h2>' % esc(d["sg"]) + table(H, rows_for(near))) if near else ""
    body = f"""
<div class="page-head"><h1>{esc(d['name'])} — {esc(d['sg'])} 장례식장 빈소 {d['rooms']}개·주차 {d['park']}대</h1><p>{esc(d['sido'])} {esc(d['sg'])} · {KIND[d['kind']][0]}</p></div>
{lead}
{ad()}
<h2 class="group-title">📋 시설 정보</h2>
{t1}
<h2 class="group-title">📊 규모 비교</h2>
<ul class="lead" style="margin-left:20px"><li>{esc(d['sg'])} 장례식장 {len(BY_SG[(d['sido'], d['sg'])])}곳 중 빈소 수 {rank_sg}위, {esc(d['sido'])} {len(BY_SIDO[d['sido']])}곳 중 {rank_sido}위입니다.</li><li>이 장례식장의 빈소 수는 전국 장례식장 중앙값(4개)보다 {'많은' if d['rooms'] > 4 else ('같은' if d['rooms'] == 4 else '적은')} 규모({size_label(d)})입니다.</li>{('<li>' + ', '.join(fl) + '을(를) 갖추고 있습니다.</li>') if fl else ''}</ul>
{nb}
<p class="note">{LEGAL}</p>
{chips([(d["sg"] + " 장례식장", "/region/%s/%s/" % (d["sido"], d["sg"])), (d["short"] + " 장례식장", "/region/%s/" % d["sido"]), ("장례 절차 안내", "/guide/process/"), ("장례식장 순위", "/rank/")] + XL_FUN)}
"""
    faq = [(f"{d['name']} 전화번호는?", d["tel"]), (f"{d['name']}의 빈소는 몇 개인가요?", f"{d['rooms']}개이며 안치 가능 인원은 {d['morgue']}구입니다."), (f"{d['name']}에 주차할 수 있나요?", f"주차 가능 대수는 {d['park']}대입니다.")]
    write(d["path"], layout(d["path"], f"{d['name']} — {d['sg']} 장례식장 전화·빈소 {d['rooms']}개·주차 {d['park']}대", f"{d['name']}({d['sido']} {d['sg']}) 전화 {d['tel']}, 빈소 {d['rooms']}개, 안치 {d['morgue']}구, 주차 {d['park']}대. 식당·매점·대기실 등 시설 정보.", body, faq,
          [("홈", "/"), ("지역별", "/region/"), (d["sido"], "/region/%s/" % d["sido"]), (d["sg"], "/region/%s/%s/" % (d["sido"], d["sg"])), (d["name"], d["path"])]), "0.5")

# ───────────────────────── 지역 ─────────────────────────
def page_sg(sido, sg):
    lst = sorted(BY_SG[(sido, sg)], key=lambda x: (-x["rooms"], x["name"]))
    tot = sum(d["rooms"] for d in lst)
    path = "/region/%s/%s/" % (sido, sg)
    body = f"""
<div class="page-head"><h1>{esc(sido)} {esc(sg)} 장례식장 {len(lst)}곳 — 전화·빈소·주차</h1><p>빈소 수 순 · {ASOF} 기준</p></div>
<p class="lead"><b>{esc(sido)} {esc(sg)}</b>에는 장례식장 {len(lst)}곳이 있고 빈소는 모두 {tot}개입니다. 가장 큰 곳은 <b>{esc(lst[0]['name'])}</b>(빈소 {lst[0]['rooms']}개)입니다. 장례식장 이름을 누르면 전화번호와 시설 정보를 볼 수 있습니다.</p>
{ad()}
{table(H, rows_for(lst))}
<p class="note">{LEGAL}</p>
{chips([(SHORT[sido] + " 전체", "/region/%s/" % sido), ("장례식장 순위", "/rank/"), ("장례 절차 안내", "/guide/process/")])}
"""
    faq = [(f"{sg}에는 장례식장이 몇 곳 있나요?", f"공공데이터 기준 {len(lst)}곳이 등록되어 있습니다."), (f"{sg}에서 가장 큰 장례식장은?", f"{lst[0]['name']}으로 빈소 {lst[0]['rooms']}개, 안치 {lst[0]['morgue']}구입니다.")]
    write(path, layout(path, f"{sido} {sg} 장례식장 {len(lst)}곳 — 전화번호·빈소·주차 비교", f"{sido} {sg} 장례식장 {len(lst)}곳 목록. 가장 큰 곳은 {lst[0]['name']}(빈소 {lst[0]['rooms']}개). 전화번호와 시설 정보.", body, faq, [("홈", "/"), ("지역별", "/region/"), (sido, "/region/%s/" % sido), (sg, path)]), "0.7")

def page_sido(sido):
    lst = BY_SIDO[sido]; sgs = collections.Counter(d["sg"] for d in lst)
    top = sorted(lst, key=lambda x: (-x["rooms"], x["name"]))[:10]
    path = "/region/%s/" % sido
    body = f"""
<div class="page-head"><h1>{esc(sido)} 장례식장 {len(lst)}곳 — 시군구별 목록</h1><p>{ASOF} 기준 · 빈소 {sum(d['rooms'] for d in lst)}개</p></div>
<p class="lead"><b>{esc(sido)}</b>에는 장례식장 {len(lst)}곳이 등록되어 있고 빈소는 모두 {sum(d['rooms'] for d in lst)}개입니다. 시군구를 눌러 지역별 장례식장을 확인하세요. 규모가 가장 큰 곳은 {esc(top[0]['name'])}(빈소 {top[0]['rooms']}개)입니다.</p>
{ad()}
<h2 class="group-title">📍 시군구별</h2>
{chips([("%s %d곳" % (sg, c), "/region/%s/%s/" % (sido, sg)) for sg, c in sorted(sgs.items())])}
<h2 class="group-title">🏆 빈소가 많은 장례식장 TOP 10</h2>
{table(H, rows_for(top))}
<p class="note">{LEGAL}</p>
{chips([("전국 장례식장 순위", "/rank/"), ("지역별", "/region/")])}
"""
    faq = [(f"{sido}에는 장례식장이 몇 곳 있나요?", f"공공데이터 기준 {len(lst)}곳입니다."), (f"{sido}에서 가장 큰 장례식장은?", f"{top[0]['name']}({top[0]['sg']})으로 빈소 {top[0]['rooms']}개입니다.")]
    write(path, layout(path, f"{sido} 장례식장 {len(lst)}곳 — 시군구별 전화번호·빈소 목록", f"{sido} 장례식장 {len(lst)}곳을 시군구별로 정리. 빈소가 가장 많은 곳은 {top[0]['name']}.", body, faq, [("홈", "/"), ("지역별", "/region/"), (sido, path)]), "0.8")

def hub_region():
    rows = [['<a href="/region/%s/">%s</a>' % (s, s), len(BY_SIDO[s]), sum(d["rooms"] for d in BY_SIDO[s])] for s in SIDOS]
    body = f"""
<div class="page-head"><h1>지역별 장례식장 — 전국 {len(DATA):,}곳 시도·시군구 목록</h1><p>{ASOF} 기준 보건복지부 공공데이터</p></div>
<p class="lead">전국 장례식장 {len(DATA):,}곳을 시도·시군구별로 정리했습니다. 지역을 누르면 장례식장 이름, 전화번호, 빈소 수, 주차 가능 대수를 한눈에 볼 수 있습니다.</p>
{ad()}
{table(['시도', '장례식장', '빈소 합계'], rows, (1, 2))}
<p class="note">{LEGAL}</p>
{chips([("장례식장 순위", "/rank/"), ("운영 종류", "/type/"), ("장례 절차", "/guide/")])}
"""
    faq = [("전국에 장례식장은 몇 곳 있나요?", f"공공데이터 기준 {len(DATA):,}곳이 등록되어 있습니다."), ("장례식장이 가장 많은 지역은?", f"{max(SIDOS, key=lambda s: len(BY_SIDO[s]))}입니다.")]
    write("/region/", layout("/region/", "지역별 장례식장 — 전국 시도·시군구 전화번호 목록", f"전국 장례식장 {len(DATA):,}곳을 시도·시군구별로 정리. 전화번호·빈소·안치·주차 정보.", body, faq, [("홈", "/"), ("지역별", "/region/")], coupang=True), "0.9")

# ───────────────────────── 순위·종류 ─────────────────────────
def page_rank(sido=None):
    lst = sorted(BY_SIDO[sido] if sido else DATA, key=lambda x: (-x["rooms"], -x["morgue"], x["name"]))[:(30 if sido else 100)]
    name = sido or "전국"; path = "/rank/%s/" % sido if sido else "/rank/"
    body = f"""
<div class="page-head"><h1>{name} 큰 장례식장 순위 TOP {len(lst)} — 빈소 많은 순</h1><p>빈소 수·안치 규모 기준 · {ASOF}</p></div>
<p class="lead">{name}에서 빈소가 많은 장례식장 {len(lst)}곳입니다. 1위는 <b>{esc(lst[0]['name'])}</b>({esc(lst[0]['sg'])})으로 빈소 {lst[0]['rooms']}개, 안치 {lst[0]['morgue']}구입니다. 빈소 수가 많을수록 동시에 여러 상주가 이용할 수 있고 빈소 대기가 적은 편입니다.</p>
{ad()}
{table(['순위'] + H, [[i + 1] + r for i, r in enumerate(rows_for(lst))], (0,))}
<p class="note">{LEGAL} 규모가 크다고 비용이나 서비스가 좋은 것은 아니며 비용은 장례식장마다 다릅니다.</p>
{chips([("지역별", "/region/"), ("장례 절차", "/guide/process/")] + ([("전국 순위", "/rank/")] if sido else []))}
"""
    faq = [(f"{name}에서 가장 큰 장례식장은?", f"{lst[0]['name']}({lst[0]['sg']})으로 빈소 {lst[0]['rooms']}개입니다."), ("빈소 수가 많으면 좋은가요?", "동시 이용 가능한 빈소가 많아 대기가 적을 수 있지만 서비스와 비용은 별개이므로 직접 확인하세요.")]
    write(path, layout(path, f"{name} 큰 장례식장 순위 TOP {len(lst)} — 빈소 많은 곳", f"{name} 장례식장 빈소 수 순위. 1위 {lst[0]['name']}(빈소 {lst[0]['rooms']}개). 안치·주차 규모 비교.", body, faq, [("홈", "/"), ("순위", "/rank/")] + ([(sido, path)] if sido else [])), "0.8" if not sido else "0.6")

def page_kind(k):
    lst = sorted([d for d in DATA if d["kind"] == k], key=lambda x: (-x["rooms"], x["name"]))
    nm, desc = KIND[k]; path = "/type/%s/" % k
    body = f"""
<div class="page-head"><h1>{nm} {len(lst)}곳 — 빈소 많은 순</h1><p>{desc}</p></div>
<p class="lead">{desc} 공공데이터에는 {nm}이 {len(lst)}곳 등록되어 있으며 빈소가 가장 많은 곳은 {esc(lst[0]['name'])}({esc(lst[0]['sido'])} {esc(lst[0]['sg'])})입니다.</p>
{ad()}
{table(['장례식장', '지역', '빈소', '안치', '주차', '구분'], [['<a href="%s">%s</a>' % (d["path"], esc(d["name"])), esc(d["short"] + " " + d["sg"]), "%d개" % d["rooms"], "%d구" % d["morgue"], "%d대" % d["park"], "공설" if d["pub"] else "사설"] for d in lst[:300]], (2, 3, 4))}
<p class="note">{LEGAL} {('상위 300곳만 표시했습니다. ' if len(lst) > 300 else '')}지역별 목록에서 전체를 볼 수 있습니다.</p>
{chips([("지역별", "/region/"), ("장례식장 순위", "/rank/")])}
"""
    faq = [(f"{nm}이란?", desc), (f"{nm}은 몇 곳인가요?", f"공공데이터 기준 {len(lst)}곳입니다.")]
    write(path, layout(path, f"{nm} {len(lst)}곳 — 전국 {nm} 목록(빈소 많은 순)", f"전국 {nm} {len(lst)}곳 목록. {desc}", body, faq, [("홈", "/"), ("운영 종류", "/type/"), (nm, path)]), "0.7")

def page_pub():
    lst = sorted([d for d in DATA if d["pub"]], key=lambda x: (x["sido"], x["sg"], x["name"]))
    body = f"""
<div class="page-head"><h1>공설 장례식장 {len(lst)}곳 — 전국 목록</h1><p>지방자치단체 등이 운영하는 공설 장례식장</p></div>
<p class="lead">공설 장례식장은 지방자치단체나 공공기관이 설치·운영하는 장례식장으로 사설보다 이용료가 낮은 경우가 많습니다. 이용 대상과 요금은 시설마다 다르니 전화로 먼저 확인하세요. 공공데이터에 공설로 등록된 곳은 {len(lst)}곳입니다.</p>
{ad()}
{table(['장례식장', '지역', '빈소', '안치', '주차'], [['<a href="%s">%s</a>' % (d["path"], esc(d["name"])), esc(d["short"] + " " + d["sg"]), "%d개" % d["rooms"], "%d구" % d["morgue"], "%d대" % d["park"]] for d in lst], (2, 3, 4))}
<p class="note">{LEGAL}</p>
{chips([("지역별", "/region/"), ("장례 절차", "/guide/process/")])}
"""
    write("/type/공설/", layout("/type/공설/", f"공설 장례식장 {len(lst)}곳 — 전국 목록·전화번호", f"전국 공설 장례식장 {len(lst)}곳 목록. 지역·빈소·안치 규모와 전화번호.", body, [("공설 장례식장이란?", "지방자치단체 등 공공이 운영하는 장례식장으로 요금이 상대적으로 낮은 편입니다.")], [("홈", "/"), ("운영 종류", "/type/"), ("공설", "/type/공설/")]), "0.7")

def hub_type():
    rows = [['<a href="/type/%s/">%s</a>' % (k, KIND[k][0]), len([d for d in DATA if d["kind"] == k]), KIND[k][1]] for k in ("병원", "전문") ]
    rows.append(['<a href="/type/공설/">공설 장례식장</a>', len([d for d in DATA if d["pub"]]), "지방자치단체 등 공공이 운영하는 장례식장입니다."])
    body = f"""
<div class="page-head"><h1>장례식장 종류 — 병원·전문·공설</h1><p>운영 형태별 목록</p></div>
<p class="lead">장례식장은 병원 안에 있는 병원 장례식장, 장례 전문 시설인 전문 장례식장, 공공이 운영하는 공설 장례식장으로 나눌 수 있습니다. 종류를 눌러 전국 목록을 확인하세요.</p>
{ad()}
{table(['종류', '곳 수', '설명'], rows, (1,))}
<p class="note">{LEGAL}</p>
{chips([("지역별", "/region/"), ("장례식장 순위", "/rank/")])}
"""
    write("/type/", layout("/type/", "장례식장 종류 — 병원·전문·공설 장례식장 목록", "병원 장례식장, 전문 장례식장, 공설 장례식장 전국 목록과 차이.", body, [("병원 장례식장과 전문 장례식장 차이는?", "병원 장례식장은 병원 부속 시설이고 전문 장례식장은 장례만 전문으로 운영하는 별도 시설입니다.")], [("홈", "/"), ("운영 종류", "/type/")], coupang=True), "0.8")

# ───────────────────────── 안내 ─────────────────────────
GUIDE_NOTE = "이 안내는 일반적인 절차를 정리한 것으로 종교·지역·가정마다 다를 수 있습니다. 구체적인 절차와 비용은 장례식장·장례지도사와 상담해 확인하세요."
def page_guide_process():
    steps = [("임종·사망 확인", "의사의 사망진단서(병원) 또는 시체검안서(병원 밖)를 받습니다. 사망진단서는 장례·사망신고·화장 신청 등에 여러 부 필요합니다."), ("장례식장 정하기·안치", "고인을 모실 장례식장을 정하고 안치합니다. 병원에서 임종했다면 병원 장례식장이 가장 빠르지만 다른 장례식장으로 옮길 수도 있습니다."),
             ("빈소 차리기·부고", "빈소를 정하고 영정사진과 상주를 정하며 가까운 분들께 부고를 알립니다."), ("입관(염습)", "고인을 염습하고 수의를 입혀 입관합니다. 보통 장례 둘째 날 진행합니다."), ("발인", "빈소에서 장지(화장장·묘지)로 떠나는 의식입니다. 보통 장례 3일째 아침에 합니다."),
             ("화장·장지", "화장 시설은 사전 예약이 필요하며 e하늘 장사정보시스템에서 예약 현황을 확인할 수 있습니다."), ("사망신고·후속 절차", "사망 후 1개월 이내 사망신고를 하고 행정복지센터에서 사망 후 행정 서비스(안심상속 원스톱 서비스 등)를 신청할 수 있습니다.")]
    body = f"""
<div class="page-head"><h1>장례 절차 안내 — 임종부터 발인·사망신고까지</h1><p>3일장 기준 일반 절차</p></div>
<p class="lead">갑작스러운 상을 당했을 때 순서를 알면 당황하지 않고 대응할 수 있습니다. 일반적인 3일장 기준으로 장례 절차를 정리했습니다. 장례식장을 정한 뒤에는 장례지도사와 상담하며 진행하는 것이 일반적입니다.</p>
{ad()}
{''.join('<h2 class="group-title">%d. %s</h2><p class="lead">%s</p>' % (i + 1, t, d) for i, (t, d) in enumerate(steps))}
<p class="note">{GUIDE_NOTE}</p>
{chips([("장례식장 찾기", "/region/"), ("조문 예절", "/guide/etiquette/"), ("큰 장례식장 순위", "/rank/")] + XL_FUN)}
"""
    faq = [("3일장은 어떻게 진행되나요?", "첫째 날 안치와 빈소 마련·부고, 둘째 날 입관, 셋째 날 발인과 화장·장지 순으로 진행하는 것이 일반적입니다."), ("사망신고는 언제까지 하나요?", "사망 사실을 안 날부터 1개월 이내에 신고해야 합니다."), ("화장은 예약해야 하나요?", "네. 화장 시설은 사전 예약이 필요하며 지역별 화장장 예약 현황을 e하늘 장사정보시스템에서 확인할 수 있습니다.")]
    write("/guide/process/", layout("/guide/process/", "장례 절차 안내 — 임종부터 발인·화장·사망신고까지 3일장 순서", "장례 절차를 임종·안치·빈소·입관·발인·화장·사망신고 순서로 정리. 3일장 기준 일반 안내.", body, faq, [("홈", "/"), ("장례 안내", "/guide/"), ("장례 절차", "/guide/process/")]), "0.8")

def page_guide_etiquette():
    body = f"""
<div class="page-head"><h1>조문 예절 — 장례식장에서 지켜야 할 매너</h1><p>복장·인사·조의금 일반 예절</p></div>
<p class="lead">문상은 고인을 추모하고 유가족을 위로하는 자리입니다. 일반적으로 알려진 조문 예절을 정리했습니다.</p>
{ad()}
<h2 class="group-title">복장</h2><p class="lead">검정 또는 어두운 색 정장이 기본입니다. 화려한 장신구와 짙은 화장은 피하고 단정한 차림으로 갑니다.</p>
<h2 class="group-title">조문 순서</h2><p class="lead">빈소에 들어가 영정 앞에서 분향(또는 헌화)한 뒤 묵념하거나 절을 합니다. 이어 상주와 맞절하거나 목례하며 짧게 위로의 말을 전합니다.</p>
<h2 class="group-title">위로의 말</h2><p class="lead">길고 자세한 말은 삼가고 “상심이 크시겠습니다”, “삼가 고인의 명복을 빕니다”처럼 짧게 전합니다. 사망 원인을 묻지 않는 것이 예의입니다.</p>
<h2 class="group-title">조의금</h2><p class="lead">흰 봉투에 ‘부의(賻儀)’ 또는 ‘조의’를 쓰고 이름을 적어 분향 후 접수처에 냅니다. 금액은 관계에 따라 정하며 종교에 따라 헌금·부의 표현이 다를 수 있습니다.</p>
<p class="note">{GUIDE_NOTE}</p>
{chips([("장례 절차 안내", "/guide/process/"), ("장례식장 찾기", "/region/")])}
"""
    faq = [("조문할 때 복장은?", "검정 또는 어두운 색의 단정한 정장이 기본입니다."), ("조문 시간은 정해져 있나요?", "빈소는 보통 하루 종일 열려 있어 가까운 시간에 조문할 수 있습니다. 다만 늦은 밤은 유가족을 배려해 피하는 것이 좋습니다.")]
    write("/guide/etiquette/", layout("/guide/etiquette/", "조문 예절 — 복장·분향·위로의 말·조의금 매너", "장례식장 조문 예절을 복장, 분향 순서, 위로의 말, 조의금 봉투 쓰는 법까지 일반 기준으로 정리했습니다.", body, faq, [("홈", "/"), ("장례 안내", "/guide/"), ("조문 예절", "/guide/etiquette/")]), "0.7")

def hub_guide():
    body = f"""
<div class="page-head"><h1>장례 안내 — 절차와 조문 예절</h1><p>처음 장례를 치르는 분을 위한 일반 안내</p></div>
<p class="lead">장례 절차와 조문 예절을 일반적인 기준으로 정리했습니다. 장례식장을 찾으려면 <a href="/region/">지역별 장례식장</a>을 이용하세요.</p>
{ad()}
{chips([("장례 절차 안내", "/guide/process/"), ("조문 예절", "/guide/etiquette/"), ("지역별 장례식장", "/region/"), ("큰 장례식장 순위", "/rank/")])}
<p class="note">{GUIDE_NOTE}</p>
"""
    write("/guide/", layout("/guide/", "장례 안내 — 장례 절차와 조문 예절", "장례 절차와 조문 예절을 일반 기준으로 정리한 안내.", body, None, [("홈", "/"), ("장례 안내", "/guide/")]), "0.7")

def page_home():
    big = sorted(DATA, key=lambda x: (-x["rooms"], x["name"]))[:10]
    body = f"""
<div class="hero"><h1>🕊️ 전국 장례식장 {len(DATA):,}곳 — 전화·빈소·주차</h1><p>지역별 장례식장 전화번호와 시설 정보를 바로 확인하세요.</p></div>
{ad()}
<div class="card-grid">
<a class="card" href="/region/"><b>📍 지역별</b><span>시도·시군구 장례식장</span></a>
<a class="card" href="/rank/"><b>🏆 큰 장례식장 순위</b><span>빈소 많은 순 TOP 100</span></a>
<a class="card" href="/type/"><b>🏥 운영 종류</b><span>병원·전문·공설</span></a>
<a class="card" href="/guide/"><b>📖 장례 안내</b><span>절차와 조문 예절</span></a>
</div>
<h2 class="group-title">🏆 빈소가 많은 장례식장</h2>
{table(H, rows_for(big))}
<p class="lead">우아장례는 보건복지부 공공데이터({ASOF} 기준)로 전국 장례식장 {len(DATA):,}곳의 전화번호, 빈소·안치 규모, 주차·식당 등 시설 정보를 정리한 사이트입니다. 비용과 상담 서비스는 제공하지 않으며 이용 전 장례식장에 직접 확인해야 합니다. 자세한 기준은 <a href="/about/">데이터 설명</a>을 참고하세요.</p>
"""
    faq = [("장례식장 정보는 어디서 가져오나요?", f"보건복지부가 공개한 전국 장례식장 현황({ASOF} 기준) 공공데이터를 사용합니다."), ("장례 비용도 알려 주나요?", "아니요. 비용은 장례식장·상품마다 달라 제공하지 않으며 장례식장에 직접 문의하셔야 합니다.")]
    write("/", layout("/", f"우아장례 — 전국 장례식장 {len(DATA):,}곳 전화번호·빈소·주차 정보", f"전국 장례식장 {len(DATA):,}곳의 전화번호·빈소 수·안치·주차·식당 정보를 지역별로 확인하세요. 장례 절차 안내 포함.", body, faq), "1.0")

def page_about():
    body = f"""
<div class="page-head"><h1>데이터 설명</h1><p>정보의 출처와 한계</p></div>
<h2 class="group-title">📚 출처</h2><p class="lead">보건복지부 ‘장례식장 현황’(공공데이터포털 15143467, {ASOF} 기준) {len(DATA):,}건을 사용했습니다. 시도·시군구, 시설명, 주소, 전화, 홈페이지, 빈소 수, 안치 가능 구수, 주차 대수, 식당·매점·유족 대기실·장애인 편의시설 설치 여부, 공설/사설, 운영 종류(병원·전문)를 반영했습니다.</p>
<h2 class="group-title">⚠️ 한계</h2><p class="lead">{LEGAL} 폐업·이전·전화번호 변경은 반영되지 않을 수 있으며 장례 비용, 요금표, 서비스 품질은 제공하지 않습니다. ‘빈소 규모’는 소형(4개 이하)·중형(5~9개)·대형(10개 이상)으로 나눈 이 사이트의 분류입니다.</p>
<h2 class="group-title">📬 문의·정정</h2><p class="lead">오류 제보는 <a href="mailto:ingmaster83@gmail.com">ingmaster83@gmail.com</a> 으로 보내 주세요.</p>
"""
    write("/about/", layout("/about/", "데이터 설명 — 출처와 한계", "우아장례 데이터 출처(보건복지부 장례식장 현황)와 한계를 공개합니다.", body, None, [("홈", "/"), ("데이터 설명", "/about/")]), "0.5")

def page_privacy():
    body = """
<div class="page-head"><h1>개인정보처리방침</h1></div>
<p class="lead">우아장례(wooafuneral.wooahouse.com, 이하 “서비스”)는 회원가입·로그인을 요구하지 않으며 이용자의 개인정보를 직접 수집하지 않습니다.</p>
<h3>자동 수집 정보</h3><p class="lead">서비스 개선을 위해 Google Analytics로 방문자 수·페이지뷰 등 익명 통계를 수집하며, Google AdSense와 쿠팡 파트너스는 맞춤 광고를 위해 쿠키를 사용할 수 있습니다. 쿠키는 브라우저 설정에서 비활성화할 수 있습니다. (<a href="https://policies.google.com/privacy">Google 개인정보처리방침</a>, <a href="https://policies.google.com/technologies/ads">Google 광고 정책</a>)</p>
<h3>쿠팡 파트너스</h3><p class="lead">일부 페이지에는 쿠팡 파트너스 활동의 일환으로 광고가 포함되어 있으며 이에 따른 수수료를 제공받을 수 있습니다.</p>
<h3>문의</h3><p class="lead"><a href="mailto:ingmaster83@gmail.com">ingmaster83@gmail.com</a></p>
<p class="note">최종 수정일: 2026년 10월 22일</p>
"""
    write("/privacy/", layout("/privacy/", "개인정보처리방침", "우아장례 개인정보처리방침", body, None, [("홈", "/"), ("개인정보처리방침", "/privacy/")]), sitemap=False)

def make_og():
    f = ROOT / "assets" / "og-image.png"
    if f.exists(): return
    try: from PIL import Image, ImageDraw, ImageFont
    except Exception: return
    im = Image.new("RGB", (1200, 630), (55, 65, 81)); dr = ImageDraw.Draw(im)
    def font(sz):
        for n in ("malgunbd.ttf", "malgun.ttf", "NanumGothicBold.ttf"):
            try: return ImageFont.truetype(n, sz)
            except Exception: pass
        return ImageFont.load_default()
    dr.rounded_rectangle((90, 90, 1110, 540), 40, fill=(249, 250, 251))
    dr.text((150, 150), "우아장례", font=font(110), fill=(31, 41, 55))
    dr.text((150, 300), "전국 장례식장 전화 · 빈소 · 주차", font=font(54), fill=(31, 41, 55))
    dr.text((150, 380), "지역별 장례식장 정보", font=font(54), fill=(31, 41, 55))
    dr.text((150, 470), "wooafuneral.wooahouse.com", font=font(34), fill=(107, 114, 128))
    im.save(f)

def main():
    t0 = time.time(); make_og()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    for nf in ROOT.glob("naver*.html"): shutil.copy(nf, OUT / nf.name)
    for d in DATA: page_place(d)
    for (s, g_) in sorted(BY_SG): page_sg(s, g_)
    for s in SIDOS: page_sido(s); page_rank(s)
    hub_region(); page_rank()
    for k in ("병원", "전문"): page_kind(k)
    page_pub(); hub_type()
    page_guide_process(); page_guide_etiquette(); hub_guide(); page_home(); page_about(); page_privacy()
    today = time.strftime("%Y-%m-%d")
    urls = "".join("<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>" % (BASE, q(p), today, pr) for p, pr in WRITTEN)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % urls, encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE, encoding="utf-8")
    (OUT / "CNAME").write_text("wooafuneral.wooahouse.com\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    nf = layout("/404.html", "페이지를 찾을 수 없습니다", "요청한 페이지를 찾을 수 없습니다.", '<div class="page-head"><h1>페이지를 찾을 수 없습니다</h1></div><div class="chips"><a class="chip" href="/">홈</a><a class="chip" href="/region/">지역별 장례식장</a></div>', None, None, noindex=True)
    (OUT / "404.html").write_text(nf, encoding="utf-8")
    print("pages", len(WRITTEN), "elapsed", round(time.time() - t0), "s")

if __name__ == "__main__":
    main()
