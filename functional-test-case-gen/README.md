# functional-test-case-gen

**Turn a feature into a traceable, executable test-case set — every expected value must point back to a line of code.**

An agent skill that refuses to hand-wave. Instead of asking a model to "write 50 test cases", it enforces a gated pipeline: align on the environment, gather evidence from code, **wait for you to approve the test points**, then expand into cases. Every oracle must cite `file:line`, or be marked `UNSURE`. Ships a linter that rejects vague assertions like "displays correctly", ambiguous action verbs, and fragile selectors.

> 给一个功能，产出一份**可执行、可追溯、预期结果有代码出处**的功能测试用例集。

一个给 AI Agent 用的测试用例生成技能（Skill / Prompt Pack）。它不是"让模型编 50 条用例"，而是强制一条有 Gate 的流程：先对齐环境，再从代码取证，等你审批测试点，最后才展开用例。

**核心主张：用例的价值不在写得快，在预期结果不编。** 每条预期值都必须能指回某一行代码、某个接口返回或某张表的字段。

---

## 为什么需要它

让模型直接写测试用例，通常会得到两种垃圾：

1. **预期结果不可判定**——"正常显示""符合预期""无异常"。这种用例跑挂了也不知道是 bug 还是写错了。
2. **把现状当需求**——先读代码，看到什么写什么，于是把已有 bug 写成预期行为。这是测试设计里最难自查的错误。

这个技能用几条硬约束把这两条堵住：预期必须标 `文件:行号`，查不到就写 `UNSURE`；测试点必须先经用户审批才能展开；前端操作的动词和选择器必须从代码里取，不许照着界面猜。

---

## 五阶段流程

| 阶段 | 产出 | 关键约束 |
|---|---|---|
| 一 · 环境与准入 | `01-context.md` | 先问不猜，缺项标 `MISSING`；三条准入判据全满足才继续 |
| 二 · 功能理解 | `02-understanding.md` | 文档与口述优先，代码只做取证兜底；固定七块，含状态机与交互清单 |
| 三 · 测试点梳理 | `03-testpoints.md` | **Gate：必须用户审批**，未批不得展开 |
| 四 · 用例展开 | `04-cases.csv` / `04-cases.md` | 一步一动作一预期；预期至少两维（UI / API / DB）取证 |
| 五 · 自检与交付 | `05-report.md` | 跑 `check_cases.py`，退出码非 0 不许交付 |

### 八条铁律

1. 未审批不展开
2. 预期结果必须有出处（`文件:行号`），查不到写 `UNSURE`
3. 密码不落盘，一律 `{{PWD_<role>}}` 占位
4. 不在生产环境做写操作
5. 一个测试点至少一条正向 + 一条反向
6. 不生成无判据的用例
7. 双向可追溯（测试点 ↔ 用例）
8. 前台操作必须落到代码：动词精确（单击 ≠ 双击 ≠ 悬停），选择器从代码取

---

## 目录结构

```
.
├── SKILL.md                          # 技能主体（Agent 读取的指令）
├── references/
│   ├── test-design-methods.md        # 七种测试设计方法的展开步骤
│   ├── code-to-oracle.md             # 从代码推导预期值的映射表
│   └── ui-interaction.md             # 动词规范、选择器优先级、组件库触发语义
├── scripts/
│   └── check_cases.py                # 用例自检：编号、正反配比、预期维度、含糊词、动词、选择器
└── templates/
    └── example-cases.csv             # 用例 CSV 模板（含正反样例）
```

---

## 安装

把整个目录放进 DSH 的技能目录：

```bash
# Linux / macOS
cp -r functional-test-case-gen ~/.dsh/skills/

# Windows
xcopy /E /I functional-test-case-gen "%USERPROFILE%\.dsh\skills\functional-test-case-gen"
```

放到 `~/.dsh/skills/` 下后，Agent 会在技能目录里看到它，并在匹配到任务时加载 `SKILL.md`。

---

## 使用

触发词：**生成测试用例 / 设计测试用例 / 梳理测试点 / 做功能测试 / 出回归用例**，或者直接给一个功能名、需求片段、代码仓路径。

典型对话：

```
你：针对登录注册功能生成测试用例
Agent：（阶段一）先问你环境、账号、写操作许可
你：本地测试环境，允许造数，账号 xxx
Agent：（阶段二）读代码取证，产出 02-understanding.md
Agent：（阶段三）给你 26 个测试点，停下来等你审批
你：确认
Agent：（阶段四、五）展开 63 条用例，跑自检脚本，交付 05-report.md
```

---

## 用例自检脚本

```bash
python scripts/check_cases.py .qa/<feature>/04-cases.csv
```

检查项：

- 编号规范（`TP-01` / `TC-TP01-01`）与测试点对齐
- 每个测试点必须有正向 + 反向用例
- 预期结果至少两维有具体值，且不含"正常""符合预期"这类不可判定词
- 每一步都要带 `→ 本步预期`
- 步骤动词必须是规范词（单击/双击/悬停/键入/勾选…），禁用"点击""输入""选择"
- 每个前台操作都必须带选择器，且选择器不能是 `nth-child` / XPath 这类脆弱写法
- 步骤与选择器数量一一对应

退出码非 0 即不通过。

---

## 一个真实案例

用这个技能给开源商城 [newbee-mall](https://github.com/newbee-ltd/newbee-mall) 的登录 / 注册功能做了一遍：

- 26 个测试点、63 条用例，每条预期都标了 `文件:行号`
- 执行 61 条：60 通过，1 条失败——**复现出一个并发缺陷**：`login_name` 缺唯一索引，并发注册同号会落两行，之后该手机号登录触发 `TooManyResultsException`，**账号永久无法登录**
- 顺带查出验证码长度校验条件写反（4 位码放行、5 位码反被拦）、缺参返回"未知异常"、错误页泄露调用栈等问题

值得注意的是：执行过程中还**修正了 6 处我自己写错的用例预期**（URL 带 `.html`、`input` 计数含提交按钮、退出登录需先悬停、退出后地址栏停在 `/logout`）。这些如果没被修正，就会变成"自动化脚本永远红的假缺陷"。

---

## 适用与不适用

**适用**：有源码可访问的 Web/接口功能、需要回归基线的核心链路、需要给评审看的可追溯用例。

**不适用**：纯探索式测试、性能测试、以及需求本身还在变的早期阶段（这时候该先对齐需求，不是先写用例）。

---

## License

MIT
