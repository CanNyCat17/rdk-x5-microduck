[![RDK X5 Duck · 自研 X5 HAT 首版设计中。图为 2S 航模电池分立样机正背面，2026 年 11 月 6 日实拍，早于新线束验证](docs/images/duck-2s.svg)](docs/CURRENT_PROTOTYPE.md)

<h2 align="center">RDK X5 Duck｜从&#8288;零&#8288;搭&#8288;建&#8288;一&#8288;台&#8288;机&#8288;载&#8288;机&#8288;器&#8288;鸭</h2>

<div align="center">

**共同开发者 [CanNyCat](https://github.com/CanNyCat17) × [WilliTourt](https://github.com/WilliTourt)** <sub>·&nbsp;AI&nbsp;辅&#8288;助&#8288;开&#8288;发&nbsp;**OpenAI&nbsp;Codex**</sub>

</div>

<div align="center">

**[实机演示](#版本与实机证据)** · **[快速开始](#选一个入口开始)** · **[仿真体验](SIMULATION.md)** · **[完整手册](docs/FULL_SOLUTION.md)**<br>
[采购](docs/PROCUREMENT.md) → [机械结构](mechanical/README.md) → [装配教程](ASSEMBLY.md) → [软件部署](DEPLOYMENT.md)

</div>

**当前以 [2S 航模电池版](docs/CURRENT_PROTOTYPE.md) 为基础。** 现在可按 [FT 分立方案](docs/FIRST_RUN.md)复刻。为减少外挂和接线，正为完整的 RDK X5 设计一块集成降压、舵机通信和三路配电的专用 HAT。

> **[X5 HAT 硬件进度](hardware/)**　首板待打样<br>
> [更新进度](https://github.com/CanNyCat17/rdk-x5-microduck/edit/main/hardware/README.md) · [上传图片](https://github.com/CanNyCat17/rdk-x5-microduck/upload/main/hardware) · [接口](docs/X5_HAT.md) · [开发进度](ROADMAP.md)

**实机进展**　X5 独立运行控制程序，已完成 15 轴联调和 IMU 读取。2S 供电、Hub 和新线束已分别验证，稳定行走待验证。

## 选一个入口开始

**先确认机型。** 陆吾 XGO-Duck 先看[原机编号与换板条件](docs/X5_REPLICATION.md)，保留原编号，请勿直接运行 FT 程序。

<table>
<tr>
<th width="50%">电脑体验</th>
<th width="50%">FT 实机复刻</th>
</tr>
<tr>
<td width="50%" align="center" valign="top"><a href="simulation/media/ft-joint-teaching.mp4"><img src="simulation/media/ft-reference.png" width="100%" alt="MuJoCo 教学模型，点击查看关节实验录像"></a></td>
<td width="50%" align="center" valign="top"><a href="ASSEMBLY.md"><img src="docs/assembly/ft_left_leg_reference.png" width="100%" alt="FT 左腿装配关系，点击查看装配教程"></a></td>
</tr>
<tr>
<td align="center"><a href="#五条命令体验软件">控制台</a> · <a href="SIMULATION.md">仿真</a><br><a href="simulation/media/ft-joint-teaching.mp4"><strong>仿真录像</strong></a></td>
<td align="center"><a href="docs/BUILD_CHECKLIST.md">检查表</a> · <a href="HARDWARE.md">接线</a><br><a href="docs/FIRST_RUN.md"><strong>首次运行</strong></a></td>
</tr>
</table>

[参与 HAT 设计](#x5-hat-设计) · [提交复刻记录](https://github.com/CanNyCat17/rdk-x5-microduck/issues/new?template=build.yml) · [贡献指南](CONTRIBUTING.md)

<details>
<summary>查看全部六种起点与对应资料</summary>

| 你想做什么 | 从这里开始 | 你会得到什么 |
|---|---|---|
| 先看方案与成果 | [完整案例](docs/FULL_SOLUTION.md) / [当前单电源样机](docs/CURRENT_PROTOTYPE.md) / [双电池成功配置卡](docs/PROTOTYPE_CONFIGURATION.md) | 看懂系统架构、实际装载、成果与后续路线 |
| 没有硬件，先体验 | [软件DEMO](DEPLOYMENT.md) / [MuJoCo仿真](SIMULATION.md) | 控制台流程体验、FT模型与小幅关节仿真 |
| 从零购买、打印、复刻 | [采购清单](docs/PROCUREMENT.md) → [装配检查表](docs/BUILD_CHECKLIST.md) → [首次运行](docs/FIRST_RUN.md) | 从零件到自己的START与首次动作 |
| 已有 FT 鸭子，接入 X5 分立方案 | [硬件与接线](HARDWARE.md) → [部署](DEPLOYMENT.md) | 确认设备差异后接入公开D运行包 |
| 已有陆吾 XGO-Duck | [换板条件和关节编号对照](docs/X5_REPLICATION.md) | 先核对版本，保留原编号。尚未通过换板验证，请勿直接运行 FT 控制程序 |
| 改结构、软件或策略 | [参与开发](CONTRIBUTING.md) / [后续安排](ROADMAP.md) | 有输入输出与验收目标的研究入口 |

</details>

## 五条命令体验软件

从[固定Release](https://github.com/CanNyCat17/rdk-x5-microduck/releases/tag/v2026.10.27.1)下载并解压完整包，进入仓库根目录。使用Python 3.10或更新版本：

```sh
cd software
python -m pip install -r requirements-tested.txt
python -m unittest discover -s tests -v
python runtime.py plan --cycles 5
python app.py --demo --port 9194
```

打开 `http://127.0.0.1:9194/`，看到 `DEMO · 无硬件`。这里演示控制流程，不访问机器人。真实连接请从[首次运行教程](docs/FIRST_RUN.md)开始；需使用自己的串口、ID、模式、offset、START和IMU安装配置。

- **无硬件体验**　[预览控制流程](DEPLOYMENT.md#4-无硬件验证与页面预览) · [用 Python 分析真实日志](tools/telemetry/README.md) · [查看目标与回读曲线](tools/telemetry/examples/telemetry.svg)

## X5 HAT 设计

![从 FT 分立方案到专用 HAT，拟集成降压稳压、总线通信与三路配电，保留完整 RDK X5](docs/images/x5-hat-plan.svg)

**2026-12-25｜[Hub 和新线束已完成实机验证](progress/2026-12-25/README.md)。** CanNyCat 已把 [HAT 需求与接口说明](docs/X5_HAT.md)交给 WilliTourt，双方争取在 **2027 年 1 月 8 日前** 交接首版样板。先在 FT 版上实测，再评估陆吾改装。

**[X5 HAT 硬件进度](hardware/)** · **15 轴集成** · **[24 章手册](docs/FULL_SOLUTION.md)** · **[软硬件开源](#本版资料)**

## 完整框架

RDK X5运行机载Linux/Python程序，连接微雪 Bus Servo Adapter (A)、15轴飞特HD1910M与JY901S IMU。固定发布基线使用USB，当前样机保留USB与UART两种微雪通信接法，需与A/B档一致。电脑浏览器通过SSH隧道访问控制台。当前成功路线使用D相对目标序列和颈部时序配合；离线MuJoCo环境提供模型观察与关节实验，RL闭环为独立推进路线。

<details>
<summary>查看完整框架图及对应的历史配置</summary>

![硬件、软件、机载执行与仿真研究全景](docs/images/system-framework.png)

图中供电和USB链路对应已发布的双电池行走基线。当前样机IMU使用UART，微雪通信使用USB或显式选择的UART，实装与供电升级见[当前样机](docs/CURRENT_PROTOTYPE.md)和[单电源专章](docs/SINGLE_POWER_R9.md)。

</details>

## 版本与实机证据

[2S 样机正背面](docs/CURRENT_PROTOTYPE.md) · [供电验证记录](progress/2026-11-06/README.md) · [Hub 与线束实测进展](progress/2026-12-25/README.md)

11 月 6 日的[正面](media/20261106/front.jpg)和[背面](media/20261106/rear.jpg)实拍早于新线束验证。

<details>
<summary>历史资料 · 11 月原封面与 10 月录像</summary>

[RDK X5 Duck 11 月 6 日封面：航模电池方案验证成功](docs/images/duck-hero-20261106.png)

**[实拍](progress/2026-10-23/README.md) · [手册](docs/FULL_SOLUTION.md) · [源码](software/) · [仿真](SIMULATION.md) · [地瓜社区](https://forum.d-robotics.cc/t/topic/35728/1)**

<details>
<summary>查看已验证的双电池短距离前进视频与冻结版本</summary>

- **看实拍**　[双电池全机载短距离前进](progress/2026-10-23/README.md)采用历史目标片段与分段颈部控制。稳定行走与实机 RL 闭环仍待验证。
- **核对硬件差异**　对照[双电池配置](docs/PROTOTYPE_CONFIGURATION.md)与[单电源样机](docs/CURRENT_PROTOTYPE.md)。后者已验证 2S 航模电池与 5V UBEC 供电方案，行走结果分开记录。

| 版本 | 已有结果 | 下一步 |
|---|---|---|
| **当前单电源布局** | X5、电池、微雪全部机载；2S 航模电池 + 5V UBEC 供电已验证 | 以[已验证的 Hub 与线束](docs/NEXT_HARDWARE_BOM.md)为对照，测带载表现与步态重复性 |
| **10月23日双电池样机** | 已实现机载短距离前进，保留完整录像和成功参数 | 作为单电源与后续步态的历史对照 |
| **长距离与RL闭环** | 仿真、适配与离线准备持续推进 | 仍需当前装载下的实机验证 |

[![10月23日双电池样机全机载短距离前进](docs/images/video-cover.jpg)](media/20261023/onboard-short-walk.mp4)

[实拍与成功参数](progress/2026-10-23/README.md) · [固定Release v2026.10.27.1](https://github.com/CanNyCat17/rdk-x5-microduck/releases/tag/v2026.10.27.1)

固定版本保留原运行包、R8A制造文件及双电池成功基线。`main`继续更新单电源文档和进展；当前单电源布局不能借用这段视频作为带载行走验收。

成功单轮参数保持：启动0°、走动请求−30°、保持0秒、过渡0.2秒、提前收颈1.1秒、自动前/后反馈0。请求角度不等于实物实际角度，新机不能直接复用原型的绝对START。

</details>

</details>

## 当前验证状态

| 项目 | 已有结果 |
|---|---|
| 单电源机载样机 | 2S 航模电池 + 5V UBEC 供电、Hub 与线束分别验证完成，行走稳定性待验证 |
| 公开D运行包 | 离线检查，1/2/3/5轮与原运行器的位置包等价；本次文档升级未代跑实机 |
| 连续2/3/5轮 | 执行完整单轮后再下一轮，软件验证完成，多轮实机效果待验证 |
| FT教学仿真 | 模型加载与小幅关节实验；不作为成功D或RL走稳证明 |
| 结构、线束、长距离与RL闭环 | 已有单电源实装照片；继续新电源固定、活动净空与线束优化，再按[路线与验收目标](ROADMAP.md)推进行走 |
| 双电池全机载短距离前进 | 10月23日实拍；前段前进，展示末段站立，保留为历史对照 |

## 本版资料

| 类别 | 内容 |
|---|---|
| 硬件 | [BOM与接口](HARDWARE.md)、[采购与备件](docs/PROCUREMENT.md)、双电池基线与[单电源进展](docs/SINGLE_POWER_R9.md)、15轴方向表 |
| 结构 | [FT本体选定件与R8A改件](mechanical/README.md)、STEP/FCStd/STL、PLA与TPU可编辑打印工程、[详细装配](ASSEMBLY.md) |
| 软件 | [D公开运行包](software/README.md)、相对轨迹、分段颈部控制、独立IMU只读检查、[逐机部署](DEPLOYMENT.md) |
| 仿真 | [MuJoCo环境](SIMULATION.md)、FT教学模型、CPU小幅关节实验、模型来源与研究边界 |
| 实机证据 | [当前单电源样机正背面](docs/CURRENT_PROTOTYPE.md)、[11月6日供电记录与原始照片](progress/2026-11-06/README.md)；[10月23日双电池短距离视频与参数](progress/2026-10-23/README.md) |
| 复刻与共建 | [首次运行](docs/FIRST_RUN.md)、[检查表](docs/BUILD_CHECKLIST.md)、Issue模板、自动化测试、[贡献指南](CONTRIBUTING.md) |

## 社区与来源

**组织 Fork** [D-Robotics](https://github.com/D-Robotics/rdk-x5-microduck) · [DevSucceed](https://github.com/DevSucceed/rdk-x5-microduck)<br>
**社区收录** [Faceduck](https://thefaceduck.com/projects/rdk-x5-duck) · [Awesome&nbsp;Microduck](https://github.com/joeynyc/awesome-microduck#replicas-and-builds)

<details>
<summary><strong>项目分工与开源致谢</strong></summary>

**项目分工**

- **CanNyCat** 主导方案选型、整机装配与 Linux/Python 控制程序开发，负责 RDK X5 适配、15 轴舵机与 IMU 联调、实机测试及开源维护。
- **WilliTourt** 负责 X5 HAT 硬件设计、打样与调试，按需参与固件开发。双方共同验证和维护。
- **OpenAI&nbsp;Codex** 协助编写控制代码和测试用例，分析调试日志、排查问题、核对测试结果并整理复刻手册。

查看[贡献者名单与致谢](CONTRIBUTIONS.md)。

**开源致谢**

- [Pollen Robotics](https://github.com/pollen-robotics/microduck) 提供 Microduck 原型及[仿真与训练工具](https://github.com/pollen-robotics/microduck_rl)。
- 感谢机械行者 Robo 与 [fanhao375](https://github.com/fanhao375/microduck-replica-cad) 分享飞特版机械结构、可编辑 CAD 和装配资料。
- 感谢 D-Robotics（地瓜机器人）团队提供 RDK 平台资源与技术支持。

</details>

- **反馈复刻问题**　在 [Issues](https://github.com/CanNyCat17/rdk-x5-microduck/issues/new/choose) 或[地瓜社区原帖](https://forum.d-robotics.cc/t/topic/35728/1)附上版本、供电、失败步骤和脱敏日志。

在团队支持下，**CanNyCat（GitHub：CanNyCat17）主导项目推进与实机集成**。RDK X5 Duck是主线，陆吾 XGO-Duck 原机作为对照，改装适配待验证；[南瓜鸭外观互动副线](projects/pumpkin-duck/README.md)已于2026-10-30结项，未完成拓展仅保留设计。欢迎通过[地瓜社区](https://forum.d-robotics.cc/t/topic/35728/1)交流，或通过[Issues](https://github.com/CanNyCat17/rdk-x5-microduck/issues/new/choose)提交复刻记录和改进。

项目基于[Pollen Robotics Microduck](https://github.com/pollen-robotics/microduck)、[Microduck RL](https://github.com/pollen-robotics/microduck_rl)、[机械行者Robo / fanhao375 FT CAD](https://github.com/fanhao375/microduck-replica-cad)等开源成果。新增软件Apache-2.0；机械与相应媒体按CC BY-NC-SA4.0等分类许可使用，详见[NOTICE](NOTICE.md)。

推荐复刻使用上方固定Release；`main`为开发分支。[历史研发记录](BUILD_LOG.md)、[踩坑经验](PITFALLS.md)、[9月源码归档](microduck-source-20260929.zip)保留供研究，新部署统一进入 `software/`。

2026-12-04 为此前计划的演示目标日期，实际进展以[实机记录](progress/2026-10-23/README.md)和[样机说明](docs/CURRENT_PROTOTYPE.md)为准。RDK X5 采用外挂方案，暂不推进翻跟头等高冲击动作。

## 南瓜鸭活动副线已结项 · 2026-10-30

**[南瓜鸭 · Pumpkin Duck Garden 结项档案](projects/pumpkin-duck/README.md)**：保留白色南瓜面具、实物瓜园、Web / UE5 展示与面具 STEP/STL 快照。视觉/语音软件、桌面机械驱动适配和全场实物互动未完成；[面具用途与瓜园互动拓展](projects/pumpkin-duck/EXTENSIONS.md)仅作设计留档，不再安排后续开发。本体主线按当前电源、结构与行走路线继续，既有固定 Release 不变。

[返回顶部](#rdk-x5-duck从零搭建一台机载机器鸭)
