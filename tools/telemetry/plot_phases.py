"""Independent SQL aggregation and self-contained SVG. No device or network access."""
import argparse
import csv
from html import escape
import json
import math
from pathlib import Path
import sqlite3

from duck_log_review import SAMPLE, analyze

NAMES = {"PREPARE_EXACT_R3": "准备", "EXACT_SENT_TARGET_PREFIX": "原始目标前段",
         "GENERATED_SMOOTH_R3": "平滑过渡", "FINAL_R3_HOLD": "保持"}
COLS = ["phase", "first_frame", "last_frame", "samples", "sum_abs_error", "mean_abs_error",
        "max_abs_error", "max_error_frames", "min_voltage_field", "min_voltage_frames"]


def aggregate(rows):
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE t(f INTEGER PRIMARY KEY, phase TEXT, err INTEGER, v REAL)")
        db.executemany("INSERT INTO t VALUES (:frame,:phase,abs(:neck_target-:neck_actual),:minimum_voltage)", rows)
        result = []
        for (phase,) in [(None,)] + db.execute("SELECT phase FROM t GROUP BY phase ORDER BY min(f)").fetchall():
            where = " WHERE (? IS NULL OR phase=?)"
            lo, hi, n, s, avg, peak, low = db.execute(
                "SELECT min(f),max(f),count(*),sum(err),avg(err),max(err),min(v) FROM t" + where,
                (phase, phase)).fetchone()
            def tied(key, value):
                query = "SELECT f FROM t" + where + " AND " + key + "=? ORDER BY f"
                return "|".join(str(f) for f, in db.execute(query, (phase, phase, value)))
            result.append([phase or "ALL", lo, hi, n, s, f"{avg:.4f}", peak, tied("err", peak), low, tied("v", low)])
        return result
    finally:
        db.close()


def scale(values, step):
    low = math.floor(min(values) / step) * step
    high = math.ceil(max(values) / step) * step
    return low, max(high, low + step)


def render(rows, stats):
    navy, teal, orange, plum, gray = "#143553", "#007969", "#bb4a1e", "#714d98", "#486479"
    left, right = 122, 1146
    total = rows[0]["total"]
    x = lambda f: left + (right - left) * f / max(1, total - 1)
    a = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 920" width="1200" height="920" role="img" aria-labelledby="title description">',
         '<title id="title">RDK X5 Duck · 颈部目标与回读</title>',
         f'<desc id="description">{total} 帧中的 {len(rows)} 个稀疏采样点。依次为颈部计数、绝对差、最低电压字段。</desc>',
         '<style>text{font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif;font-variant-numeric:tabular-nums}circle:hover{stroke:#10283e;stroke-width:2;r:5px}</style>',
         '<rect width="1200" height="920" fill="white"/>']

    def label(xx, yy, value, size=16, color=gray, anchor="start", weight=400):
        a.append(f'<text x="{xx:.2f}" y="{yy:.2f}" fill="{color}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(value))}</text>')

    def line(x1, y1, x2, y2, color="#d9e5eb", w=1):
        a.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{w}"/>')

    label(46, 43, "RDK X5   /   DUCK     ·     TELEMETRY", 16, teal, weight=700)
    label(46, 89, "颈部目标与回读", 35, navy, weight=700)
    label(right, 49, f'{len(rows)} 个稀疏采样点   /   日志声明 {total} 帧', 21, navy, "end", 700)
    label(right, 85, f"按采样点等权    ·    平均绝对差 {stats[0][5]} 个原始计数", 18, gray, "end")
    line(46, 112, right, 112)
    label(46, 148, "01   颈部位置   /   原始计数", 20, navy, weight=700)
    for xx, name, color in [(888, "目标", navy), (1030, "回读", teal)]:
        line(xx, 141, xx+32, 141, color, 3)
        label(xx+42, 147, name, 17, color)
    label(46, 438, "02   目标与回读的绝对差   /   原始计数", 20, navy, weight=700)
    label(46, 647, "03   minimum_voltage   /   日志字段值", 20, navy, weight=700)
    target = [r["neck_target"] for r in rows]
    actual = [r["neck_actual"] for r in rows]
    err = [abs(i-j) for i, j in zip(target, actual)]
    vol = [r["minimum_voltage"] for r in rows]
    intervals = [i for i, r in enumerate(rows) if not i or r["phase"] != rows[i-1]["phase"]] + [len(rows)]
    ticks = [round((total-1) * i / 8) for i in range(9)]
    if total == 400:
        ticks = [*range(0, 400, 50), 399]
    panels = [(196, 394, scale(target+actual, 20), [(target, navy, "目标"), (actual, teal, "回读")]),
              (462, 598, (0, max(4, math.ceil(max(err)/4)*4)), [(err, orange, "绝对差")]),
              (672, 800, scale(vol, .2), [(vol, plum, "minimum_voltage")])]
    for idx, (top, bottom, (low, high), series) in enumerate(panels):
        y = lambda v: bottom - (v-low) * (bottom-top) / (high-low)
        for j, (start, end) in enumerate(zip(intervals, intervals[1:])):
            xx = x(rows[start]["frame"])
            stop = x(rows[end]["frame"]) if end < len(rows) else right
            bg = ["#f1f6fa", "#e6f6f0"][j % 2]
            a.append(f'<rect x="{xx:.2f}" y="{top}" width="{stop-xx:.2f}" height="{bottom-top}" fill="{bg}"/>')
            phase = rows[start]["phase"]
            name = NAMES.get(phase, phase)
            if not idx and (stop-xx) > 16*len(name):
                label((xx+stop)/2, 183, name, 15, teal, "middle", 600)
        for f in sorted(set(ticks)):
            line(x(f), top, x(f), bottom)
        num = 6 if not idx else 4
        for k in range(num+1):
            val = low + k*(high-low)/num
            line(left, y(val), right, y(val))
            label(left-16, y(val)+5, f"{val:g}", 15, gray, "end")
        for values, color, name in series:
            pts = " ".join(f'{x(r["frame"]):.2f},{y(v):.2f}' for r, v in zip(rows, values))
            a.append(f'<polyline fill="none" stroke="{color}" stroke-linejoin="round" stroke-width="2.5" points="{pts}"/>')
            for r, v in zip(rows, values):
                f = r["frame"]
                title = escape(f'帧 {f} · {r["elapsed_s"]:.3f} s · {r["phase"]} · {name} {v}')
                a.append(f'<circle data-frame="{f}" cx="{x(f):.2f}" cy="{y(v):.2f}" r="3.6" fill="{color}" stroke="white" stroke-width="1"><title>{title}</title></circle>')
        if idx:
            val = max(err) if idx == 1 else min(vol)
            f = rows[values.index(val)]["frame"]
            desc = "最大绝对差" if idx == 1 else "最低字段值"
            label(right, top-23, f"{desc} {val:g}   ·   帧 {f}（首个）", 17, color, "end", 700)
            a.append(f'<circle cx="{x(f):.2f}" cy="{y(val):.2f}" r="8" fill="none" stroke="{color}" stroke-width="2"/>')
    for f in sorted(set(ticks)):
        label(x(f), 829, f, 16, gray, "middle")
    label(46, 829, "帧号", 16, navy)
    line(46, 851, right, 851)
    label(46, 883, "横轴为原始帧号，连线仅帮助读图。悬停圆点可查样本。未采样帧的读数未知，两个极值不足以判定供电故障。", 17)
    return "\n".join(a+["</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=SAMPLE)
    parser.add_argument("--out", type=Path, default=Path("telemetry-out"),
                        help="写入新目录，默认使用当前目录下的 telemetry-out")
    args = parser.parse_args()
    try:
        data = json.loads(args.path.read_text(encoding="utf-8-sig"))
        summary = analyze(data)
        rows = data["telemetry"]
        # Avoid formulas in CSV and a collision with the overall row.
        for phase in summary["phases"]:
            if phase == "ALL" or phase.lstrip().startswith(("=", "+", "-", "@")):
                raise ValueError("导出时请使用普通文本阶段名，ALL 保留给汇总行")
        stats = aggregate(rows)
        svg = render(rows, stats)
        args.out.mkdir(exist_ok=False, parents=True)
        with (args.out / "phases.csv").open("w", encoding="utf-8", newline="") as f:
            wr = csv.writer(f, lineterminator="\n")
            wr.writerow(COLS)
            wr.writerows(stats)
        (args.out / "telemetry.svg").write_text(svg, encoding="utf-8", newline="\n")
        (args.out / "summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    except FileExistsError:
        parser.error(f"目录已存在，请用 --out 指定新目录：{args.out}")
    except (ValueError, OSError, OverflowError, sqlite3.Error) as error:
        parser.error(str(error))
    for group in stats:
        print(*group)


if __name__ == "__main__":
    main()
