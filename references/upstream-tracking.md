# 上游跟踪表（PR / issue 台账）

更新：2026-12-27。每季度复查一次（下次 **2027-03-27**）；**连续两个季度无回复 → 判「上游已弃」，转 fork 自维护**。

| 项目 | 上游 | 我们的动作 | 状态（2026-12-27） | 下一步 |
|:--|:--|:--|:--|:--|
| DeathChest | `DevCyntrix/death-chest`（MIT，19★，最后 push 2026-07-24，owner 本人 GitHub 活跃） | PR #102（open，2026-08-05；含 chunk 预加载 + destroyChest 幂等 + 动画钳制 3 个 fix）；2026-12-27 已在 PR 下 ping 并提议 collaborator/转移仓库 | https://github.com/DevCyntrix/death-chest/pull/102#issuecomment-8099376037 | 2027-01-27 再看一次；无回复则按 fork 自发布走（Hangar 项目 `CyntrixAlgorithm/DeathChest` 绑定 owner，接不了；Modrinth 同名是别人） |
| LoginSecurity | `lenis0012/LoginSecurity`（Apache-2.0，113★，最后 commit 2025-11-13，**最后合并 PR 2023-08-27**，171 open） | fork `OrzMC/LoginSecurity` **3.4.0** 已发版（2026-12-27，jar sha256 `ac33cb17…`）；上游 PR #379（分支 `fix/session-null-npe`，base `2fd1895`，只含两个 NPE 修复，不含 gradle/镜像改动） | https://github.com/OrzMC/LoginSecurity/releases/tag/v3.4.0 · https://github.com/lenis0012/LoginSecurity/pull/379 | Modrinth/Hangar 项目还没建（需 token，见下）；2027-01-27 复查 PR #379 |
| LimboAPI | `Elytrium/LimboAPI`（AGPL-3.0，活跃：2026-12-23 有提交与 dev-build） | PR #286（light mask 修正）**无评论被关**（12-25）；PR #287（Gson 兼容）被关（12-19，上游自己 12-15 修了）；issue #285 于 2026-12-27 追评问是否接受修正 PR | https://github.com/Elytrium/LimboAPI/issues/285#issuecomment-8099380162 | 上游 master 仍用 `this.mask` 拼 light mask → 继续用 `limboapi-1.2.0-lightfix.jar`；2027-01-27 看回复 |
| GetMeHome | `SimonOrJ/GetMeHome`（2019 停更） | 已在 `OrzMC/GetMeHome` 自维护（Paper 26.2 + Brigadier） | — | 无上游 PR；无需跟进 |
| ToolStats | `hyperdefined/ToolStats` | 官方 `2.0.8-fix` 已修 | — | 无需跟进 |

## 事实与规则

- **GitHub 没有「申请成为维护者」的流程**：只有 owner 主动加 collaborator / 转移仓库，或自己 fork 发布。可做的只有发一条带数据的请求（PR 挂了多久、已投产多久、愿意维护）。
- **渠道才值钱**：SpigotMC 资源页、Hangar 项目、Modrinth 项目都绑定原 owner 账号，fork 接不了；所以能推动上游合并才有渠道收益。
- **许可**：MIT / Apache-2.0 可以 fork 再发布（保留 LICENSE / NOTICE 与来源说明）；AGPL-3.0 发修改版要附源码链接。
- **本机没有 Modrinth / Hangar token**（env、`~/.gradle/gradle.properties`、OrzMC org secrets 都没有）→ LoginSecurity 的 Modrinth 项目（slug `loginsecurity` 目前空闲）与 Hangar 项目需人工建或提供 token；`build.gradle.kts` 里的 `hangarPublish` 已配好，有 token 后 `./gradlew hangarPublish` 即可发版。
- PR/issue 正文一律写文件用 `--body-file`（见 `plugin-fork-upstream-pr.md` §6）；发完读回确认。
