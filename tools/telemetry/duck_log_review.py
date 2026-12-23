#!/usr/bin/env python3
"""离线复盘 RDK X5 Duck 的里程碑日志。仅用 Python 3.10+ 标准库。

在仓库根目录运行 python tools/telemetry/duck_log_review.py
其他路径可用 python tools/telemetry/duck_log_review.py path/to/log.json --json
运行合成样本测试用 python tools/telemetry/duck_log_review.py --self-test

参考数据 https://github.com/CanNyCat17/rdk-x5-microduck/blob/main/milestone_telemetry.json
Git blob 1418e37f77b3538351d9381bab5fbec7e77fb4c8
只读本地 JSON，无需串口、网络或机器人。退出码 0 表示分析完成，1 表示自测失败，
2 表示参数或输入无效。采样间隔提示不影响退出码，自动检查可读取 JSON 的 notes。
"""

import argparse
import json
import math
import statistics
import unittest
from pathlib import Path

SAMPLE = Path(__file__).resolve().parents[2] / "milestone_telemetry.json"


def summarize(rows):
    """按采样点等权计算，保留全部并列极值的原始帧号。"""
    errors = [abs(r["neck_target"] - r["neck_actual"]) for r in rows]
    peak = max(errors)
    low = min(r["minimum_voltage"] for r in rows)
    return {
        "samples": len(rows),
        "mean_abs_error": round(statistics.mean(errors), 4),
        "max_abs_error": peak,
        "max_error_frames": [r["frame"] for r, e in zip(rows, errors) if e == peak],
        "min_voltage_field": low,
        "min_voltage_frames": [r["frame"] for r in rows if r["minimum_voltage"] == low],
    }


def analyze(data):
    rows = data.get("telemetry") if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError("需要非空的 telemetry 数组")
    phases, notes = {}, []
    total, last_frame, last_time = None, -1, -1
    for i, row in enumerate(rows):
        location = f"telemetry[{i}]"
        if not isinstance(row, dict):
            raise ValueError(f"{location} 需要一个对象")
        phase = row.get("phase")
        if not isinstance(phase, str) or not phase.strip():
            raise ValueError(f"{location} 缺少有效的 phase")
        for key in ("frame", "total", "neck_target", "neck_actual"):
            if type(row.get(key)) is not int:  # 排除布尔值，避免把 true 当成 1
                raise ValueError(f"{location} 的 {key} 需要整数")
        for key in ("elapsed_s", "minimum_voltage"):
            value = row.get(key)
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError(f"{location} 的 {key} 需要有限数值")
        if total is None:
            total = row["total"]
        frame, elapsed = row["frame"], row["elapsed_s"]
        if row["total"] != total or not 0 <= frame < total:
            raise ValueError(f"{location} 总帧数不一致或帧号越界")
        if frame <= last_frame or elapsed < 0 or elapsed < last_time:
            raise ValueError(f"{location} 帧号重复、乱序或时间异常")
        phases.setdefault(phase, []).append(row)
        last_frame, last_time = frame, elapsed

    # 只比较公开样本的记录节奏。其他记录器可能采用不同采样策略。
    frames = [r["frame"] for r in rows]
    if frames[0] != 0 or frames[-1] != total - 1:
        notes.append("首帧或末帧未采样，统计仅覆盖已有记录。")
    if total == 400 and frames != [*range(0, 400, 10), 399]:
        notes.append("采样帧序列与公开的 400 帧样本不同，请核对采样策略或记录完整性。")
    if data.get("status") != "completed":
        notes.append("日志未标记为 completed，请确认执行状态。")
    return {
        "total_frames": total,
        "overall": summarize(rows),
        "phases": {name: summarize(group) for name, group in phases.items()},
        "notes": notes,
    }


def show(result):
    print(f"日志声明 {result['total_frames']} 帧，记录 {result['overall']['samples']} 个采样点。")
    print("按采样点统计颈部目标与回读的绝对差，单位为原始计数。并列时显示首帧。")
    for name, group in [("全部", result["overall"]), *result["phases"].items()]:
        print(f"\n{name}（{group['samples']} 点）")
        print(f"  绝对差均值 {group['mean_abs_error']:.2f}，"
              f"最大 {group['max_abs_error']}（帧 {group['max_error_frames'][0]}）")
        print(f"  minimum_voltage 最小值 {group['min_voltage_field']}"
              f"（帧 {group['min_voltage_frames'][0]}）")
    print("\n仅描述已记录样本，未采样帧的极值未知。仅凭这份日志无法判断故障原因。")
    for note in result["notes"]:
        print("注意：", note)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(frame=i, total=3, elapsed_s=i / 10, phase=phase,
                 neck_target=10, neck_actual=actual, minimum_voltage=v)
            for i, (phase, actual, v) in enumerate([("A", 8, 4.2), ("A", 12, 4.1), ("B", 10, 4.0)])
        ]
        self.data = dict(status="completed", telemetry=self.rows)

    def test_phases_and_ties(self):
        result = analyze(self.data)
        self.assertEqual(result["notes"], [])
        self.assertEqual(result["overall"]["mean_abs_error"], 1.3333)
        self.assertEqual(result["overall"]["min_voltage_frames"], [2])
        self.assertEqual(result["phases"]["A"]["max_error_frames"], [0, 1])
        self.assertEqual(result["phases"]["A"]["min_voltage_field"], 4.1)

    def test_bad_data(self):
        for patch in ({"frame": 0}, {"total": 2}, {"elapsed_s": -1},
                      {"neck_actual": None}, {"minimum_voltage": float("nan")}, {"phase": ""}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                analyze({"telemetry": [self.rows[0], {**self.rows[1], **patch}]})
        with self.assertRaises(ValueError):
            analyze({"telemetry": []})

    def test_sparse_sampling(self):
        self.data["telemetry"] = [dict(self.rows[0], total=400, frame=f, elapsed_s=f / 50)
                                  for f in [*range(0, 400, 10), 399]]
        self.assertFalse(analyze(self.data)["notes"])
        self.data["telemetry"].pop(3)
        self.assertTrue(analyze(self.data)["notes"])


def main():
    parser = argparse.ArgumentParser(description="离线查看 Duck 颈部跟随差值与电压字段")
    parser.add_argument("path", nargs="?", type=Path, default=SAMPLE,
                        help="里程碑 JSON 文件路径")
    parser.add_argument("--json", action="store_true", help="输出 JSON，包含所有并列帧")
    parser.add_argument("--self-test", action="store_true", help="仅运行合成样本测试")
    args = parser.parse_args()
    if args.self_test:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(ReviewTests)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    try:
        result = analyze(json.loads(args.path.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError, OverflowError) as error:
        parser.error(f"{args.path} 读取或分析失败，{error}")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        show(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
