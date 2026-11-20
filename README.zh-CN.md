# POBG — 给 AI 助手用的流放之路 2 资料与 BD 工具（简体中文）

[English](README.md) | [繁體中文](README.zh-TW.md) | **简体中文**

这是 [GGaryyy/POBG](https://github.com/GGaryyy/POBG) 的分支，加了简体中文和原生 Windows 支持。用简体中文问你的
AI 助手流放之路 2 的问题，答案取自本地资料，附 poe2db 出处和抓取日期；要 BD 时给出逐项核对过的技能、天赋、装备和
Path of Building 导入码。其余功能与说明见[英文 README](README.md)。

## 简体中文

设置环境变量 `POBG_ZH=cn` 后，中文资料和术语全部来自 [poe2db.tw/cn](https://poe2db.tw/cn)（国服客户端用语），
例如 基石天赋、引路石、使命；回答里的中文字段名为 `*_zh_cn`，出处链接指向 `/cn/` 页面。不设置时与上游相同（繁体中文）。

- 资料快照：`data/zh_cn/`，2026-11-21 抓取；天赋树与 Path of Building 0.23.1 一致。
- 简体中文模式下不能在对话里更新资料（`update_data`、`refresh_gem` 会拒绝），资料随程序发布。
- 宝石说明、各等级效果仍是英文原文（与繁体中文版相同），由 AI 引用时请以英文为准。
- 维护方法见 [src/zh_cn/README.md](src/zh_cn/README.md)。

## 原生 Windows

不需要 WSL，也不一定要 uv：任何 Python 3.10 及以上版本，装好 `mcp`、`networkx`、`requests`、`beautifulsoup4`
四个依赖即可在 PowerShell 或 cmd 里运行：

```
set POBG_ZH=cn
python -m src.tools.mcp_server
```

（在本仓库目录下运行。）Windows 上已跑通全部测试；数据锁文件在被占用时仍可读取。

## Path of Building 宝石身份

`data/pob/gems.json` 来自 PoE2 Build Assistant 对 Path of Building 0.23.1（601768bd）`Gems.lua` 与技能模块的索引：
导出的导入码使用该版本 PoB 自己保存的宝石 id；该版本 PoB 没有的宝石不写入，并说明原因；PoB 不能作为主技能的宝石
不会成为技能组的主技能；`verify_build` 的宝石结果带 `pob`（known、main_skill、why_not）。

## 资料来源与许可

代码为 MIT 许可（`LICENSE`，原作者 GGaryyy）。`data/` 中的资料不受 MIT 约束：流放之路 2 的内容属于 Grinding Gear
Games；poe2db.tw 的资料按其声明的 CC BY-NC-SA 3.0 使用（署名、非商业、相同方式共享），每条记录保留 poe2db 出处链接；
天赋树与使命奖励来自 PathOfBuilding-PoE2（MIT）；天梯快照来自 poe.ninja，不含角色与账号名。本项目与上述各方无关。
