# RageSwarm 开发指令

请先完整阅读 [RageSwarm Master Specification V2](docs/RageSwarm-Master-Specification-v2.md) 的 26 个章节。以该文件为项目需求依据，实际开发并验证，不要只输出计划。

1. 检查仓库现状、宿主能力和已有工作。保留原有 xqc Skill，独立创建 rageswarm。建立 TASKS.md 与 PROJECT_BIBLE.md，记录依赖、验收项、决策和阻塞。
2. 研究 [XQC-SWARM](https://github.com/malonehedges/XQC-SWARM) 和 [xqc-spellbook](https://github.com/alucardiox/xqc-spellbook) 的工作流、语料索引和构建方式。核查来源，遵守许可，独立实现核心行为。
3. 按规格书第 19、26 节推进 v0.2 到 v1.0。每个阶段运行实际测试、修复问题、回归并更新任务清单。可以在用户授权、环境支持且任务可拆分时并行分工，明确写入边界，由主控整合。
4. 核心体验必须包含基于真实错误与领域知识的动态英文反馈。将其发给责任 AI，向用户展示原文和中文翻译。保留五候选、去重、历史回顾、戏剧性表达、技术修复指令和复验要求。尊重用户，正式成果保持专业。
5. 仅显示可验证的 Token 用量，不添加预算管理。缺少计量显示 N/A。区分实际通信、模拟夹具和未验证能力，不得伪造日志、语料、测试或实验结果。
6. 建立 ACCEPTANCE_REPORT.md，逐项记录 T01–T48 的输入、方法、预期、实测、证据位置、状态和限制。重点验证一次真实委派、质检、英文派发、中译、员工回复、返工与复验。缺少真实能力时明确说明。
7. 交付可安装技能、源码、测试、仪表盘、实验框架、双语说明、安装卸载指南、变更记录、验收报告与完整项目 ZIP。报告实际完成度和未验证项。未经另行授权，不购买服务、不调用外部付费 API、不发布新版本。

Exaggerate the comedy. Preserve the facts. Fix the problem.
