"""核对两份 15 轴通信记录，生成可复核的中文对比报告。"""

from datetime import datetime
from html import escape
from sys import float_info


_IDS = tuple(str(i) for i in range(1, 16))
_ERRORS = {"timeout": "超时", "bad_id": "编号异常", "bad_checksum": "校验和错误", "bad_length": "长度异常"}


def _require(ok, field):
    if not ok:
        raise ValueError(f"记录缺失或格式错误：{field}")


def _integer(x, minimum=0):
    return type(x) is int and x >= minimum


def _number(x):
    return type(x) in (int, float) and 0 <= x <= float_info.max


def _summarize(data, setup):
    _require(isinstance(data, dict) and data.get("setup") == setup, "方案顺序应为分立、HAT")
    _require(_integer(data.get("schema")) and data["schema"] == 1, "格式版本")
    _require(data.get("source") in ("simulation", "serial"), "数据来源")
    for key, name in (("condition", "工况"), ("revision", "版本"), ("timestamp", "时间戳")):
        value = data.get(key)
        _require(isinstance(value, str) and value.strip() and value.isprintable(), name)
    stamp = data["timestamp"]
    try:
        datetime.fromisoformat(stamp[:-1] + "+00:00" if stamp.endswith("Z") else stamp)
    except ValueError as exc:
        raise ValueError("时间戳格式错误") from exc
    _require("T" in stamp or " " in stamp, "时间戳应含时刻")
    _require(_integer(data.get("baud")) and data["baud"] == 1_000_000, "波特率")
    _require(_integer(data.get("period_ms"), 1), "周期")
    n, samples = data.get("rounds"), data.get("samples")
    _require(_integer(n, 1) and isinstance(samples, list) and len(samples) == n, "轮次")
    missing = dict.fromkeys(_IDS, 0)
    errors = dict.fromkeys(_ERRORS, 0)
    elapsed, volts, temps = [], [], []
    complete = status = error = 0
    for i, row in enumerate(samples, 1):
        label = f"第 {i} 轮"
        _require(isinstance(row, dict) and _integer(row.get("round")) and row["round"] == i, label)
        _require(_number(row.get("elapsed_ms")), label + "耗时")
        elapsed.append(row["elapsed_ms"])
        counts, axes = row.get("errors"), row.get("axes")
        _require(isinstance(counts, dict), label + "通信异常")
        for key, name in _ERRORS.items():
            _require(_integer(counts.get(key)), label + name)
            errors[key] += counts[key]
        _require(isinstance(axes, dict) and axes.keys() == missing.keys(), label + "轴编号应为 1 至 15")
        complete += all(v is not None for v in axes.values())
        for sid, reply in axes.items():
            if reply is None:
                missing[sid] += 1
                continue
            axis = f"{label} {sid} 号轴"
            _require(isinstance(reply, dict) and _number(reply.get("voltage_v")), axis + "电压")
            for key in ("temp_c", "status", "error"):
                _require(_integer(reply.get(key)) and reply[key] <= 255, axis + "温度或状态字节")
            volts.append(reply["voltage_v"])
            temps.append(reply["temp_c"])
            status += reply["status"] != 0
            error += reply["error"] != 0
    elapsed.sort()
    return {
        "rate": 100 * len(volts) / (15 * n), "complete": complete,
        "p95": elapsed[(95 * n - 1) // 100],
        "over": sum(t > data["period_ms"] for t in elapsed),
        "status": status, "error": error, "low": min(volts, default=None),
        "peak": max(temps, default=None), **errors, **missing,
    }


def _literal(value):
    return "<code>" + escape(value).replace("|", "&#124;").replace("`", "&#96;") + "</code>"


def render_report(base: dict, hat: dict) -> str:
    """只比较同源、同工况、同采集设置的分立与 HAT 记录。"""
    a, b = _summarize(base, "discrete"), _summarize(hat, "hat")
    for key, name in (("source", "来源"), ("condition", "工况"), ("period_ms", "周期"),
                      ("baud", "波特率"), ("rounds", "轮次")):
        if base[key] != hat[key]:
            raise ValueError(f"两组记录的{name}不一致，不能比较")
    note = ("**模拟数据，仅用于验证工具，不代表硬件实测。**" if base["source"] == "simulation"
            else "**串口实测，仅反映所记录工况下的通信和舵机遥测。**")
    lines = [
        "# 分立方案与 HAT 的 15 轴通信对比", "", note, "",
        f"工况 {_literal(base['condition'])}，每组 {base['rounds']} 轮，周期 {base['period_ms']} 毫秒，"
        f"波特率 {base['baud']}。", "",
        f"- 分立方案 {_literal(base['revision'])}，采集时间 {_literal(base['timestamp'])}",
        f"- HAT {_literal(hat['revision'])}，采集时间 {_literal(hat['timestamp'])}", "",
        "| 指标 | 分立方案 | HAT | 差值（HAT 减分立） |", "| --- | ---: | ---: | ---: |",
    ]

    if base["source"] == "simulation":
        labels = {"none": "无故障", "drop": "丢包", "checksum": "校验和错误",
                  "duplicate": "重复", "reorder": "乱序", "length": "长度异常", "truncated": "截断"}
        notes = ["模拟耗时仅计本机处理时间，未模拟串口线速和等待时长。"]
        for title, source in (("分立", base), ("HAT", hat)):
            fault = source.get("fault")
            _require(isinstance(fault, str) and fault in labels, "模拟故障")
            axis, every = source.get("axis"), source.get("every")
            _require(_integer(axis, 1) and axis <= 15 and _integer(every, 1), "模拟参数")
            detail = "" if fault == "none" else f"，每 {every} 轮对 {axis} 号轴注入"
            notes.append(f"- {title}模拟为{labels[fault]}{detail}")
        lines[4:4] = notes + [""]

    def metric(key, name, digits=0, unit="", delta_unit=""):
        x, y = a[key], b[key]
        spec = f".{digits}f" if digits else "d"

        def display(value):
            return "无数据" if value is None else f"{value:{spec}}{unit}"

        delta = "—" if x is None or y is None else f"{y - x:+{spec}}{delta_unit}"
        lines.append(f"| {name} | {display(x)} | {display(y)} | {delta} |")

    metric("rate", "有效回包率", 2, "%", " 个百分点")
    metric("complete", "完整轮数")
    metric("p95", "P95 耗时（毫秒）", 3)
    metric("over", "超过周期的轮数")
    for key, name in _ERRORS.items():
        metric(key, f"通信异常 · {name}（次）")
    metric("status", "状态寄存器非零（包）")
    metric("error", "应答错误字节非零（包）")
    metric("low", "最低遥测电压（伏）", 2)
    metric("peak", "遥测温度峰值（摄氏度）")
    lines.extend(["", "## 各轴缺失回包", "", "| 支路与编号 | 分立方案 | HAT | 差值（HAT 减分立） |",
                  "| --- | ---: | ---: | ---: |"])
    for i, sid in enumerate(_IDS):
        metric(sid, f"{('左腿', '右腿', '头颈及嘴')[i // 5]} {sid.zfill(2)}")
    lines.extend([
        "", "有效回包率按收到的有效回复数除以轮数和轴数的乘积计算。有状态告警的有效回复仍计入，"
        "两类非零字节分别计数。完整轮要求 15 轴均有回复。通信异常按记录的事件数累计，可能与缺包数不同。",
        "", "P95 取耗时升序排列后第 95% 位置向上取整的样本。电压和温度仅统计已收到的回复。"
        "舵机遥测无法替代示波器测得的瞬态压降，也无法反映接头温升。本报告不作硬件验收判定。", "",
    ])
    return "\n".join(lines)
