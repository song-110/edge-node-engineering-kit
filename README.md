# EdgeKit

边缘节点分布式系统、传感器封装与联调工程框架。

EdgeKit 把跨板协同、传感器接入、板级联调和版本发布中可复用的工程约束整理成一套可检查的基线。它适合用作异构边缘设备的项目骨架、接口评审依据和联调验收清单。

## 范围

本仓库包含：

- 分布式节点的身份、角色、就绪状态、失败处理和兼容性规范。
- 传感器清单、驱动生命周期、单位、质量位和健康状态约定。
- 板级 bring-up、联调排障、测试分层和发布门槛。
- 节点、传感器和接口契约的 JSON Schema 与示例。
- 不依赖第三方包的契约校验器。
- 可移植的传感器 C 接口和主机侧测试。

本仓库不包含特定产品的固件、板级实现、AI 模型、实验原始数据或受控研究材料。公开导出规则见 [范围与边界](docs/00-scope-and-boundaries.md)。

## 快速开始

校验全部示例契约：

```powershell
$env:PYTHONPATH = "$PWD/src"
python -m edgekit.cli validate examples
```

运行 Python 测试：

```powershell
$env:PYTHONPATH = "$PWD/src"
python -m unittest discover -s tests -v
```

运行公开发布审计：

```powershell
python tools/release_audit.py .
```

Linux 或 CI 环境使用：

```bash
export PYTHONPATH=src
python -m edgekit.cli validate examples
python -m unittest discover -s tests -v
python tools/release_audit.py .
```

## 目录

| 路径 | 用途 |
| --- | --- |
| `docs/` | 架构、联调、测试、发布和评审规范 |
| `schemas/` | 节点、传感器和接口契约的 JSON Schema |
| `examples/` | 可直接校验的配置示例和 C 适配器示例 |
| `include/edgekit/` | 与 MCU、RTOS 和 Linux 均可集成的公共 C 接口 |
| `src/edgekit/` | 契约加载、类型分派和语义校验 |
| `templates/` | bring-up 记录、测试计划、ADR 和发布清单 |
| `tools/` | 公开发布审计 |

## 核心规则

1. 应用层只依赖逻辑设备与稳定接口，不直接依赖寄存器、引脚或厂商对象。
2. 每个设备、节点和接口都有唯一标识、所有者、版本和健康状态。
3. 网络故障只能降低远端能力，不能改变本地安全闭环的完成路径。
4. 超时、重试、幂等、背压和降级策略必须写在接口契约中。
5. 联调结论必须附带环境、版本、输入、观测值和结果，口头结论不进入发布记录。
6. 版本兼容以契约版本和显式能力协商为准，不以“测试时能用”代替兼容性声明。

## 文档入口

- [系统架构](docs/01-system-architecture.md)
- [分布式系统工程规范](docs/02-distributed-system-engineering.md)
- [传感器抽象与封装](docs/03-sensor-abstraction.md)
- [板级集成与 bring-up](docs/04-board-integration-and-bringup.md)
- [联调排障手册](docs/05-integration-debug-playbook.md)
- [测试与验收](docs/06-test-and-acceptance.md)
- [版本与发布管理](docs/07-versioning-and-release.md)
- [代码评审清单](docs/08-code-review-checklist.md)

## 状态

当前版本为工程框架基线，示例用于接口和流程验证。板端可用性取决于具体 BSP、驱动和硬件资源表，不能由本仓库的示例直接推导。

仓库未附开源许可证。对外发布前由权利人明确许可证；在此之前，保留全部权利。
