# 用 RDK X5 复刻 Microduck｜两种起点

**首版目标**是交付一块 X5 专用 HAT 和一套能独立完成首次动作的资料。开发者拿到板后，尽量只需固定、插线、部署和标定。HAT 尚未打样，以下是设计和验收计划。当前可用的是[分立方案](CURRENT_PROTOTYPE.md)。

| 手里已有 | 计划补齐 | 首次复刻要验证什么 |
|---|---|---|
| FT 版 Microduck 结构、15 个 HD1910M、匹配的电池及充电器、完整 RDK X5 | HAT、对应支架与配线、适配版软件。按最终 BOM 确认是否还需外接 IMU | 对照原微雪转接板、Hub 和外置稳压模块，记录少了几根线、节省多少时间 |
| 陆吾 XGO-Duck 整机和 RDK X5 | 拟配同款 HAT、可拆支架、必要的防呆转接线和软件配置。确认 IMU 方案，原电源另验 | 保留鸭身与 15 个舵机，替换 UNO Q 和原扩展板。全程不剪线、不改原 ID、不破坏壳体，能装回原机 |

**采购建议**　从零搭建可按[采购清单](PROCUREMENT.md)在淘宝等渠道分项询价，结构可自行打印或委托加工。先确认结构版本、舵机料号、配线和电源。陆吾的[电子套件说明](https://github.com/LuwuDynamics/xgoduck_hardware/blob/064a2f71b8b2331d1d9ef809a59ee524575a1692/README_CN.md)与完整机器鸭有区别，采购前逐项核对清单。适配验证完成前，不建议为迁移专门购买套件。

## 为什么值得做陆吾适配

两套机器都源自 Microduck。陆吾的[公开 BOM](https://github.com/LuwuDynamics/xgoduck_hardware/blob/064a2f71b8b2331d1d9ef809a59ee524575a1692/docs/BOM.md)确认使用 15 个 HD-1910-C001 / HD1910M、1 Mbit/s 总线，与本机有共同基础。优先复用已装好的躯干和关节，可省去重打整套结构、拆装舵机的工作。能否保留原装线束、电池和外壳，须按具体版本验证。

| 检查项 | 已核实的差异 | 首版处理方式 |
|---|---|---|
| 主控及固定 | 陆吾用 Arduino UNO Q 加专用扩展板，STM32 处理舵机与传感器。按[V1.1 制板文件](https://github.com/LuwuDynamics/xgoduck_hardware/blob/064a2f71b8b2331d1d9ef809a59ee524575a1692/PCBA/ProductionDocuments/GeberFile/ArduinoUnoQV1.1.GM1)的外形坐标估算，扩展板约 68.6 × 53.3 mm。[X5 规格书](https://archive.d-robotics.cc/downloads/hardware/rdk_x5/RDX%20X5.pdf)给出的整板尺寸为 85 × 56 × 20 mm | 两者是不同板件，板框尺寸不能代替安装空间。先量原固定点，用 X5 加 HAT 等高模型试装可拆支架，查散热、重心、插拔和髋颈净空 |
| 接头与线序 | [V1.1 BOM](https://github.com/LuwuDynamics/xgoduck_hardware/blob/064a2f71b8b2331d1d9ef809a59ee524575a1692/PCBA/BOM/ArduinoUnoQV1.1.xlsx)列出 P1/P2/P3 为 292253-3。本机已有 5264 转 AMP2.0 线。[旧板说明](https://github.com/LuwuDynamics/xgoduck_hardware/blob/064a2f71b8b2331d1d9ef809a59ee524575a1692/PCBA/archive/pre-V1.1/README.md)记录 U3/U4/U5 曾有信号与地对调问题 | 先认板号，断电测每条线两端的信号、电源、地。旧线可能已经交叉，不能照搬旧板换线方法。按实测配有标识的转接线，另核载流和压降 |
| 舵机编号 | [陆吾装配指南](https://github.com/LuwuDynamics/xgoduck_hardware/blob/064a2f71b8b2331d1d9ef809a59ee524575a1692/docs/BUILD_GUIDE.md)使用 10–14、20–24、30–34，嘴为 34。[本机程序](../software/contract.py)读 01–15，嘴为 15，位置包只写 01–14。**同号可能对应不同关节** | 新增独立软件配置，逐关节核对物理 ID、方向、模式、偏移和限位。单读、同步读、写入保护和位置包同时适配，先离线测试拒绝重复 ID、缺轴和嘴部误写。当前程序不能直接驱动原编号陆吾机 |
| IMU 与标定 | 陆吾[V1.1 板](https://github.com/LuwuDynamics/xgoduck_hardware/blob/064a2f71b8b2331d1d9ef809a59ee524575a1692/PCBA/README_CN.md)的 QMI8658A 随原板拆下。本机[软件](../software/imu.py)读串口 JY901S | 首版明确随板 IMU 或外接件，验证驱动、坐标轴、时序和安装方向。重新采集本机 START，不套用其他机器的零位或步态 |
| 电池与供电 | 陆吾清单列 18650 电池包与 XH 接口。本机验证的是 2S 航模电池和外置 5V UBEC | 核对电池保护、极性、线径、放电能力和充电器。按[电源评审要求](X5_HAT.md)分路测电流、压降及温升。不把原电池直接接 X5，不沿用未经验证的充电路径 |

## 如何判断可以推荐给开发者

1. **先做可逆试装。** 记录机身版、板号、原线序和原配置，保留原件。断电验证支架和转接线，明确还需哪些零件。首轮仅覆盖基础运动，音视频附件另测。
2. **再做上电验证。** 电源及保护单独通过后，分支只读核对 15 轴，核对 IMU。映射、写入保护和标定全部通过后，在支撑下做小幅动作，再按 [HAT 验收表](X5_HAT.md)做整机带载测试。出现异常、掉线或干涉立即停测。
3. **最后请他人复刻。** 从齐套开箱计时，到独立完成首次受控动作结束。记录额外采购、改线、求助、耗时与失败步骤。陆吾机另做恢复原控制系统的回归测试。仅对通过的具体组合发布适配结论。

| 组合 | 资料核对 | 安装与接线 | 整机带载 | 独立复刻 |
|---|---|---|---|---|
| FT 基准机 + X5 HAT | 已有分立样机对照 | 待打样 | 待测 | 待测 |
| XGO-Duck + X5 HAT | 已比对公开资料，待确认实物版本 | 待试装 | 待测 | 待测 |

记录模板可直接粘贴到[复刻反馈](https://github.com/CanNyCat17/rdk-x5-microduck/issues/new?template=build.yml)中，附脱敏日志即可。

> 机身与板号 / 软件版本 / 原件复用与新增件 / 是否改线或改 ID / 15 轴及 IMU 检查 / 首次动作与用时 / 求助或卡点 / 陆吾原机恢复结果

资料基线为陆吾硬件仓库 [064a2f7](https://github.com/LuwuDynamics/xgoduck_hardware/tree/064a2f71b8b2331d1d9ef809a59ee524575a1692)。原机行走、X5 分立样机行走和 HAT 复刻分别记录。
