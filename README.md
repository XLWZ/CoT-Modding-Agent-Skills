# CoT Mod Agent Skills / Course of Temptation 模组开发 Agent Skills

[![CI](https://github.com/XLWZ/CoT-Modding-Agent-Skills/actions/workflows/ci.yml/badge.svg)](https://github.com/XLWZ/CoT-Modding-Agent-Skills/actions/workflows/ci.yml)

**语言 / Language:** [中文](#中文) | [English](#english)

面向 **Course of Temptation**（SugarCube 2.36.1 + `sugarcube-2-ModLoader`）的模块化 Agent Skills 集合，包含开发工作流、SugarCube 2 参考、CoT 内部系统与内容 Schema、三层测试及配套 CLI 脚本。

---

<a id="中文"></a>
## 中文

### 快速启用

本仓库根目录直接平铺各个 Skill 目录，在任意 CoT 工作区中直接克隆到 `.agents/skills`（或对应 Agent 工具的 `skills/` 目录）即可立即生效，无需额外配置或软链接：

```bash
# 在你的 CoT 游戏/工作区根目录执行
git clone https://github.com/XLWZ/CoT-Modding-Agent-Skills.git .agents/skills

# 后续更新
git -C .agents/skills pull
```

> 若你的 Agent 工具使用 `.claude/skills` 等其他目录，直接 `git clone https://github.com/XLWZ/CoT-Modding-Agent-Skills.git .claude/skills` 即可；文档中的命令行示例按需替换前缀路径。

### Skill 目录一览

| Skill | 职责范围 | 配套脚本 |
|---|---|---|
| [`cot-mod-dev`](./cot-mod-dev/SKILL.md) | ModLoader 架构与启动周期、`boot.json` 规范、CoT 与 DoL 内置 Addon 差异、`TweeReplacer` / `ReplacePatcher` / `ConflictChecker` / `ImageLoaderHook`、`ModI18N` 共存与 ASI 分号护栏 | [`cot_extract.py`](./cot-mod-dev/scripts/cot_extract.py)、[`cot_pack.py`](./cot-mod-dev/scripts/cot_pack.py) |
| [`cot-sugarcube2-reference`](./cot-sugarcube2-reference/SKILL.md) | SugarCube 2.36.1 语法、TwineScript、内置宏、JS API、事件周期、存档序列化（`JSON.reviveWrapper` / 热装与卸载注意）及 CoT 的 20 个自定义宏与 PRNG 扩展 | — |
| [`cot-game-systems`](./cot-game-systems/SKILL.md) | CoT 75 个 JS / 11 个 CSS 模块映射、`setup.*` 数据库与核心类、物品/商店/服装/事件/需求/技能/怀孕 Schema、240 个 `GlobalWidgets`、UI DOM 锚点与 `ModI18N` 双语规范 | — |
| [`cot-mod-testing`](./cot-mod-testing/SKILL.md) | 三层验证流程（`boot.json` 静态检查 → `jsdom` 单元测试与 WhoIsHere ASI 拼接测试 → 无头 Chromium CDP 真机多 Mod 共存冒烟测试）与 CI/CD 模板 | [`cot_smoke_check.mjs`](./cot-mod-testing/scripts/cot_smoke_check.mjs) |

### 常用 CLI 工具示例

以下示例假设本仓库位于 `.agents/skills/`，且工作区存在 `CourseOfTemptation-ModLoader-*.html`：

```bash
# 1. 从 CoT 单文件 HTML 检视/提取原版源码
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py info
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py passage "PassageFooter"
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py js "pregnancy.js" --head 120
python3 .agents/skills/cot-mod-dev/scripts/cot_extract.py search "will_become_pregnant" --scope both

# 2. 校验 boot.json 并构建确定性 Mod 压缩包
python3 .agents/skills/cot-mod-dev/scripts/cot_pack.py mods/MyCoTMod --check-only --strict
python3 .agents/skills/cot-mod-dev/scripts/cot_pack.py mods/MyCoTMod

# 3. 使用无头 Chromium 在真实 CoT HTML 中执行多 Mod 共存冒烟测试（需要 Node 22+ 与 Chromium）
node .agents/skills/cot-mod-testing/scripts/cot_smoke_check.mjs \
  --zip WhoIsHere-1.0.0.mod.zip \
  --zip mods/MyCoTMod/dist/MyCoTMod-v1.0.0.zip \
  --expect-mod "WhoIsHere" \
  --expect-mod "MyCoTMod" \
  --assert "Boolean(window.MyCoTMod)"
```

### 仓库自检与 CI

仓库内置自检脚本（同时在 `.github/workflows/ci.yml` 中运行），用于验证所有 Skill 的 YAML frontmatter、Markdown 相对链接、Python/Node 脚本语法以及 `cot_pack.py` 边界用例：

```bash
python3 scripts/validate_skills.py
```

### 许可证

本仓库采用 **MIT + No Capture License (`MITNC-1.1`)**（`LicenseRef-MITNC-1.1`），详见 [LICENSE](./LICENSE)。

> 注意：本仓库不包含、也不授权《Course of Temptation》游戏本体及其素材，也不包含 `WhoIsHere`、`ModI18N` 等第三方 Mod。

---

<a id="english"></a>
## English

Modular Agent Skills suite for developing mods for **Course of Temptation** (`SugarCube 2.36.1` + `sugarcube-2-ModLoader`), covering architecture, SugarCube 2 reference, CoT internal systems & schemas, three-tier testing, and reusable CLI helpers.

### Quick Install

Each skill directory lives directly at the repository root, so you can clone this repository straight into `.agents/skills` (or your agent harness's `skills/` folder) to activate all skills immediately:

```bash
# Run in your CoT workspace root
git clone https://github.com/XLWZ/CoT-Modding-Agent-Skills.git .agents/skills

# Update later
git -C .agents/skills pull
```

### Included Skills

| Skill | Scope | Helper Scripts |
|---|---|---|
| [`cot-mod-dev`](./cot-mod-dev/SKILL.md) | ModLoader lifecycle, `boot.json` spec, CoT vs DoL bundled addons, `TweeReplacer` / `ReplacePatcher` / `ConflictChecker` / `ImageLoaderHook`, `ModI18N` coexistence, ASI semicolon guardrails | [`cot_extract.py`](./cot-mod-dev/scripts/cot_extract.py), [`cot_pack.py`](./cot-mod-dev/scripts/cot_pack.py) |
| [`cot-sugarcube2-reference`](./cot-sugarcube2-reference/SKILL.md) | SugarCube 2.36.1 markup, TwineScript, macros, JS APIs, event lifecycle, save serialization (`JSON.reviveWrapper`, hot-install & uninstall safety), CoT's 20 custom macros & PRNG extensions | — |
| [`cot-game-systems`](./cot-game-systems/SKILL.md) | CoT's 75 JS / 11 CSS module map, `setup.*` databases & classes, item/shop/clothing/event/need/skill/pregnancy schemas, 240 `GlobalWidgets`, UI DOM anchors, `ModI18N` bilingual conventions | — |
| [`cot-mod-testing`](./cot-mod-testing/SKILL.md) | Three-tier testing (`boot.json` lint → `jsdom` unit tests & WhoIsHere ASI test → headless Chromium CDP real-game multi-mod coexistence smoke tests) & CI/CD templates | [`cot_smoke_check.mjs`](./cot-mod-testing/scripts/cot_smoke_check.mjs) |

### Validation & CI

Run the repository self-check locally (also enforced by `.github/workflows/ci.yml`):

```bash
python3 scripts/validate_skills.py
```

### License

Released under the **MIT + No Capture License (`MITNC-1.1`)** (`LicenseRef-MITNC-1.1`); see [LICENSE](./LICENSE).

> Note: This repository does not include or license the *Course of Temptation* game or its assets, nor third-party mods such as `WhoIsHere` or `ModI18N`.
