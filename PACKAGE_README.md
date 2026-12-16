# inf-vein-swind（跨平台加密安装包）

| 产物 | 用途 |
|---|---|
| `inf_vein_swind-*-cp312-none-any.whl` | 纯 Python 加密 wheel（Win/macOS/Linux 共用） |
| `*-py312-any.zip` | Windows 优先解压套件（含 install.ps1 / install.py / install.sh） |
| `*-py312-any.tar.gz` | Linux/macOS 优先套件 |

环境变量：`INF_VEIN_SWIND_KEY_FILE`（32-byte key，base64；**禁止进包**）  
Python：CPython 3.12 · 依赖：`cryptography>=42`（PyPI）

## 运行前提：宿主 inf-vein Fate

安装后的 SDK 所有 `Client` 方法与 CLI 命令都经宿主 inf-vein 的 `valhalla_server.fate_runtime.execute` 执行。宿主需可导入（`PYTHONPATH`、`INF_VEIN_HOST_PATH` 或同级 `inf-vein` 检出）；缺失时抛 `FateUnavailableError`，CLI 退出码 3，不回退。

与 inf-vein **rc27** 一起使用时：

- 宿主环境需要 rc27 的依赖，其中包含 `jsonschema>=4.23`。
- 重建的 `0.1.0rc1` wheel 声明 entry point `swind = inf_vein_swind.fate_adapter:provide`（组 `inf_vein.fate_extensions`），rc27 的 `swind_bridge.install()` 可自动发现并注册 7 个 `swind.*` 操作。

```bash
# Unix
tar -xzf inf-vein-swind-0.1.0rc1-py312-any.tar.gz && cd inf-vein-swind-0.1.0rc1-py312-any
export INF_VEIN_SWIND_KEY_FILE=$HOME/.inf-vein-swind/keys/0.1.0rc1.key
./install.sh
```

```powershell
Expand-Archive inf-vein-swind-0.1.0rc1-py312-any.zip
cd inf-vein-swind-0.1.0rc1-py312-any
$env:INF_VEIN_SWIND_KEY_FILE = "$env:USERPROFILE\.inf-vein-swind\keys\0.1.0rc1.key"
.\install.ps1
```

重打套件：`python tools/build_platform_packages.py`
