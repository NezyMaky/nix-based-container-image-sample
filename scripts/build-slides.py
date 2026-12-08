"""LT スライド (slides/lt.pptx) を生成する。HTML 版 slides/lt.html と同じ構成・配色。"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

# ---- palette (Nix blue, dark) ----
BG = RGBColor(0x0C, 0x13, 0x22)
PANEL = RGBColor(0x12, 0x1C, 0x30)
PANEL2 = RGBColor(0x18, 0x25, 0x3D)
INK = RGBColor(0xE8, 0xEE, 0xF8)
DIM = RGBColor(0x9F, 0xB0, 0xCC)
FAINT = RGBColor(0x64, 0x76, 0x9A)
ACCENT = RGBColor(0x7E, 0xBA, 0xE4)
ACCENT2 = RGBColor(0x52, 0x77, 0xC3)
GOOD = RGBColor(0x74, 0xD4, 0x9B)
WARN = RGBColor(0xE8, 0xB8, 0x6D)
CRIT = RGBColor(0xE8, 0x79, 0x6D)
LINE = RGBColor(0x2A, 0x3A, 0x55)

SANS = "Helvetica Neue"
MONO = "Menlo"

EMU_IN = 914400
SW, SH = 13.333, 7.5

prs = Presentation()
prs.slide_width = Emu(int(SW * EMU_IN))
prs.slide_height = Emu(int(SH * EMU_IN))
BLANK = prs.slide_layouts[6]


def set_font(run, name):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set("typeface", name)


def new_slide():
    slide = prs.slides.add_slide(BLANK)
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = BG
    bg.line.fill.background()
    bg.shadow.inherit = False
    return slide


def rect(slide, l, t, w, h, fill=None, line=None, line_w=1.0, radius=0.08, rounded=True):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
        Inches(l), Inches(t), Inches(w), Inches(h),
    )
    if rounded:
        try:
            shape.adjustments[0] = radius
        except (IndexError, KeyError):
            pass
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_w)
    shape.shadow.inherit = False
    return shape


def text(slide, l, t, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         space_after=6, line_spacing=1.1, wrap=True):
    """runs: list of paragraphs; each paragraph is list of (txt, size, color, bold, font)."""
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        p.space_before = Pt(0)
        p.line_spacing = line_spacing
        for (txt, size, color, bold, font) in para:
            r = p.add_run()
            r.text = txt
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.font.bold = bold
            set_font(r, font)
    return tb


def R(txt, size, color=INK, bold=False, font=SANS):
    return (txt, size, color, bold, font)


def rail(slide, n, total=8):
    rect(slide, 0, 0, 0.09, SH, fill=ACCENT2, rounded=False)
    # layer bars
    for i, w in enumerate((0.34, 0.27, 0.2)):
        bar = rect(slide, 0.32, 0.42 + i * 0.12, w, 0.05,
                   fill=ACCENT if i == 0 else ACCENT2, rounded=False)
    text(slide, 0.0, SH - 0.62, 0.95, 0.4,
         [[R(f"{n:02d}", 11, ACCENT, True, MONO), R(f" / {total:02d}", 11, FAINT, False, MONO)]],
         align=PP_ALIGN.CENTER)


def head(slide, eyebrow, title_runs):
    text(slide, 1.15, 0.72, 11.0, 0.4, [[R(eyebrow, 12.5, ACCENT, True, MONO)]])
    text(slide, 1.1, 1.18, 11.3, 1.5, [title_runs], line_spacing=1.04, space_after=0)


# ============ SLIDE 1 — TITLE ============
s = new_slide(); rail(s, 1)
text(s, 1.15, 1.55, 11.0, 0.4,
     [[R("LT", 13, DIM, False, MONO), R("  ·  ", 13, FAINT, False, MONO),
       R("5 min", 13, ACCENT, True, MONO), R("  ·  Nix × Container Images", 13, DIM, False, MONO)]])
text(s, 1.1, 2.15, 11.5, 2.2,
     [[R("Nix で", 50, INK, True), R("コンテナイメージ", 50, ACCENT, True)],
      [R("を宣言する", 50, INK, True)]],
     line_spacing=1.02, space_after=0)
text(s, 1.15, 4.35, 9.8, 1.3,
     [[R("Dockerfile を書かずに、Nixpkgs の ", 17, DIM),
       R("dockerTools", 17, ACCENT, False, MONO),
       R(" で再現可能なイメージを組み立て、GHCR へ公開し、SBOM と脆弱性レポートまで自動化する。", 17, DIM)]],
     line_spacing=1.3)
chips = ["dockerTools.buildLayeredImage", "Nix flakes", "Syft + Grype", "GitHub Actions → GHCR"]
x = 1.15
for c in chips:
    w = 0.22 + len(c) * 0.095
    rect(s, x, 5.75, w, 0.44, fill=PANEL, line=LINE, line_w=1.0, radius=0.5)
    text(s, x, 5.75, w, 0.44, [[R(c, 11, INK, False, MONO)]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    x += w + 0.2


# ---- helpers for column / card slides ----
def col(slide, l, t, w, h, title, items, accent):
    rect(slide, l, t, w, h, fill=PANEL, line=LINE, line_w=1.0, radius=0.05)
    rect(slide, l, t, 0.07, h, fill=accent, rounded=False)
    text(slide, l + 0.35, t + 0.3, w - 0.6, 0.5, [[R(title, 16, INK, True, MONO)]])
    paras = []
    for head_txt, tail_txt in items:
        runs = [R("•  ", 13.5, accent)]
        if head_txt:
            runs.append(R(head_txt, 13.5, INK, True))
        runs.append(R(tail_txt, 13.5, DIM))
        paras.append(runs)
    text(slide, l + 0.35, t + 0.95, w - 0.65, h - 1.1, paras, line_spacing=1.12, space_after=9)


# ============ SLIDE 2 — WHY ============
s = new_slide(); rail(s, 2)
head(s, "01 / なぜ Nix か",
     [R("Dockerfile の「なんとなく動く」を宣言で置き換える", 29, INK, True)])
cy, ch = 2.6, 4.2
col(s, 1.15, cy, 5.45, ch, "# Dockerfile", [
    ("手続き的", " — install の積み重ね。実行時刻で結果が変わる"),
    ("ビルドが非再現的", " — 親イメージ・リポジトリの状態に依存"),
    ("", "何が入っているか後から追いにくい"),
    ("", "余分なシェル・パッケージマネージャが同梱されがち"),
], CRIT)
col(s, 6.9, cy, 5.45, ch, "# Nix", [
    ("宣言的", " — 欲しいパッケージの集合を書くだけ"),
    ("再現可能", " — flake.lock で入力を固定"),
    ("", "依存は閉包として厳密に決まる → そのまま SBOM に"),
    ("", "必要なものだけ。レイヤーも Nix が最適配置"),
], GOOD)


# ============ SLIDE 3 — IMAGE TREE ============
s = new_slide(); rail(s, 3)
head(s, "02 / 作ったもの", [R("4 つのイメージを継承でつなぐ", 29, INK, True)])
nodes = [
    (1.15, "base", ":latest", "BusyBox · curl · CA 証明書", ACCENT),
    (2.0, "ruby", ":ruby", "fromImage = base ＋ Ruby / RubyGems", ACCENT2),
    (2.85, "rails", ":rails", "fromImage = ruby ＋ Rails 一式", ACCENT2),
    (2.0, "socat", ":socat", "fromImage = base ＋ socat", ACCENT2),
]
ny = 2.5
for (lx, name, tag, what, bar) in nodes:
    w = 13.2 - lx - 0.9
    nh = 0.72
    rect(s, lx, ny, w, nh, fill=PANEL, line=LINE, line_w=1.0, radius=0.12)
    rect(s, lx, ny, 0.06, nh, fill=bar, rounded=False)
    text(s, lx + 0.35, ny, 5.0, nh,
         [[R(name, 16, INK, True, MONO), R("  " + tag, 13, ACCENT, False, MONO)]],
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, lx + 0.35, ny, w - 0.6, nh, [[R(what, 12.5, DIM)]],
         align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    ny += nh + 0.22
text(s, 1.15, ny + 0.1, 11.2, 0.8,
     [[R("各イメージは ", 14, DIM), R("images/*.nix", 14, ACCENT, False, MONO),
       R(" の 1 ファイルで定義。", 14, DIM),
       R("親イメージを fromImage で受け取り、差分だけを足す", 14, INK, True),
       R("ので、ベースの更新は全体に波及する。", 14, DIM)]], line_spacing=1.3)


# ============ SLIDE 4 — HOW ============
s = new_slide(); rail(s, 4)
head(s, "03 / 仕組み", [R("flake が組み立て、1 行でレイヤーイメージに", 27, INK, True)])
code_lines = [
    [R("# flake.nix — makeImages pkgs", 12.5, FAINT, False, MONO)],
    [R("base      = import ./images/base.nix { … };", 12.5, INK, False, MONO)],
    [R("baseImage = ", 12.5, INK, False, MONO),
     R("pkgs.dockerTools.buildLayeredImage", 12.5, ACCENT, False, MONO),
     R(" base;", 12.5, INK, False, MONO)],
    [R(" ", 12.5, INK, False, MONO)],
    [R("ruby      = import ./images/ruby.nix {", 12.5, INK, False, MONO)],
    [R("  ", 12.5, INK, False, MONO), R("inherit", 12.5, ACCENT, False, MONO),
     R(" pkgs imageName baseImage baseEnv; };", 12.5, INK, False, MONO)],
    [R("rubyImage = ", 12.5, INK, False, MONO),
     R("pkgs.dockerTools.buildLayeredImage", 12.5, ACCENT, False, MONO),
     R(" ruby;", 12.5, INK, False, MONO)],
    [R(" ", 12.5, INK, False, MONO)],
    [R("# images/ruby.nix", 12.5, FAINT, False, MONO)],
    [R("contents  = [ ", 12.5, INK, False, MONO), R("pkgs.ruby", 12.5, WARN, False, MONO),
     R(" ];", 12.5, INK, False, MONO)],
    [R("fromImage = baseImage;", 12.5, INK, False, MONO)],
]
rect(s, 1.15, 2.55, 7.0, 4.05, fill=PANEL, line=LINE, line_w=1.0, radius=0.04)
text(s, 1.45, 2.8, 6.5, 3.6, code_lines, line_spacing=1.28, space_after=0)


def card(slide, l, t, w, h, tag, body):
    rect(slide, l, t, w, h, fill=PANEL, line=LINE, line_w=1.0, radius=0.07)
    text(slide, l + 0.32, t + 0.26, w - 0.6, 0.4, [[R(tag, 11, ACCENT, True, MONO)]])
    text(slide, l + 0.32, t + 0.72, w - 0.64, h - 0.9, [body], line_spacing=1.28)


card(s, 8.45, 2.55, 3.9, 1.93, "buildLayeredImage",
     [R("Docker デーモン不要。Nix がパッケージ閉包を解析し、", 12.5, DIM),
      R("共有される依存を自動でレイヤー分割", 12.5, INK, True), R("する。", 12.5, DIM)])
card(s, 8.45, 4.67, 3.9, 1.93, "同じ定義を 2 回評価",
     [R("makeImages を unstable と 26.11 の両 Nixpkgs に適用し、", 12.5, DIM),
      R("2 ラインを 1 つの定義から", 12.5, INK, True), R("生成。", 12.5, DIM)])


# ============ SLIDE 5 — TWO LINES ============
s = new_slide(); rail(s, 5)
head(s, "04 / リリースライン", [R("unstable と 26.11、2 本立てで公開", 29, INK, True)])
cy, ch = 2.55, 3.4
col(s, 1.15, cy, 5.45, ch, "unstable", [
    ("", "入力は nixos-unstable チャンネル"),
    ("main への push", " が引き金"),
    ("", "タグ: latest / ruby / rails / socat"),
    ("", "最新パッケージを追う「動く最前線」"),
], GOOD)
col(s, 6.9, cy, 5.45, ch, "26.11（安定版）", [
    ("", "入力は nixos-26.11 チャンネル"),
    ("26.11 ブランチ", " に v26.11.x タグ"),
    ("", "タグ: rails-26.11.0 のような固定版"),
    ("", "パッチ番号ごとに再現可能なリリース"),
], ACCENT2)
text(s, 1.15, 6.2, 11.2, 0.8,
     [[R("flake.lock", 13.5, ACCENT, False, MONO), R(" がチャンネルを固定。更新は ", 13.5, DIM),
       R("nix flake update nixpkgs / nixpkgs-stable", 13.5, INK, False, MONO),
       R(" を各ブランチで実行する。", 13.5, DIM)]], line_spacing=1.3)


# ============ SLIDE 6 — SBOM / SCAN ============
s = new_slide(); rail(s, 6)
head(s, "05 / 透明性", [R("中身を SBOM に、脆弱性を自動スキャン", 29, INK, True)])
card(s, 1.15, 2.55, 5.45, 1.85, "Syft",
     [R("各イメージから ", 13, DIM), R("SPDX / Syft 形式の SBOM", 13, INK, True),
      R(" を生成。Nix の閉包がそのまま正確な部品表になる。", 13, DIM)])
card(s, 1.15, 4.55, 5.45, 1.95, "Grype",
     [R("SBOM を照合し ", 13, DIM), R("深刻度と修正バージョン", 13, INK, True),
      R(" を抽出。結果は GitHub Pages で unstable と 26.11 を並べて比較。", 13, DIM)])
stats = [("4", "イメージを毎回スキャン"), ("2", "ライン (unstable / 26.11) を比較"),
         ("3", "成果物：SPDX / Syft / Grype JSON")]
sy = 2.65
for (v, l) in stats:
    text(s, 6.95, sy, 5.3, 0.7, [[R(v, 34, ACCENT, True, MONO)]], space_after=0)
    text(s, 7.05, sy + 0.62, 5.3, 0.4, [[R(l, 12.5, DIM)]], space_after=0)
    sy += 1.12
text(s, 6.95, 6.2, 5.4, 0.9,
     [[R("注：検出はスキャン時点の DB と照合範囲に依存。Nixpkgs が個別に当てた修正は上流バージョンだけでは判定できないことがある。", 11, FAINT)]],
     line_spacing=1.3)


# ============ SLIDE 7 — CI PIPELINE ============
s = new_slide(); rail(s, 7)
head(s, "06 / 自動化", [R("push 一発でビルド → 検証 → 公開 → 可視化", 27, INK, True)])
steps = [
    ("01", "Build", "nix build で 4 イメージを生成し docker load"),
    ("02", "Verify", "各イメージを実行し curl / ruby / rails / socat を確認"),
    ("03", "Scan", "Syft で SBOM、Grype で脆弱性を集計しアーティファクト化"),
    ("04", "Push", "GHCR にログインし全タグを push"),
    ("05", "Pages", "report-data に蓄積し Pages へデプロイ"),
]
sw = (13.2 - 1.15 - 0.9 - 4 * 0.22) / 5
sx = 1.15
for (n, t, d) in steps:
    rect(s, sx, 2.75, sw, 2.5, fill=PANEL, line=LINE, line_w=1.0, radius=0.07)
    text(s, sx + 0.22, 2.98, sw - 0.4, 0.4, [[R(n, 11, ACCENT, True, MONO)]])
    text(s, sx + 0.22, 3.42, sw - 0.4, 0.5, [[R(t, 15, INK, True)]])
    text(s, sx + 0.22, 3.95, sw - 0.42, 1.2, [[R(d, 11, DIM)]], line_spacing=1.25)
    if sx > 1.15:
        text(s, sx - 0.26, 3.75, 0.3, 0.4, [[R("→", 13, FAINT)]], align=PP_ALIGN.CENTER)
    sx += sw + 0.22
text(s, 1.15, 5.75, 11.2, 0.9,
     [[R("安定版は ", 14, DIM), R("workflow_dispatch", 14, ACCENT, False, MONO),
       R(" から 26.11 ブランチ先端に ", 14, DIM),
       R("v26.11.x タグを付与", 14, INK, True),
       R("し、同じ実行でビルド・スキャン・公開まで通す。", 14, DIM)]], line_spacing=1.3)


# ============ SLIDE 8 — TAKEAWAYS ============
s = new_slide(); rail(s, 8)
head(s, "07 / まとめ", [R("持ち帰り", 29, INK, True)])
items = [
    ("01", "コンテナも宣言で書ける。", "Dockerfile の手続きを、Nix の「欲しいものの集合」に置き換えられる。"),
    ("02", "再現性がタダで SBOM になる。", "閉包が確定しているから、中身の列挙とスキャンが自然に成立する。"),
    ("03", "継承と 2 ライン生成。", "1 つの定義から base→ruby→rails と unstable / 26.11 を派生できる。"),
    ("04", "公開まで CI に載る。", "push から GHCR 公開・レポート可視化まで一本道。"),
]
ty = 2.45
for (n, k, v) in items:
    th = 0.82
    rect(s, 1.15, ty, 11.2, th, fill=PANEL, line=LINE, line_w=1.0, radius=0.09)
    text(s, 1.45, ty, 0.7, th, [[R(n, 15, ACCENT, True, MONO)]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 2.2, ty, 9.9, th, [[R(k, 13.5, INK, True), R(v, 13.5, DIM)]],
         anchor=MSO_ANCHOR.MIDDLE, line_spacing=1.15)
    ty += th + 0.18
text(s, 1.15, ty + 0.12, 11.2, 0.6,
     [[R("ghcr.io/nezymaky/nix-based-container-image-sample", 12.5, ACCENT, False, MONO),
       R("  — レポートは GitHub Pages で公開中。ご清聴ありがとうございました。", 12.5, DIM)]])


out = Path(__file__).resolve().parent.parent / "slides" / "lt.pptx"
prs.save(str(out))
print("saved:", out)
