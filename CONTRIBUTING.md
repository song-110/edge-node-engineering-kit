# 贡献规范

## 提交前

1. 新行为先更新 ADR、契约或清单。
2. 不提交密钥、个人信息、模型、原始实验数据和受控材料。
3. 对外部契约的修改必须说明兼容性。
4. 修复缺陷时增加回归测试。

## 提交信息

使用简短祈使句说明结果：

```text
add sensor readiness validation
fix non-idempotent retry check
document network partition fallback
```

同一提交只处理一个主题。格式化、重构和行为变更尽量分开。

## 合并前检查

```bash
export PYTHONPATH=src
python -m edgekit.cli validate examples
python -m unittest discover -s tests -v
python tools/release_audit.py .
make check-c
```

评审关注所有权、错误语义、兼容性、资源上限和可验证性。格式问题不掩盖行为缺陷。
