# StatForge 统计工坊

[English](README.en.md) · [版本记录](CHANGELOG.md)

面向制造和质量工程的 Windows 桌面统计工具。导入 CSV 或 Excel，按组比较数据，批量生成统计图表。界面为简体中文，计算在本机完成。

## 第一次使用

1. 将单文件版 StatForge.exe 放在可写文件夹，双击启动。首次运行会生成 9 份 CSV 示例。已有同名文件会保留。
2. 选择 **过程能力 → 载入当前模板**。示例中有 100 条模拟记录，含单侧和双侧规格。
3. 选择 **单项出图** 或 **一键全部出图**。在输出目录查看 PNG、PDF、SVG 图表和 CSV 统计结果。

![模拟数据生成的过程能力报告](docs/cap.png)

## 模板与分析方法

| 编号 | 功能 | 输入方式 |
| --- | --- | --- |
| 1 | 箱线图 | 每列一个方案 |
| 2 | 单值图 | 两列分组标签与一列测量值 |
| 3 | 过程能力 | 第 1 行为指标，第 2 至 6 行为规格与单位，第 7 行起为测量值 |
| 4A / 4B | SPC 控制图 | 按时间排序的单值 I-MR，或每组 2 至 10 个读数的 Xbar-R |
| 5 | 测量系统 GRR | 平衡交叉设计，零件、操作员、重复次数和测量值 |
| 6 | 柏拉图 | 不良类型与数量 |
| 7 | 单因素方差分析 | 方案与测量值 |
| 8 | 一元线性回归 | X 与 Y 成对观测 |

![模拟数据生成的箱线图](docs/box.png)

**统计口径**　默认将全部样本作为一个子组，组内与整体标准差相同，因此 Cpk 与 Ppk 相等。需要按相邻观测估计短期波动时，请先确认观测顺序与过程稳定性，再选移动极差法。所有示例与规格均为虚构，不能用作验收标准。正式使用前请用已知结果复核。

## 从源码运行

在 Windows x64、Python 3.13 和 Tk 环境中验证。使用全新虚拟环境，在项目根目录执行以下 PowerShell 命令。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
~~~

## 自检与构建

~~~powershell
.\.venv\Scripts\python.exe app.py --smoke-test
.\.venv\Scripts\python.exe -m PyInstaller StatForge.spec
~~~

自检需要桌面环境，成功后生成启动自检.txt。构建产物位于 dist/StatForge.exe。构建脚本只接收指定的 9 份 CSV，并核对文件摘要。请在其他目录保存真实数据。提交问题时仅附可复现的模拟数据。

尚未指定开源许可证。
