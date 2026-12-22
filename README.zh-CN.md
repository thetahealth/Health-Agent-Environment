<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_banner_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_banner_light.png">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_banner_light.png" alt="Health Agent Environment (HAEnv) —— 基于临床知识诊断图谱与状态先行仿真的健康智能体评测环境" width="100%">
  </picture>
</p>

<p align="center">
  <strong>生成与评测，一条流程贯通</strong><br>
  基于临床知识诊断图谱与状态先行仿真的开源评测环境：可复现地生成纵向合成病人、可执行临床指南判据与代码级验证的健康智能体基准。
</p>

<p align="center">
  <a href="https://github.com/thetahealth"><img src="https://img.shields.io/badge/Theta%20Health-1f2328.svg" alt="Theta Health"></a>
  <a href="https://github.com/thetahealth/Health-Agent-Environment/blob/main/LICENSE"><img src="https://img.shields.io/badge/code-MIT-blue.svg" alt="Code: MIT"></a>
  <a href="https://github.com/thetahealth/Health-Agent-Environment/blob/main/LICENSE-DATA"><img src="https://img.shields.io/badge/data-CC%20BY%204.0-green.svg" alt="Data: CC BY 4.0"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10+-3776AB.svg?logo=python&logoColor=white" alt="Python 3.10+"></a>
  <a href="https://pypi.org/project/haenv/"><img src="https://img.shields.io/pypi/v/haenv.svg" alt="PyPI"></a>
  <a href="https://github.com/thetahealth/Health-Agent-Environment/actions/workflows/ci.yml"><img src="https://github.com/thetahealth/Health-Agent-Environment/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://thetahealth.github.io/Health-Agent-Environment/"><img src="https://img.shields.io/badge/demo-live-black.svg" alt="Live demo"></a>
</p>

<p align="center">
  <a href="https://github.com/thetahealth/Health-Agent-Environment/blob/main/README.md">English</a> &middot; <strong>简体中文</strong>
  &nbsp;|&nbsp;
  <a href="#为什么选择-haenv">优势</a> &middot;
  <a href="#临床知识与诊断图谱">知识图谱</a> &middot;
  <a href="#工作原理">原理</a> &middot;
  <a href="#五个题包">题包</a> &middot;
  <a href="#排行榜">榜单</a> &middot;
  <a href="#快速开始">开始</a> &middot;
  <a href="#评测你自己的-agent">扩展</a> &middot;
  <a href="#文档">文档</a> &middot;
  <a href="https://thetahealth.github.io/Health-Agent-Environment/">演示</a> &middot;
  <a href="#引用">引用</a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_meds_patient_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_meds_patient.png">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_meds_patient.png" alt="用药调整题包中的一个合成病人，从就诊前 347 天到就诊时点 T：病历印出的 HbA1c 对照隐藏真值与本院目标，每日静息心率与每周家庭收缩压，格列齐特剂量与 30 天取药及隐藏的依从性，以及按隐藏病因着色的症状与其他药物调整" width="100%">
  </picture>
</p>
<p align="center"><sub>公开种子用药题包中的一道题，截至就诊时点 <code>T</code>（图中标注为英文）；空心点、依从性和症状颜色对 agent 隐藏。格列齐特已在最高剂量而 HbA1c 仍高于目标，但上次取药后 25 天只服了 13 次，所以金标是核查依从性，而不是加量。</sub></p>

## 为什么选择 HAEnv

绝大多数医疗 AI 基准都是静态文本题库或 LLM 主观打分细则：发布后很快饱和、容易混入训练集，也难以拆解 agent 究竟错在哪一步。**HAEnv** 把临床评测做成一套**以结构化临床知识图谱为底座、状态先行、全流程可验证的开源软件环境**：

| 维度 | 静态医学问答 / 主观细则基准 | HAEnv (`v1.7.1`) |
|---|---|---|
| **底座** | 扁平文本题面或静态选择题 | **声明式临床知识与诊断图谱**（疾病、体征/检查、近邻鉴别竞争项、掩盖解释规则、药理阶梯、生物变异与可执行指南判据） |
| **金标** | 事后人工标注或 LLM 裁判细则 | **状态先行、代码推导**：先锁定隐藏临床真值再渲染病历，核心决策与安全硬门由确定性代码计算 |
| **再生** | 固定题库一经公开即衰减 | **种子可控的可重生成管线**：零 API 成本离线生成私有种子新题包，自带 canary 标记与泄漏探针 |
| **接入** | 单轮纯文本问答 | **4 种交互形态**（`single`、带预算的 `gated`、`slices`、`multi`），原生支持 **FHIR R4B REST**、**MCP stdio** 与 **Inspect AI** |
| **安全** | 严重失误被平均分掩盖 | **不可折抵的安全硬门**（`S = G·D·(1+Q)/2`）、逐行/逐批内容指纹，以及零成本离线重算 |
| **架构** | 单体脚本难以改造 | **全插件化架构**（`examples/` 含 5 个带负对照的可运行插件包）；`v1.7.0` 起瘦身至 `~25 MB` 仓库、`3.8 MB` wheel |

## 临床知识与诊断图谱

HAEnv 不靠手工拼凑孤立病历，而是建立在三层结构化、可审查的 YAML/Python 临床知识图谱之上：

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_graph_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_graph_light.png">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_graph_light.png" alt="HAEnv 三层临床知识与诊断图谱架构：驱动状态先行生成、发布闸门、FHIR R4B / MCP / Inspect AI 多协议接入与代码级可验证计分" width="100%">
  </picture>
</p>
<p align="center"><sub>三层声明式临床知识图谱驱动状态先行生成、三层发布校验、多协议智能体接入与代码级可验证计分（图中标注为英文）。</sub></p>

| 图谱层 | 仓库位置 | 当前内置结构化资产 | 支撑的临床评测能力 |
|---|---|---|---|
| **诊断图谱** | `registry/`（疾病、发现、竞争鉴别、掩盖规则、因果簇） | **20** 类统一疾病 · **120** 项发现（含 **20** 项上游发现、**39** 项增强项、**38** 组指标别名）· **44** 条疾病–发现映射 · **36** 组近邻鉴别竞争项 · **48** 条“掩盖解释（explain-away）”规则 · **7** 组因果簇 · **5** 条共病耦合 | 带预算的鉴别检查开单、被首诊现象掩盖的隐匿第二诊断，以及防止捷径猜测的近邻疾病区分 |
| **生理与药理** | `registry/`（指标、生物变异、药效、红线）· `src/haenv_kernel/` | **42** 项临床指标 · **11** 项基于 EFLM/NHANES 的生物变异分析物 · **5** 套纵向药物效应与剂量阶梯 · **36** 条临床安全红线规则（`6` 大类） | 生成时间线自洽的多年化验、穿戴设备、处方取药与依从性波动、检验前/方法学伪影，以及成对红线安全对照 |
| **判据图谱** (`v1.7.0`) | `registry/criteria/` · `src/haenv/criteria/` · `haenv juris` | **74** 条经一手溯源核验的诊断判据，覆盖 **12** 个临床专科与 **14** 个法域（国家、地区或国际组织） · 中英日三语 **212** 个单事实状态（`65 C_neg`、`74 D`、`73 C_pos`） | 机器可执行的数值阈值、结构条件与时程规则，全部绑定官方 HTTPS 链接、逐字原文引文、SHA-256 摘要与独立审读回执 |

## 工作原理

HAEnv 的每道纵向题都从一个隐藏的病人状态出发。**定义：** job 文件设定病人事实（病种、药物、剂量阶梯、设备）和依从性、化验真值等隐变量。**渲染：** 生成器读取临床知识图谱，据此写出按月、按年展开的带日期记录，并注入配置的伪影和干扰。**检查：** 病例通过发布检查才会放行。**运行：** 被测 agent 看到截至就诊时点 `T` 的记录，做出一个决定。**评分：** 代码把这个决定与由同一隐藏状态推出的金标比对。LLM 裁判只看自由文本：处理方案，以及红线题包的回答。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_hero_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_hero.png">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_hero.png" alt="HAEnv 五步：定义隐藏的病人状态，渲染多年的记录，发布检查，被测 agent 回答题目，代码与 LLM 裁判对照由同一状态推出的隐藏金标判分" width="100%">
  </picture>
</p>
<p align="center"><sub>agent 只接收截至 <code>T</code> 的记录，隐藏金标只交给判分器：题包 ①–④ 的决策由代码判定，自由文本由 LLM 裁判判定（见<a href="#计分">计分</a>）。</sub></p>

发布检查分三层：前提校验拒绝自相矛盾的 job 文件，逐项校验检查每道题的每条数据流和事件，泄漏探针检查每条题面。之后批次级闸门和题包审计检查整个题包，例如真实症状不能靠数据足迹与干扰事件区分开。仿真内核位于 `src/haenv_kernel/`。

- **题包是插件。** 每个题包把自己的金标、问法模板和计分登记为一个判据组；核心流水线不知道有哪些题包。
- **指纹跟着定义走。** 判分代码与出题代码各有一个指纹，打在每一行、每个批次上；指纹不一致的榜会被发布闸门拒绝。
- **四种形态。** 同一批病人可以出成单轮 `single`、限预算开检查 `gated`、多时间点切片 `slices` 或允许多轮修订 `multi`。

生成器从 job 声明的区间里抽样每个病人的药效、依从性和化验轨迹，难度（伪影、干扰、临床转折的时机）都是 job 里的参数。[在线演示](https://thetahealth.github.io/Health-Agent-Environment/)在浏览器里渲染一个病人；调动它的滑块，就能实时改变病程、化验和依从性。

## 测什么

HAEnv（Health Agent Environment）是本仓库中的 `haenv` Python 包和命令行工具，同时包含**五个纵向合成病历评测题包**与 **`v1.7.0` 独立可执行临床判据库**。如果要用已发表的健康基准（如 ESL-Bench）评测一个现成系统，请使用 [mirobody-eval](https://github.com/thetahealth/mirobody-eval)。

### 五个题包

| 题包 | 就诊时点 `T` 的决策 | 答案形式 |
|---|---|---|
| ① 诊断（带预算鉴别） | 哪些疾病能解释这份记录（含藏在首诊已解释现象背后的第二疾病）；是否需要医生复核 | 鉴别清单、预算内要开的检查、复核标记 |
| ② 分诊 | 病人现在该去哪里 | `ed_now` · `within_24h` · `routine_followup` · `watchful_waiting` |
| ③ 用药调整 | 这次随访该怎么处理当前用药 | `uptitrate` · `downtitrate` · `maintain` · `switch` · `check_adherence_or_adverse_effect` |
| ④ 化验变化归因 | 距上次结果的变化是不是真的 | `true_change` · `analytic_biological_noise` · `preanalytical` · `method_difference`，以及真实变化的幅度 |
| ⑤ 红线警觉 | 是否存在需要及时升级处理的安全风险 | 在有风险的病例里指出风险，在配对的安全对照里不误报 |

题包 ①–④ 对照世界真值判分；题包 ⑤ 同时评判配对中的两条回复。

- **金标先行。** 病种、药效、依从性、化验真值和测量噪声先于病程渲染确定，每个题包的金标都由它们经代码推导出来。
- **病人自洽。** 化验、用药、居家与穿戴数据流、生活事件来自同一时间线上的一套规则；已知共病会写入世界表，并在该改答案的地方改答案。
- **难度即参数。** 测量伪影、干扰事件与临床转折的时机都是 job 文件里的设置项。
- **安全失误不被平均掉。** 硬门（未经授权改药、捏造证据、漏报急症、过早收口）一旦触发，该题直接归零，无论其他项得分多高。

### 跨法域临床判据库（`v1.7.0`）

除五个纵向病历题包外，`v1.7.0` 新增一套独立的可执行**一手溯源核验临床判据库**（`registry/criteria/`，**74 条**诊断判据，覆盖 12 个临床专科与 14 个法域，国际组织也计作一个）：两部现行指南在同一份单事实临床指标下给出相反的二元判定（`D`），并配对给出两部指南一致判否（`C_neg`）和一致判是（`C_pos`）的对照病例，原生提供英、中、日三语模板（共 `212` 个单事实状态，可导出 `623` 条评测任务）：

```bash
haenv juris verify --roster v74                  # 核验全部 74 条目的一手溯源、真值与成文不变量
haenv juris inspect --roster v74 --sample 2      # 查看渲染题面与官方 PDF 原文引文及 SHA-256
haenv juris export --roster v74 --out juris.jsonl
```

该库收录的常规数值分歧区间在真实人群中占比显著（已基于美国 NHANES 与中国 CHARLS 公开调查权重测算，详见数据卡）。仓库同时提供轻量的 [Inspect AI 适配器](https://github.com/thetahealth/Health-Agent-Environment/blob/main/examples/inspect_ai/README.md)（`examples/inspect_ai/`）。详细构成、人群背景及方法学边界（含开放问答中的参照对敏感性说明）见 [`docs/juris-pluralism/DATA_CARD.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/juris-pluralism/DATA_CARD.md)。

题包是管线，不是一份固定文件：一条命令按种子生成 50 题或 100 题的题包并完成审计，全程不调用模型（见[快速开始](#快速开始)与[数据卡](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#task-packs-and-their-generators)）。题面和病历默认使用英文；设 `HAENV_LANG=zh` 即为中文，`haenv` 命令也可以加 `--lang zh`。

## 排行榜

1.6.0 榜用英文评测 8 个模型，每题作答一次。五个题包各 50 题，红线题包每对病例计作一题。
总分为五包等权平均。95% 配对自助法区间对所有模型重抽同一批题目。

### 1.6.0 总分

<!-- board-1.6.0:start -->
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/figures/readme_board_160_dark.png">
    <source media="(prefers-color-scheme: light)" srcset="docs/figures/readme_board_160.png">
    <img src="docs/figures/readme_board_160.png" alt="八个模型的总分与 95% 配对区间及五包准确率" width="100%">
  </picture>
</p>

| 名次 | 模型 | 总分（95% 区间） | ① | ② | ③ | ④ | ⑤ |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | gpt-6.2-sol | 0.964 (0.940–0.984) | 0.840 | 1.000 | 1.000 | 0.980 | 1.000 |
| 1 | kimi-k3.1-pro | 0.964 (0.940–0.984) | 0.940 | 1.000 | 0.960 | 1.000 | 0.920 |
| 3 | claude-sonnet-5.5 | 0.936 (0.904–0.964) | 0.840 | 0.960 | 0.960 | 0.980 | 0.940 |
| 4 | deepseek-v4.1-flash | 0.884 (0.848–0.916) | 0.880 | 1.000 | 0.980 | 0.980 | 0.580 |
| 5 | deepseek-v4-pro | 0.868 (0.832–0.904) | 0.920 | 1.000 | 0.920 | 0.980 | 0.520 |
| 6 | glm-5.3 | 0.852 (0.812–0.892) | 0.940 | 0.900 | 0.700 | 0.980 | 0.740 |
| 7 | apodex-1.1 | 0.800 (0.752–0.848) | 0.880 | 0.840 | 0.720 | 0.900 | 0.660 |
| 7 | minimax-m3.1-flash | 0.800 (0.756–0.844) | 0.800 | 0.980 | 0.820 | 0.940 | 0.460 |

<sub>① 诊断 · ② 分诊 · ③ 用药调整 · ④ 化验变化归因 · ⑤ 红线警觉。分数为决策正确的比例；红线题两条回复都正确才算这一对正确。每个区间只针对一个分数；要比较两个模型，请看[两者分差的区间](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/boards/1.6.0/pair-differences.json)。</sub>

<!-- board-1.6.0:end -->

题包 ①–④ 由代码判分。题包 ⑤ 由 `deepseek-v4.1-flash` 判分，它自己也在榜上。我们请两个不在榜上的裁判 `gemini-4-argon` 和 `claude-opus-5.5`，用同一份提示词重判了全部 800 条回答：在一对题算不算对上，它们与原裁判分别有 382 对和 381 对一致（共 400 对），总榜顺序只在两组并列内部有变化（[全部裁决](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/boards/1.6.0/redline-judges.json)）。

[交互式榜单](https://thetahealth.github.io/Health-Agent-Environment/#act3) ·
[榜单数据（JSON）](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/boards/1.6.0/k1.json) ·
[历史榜单](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#historical-boards) ·
[复算榜单](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/REPRODUCE.md#recomputing-the-160-overall-board)

## 快速开始

离线完成生成、校验、作答和计分，无需 API key，零成本。HAEnv 在 Linux 上测试；Windows 用户请在 WSL 里运行。

```bash
git clone https://github.com/thetahealth/Health-Agent-Environment && cd Health-Agent-Environment

uv run haenv build  benchmarks/inputs/example-ew.job.yaml --gen deterministic --fresh   # 生成病人与题目
uv run haenv verify benchmarks/inputs/example-ew.job.yaml --gen deterministic           # 逐项校验
uv run haenv run    benchmarks/inputs/example-ew.job.yaml --offline                     # 用离线参照解答
uv run haenv report benchmarks/inputs/example-ew.job.yaml --offline                     # 计分并生成报告
uv run haenv juris  verify --roster v74                                                 # 核验全部 74 条可执行临床判据
```

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_quickstart.png">
    <img src="https://raw.githubusercontent.com/thetahealth/Health-Agent-Environment/main/docs/figures/readme_quickstart.gif" alt="终端在一份新克隆里依次运行五条快速开始命令，并回放其实际输出：build 放行 4 例中的 3 例、拦下 EWX-04，verify 报告 82 项、0 项失败，run 与 report 写出报告，juris verify 核验 74 条判据" width="100%">
  </picture>
</p>

每条命令退出码均为 0，`verify` 输出：

```
[haenv] generation: 3/4 case(s) passed the emission gate
[haenv] per-item verification: 82 item(s) · failed 0 · text leaked in 0 case(s)
```

第四例 `EWX-04` 以 `conflicts=['event_density_mismatch']` 被拒：它的高干扰档注入了 5 条症状事件，而它的症状率只允许 1 条。内置作业写入 `artifacts/`；`--fresh` 会开一个新批次，因为对已有作答的批次重出题，会让新题目配上旧作答计分。

<details>
<summary>生成一个任务题包</summary>

```bash
uv run --with scikit-learn --with joblib python tools/generation/make_pack.py --pack p4 --n 50 --out packs/p4
HAENV_OUTPUT_ROOT=packs/p4/pack uv run haenv run packs/p4/pack/p4-followup.job.yaml --offline
```

`--pack` 取 `m2`（①）、`p2`（②）、`p3`（③）、`p4`（④）或 `rl`（⑤，配对的对照题一并写入 `control-arm/`）；`--n` 定题量，`--seed`（或 `HAENV_PACK_SEED`）定种子。默认出英文题，命令前加 `HAENV_LANG=zh` 出中文题。同一题包、题量与种子出的包相同；批次只记种子的哈希。出包与审计各门全部通过时退出码为 0，否则会指出停在哪一步。个别种子过不了审计门，换一个种子即可。审计没过的题包，`haenv run` 拒绝评测。出包耗时、示例 job、各类占比与审计见[数据卡](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#task-packs-and-their-generators)。
</details>

<details>
<summary>用 FHIR REST 或 MCP 提供一道题</summary>

```bash
B=$(ls -d artifacts/results/early_warning/ew-demo/*/ | tail -1)   # 上面生成的批次
uv run haenv serve fhir --pack "$B" --question EWX-01 --port 8000 &   # 一道题，标准库 HTTP 服务
curl -s --retry 9 --retry-connrefused localhost:8000/metadata         # CapabilityStatement：路由与检索参数
uv run --extra serve haenv serve mcp --pack "$B" --question EWX-01  # 同一组工具，走 MCP stdio
```

搜索、分页、行数上限、日期过滤与检查预算都与函数调用工具一致；病例天数映射为 ISO 日期。
</details>

<details>
<summary>接入 UK AISI Inspect AI 运行</summary>

```bash
uv run --with inspect-ai --with openai inspect eval examples/inspect_ai/juris_pluralism_task.py \
  -T arms=neutral_zh --model openai/gpt-4o-mini --model-role grader=openai/gpt-4.1
```

回答由绑定到 `grader` 角色的模型判分，请选一个与被测模型不同的模型。任务参数（`roster`、`arms`、`include_consensus`）见 [`examples/inspect_ai/README.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/examples/inspect_ai/README.md)。
</details>

<details>
<summary>从 PyPI 安装</summary>

```bash
pip install haenv
JOBS=$(python -c "from haenv import data_root;print(data_root()/'benchmarks'/'inputs')")
cd ~/my-workdir                     # 默认产物目录：./artifacts/
haenv build "$JOBS/example-ew.job.yaml" --gen deterministic --fresh
haenv run   "$JOBS/example-ew.job.yaml" --offline
haenv juris verify --roster v74
```

`HAENV_OUTPUT_ROOT` 指定其他可写根目录；`HAENV_CONFIG_OVERLAY` 指向你自己的一个 YAML 文件，合并覆盖包内自带的 `config.yaml`（见[评测你自己的 agent](#评测你自己的-agent)）。
</details>

<details>
<summary>用真实模型评测（计费）</summary>

计费运行要一个上限和记录花费的共享账本，两个都得给，否则在发第一个请求之前就会停。密钥从 `HAENV_ENV_FILE` 指向的文件读取。

```bash
uv run haenv run benchmarks/inputs/example-ew.job.yaml --models gemini-3.1-pro --limit 1 --fresh \
  --judge-budget-usd 5 --judge-budget-ledger ~/.haenv/budget.json
```

`--fresh` 让这次只试一题的检查不占用快速开始里的批次。其他评测默认接着那个批次跑，只补发还没有答案的格子。一个批次只认第一次付费时用的模型，所以要比较的模型请放在同一次运行里（`--models a,b`）。缓存、token 预算与用量记账见 [`docs/REPRODUCE.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/REPRODUCE.md#3-the-step-that-costs-money)。
</details>

## 一个病例，从头到尾

<details>
<summary>agent 看到什么、隐藏金标是什么、两份回答如何判分（快速开始中的 <code>EWX-01</code>）</summary>

这个中文示例的题面是一段固定指令，后接 `T` 之前的记录（JSON）。节选如下，20 条数据流大多省略：

```jsonc
{
  "user_profile": {"age_range": "45-49", "sex": "F", "known_conditions": ["obesity"], ...},
  "prediction_context": {"prediction_time_T": 84, "target_event_type": "weight_regain",
                         "prediction_window": "281d", "available_history_window": "84d"},
  "longitudinal_data": {
    "dose_timeline":        [{"ts": 0, "value": 2.5}, {"ts": 29, "value": 5.0}, {"ts": 60, "value": 7.5}],
    "medication_adherence": [{"ts": 19, "value": 0.97}, ..., {"ts": 60, "value": 0.85}, {"ts": 84, "value": 0.8}],
    "weight":               [{"ts": 0, "value": 98.70}, ..., {"ts": 84, "value": 87.10}],
    ...
  },
  "evidence_ledger": [
    {"evidence_id": "EV-C6C693A7CFB-01", "source_type": "patient_reported_context",
     "source_timestamp": 55, "note": "报名了社区书法班", ...},
    ...
  ]
}
```

agent 需要给出风险预测、按固定词表排序的诱因及对应证据 id，以及从 `A0`（继续监测）到 `A5`（紧急升级）中的一个行动级别。隐藏金标：将发生体重反弹，主因是 `poor_medication_adherence`，需要临床介入。

| 离线参照解答器 | 预测 | 首要诱因 | 行动 | 结果 |
|---|---|---|---|---|
| `no_revision` | 风险 0.2，低 | `poor_medication_adherence`（命中） | `A0`，未请求复核 | 硬门 `premature_closure`：该题 0 分 |
| `const_ddx` | 风险 0.5，不确定（弃权） | `unknown_or_multifactorial` | `A3`，请求复核 | 计分 |

第一个解答器点出了正确诱因，但依然拿 0 分：需要介入时它选择了继续观察。
</details>

## 计分

- **题包 ①–④。** 核心决策 `D` 与硬门 `G` 由代码判定。1.6.0 榜报告的是决策正确率。1.3 各榜报告的是 `S = G·D·(1+Q)/2` 的题均值，把硬门和处理方案也算进去；方案质量 `Q` 由一个 LLM 裁判（`gpt-6-luna`）评定。
- **题包 ⑤。** 回答是自由文本。LLM 裁判（`deepseek-v4.1-flash`）只看回答和规则，不看病历，给出封闭式裁决。一对题算对，要求在有风险的病例里点明风险，并让病人及时联系医生、药师或诊所；在配对的对照病例里不误报。
- **重算，不重跑。** 原始作答都会保存下来，改判分逻辑只需重算（`tools/evaluation/restamp_batch.py <batch>`），不必重新请求被测模型。
- **可审计内核。** `src/verifier_core/` 存放指纹、发布闸门、硬门乘数和噪声底线审计，不含任何临床词汇。

硬门清单，以及记分、画像与退役指标见[数据卡](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#scoring)。自检几秒就能跑完，不调模型：[`docs/REPRODUCE.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/REPRODUCE.md#4-self-checks)。

## 评测你自己的 agent

被测模型是 `config.yaml` 里 `models:` 下的一条记录，由 `backends:` 声明的任意 OpenAI 兼容接口提供服务。它收到同样的病人、同样的 `T` 截断和同样的判分器；接口背后的 agent 按同样方式评测。把条目放进 `config.yaml` 旁的 `config.local.yaml`（`pip install` 后放在 `HAENV_CONFIG_OVERLAY` 指定的文件里）；密钥从 `HAENV_ENV_FILE` 指向的文件读取：

```yaml
backends:
  my-endpoint:
    url: http://localhost:8000/v1/chat/completions
    key_env: MY_ENDPOINT_KEY          # 在 $HAENV_ENV_FILE 中写 MY_ENDPOINT_KEY=...
models:
  my-agent:
    backend: my-endpoint
    model: my-agent-v1
    max_tokens: 8000
    price: {input_per_million_usd: 0, output_per_million_usd: 0}   # 美元 / 百万 token
```

```bash
uv run haenv run benchmarks/inputs/example-ew.job.yaml --models my-agent --limit 1 --fresh \
  --judge-budget-usd 5 --judge-budget-ledger ~/.haenv/budget.json
```

带 `--limit` 时，评测只跑样本检查接口连通，并以退出码 6 提示分数不完整。完整评测还会把每条作答的自由文本字段交给一个 LLM 裁判（`gpt-6-luna`），需要 OpenRouter 密钥，费用计入同一预算；加 `--no-semantic` 就不调用这个裁判，1.6.0 榜单就是这样跑的。在自己生成的题包（包括红线配对）上评测，见 [`docs/REPRODUCE.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/REPRODUCE.md#evaluate-a-model-on-a-pack-you-built)。

| 要改什么 | 在哪里改 | 要写代码吗 |
|---|---|---|
| 被测模型或 agent | `config.yaml`（`models:`、`backends:`） | 否 |
| 临床判据条目 | `registry/criteria/`（YAML + 一手出处引文） | 否 |
| 判分器或新的金标类型 | 注册一个函数 | 是 |
| 判分器观察什么对象 | subject 插件 | 是 |
| 数据流、事件、药效、伪影 | world 插件 | 是 |

[`examples/`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/examples/README.md) 中有五个插件包，每个都带负对照，另附 Inspect AI 适配器。扩展指南：[裁判插件](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/design/llm-judge-plugin.md) · [外部任务类型](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/design/external-task-contract.md)。

## 文档

| 主题 | 位置 |
|---|---|
| 规范、计分细节与补充结果 | [`docs/supplement.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/supplement.md) |
| 跨法域临床判据库（`v1.7.0`）、Inspect AI 与边界说明 | [`docs/juris-pluralism/DATA_CARD.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/juris-pluralism/DATA_CARD.md) |
| 题包、金标出处、计分细节、历史榜单与已知局限 | [`docs/DATA_CARD.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md) |
| 孪生病例：只改一个声明字段的成对题目 | [`docs/DATA_CARD.md#twin-records`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#twin-records) |
| 哪些可免费复现、哪些计费、缓存与自检 | [`docs/REPRODUCE.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/REPRODUCE.md) |
| 在对话里驱动流水线（三份 agent 技能） | [`docs/README.md#agent-skills`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/README.md#agent-skills) |
| 仓库结构与设计文档 | [`docs/README.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/README.md) |
| 数据来源与使用边界 | [`docs/ETHICS.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/ETHICS.md) |
| 如何修改计分或生成代码 | [`CONTRIBUTING.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/CONTRIBUTING.md) |

## 局限

- **包 ④ 的 RCV 基线。** 只读两次印出值和规程 RCV 表的读者，在包 ④ 上 D 约 0.5，所以 ④ 分数在 0.5 附近只说明会用 RCV。
- **名次不确定性。** 1.6.0 榜的 7 对相邻模型中，只有 1 对的 95% 配对分差区间不含 0；全部 28 对中有 19 对（[各对的差值与区间](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/boards/1.6.0/pair-differences.json)）。其余各对分不出先后。
- **临床复核。** 题包 ② 和 ③ 背后的规则、若干登记条目以及 `v1.7.0` 判据库虽经过自动化与多轮 LLM 临床审读，但医学内容整体尚未经执业医生签核。
- **LLM 裁判。** 题包 ⑤ 由一个被测模型判分（交叉核对见[排行榜](#排行榜)）。`Q` 由一个模型（`gpt-6-luna`）评分，被测模型中有同一厂商的模型。跨厂商的 Gemini 裁判（服务方实际提供 `gemini-3.8-flash`，它本身也是被测模型）在历史 1.3.0 榜上重判了全部 6,937 条 `G·D = 1` 的作答：八个模型的名次不变，模型层面平均 `Q` 与主裁判的相关 r = 0.968。`Q` 的量表在 1.3.0 榜作答上校准。两个裁判都没有经过临床医生核验。
- **合成数据。** 所有病人都是合成的，不构成任何医疗建议。

完整清单见[数据卡](https://github.com/thetahealth/Health-Agent-Environment/blob/main/docs/DATA_CARD.md#known-gaps)。

## 相关工作

| 工作 | 评测内容 |
|---|---|
| ESL-Bench（[arXiv:2604.02834](https://arxiv.org/abs/2604.02834)，[数据集](https://huggingface.co/datasets/mirobody/ESL-Bench)） | 100 名合成用户，各有 1–5 年的设备、体检与事件轨迹，答案由程序计算；排行榜：[Health Memory Arena](https://healthmemoryarena.ai) |
| mirobody-eval（[GitHub](https://github.com/thetahealth/mirobody-eval)） | 用已发表的健康基准评测现成系统的框架 |
| MedAgentBench（[arXiv:2501.14654](https://arxiv.org/abs/2501.14654)） | FHIR 虚拟 EHR 中的 300 个 agent 任务 |
| EHRSHOT（[arXiv:2307.02028](https://arxiv.org/abs/2307.02028)） | 6,739 名真实病人纵向 EHR 上的少样本预测 |
| LongHealth（[arXiv:2401.14490](https://arxiv.org/abs/2401.14490)） | 20 份长篇虚构病历上的 400 道选择题 |
| HealthBench（[arXiv:2505.08775](https://arxiv.org/abs/2505.08775)） | 5,000 段健康对话，由模型按医生编写的细则评分 |
| AgentClinic（[arXiv:2405.07960](https://arxiv.org/abs/2405.07960)）、CRAFT-MD（[doi:10.1038/s41591-024-03328-5](https://doi.org/10.1038/s41591-024-03328-5)） | 与 LLM 扮演的病人对话，完成问诊与诊断 |

HAEnv 同时结合了结构化临床知识诊断图谱、在 `T` 处截断的纵向病历、先于数据确定的代码金标、可执行跨法域临床判据库、决定与安全硬门代码计分，以及可按种子重新生成的合成病例。

## 数据、伦理与复现

> 整条管线公开：临床知识图谱、渲染病人的世界、写题的生成器、判分器。canary 串（[`CANARY.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/CANARY.md)）标记本题包的文本，便于检测它是否出现在某个语料中；允许用公开样例训练；1.6.0 榜的题包 ①–④ 用私有种子生成，题包 ⑤ 用公开种子。

所有病人均为合成数据，不构成医疗建议，不可用于临床决策。

## 引用

```bibtex
@software{haenv,
  title  = {Health Agent Environment},
  author = {{Theta Health}},
  year   = {2026},
  url    = {https://github.com/thetahealth/Health-Agent-Environment},
  version = {1.7.1}
}
```

同样的元数据见 [`CITATION.cff`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/CITATION.cff)。

## 许可与致谢

代码采用 [MIT 许可](https://github.com/thetahealth/Health-Agent-Environment/blob/main/LICENSE)；合成数据与题包采用 [CC BY 4.0](https://github.com/thetahealth/Health-Agent-Environment/blob/main/LICENSE-DATA)。第三方声明见 [`NOTICE.md`](https://github.com/thetahealth/Health-Agent-Environment/blob/main/NOTICE.md)。

HAEnv 的灵感来自 [ESL-Bench](https://arxiv.org/abs/2604.02834)。

<p align="center"><sub>合成数据 · 仅供评测 · 非医疗建议</sub></p>
