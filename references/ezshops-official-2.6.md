# EzShops 换回官方版（2026-12-14 / 2.6.0 → 12-17 升 2.6.1）

> ✅ **2026-12-17：官方 2.6.1 已含我们提的 #103 修复（PR #104，`SchedulerAdapter` 全局区调度），Folia 的 `teams-integration.enabled` 已改回 `true`，两台实例实跑通过。下面「唯一坑」一节保留作为历史记录，该 workaround 不再需要。**

## 结论
- **两台测试服实例现在都跑官方 `ez-plugins/EzShops` 2.6.0**（GitHub Release 资产，sha256
  `75f3394e…56123a`，4,291,874 B），**不再需要自建 jar**。
- 此前自建的 `EzShops-2.5.9.jar` 来自 `upstream/main@53b2586`，其内容 = 官方 2.6.0 的全部资源文件
  （`config.yml`/`messages/*`/`shop/**` 归一化后逐字节相同），我们依赖的修复
  **#79 / #80 / #81 / #84 / #89 都已进入官方 tag 2.6.0**（`git merge-base --is-ancestor` 全部 IN）。
  2.6.0 新增：子分类（`parent:`）、Sell wands（`sellwands.yml` + `/sellwand`）、`#96` Vault 晚加载、`#99` teamshop。
- 配置/数据零迁移：`config.yml`、`shop.yml`、`shop/**` 与 2.5.9 构建版无差异；仅**新增** `sellwands.yml`
  （首启自动生成，3 个默认 wand 类型）与运行时 `sellwand-usage.yml`。

## ⚠️ 唯一坑：Folia 实例必须关掉 teams-integration
2.6.0 的 `#99` 修复在 `TeamShopComponent.enable()`（第 57 行）用
`plugin.getServer().getScheduler().runTask(...)` 做首 tick 重试。Folia 的 `CraftScheduler` 对非区域调度器调用
直接抛 `UnsupportedOperationException`（`CraftScheduler.handle:517`），导致
`Failed to enable EzShops component` → **整个插件被禁**（`plugin.yml` 写着 `folia-supported: true`，这是上游回归）。

- **Paper 实例**：不用改（`CraftScheduler` 正常），日志会出现一行 `TeamsAPI service not available - team shop features disabled.`
- **Folia 实例**：把 `plugins/EzShops/config.yml` 的 `teams-integration.enabled` 改成 `false`。
  这样走的是 47–51 行的 early return，不发调度器任务，启动日志：`teams-integration is disabled in config.yml - skipping.`
  我们本来就没装 TeamsAPI，功能零损失。改前备份 `config.yml.bak-20261214`。

## 实测记录（paper `716c2f` / folia `8A932D`）
```
[EzShops] Enabling EzShops v2.6.0
[EzShops] EzShops (smp mode: shop/smp/, shop/, shop.yml): Shop configuration loaded: 207 item(s) across 12 categories.
[EzShops] Shop transactions: using YAML transaction repository.
[EzShops] [SellWands] Loaded 3 sell wand type(s).
[EzShops] EzShops plugin enabled.
```
无 `duplicate keys` 警告；`Done (…)` 正常。
回滚件：~~`E:\tmp\ezs-backup-20261214-{paper,folia}\`~~（2026-12-17 已清理）。

## 还要做的
- **已提上游 issue #103**（2026-12-14，OPEN）：https://github.com/ez-plugins/EzShops/issues/103
  —— 附完整堆栈、复现步骤、建议修法（`getGlobalRegionScheduler()` 或 `isFolia()` 分支）与 config 规避法。
  跟进：等上游修（预期 2.6.1）→ 修好且发布后把 Folia 的 `teams-integration.enabled` 改回 `true`（或保持 false，我们无 TeamsAPI）。
- 上游 2.6.1 已修（issue #103 已 CLOSED，PR #104 顺带把菜单/牌子/玩家商店都换成 region-aware 调度）→ Folia 已回 `true`；
- 🧹 **2026-12-17 清理**：`E:\tmp\ezs-main`、`ezs240`、`ezs-stage*`、`ezs-backup-20261214-*`、Maven 3.9.16 均已删除；`OrzMC/EzShops` fork **已归档**（`gh repo delete` 需 `delete_repo` scope，未执行）→ 本文下方「回滚件」路径已不存在。`OrzMC/EzShops` fork 与 `E:\tmp\ezs-main`
  可以归档，但别删构建文档（哪天要再自编译用得上）。
