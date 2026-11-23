# Agent 接入

## 技能入口

同一份 `skills/project-governance/` 供四类 Agent 读取，不维护四套规则。

| 工具 | 默认个人技能目录 | 机制采用方式 |
|---|---|---|
| Codex | `~/.codex/skills/project-governance` | 选择技能或明确读取 `SKILL.md`；项目规则在 `AGENTS.md` |
| Claude Code | `~/.claude/skills/project-governance` | 选择技能；项目 `CLAUDE.md` 轻量引用 `AGENTS.md` |
| ZCode | `~/.zcode/skills/project-governance` | 沿用现有技能安装位置；显式加载并验证当前客户端实际发现 |
| DeepSeek Harness | `~/.dsh/skills/project-governance` | 官方本地技能 provider 发现 `SKILL.md`；也支持项目 `.dsh/skills/` |

安装器在真实个人目录安装时尊重 `CODEX_HOME` 和 `DSH_HOME`；提供 `--home` 时完全使用隔离目录，不混入真实环境变量路径。Claude/ZCode 的自定义位置通过各自客户端配置，不能假定全工具共用一个配置格式。

初次使用明确调用技能，在目标项目执行“检查”，核对读取的绝对项目路径。技能目录存在不代表客户端已载入，更不代表真实业务执行已通过。必要时重开会话，或直接给出 `SKILL.md` 的位置。

## 公开包的执行边界

| 工具 | 本公开包提供 | 需要在目标环境另行验证 |
|---|---|---|
| Codex | 共同技能、安装入口及项目规则模板 | 技能实际加载、模型任务及可选外部调度 |
| Claude Code | 同上，另有薄 `CLAUDE.md` 模板 | 同上 |
| ZCode | 共同技能与安装入口 | 客户端实际发现、加载及可选外部调度 |
| DeepSeek Harness | 共同技能与安装入口 | 当前版本的技能发现、模型任务及可选外部调度 |

本包不包含任何 Agent 的 CLI、认证配置、执行适配器或 Taskboard 调度服务。四个安装入口可建立，不等于四个客户端均已实际加载，也不等于模型执行、自动续接和跨 Agent 行为已经通过端到端验收。

## DeepSeek Harness 的两个独立能力

- **治理技能**：参考官方 `<dshHome>/skills/<name>/SKILL.md` 目录约定，实际发现行为以所用客户端版本核验为准。
- **任务面板入口**：Taskboard 官方 v1.1.27 包含 Harness 侧栏插件；它读取当前 Taskboard runtime 并打开面板，没有在所检查的插件中实现任务派发或 Harness 会话续接。

下一步执行适配必须先核实当前 Harness 支持的非交互执行、会话标识、继续会话和结果读取接口，完成真实最小任务及同卡返工验证后再声明自动执行可用。不得因为能在侧栏打开看板就标记该执行器可调度。

## 官方参考

- [Harness 技能发现规则](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/skills.md)
- [Harness 本地技能 provider](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.md)
- [Taskboard Harness 插件，固定 v1.1.27](https://github.com/chuspeeism/dashi-taskboard/tree/v1.1.27/integrations/deepseek-harness)
