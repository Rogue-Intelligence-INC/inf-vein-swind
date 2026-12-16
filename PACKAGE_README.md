# inf-vein-swind（加密安装包）

独立产品 SDK：行业识别 → 科学信号 →（可选）LLM → s-wind 交付。

- Wheel：`releases/inf-vein-swind-0.1.0rc1/inf_vein_swind-0.1.0rc1-cp312-none-any.whl`
- SHA-256：`6baf323704ba20105c351d4ad6800ed99651efc6105a1d6167a0495a2ad9dd96`
- 环境变量：`INF_VEIN_SWIND_KEY_FILE`（32-byte key，base64 文本，**禁止进 git**）
- Python：CPython 3.12

```bash
export INF_VEIN_SWIND_KEY_FILE=/path/to/0.1.0rc1.key
pip install "cryptography>=42"
pip install --no-index --no-deps --force-reinstall \
  releases/inf-vein-swind-0.1.0rc1/inf_vein_swind-0.1.0rc1-cp312-none-any.whl
python -c "from inf_vein_swind import Client; print(Client().recognize('110 psig steam e-boiler')['best']['pack_id'])"
```
