# inf-vein-swind（跨平台加密安装包）

| 产物 | 用途 |
|---|---|
| `inf_vein_swind-*-cp312-none-any.whl` | 纯 Python 加密 wheel（Win/macOS/Linux 共用） |
| `*-py312-any.zip` | Windows 优先解压套件（含 install.ps1 / install.py / install.sh） |
| `*-py312-any.tar.gz` | Linux/macOS 优先套件 |

环境变量：`INF_VEIN_SWIND_KEY_FILE`（32-byte key，base64；**禁止进包**）  
Python：CPython 3.12 · 依赖：`cryptography>=42`（PyPI）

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
