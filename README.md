# inf-vein-swind

独立冻结的 **inf-vein × s-wind** 产品 SDK（加密 wheel + **跨平台安装包**）。

- **不修改** 原仓库 [inf-vein](https://github.com/Rogue-Intelligence-INC/inf-vein)
- 能力：行业题目识别 → 科学信号 →（可选）LLM 整理 → 投入 [s-wind](https://github.com/Rogue-Intelligence-INC/s-wind) 交付
- **Windows / macOS / Linux** · CPython **3.12** · AES-256-GCM 字节码 · 钥文件在仓外

当前冻结：**0.1.0rc1**

---

## 跨平台安装包

| 包 | 平台 | SHA-256 |
|---|---|---|
| [`packages/inf-vein-swind-0.1.0rc1-py312-any.zip`](releases/inf-vein-swind-0.1.0rc1/packages/inf-vein-swind-0.1.0rc1-py312-any.zip) | **Windows**（也可用在其它系统） | `ca8fc3c6f08f2e72da33c87a59b7fa76b23c465c71b1f944bd2b19e3fbf336ed` |
| [`packages/inf-vein-swind-0.1.0rc1-py312-any.tar.gz`](releases/inf-vein-swind-0.1.0rc1/packages/inf-vein-swind-0.1.0rc1-py312-any.tar.gz) | **Linux / macOS** | `14f40472b02a1187e8c3caba58140b8398471089da8333f8e76aa4b576fe9539` |
| [`inf_vein_swind-0.1.0rc1-cp312-none-any.whl`](releases/inf-vein-swind-0.1.0rc1/inf_vein_swind-0.1.0rc1-cp312-none-any.whl) | 任意（纯 Python wheel） | `6baf323704ba20105c351d4ad6800ed99651efc6105a1d6167a0495a2ad9dd96` |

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

### 3. 可选：对接平台相关的 `swind` 二进制

```bash
export SWIND_BIN=/path/to/swind      # Linux/macOS
# Windows: $env:SWIND_BIN = 'C:\path\to\swind.exe'
```

`swind` 本体按 OS 另发；本 SDK 安装包不内嵌原生优化器。

---

## SDK API

```python
from inf_vein_swind import Client

c = Client(swind_bin=r"/path/to/swind")  # complete=… 可选（LLM）

hit = c.recognize("Replace gas steam boilers with e-boilers at 110 psig…")
assert hit["best"]["pack_id"] == "steam_electrification"

c.science("thermodynamic heat transfer / fluid continuity…")
draft = c.analyze(brief, use_llm=False, customer_id="cust-demo", case_id="steam-1")
# result = c.solve(brief, evidence=ev, dir="out/delivery")  # PENDING 保留
```

CLI：`python -m inf_vein_swind recognize|science|analyze|install-fate`

---

## 与原 inf-vein / s-wind

| 组件 | 角色 |
|---|---|
| **inf-vein**（原仓） | 通用 Fate / 证据 / 模型绑定 — **本冻结不改它** |
| **inf-vein-swind**（本仓） | 跨平台行业 SDK 安装包 |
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
