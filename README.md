# inf-vein-swind

独立冻结的 **inf-vein × s-wind** 产品 SDK（加密 wheel 安装包）。

- **不修改** 原仓库 [inf-vein](https://github.com/Rogue-Intelligence-INC/inf-vein)
- 能力：行业题目识别 → 科学信号 →（可选）LLM 整理 → 投入 [s-wind](https://github.com/Rogue-Intelligence-INC/s-wind) 交付
- Python **3.12** · AES-256-GCM 字节码 wheel · 钥文件在仓外

当前冻结：**0.1.0rc1**

---

## 安装包（git 暂存的 wheel）

| 文件 | 说明 |
|---|---|
| [`releases/inf-vein-swind-0.1.0rc1/inf_vein_swind-0.1.0rc1-cp312-none-any.whl`](releases/inf-vein-swind-0.1.0rc1/inf_vein_swind-0.1.0rc1-cp312-none-any.whl) | 加密安装包 |
| [`releases/inf-vein-swind-0.1.0rc1/candidate.json`](releases/inf-vein-swind-0.1.0rc1/candidate.json) | 版本 / SHA-256 / 检查记录 |
| [`releases/inf-vein-swind-0.1.0rc1/WHEEL_SHA256`](releases/inf-vein-swind-0.1.0rc1/WHEEL_SHA256) | `6baf323704ba20105c351d4ad6800ed99651efc6105a1d6167a0495a2ad9dd96` |

### 1. 准备许可证钥（永不进 git）

```powershell
# 若本地已有冻结钥：
$env:INF_VEIN_SWIND_KEY_FILE = "$env:USERPROFILE\.inf-vein-swind\keys\0.1.0rc1.key"
```

钥为 **32 字节** 的 base64 文本；由发版方离线分发。

### 2. 安装

```powershell
cd inf-vein-swind
# cryptography 需已装在当前 Python（在线一次即可）
python -m pip install "cryptography>=42"
python -m pip install --no-index --no-deps --force-reinstall `
  .\releases\inf-vein-swind-0.1.0rc1\inf_vein_swind-0.1.0rc1-cp312-none-any.whl
```

或一键校验 SHA + 安装 + 冒烟：

```powershell
$env:INF_VEIN_SWIND_KEY_FILE = "$env:USERPROFILE\.inf-vein-swind\keys\0.1.0rc1.key"
python tools\install_from_release.py
```

### 3. 可选：对接 `swind` 二进制

```powershell
$env:SWIND_BIN = "C:\path\to\swind.exe"
```

---

## SDK API

```python
from inf_vein_swind import Client

c = Client(swind_bin=r"C:\path\to\swind.exe")  # complete=… 可选（LLM）

# 行业识别（确定性词表/标准/标签）
hit = c.recognize("Replace gas steam boilers with e-boilers at 110 psig…")
assert hit["best"]["pack_id"] == "steam_electrification"

# 科学信号
c.science("thermodynamic heat transfer / fluid continuity…")

# 整理为 S-wind IndustryRequest（use_llm=True 需绑定 complete）
draft = c.analyze(brief, use_llm=False, customer_id="cust-demo", case_id="steam-1")

# 有 evidence 时投入 s-wind 交付（PENDING 不会被抹掉）
# result = c.solve(brief, evidence=ev, dir="out/delivery")
```

CLI：

```text
python -m inf_vein_swind recognize "…"
python -m inf_vein_swind science "…"
python -m inf_vein_swind analyze "…"
python -m inf_vein_swind install-fate   # 仅运行时注册到宿主 inf-vein，不改其源码
```

---

## 与原 inf-vein / s-wind 的关系

| 组件 | 角色 |
|---|---|
| **inf-vein**（原仓） | 通用 Fate / 证据 / 模型绑定 — **本冻结不改它** |
| **inf-vein-swind**（本仓） | 行业识别 + 科学信号 + LLM→请求 + s-wind 交付 SDK |
| **s-wind** | 代数优化 / 多通道交付（图纸·3D·Excel·PENDING） |

可选：`Client.install_fate()` 在**已导入的宿主**进程里注册 Fate 操作，属于运行时挂钩，不是改仓库。

---

## 开发与重打加密包

```powershell
# 源码自测
$env:PYTHONPATH = "$PWD"
python -m pytest tests -q

# 重打 wheel（钥必须在仓外）
python tools\build_encrypted_sdk.py `
  --out $env:USERPROFILE\.inf-vein-swind\editions\0.1.0rc1 `
  --key-file $env:USERPROFILE\.inf-vein-swind\keys\0.1.0rc1.key
# 再把生成的 .whl 拷回 releases/inf-vein-swind-0.1.0rc1/ 并更新 candidate.json
```

详见 [`PACKAGE_README.md`](PACKAGE_README.md)。
