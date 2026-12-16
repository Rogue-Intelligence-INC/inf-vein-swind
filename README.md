# inf-vein-swind

独立冻结的 **inf-vein × s-wind** 产品 SDK（加密 wheel + **跨平台安装包**）。

- **不修改** 原仓库 [inf-vein](https://github.com/Rogue-Intelligence-INC/inf-vein)
- 能力：行业题目识别 → 科学信号 →（可选）LLM 整理 → 投入 [s-wind](https://github.com/Rogue-Intelligence-INC/s-wind) 交付
- **所有公开结果都经宿主 inf-vein 的 Fate 运行时整合**（见下文「Fate 强制路径」）；没有宿主 Fate 时直接报错，不返回未经整合的结果
- **Windows / macOS / Linux** · CPython **3.12** · AES-256-GCM 字节码 · 钥文件在仓外

当前冻结：**0.1.0rc1**（对应已合并的 [PR #1](https://github.com/Rogue-Intelligence-INC/inf-vein-swind/pull/1)，`main` 合并提交 `b77cd4c`）

---

## 跨平台安装包

| 包 | 平台 | SHA-256 |
|---|---|---|
| [`packages/inf-vein-swind-0.1.0rc1-py312-any.zip`](releases/inf-vein-swind-0.1.0rc1/packages/inf-vein-swind-0.1.0rc1-py312-any.zip) | **Windows**（也可用在其它系统） | `20cb2d759ad4991a8c7aa962543f4858149d2dd18517b365abc99c2fc2979832` |
| [`packages/inf-vein-swind-0.1.0rc1-py312-any.tar.gz`](releases/inf-vein-swind-0.1.0rc1/packages/inf-vein-swind-0.1.0rc1-py312-any.tar.gz) | **Linux / macOS** | `33ed3b3cfa015b5198749d9c5c8d50c02451cd0b413937f650c2942d8a214234` |
| [`inf_vein_swind-0.1.0rc1-cp312-none-any.whl`](releases/inf-vein-swind-0.1.0rc1/inf_vein_swind-0.1.0rc1-cp312-none-any.whl) | 任意（纯 Python wheel） | `e13aed8fa6136ac81a3ee95031bb6a7449a8f665c7cec22179dc30685f795597` |

清单：[`packages/MANIFEST.json`](releases/inf-vein-swind-0.1.0rc1/packages/MANIFEST.json) · [`packages/SHA256SUMS`](releases/inf-vein-swind-0.1.0rc1/packages/SHA256SUMS)

Wheel 标签 `cp312-none-any`：同一安装包覆盖三平台；原生依赖仅 `cryptography`（从 PyPI 安装）。

### 1. 准备许可证钥（永不进 git / 不进安装包）

```bash
# Linux / macOS
export INF_VEIN_SWIND_KEY_FILE="$HOME/.inf-vein-swind/keys/0.1.0rc1.key"

# Windows PowerShell
$env:INF_VEIN_SWIND_KEY_FILE = "$env:USERPROFILE\.inf-vein-swind\keys\0.1.0rc1.key"
```

### 2. 解压并安装

**Windows**

```powershell
Expand-Archive inf-vein-swind-0.1.0rc1-py312-any.zip -DestinationPath .
cd inf-vein-swind-0.1.0rc1-py312-any
powershell -ExecutionPolicy Bypass -File .\install.ps1
# 或: python install.py
```

**Linux / macOS**

```bash
tar -xzf inf-vein-swind-0.1.0rc1-py312-any.tar.gz
cd inf-vein-swind-0.1.0rc1-py312-any
chmod +x install.sh
./install.sh
# 或: python3 install.py
```

**从本 git 仓库直接装（已含 wheel + 安装脚本）**

```bash
cd releases/inf-vein-swind-0.1.0rc1
# Windows: .\install.ps1
# Unix:    ./install.sh
# Any:     python3 install.py
```

一键校验（开发机）：

```bash
python tools/install_from_release.py
```

### 3. 准备宿主 inf-vein Fate 运行时（必需）

本 SDK 不自带 Fate。运行任何 `Client` 方法或 CLI 命令前，宿主 inf-vein 必须可被导入：

```bash
# 方式 A：把 inf-vein 检出目录加入 PYTHONPATH
export PYTHONPATH=/path/to/inf-vein

# 方式 B：显式指定宿主目录
export INF_VEIN_HOST_PATH=/path/to/inf-vein

# 方式 C：inf-vein 与本仓同级检出（<rogue-products>/inf-vein），自动发现
```

对接 inf-vein **rc27** 的 `swind_bridge` 时，宿主环境还需要 rc27 自身的依赖，其中包含 `jsonschema>=4.23`（rc27 `pyproject.toml` 声明）；本 SDK 自身只声明 `cryptography>=42`。

### 4. 可选：对接平台相关的 `swind` 二进制

```bash
export SWIND_BIN=/path/to/swind      # Linux/macOS
# Windows: $env:SWIND_BIN = 'C:\path\to\swind.exe'
```

`swind` 本体按 OS 另发；本 SDK 安装包不内嵌原生优化器。

---

## Fate 强制路径

`Client` 的 7 个公开方法 `recognize`、`science`、`analyze`、`solve`、`route`、`assemble`、`export`，以及 CLI 命令 `recognize`、`science`、`analyze`、`solve`、`install-fate`，都把工作作为 SDK Fate 操作（`inf_vein_swind.<op>`）交给宿主 `valhalla_server.fate_runtime.execute` 执行：proposal → obligations → `task_gate` → 签名 `task_artifact`。

- 只有 Fate 状态为 `completed` 且门禁接受时才返回结果，结果中附带 `fate` 记录（`operation`、`status`、`gate_accepted`、`artifact_id`、obligations）。
- Fate 未放行时返回弃权结果（`status: "unresolved"`、`decision: "abstain"`、`reason: "fate_<status>"`），不返回原始 proposal。
- 找不到可用宿主 Fate 运行时（或宿主缺少 `execute()` / 任务注册表）时抛出 `FateUnavailableError`；Fate 执行中抛错时抛出 `FateExecutionError`。两者都从 `inf_vein_swind` 顶层导出。CLI 捕获这两类错误，向 stderr 输出 JSON 错误并以**退出码 3** 结束。**没有任何静默回退**。
- LLM 调用（`refine=True`、`use_llm=True`）一律经宿主 `valhalla_server.fate_semantics.call`；该模块不可用或调用失败时直接报错，不再绕过 Fate 直接调用模型。

## 行业识别：没有默认行业包

已移除硬编码的 `steam_electrification` 默认行业包。

- 题目缺少足够行业证据时，`recognize` 返回 `status: "unmatched"`、`best: null`，并给出 `unmatched_reason`（`insufficient_industry_evidence` 或 `no_catalog_signal`）和 `insufficient_candidates`。
- 通用规则（不针对具体题目措辞）：某个行业包在题目中唯一的证据只是一个目录词条，而题目主要由该包声明科学领域之外的科学/数学内容驱动时，这个孤立词条（例如材料或物体名）视为偶然重合，不接受该包。调用方显式给出的 `tags` / `standards`，以及多个独立词条的证据，始终视为充分。
- `science` 仍会识别科学领域，例如一般物理题的 `science` 结果为 `physics`。
- `analyze` / `solve` 在未识别出行业包时返回 `status: "unresolved"`（`unresolved_reason: "industry_pack_not_recognized"`、`requires_explicit_pack: true`），不会替换成默认包。
- `refine=True` 时 LLM 只能在确定性识别已支持的候选中选择；模型返回空 `pack_id` 时结果改为 `unmatched`（`unmatched_reason: "llm_refine_no_industry_pack"`）。

## 调用方 ID 保留

`analyze` / `solve` 的 `customer_id` / `case_id` 以调用方传入值为准；`use_llm=True` 时 LLM 给出的 ID 建议**不会覆盖**调用方传入的 ID，也不会覆盖 `Client` 默认值（`cust-infvein` / `case-001`）。LLM 的建议只保留在结果单独的 `llm` 字段中。只有调用方 ID 为空白时，才会采用 LLM 建议填充。

---

## SDK API

```python
from inf_vein_swind import Client, FateUnavailableError

c = Client(swind_bin=r"/path/to/swind")  # complete=… 可选（LLM）

# 所有调用都经宿主 Fate 执行；宿主 Fate 不可用时抛 FateUnavailableError
hit = c.recognize("Replace gas steam boilers with e-boilers at 110 psig…")
assert hit["best"]["pack_id"] == "steam_electrification"
assert hit["fate"]["gate_accepted"] is True

c.science("thermodynamic heat transfer / fluid continuity…")

phys = c.recognize("A steel ball of mass 2 kg is dropped from 20 m. Use Newton mechanics…")
assert phys["status"] == "unmatched"          # 一般物理题不会落到默认行业包

draft = c.analyze(brief, use_llm=False, customer_id="cust-demo", case_id="steam-1")
# draft["request"]["customer_id"] == "cust-demo"（use_llm=True 时同样保留）
# result = c.solve(brief, evidence=ev, dir="out/delivery")  # 未给 evidence 时 delivery 为 null
```

CLI：`python -m inf_vein_swind recognize|science|analyze|solve|install-fate`（`analyze` / `solve` 支持 `--customer-id`、`--case-id`）

---

## 对接 inf-vein rc27 `swind_bridge`

rc27 在 inf-vein 中只保留 S-wind 接入接口（`valhalla_server.swind_bridge` / `valhalla_server.fate_extensions`），不包含 S-wind 逻辑。本 SDK 通过 entry point 提供实现：

```toml
[project.entry-points."inf_vein.fate_extensions"]
swind = "inf_vein_swind.fate_adapter:provide"
```

重建后的 `0.1.0rc1` wheel 的 `entry_points.txt` 已包含该声明。把它与 inf-vein rc27 装在同一环境后：

```python
from valhalla_server import swind_bridge

swind_bridge.available()        # True：通过 entry point 发现 swind provider（不导入它）
swind_bridge.install()          # 无参调用，自动发现并注册全部 7 个 swind.* 操作；重复调用幂等
# ['swind.recognize', 'swind.science', 'swind.analyze', 'swind.solve',
#  'swind.route', 'swind.assemble', 'swind.export']

res = swind_bridge.run("swind.recognize", {"brief": "Size a centrifugal pump and piping…"})
# 经 fate_runtime.execute 执行，返回 Fate 结果（status / gate / artifact / output）
```

- 未注册的 `swind.*` 操作会报 `ExtensionError`。
- 本 SDK 侧也可直接调用 `inf_vein_swind.fate_adapter.run_bridge(short, value, arguments=None, complete=None)`：它会在需要时以 `provide` 安装 provider，再经 `swind_bridge.run` 执行 `swind.<short>`；宿主没有 `swind_bridge`（非 rc27+）时抛 `FateUnavailableError`。
- 也可以显式调用 `swind_bridge.install(inf_vein_swind.fate_adapter.provide)`。

---

## 验证记录

以下均为本地验证，未作为官方发布验收：

- **CPU pytest**：**44/44 通过**（`tests/test_api.py`、`tests/test_fate_hardening.py`、`tests/test_rc27_bridge_fixes.py`）。
- **非官方 24B 真实模型联调**（rc27 + 本 SDK）：桥接调用 **10/10** 经 Fate 返回 `completed` 并带签名 artifact；钢球自由落体物理题 `recognize` 返回 `unmatched`（`science` 识别为 `physics`，`analyze` 为 `unresolved`）；`use_llm=True` 时调用方 `customer_id` / `case_id` 及默认值均原样保留。
- **重建 wheel 的 entry point 自动发现**（CPU，独立 venv，不挂本仓源码路径）：装入新 wheel 后 `swind_bridge.available()` 为 `True`，无参 `swind_bridge.install()` 注册全部 7 个 `swind.*` 操作。

---

## 与原 inf-vein / s-wind

| 组件 | 角色 |
|---|---|
| **inf-vein**（原仓） | 通用 Fate / 证据 / 模型绑定；rc27 起提供纯接口的 `swind_bridge` / `fate_extensions` — **本冻结不改它** |
| **inf-vein-swind**（本仓） | 跨平台行业 SDK 安装包；所有结果经宿主 Fate 整合，并通过 `inf_vein.fate_extensions` entry point 向 rc27 注册 `swind.*` 操作 |
| **s-wind** | 代数优化 / 多通道交付（按平台提供二进制） |

---

## 重打包

```bash
# 加密 wheel（钥在仓外）
python tools/build_encrypted_sdk.py \
  --out "$HOME/.inf-vein-swind/editions/0.1.0rc1" \
  --key-file "$HOME/.inf-vein-swind/keys/0.1.0rc1.key"
# 拷贝 .whl → releases/inf-vein-swind-0.1.0rc1/

# 生成 zip / tar.gz 跨平台套件
python tools/build_platform_packages.py --version 0.1.0rc1
```

详见 [`PACKAGE_README.md`](PACKAGE_README.md) 与套件内 [`README-INSTALL.md`](releases/inf-vein-swind-0.1.0rc1/README-INSTALL.md)。
