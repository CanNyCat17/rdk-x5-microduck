# 用 Python 复盘机器鸭日志

400 帧里，颈部目标与回读相差最大的是哪一帧？只用 Python 3.10 或更高版本和[仓库中的公开日志](../../milestone_telemetry.json)就能复算。无需联网、安装第三方包或连接机器人。

![上图对照目标与回读，中图显示绝对差，下图显示最低电压字段。横轴为真实帧号。](examples/telemetry.svg)

## 从仓库根目录开始

```sh
python tools/telemetry/duck_log_review.py
python tools/telemetry/plot_phases.py --out telemetry-out
```

第一条命令打印统计结果。第二条把汇总、分阶段表和图写进新目录。打开 `telemetry-out/telemetry.svg`，悬停数据点可查帧号和相对时间。再次运行时换一个输出目录，避免覆盖前次结果。Windows 可按本机环境将 `python` 换成 `py -3` 或 `python3.12`。

**示例输出**　[JSON 汇总](examples/summary.json) · [分阶段 CSV](examples/phases.csv) · [SVG 曲线](examples/telemetry.svg)

## 怎样读结果

| 指标 | 本例 | 解释 |
| --- | ---: | --- |
| 已记录采样点 | 41 / 400 | 帧号为 0、10、…、390、399。连线仅辅助阅读。 |
| 平均绝对差 | 4.7317 | 194 个原始计数除以 41 个观测点，每点等权。 |
| 最大绝对差 | 15 | 帧 230，目标 2850、回读 2865，此时电压字段为 4.1。 |
| minimum_voltage 最低字段值 | 3.7 | 帧 190，此时绝对差为 8。 |

两个极值出现在不同帧。同一阶段出现这两项记录，不能证明供电造成了误差。计数未经标定，不能直接换算为角度。样本无法证明未采样帧的表现或整机行走稳定性。

## 分析自己的同格式文件

```sh
python tools/telemetry/duck_log_review.py "my-log.json" --json
python tools/telemetry/plot_phases.py "my-log.json" --out "my-results"
```

保留顶层 `status` 和非空 `telemetry` 数组。每个观测点应包含 `frame`、`total`、`elapsed_s`、`phase`、`neck_target`、`neck_actual` 和 `minimum_voltage`。两个脚本都检查帧号顺序、时间、字段类型和总帧数。采样节奏及完成状态提示见 JSON 的 `notes`。绘图脚本用 SQLite 另算分阶段统计，CSV 中并列的帧号用竖线分开。

## 运行测试

```sh
python tools/telemetry/duck_log_review.py --self-test
python tools/telemetry/test_inputs.py
```

前三项用合成数据核对并列值、异常数据和稀疏采样。后三项检查重复帧、缺失回读字段，以及从其他目录复算三份示例并防止覆盖。所有测试都在本机离线运行。
