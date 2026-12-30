#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""トップ画面(ヒーロー)の山の絵を作り、index.html の目印の間に書き込む。

    python scripts/gen_hero.py          # index.html を書き換える
    python scripts/gen_hero.py --check  # 書き換えず、index.html と一致するかだけ見る

絵は乱数で作るが種を固定してあるので、何度回しても同じ絵になる。
index.html 側の目印の間は生成物なので直接いじらず、ここを直して回し直すこと。

- 横 2400 で描く。画面には「高さいっぱい・横は中央だけ」で映るので(xMidYMax slice)、
  スマホでは x=950〜1450 あたり、PC では横いっぱいが見える。横長でも山頂が切れないための幅。
- 光は右から。山頂の左の面に影を重ねて立体に見せる。
- 主峰は中央(x=1200)から外してある。中央の上半分には白い文字が載るので、
  そこに白い雪を置くと文字が読めなくなる。
- 雪は、いつも出る山頂の雪と、冬だけの雪(class="winter-only")の2段。
  冬かどうかは index.html 末尾の snowSeason が決める(降る雪と同じ期間)。
"""
import random
import sys
from pathlib import Path

INDEX = Path(__file__).resolve().parent.parent / "index.html"
BEGIN, END = "<!-- hero-art:begin (scripts/gen_hero.py が書く。直接いじらない) -->", "<!-- hero-art:end -->"
W, H = 2400, 1000

# (山頂と鞍部の並び, 岩のギザギザの強さ)。山頂は鞍部と交互に並べる
FAR = [(0, 600), (110, 545), (215, 618), (365, 505), (500, 612), (590, 572), (672, 628),
       (800, 580), (870, 622), (1000, 532), (1165, 640), (1400, 462), (1540, 588), (1625, 548),
       (1745, 632), (1850, 578), (1925, 612), (2060, 498), (2200, 622), (2300, 556), (2400, 610)]
MID = [(0, 700), (170, 660), (330, 745), (560, 640), (740, 748), (900, 672), (1040, 742),
       (1215, 655), (1400, 755), (1590, 662), (1760, 742), (1930, 650), (2120, 748),
       (2290, 668), (2400, 715)]
NEAR = [(0, 830), (240, 770), (460, 842), (700, 762), (930, 838), (1060, 790), (1250, 850),
        (1470, 765), (1690, 842), (1900, 775), (2130, 845), (2320, 782), (2400, 805)]
FRONT = [(0, 900), (300, 868), (620, 925), (960, 880), (1240, 930), (1560, 872), (1900, 926),
         (2200, 878), (2400, 905)]


def ridge(ctrl, rough, rng, step=9):
    """制御点の間を中点変位で細かく割り、岩稜の線にする"""
    def split(a, b, amp):
        if b[0] - a[0] <= step:
            return [a]
        t = .4 + .2 * rng.random()
        m = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + (rng.random() - .5) * amp)
        return split(a, m, amp * .56) + split(m, b, amp * .56)
    out = []
    for a, b in zip(ctrl, ctrl[1:]):
        out += split(a, b, (b[0] - a[0]) * rough)
    return out + [ctrl[-1]]


def path(pts, close=True):
    """相対座標の整数で書いて短くする(丸めの誤差は溜めない)"""
    q = [(round(x), round(y)) for x, y in pts]
    s, (px, py) = f"M{q[0][0]} {q[0][1]}l", q[0]
    for i, (x, y) in enumerate(q[1:]):
        dx, dy = x - px, y - py
        if dx or dy:
            s += ("" if dx < 0 or s[-1] == "l" else " ") + f"{dx}" + ("" if dy < 0 else " ") + f"{dy}"
        px, py = x, y
    return s + ("z" if close else "")


def body(r):
    return path(r + [(W, H), (0, H)])


def spur(x, y, depth, drift, rng):
    """山頂から下りてくる尾根の線(左右に折れながら下る)"""
    pts, d, side = [(x, y)], 0, 1
    while d < depth:
        s = 9 + 15 * rng.random()
        d += s
        side = -side
        x += drift * s + side * s * (.25 + .5 * rng.random())
        pts.append((x, y + d))
    return pts


def at(r, x):
    for a, b in zip(r, r[1:]):
        if a[0] <= x <= b[0]:
            return a[1] + (b[1] - a[1]) * (x - a[0]) / ((b[0] - a[0]) or 1)
    return r[-1][1]


def shade(ctrl, r, depth, bottom, rng):
    """影の面。山頂の左側ぜんぶと、右の明るい面に落ちる細い谷の影。
    左側の面は、影のグラデーションが消えきる高さ(bottom)まで伸ばす。手前で止めると水平な切れ目が見える"""
    out = []
    for i in range(1, len(ctrl) - 1, 2):
        (lx, ly), (px, py), (rx, _) = ctrl[i - 1:i + 2]
        left = [p for p in r if lx <= p[0] <= px]
        down = spur(px, py, bottom - py, .10, rng)
        gully = spur(lx, ly, bottom - ly, -.22, rng)   # 鞍部から落ちる谷。まっすぐ下ろすと縦線に見える
        out.append(path(left + down[1:] + gully[:0:-1]))
        for f in (.28, .52, .74):
            f += (rng.random() - .5) * .12
            sx = px + (rx - px) * f
            sy = at(r, sx)
            dn = spur(sx, sy, depth * (.75 - f * .5), .28, rng)
            w = (rx - px) * .13
            ex, ey = dn[-1]
            out.append(path(dn + [(ex - w * .5, ey - 8), (sx - w * .35, sy + depth * .22)]))
    return "".join(out)


def snow(r, line, depth, rng):
    """標高 line より上の雪。山頂ほど厚く、鞍部へ向かって薄くなる。下端は谷筋に沿って不揃いに垂れる
    (下端を同じ高さに揃えると、つららの列に見える)"""
    top = min(y for _, y in r)
    out, run = [], []

    def flush():
        if len(run) > 3:
            low, x, deep = [], run[0][0], False
            while x < run[-1][0] - 6:
                y = at(run, x)
                thick = depth * max(0, (line - y) / (line - top)) ** .8
                deep = not deep
                low.append((x, y + 3 + thick * ((.6 + .75 * rng.random()) if deep else (.2 + .4 * rng.random()))))
                x += 7 + 20 * rng.random() ** 1.5
            out.append(path(run + low[:0:-1]))
        run.clear()
    for p in r:
        if p[1] < line:
            run.append(p)
        else:
            flush()
    flush()
    return "".join(out)


def trees(ctrl, r, lo, hi, gap, rng):
    """稜線に並ぶ針葉樹のシルエットを足した線"""
    out, x = [(0, at(r, 0))], 4
    while x < W - 12:
        h = lo + (hi - lo) * rng.random() ** 1.6
        w = h * .2 + 1.5
        y = at(r, x)
        out += [(x - w, y + 1), (x, y - h), (x + w, y + 1)]
        x += w * 2 + gap * rng.random() ** 2
    return out + [(W, at(r, W))]


def build():
    rng = random.Random(3190)
    far, mid = ridge(FAR, .30, rng), ridge(MID, .22, rng)
    near, front = ridge(NEAR, .12, rng, 14), ridge(FRONT, .08, rng, 20)
    P = lambda d, fill, extra="": f'    <path d="{d}" fill="{fill}"{extra}/>'
    win = ' class="winter-only"'
    return "\n".join([
        f'  <svg class="hero-bg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice" aria-hidden="true">',
        '    <defs>',
        '      <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">',
        '        <stop offset="0" stop-color="#16233f"/><stop offset=".3" stop-color="#263d66"/>',
        '        <stop offset=".41" stop-color="#36507f"/><stop offset=".54" stop-color="#7c96c2"/><stop offset=".66" stop-color="#ecdfd8"/>',
        '      </linearGradient>',
        '      <radialGradient id="sun"><stop offset="0" stop-color="#ffdfa8" stop-opacity=".95"/>',
        '        <stop offset=".35" stop-color="#ffcf9a" stop-opacity=".38"/><stop offset="1" stop-color="#ffc793" stop-opacity="0"/></radialGradient>',
        # 霧は上下とも透明で終わらせる(片側だけだと、山の切れ目に横線が出る)
        '      <linearGradient id="mist" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e6ecf5" stop-opacity="0"/>',
        '        <stop offset=".6" stop-color="#e6ecf5" stop-opacity=".55"/><stop offset="1" stop-color="#e6ecf5" stop-opacity="0"/></linearGradient>',
        '      <linearGradient id="shade" gradientUnits="userSpaceOnUse" x1="0" y1="480" x2="0" y2="760"><stop offset="0" stop-color="#20376b" stop-opacity=".72"/><stop offset="1" stop-color="#20376b" stop-opacity="0"/></linearGradient>',
        '      <linearGradient id="shade2" gradientUnits="userSpaceOnUse" x1="0" y1="640" x2="0" y2="850"><stop offset="0" stop-color="#1d2f5a" stop-opacity=".6"/><stop offset="1" stop-color="#1d2f5a" stop-opacity="0"/></linearGradient>',
        '    </defs>',
        f'    <rect width="{W}" height="{H}" fill="url(#sky)"/>',
        '    <circle cx="1610" cy="560" r="360" fill="url(#sun)"/>',
        P(body(far), "#8fa3c6"),
        P(snow(far, 560, 62, rng), "#f3f6fb"),
        P(snow(far, 645, 150, rng), "#f3f6fb", win),
        P(shade(FAR, far, 200, 760, rng), "url(#shade)"),
        f'    <rect y="590" width="{W}" height="190" fill="url(#mist)"/>',
        P(body(mid), "#5b7099"),
        P(snow(mid, 735, 90, rng), "#c9d5e8", win),
        P(shade(MID, mid, 170, 850, rng), "url(#shade2)"),
        f'    <rect y="700" width="{W}" height="170" fill="url(#mist)" opacity=".6"/>',
        P(path(trees(NEAR, near, 5, 15, 5, rng) + [(W, H), (0, H)]), "#33456c"),
        f'    <rect y="800" width="{W}" height="140" fill="url(#mist)" opacity=".22"/>',
        P(path(trees(FRONT, front, 12, 38, 16, rng) + [(W, H), (0, H)]), "#18253f"),
        '  </svg>'])


def main():
    raw = INDEX.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    if s.count(BEGIN) != 1 or s.count(END) != 1:
        sys.exit("index.html に hero-art の目印が1組ありません")
    a, b = s.index(BEGIN) + len(BEGIN), s.index(END)
    new = s[:a] + "\n" + build() + "\n  " + s[b:]
    if "--check" in sys.argv:
        if new != s:
            sys.exit("NG: index.html の山の絵が gen_hero.py の出力と違います(python scripts/gen_hero.py)")
        print("OK: 山の絵は gen_hero.py の出力どおり")
        return
    INDEX.write_bytes(new.replace("\n", nl).encode("utf-8"))
    print(f"index.html に書き込みました(絵 {len(build()) / 1024:.1f}KB)")


if __name__ == "__main__":
    main()
