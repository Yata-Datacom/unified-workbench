# Unified Workbench（统一工作台）

基于共享设备清单的只读外壳 —— Yata Datacom 工具链的形态2：NADI（配置生成）、
Jalur（SSH 巡检 / SDN）、Perch（profile 巡检）与共享的 `unified_inventory.json`。

工作台永不写入共享清单，也不代理、不内嵌任何模块；每个模块的控制台都通过
新标签页打开。

## 快速开始

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/workbench            # http://127.0.0.1:8090
```

未配置任何数据源时，使用内置演示数据（`demo/unified_inventory.json`，
每条都标注 "synthetic demo entry — not a real device"）。

## 共享文件解析顺序

1. `UNIFIED_INVENTORY_DIR` —— 存放 `unified_inventory.json` 的目录
   （inventory-store §5.4 约定）。
2. `--file /path/to/unified_inventory.json` 命令行参数。
3. 内置演示数据。

配置的位置缺失或损坏时会回退并显示警告横幅，不会启动失败。

## 模块控制台地址

通过环境变量设置，默认指向本机端口：

| 环境变量 | 模块 | 默认值 |
|---|---|---|
| `WORKBENCH_NADI_URL` | NADI 控制台 | `http://127.0.0.1:8000` |
| `WORKBENCH_JALUR_URL` | Jalur 控制台 | `http://127.0.0.1:8001` |
| `WORKBENCH_PERCH_URL` | Perch 控制台 | `http://127.0.0.1:8377` |

## 对账 / 漂移视图

`UNIFIED_LOCAL_<TOOL>` 指向各工具的本地清单文件；对账页用
`inventory_store.sync.reconcile` 按工具比对本地与共享数据。未配置的工具
显示「未配置」。

| 环境变量 | 工具 | 本地文件示例 |
|---|---|---|
| `UNIFIED_LOCAL_NADI` | nadi | `.nadi` 项目文件 |
| `UNIFIED_LOCAL_JALUR` | jalur | `jalur_devices.json` |
| `UNIFIED_LOCAL_PERCH` | perch | `profiles.json` |

## 端口

| 服务 | 端口 |
|---|---|
| Unified Workbench（本仓库） | 8090 |
| NADI | 8000 |
| Jalur | 8001 |
| Perch | 8377 |

## 为什么用 git 依赖引入 inventory-store

`pyproject.toml` 依赖 `inventory-store @ git+https://github.com/Yata-Datacom/inventory-store.git`
—— 该仓库是公开的，CI 无需 token 即可安装。schema 与对账逻辑只保留一份，
不在本仓库复制。

## 红线

- 只读：任何接口都不会写入共享清单文件（有测试保证）。
- 不读取、不展示任何凭据；适配器直接丢弃 `username`/`password`。
- 不触碰三个模块仓库（NADI / Jalur / Perch）。

## 开发

```bash
.venv/bin/ruff check src tests
.venv/bin/pytest -q
```

CI 对齐 inventory-store 的 `ci.yml`（ubuntu/windows × Python 3.10/3.12，
外加 ruff 任务）。

English: see [README.md](README.md).