#!/usr/bin/env python3
"""EVA-Matisse を、この時計で使う文字だけの Web フォント (WOFF2) に切り出す。

使い方:
    pip install fonttools brotli
    python3 tools/subset-font.py EVA-Matisse_Classic.ttf
        -> fonts/eva-matisse.woff2 を生成する

    出力名を変える場合:
    python3 tools/subset-font.py EVA-Matisse_Standard.ttf -o fonts/eva-matisse.woff2

収録文字は、画面に実際に出る文字から決める:
  - index.php / assets/app.js / assets/app.css に含まれる全文字
  - 曜日 (月火水木金土日曜) や動的表示で必要な追加文字
  - ASCII 印字可能文字すべて (英字見出し・数字・記号用)

注意: 元フォント (Fontworks EVA-Matisse) は個人利用向けライセンスの製品。
      切り出したファイルの扱いも、そのライセンス範囲内で。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCAN_FILES = ["index.php", "assets/app.js", "assets/app.css", "lib/fonts.php"]
EXTRA_CHARS = (
    "月火水木金土日曜"          # 曜日表示 (Intl が出す短縮形)
    "日本標準時世界活動限界作戦遂行中現地"  # 動的に差し替わる見出し
    "開始停止再開"              # タイマーボタンの状態変化
    "0123456789"
    "　"                        # 全角スペース
)


def collect_chars() -> str:
    chars: set[str] = set()
    for rel in SCAN_FILES:
        p = ROOT / rel
        if p.exists():
            chars.update(p.read_text(encoding="utf-8", errors="ignore"))
    chars.update(EXTRA_CHARS)
    chars.update(chr(c) for c in range(0x20, 0x7F))  # ASCII printable
    # 制御文字と、ソースコード都合でのみ出る記号類のうち画面に出ないものは残しても無害
    chars = {c for c in chars if c.isprintable()}
    return "".join(sorted(chars))


def main() -> int:
    ap = argparse.ArgumentParser(description="Subset EVA-Matisse to the characters this clock uses.")
    ap.add_argument("source", help="元フォント (.ttf / .otf)")
    ap.add_argument("-o", "--output", default=str(ROOT / "fonts" / "eva-matisse.woff2"),
                    help="出力先 WOFF2 (既定: fonts/eva-matisse.woff2)")
    args = ap.parse_args()

    try:
        from fontTools import subset
    except ImportError:
        print("fonttools が要ります: pip install fonttools brotli", file=sys.stderr)
        return 1

    text = collect_chars()
    print(f"収録文字数: {len(text)}")

    font = subset.load_font(args.source, subset.Options())
    opts = subset.Options(
        flavor="woff2",
        layout_features="*",
        name_IDs="*",
        notdef_outline=True,
        recommended_glyphs=True,
    )
    # Fontworks 製フォントの gasp テーブルは fontTools が解釈できない
    # 余分なデータを含むことがあるため、Web 表示に不要な gasp は落とす
    opts.drop_tables = list(opts.drop_tables) + ["gasp"]
    ss = subset.Subsetter(options=opts)
    ss.populate(text=text)
    ss.subset(font)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    font.save(str(out))
    print(f"生成: {out} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
