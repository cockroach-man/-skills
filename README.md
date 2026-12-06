# -skills

Test-focused agent skills for AI coding agents.

Currently ships one skill: **[functional-test-case-gen](functional-test-case-gen/)** — turns a feature into a traceable, executable test-case set where **every expected result points back to a line of code**.

用来装一些测试 Agent 用到的 skill。

---

## Skills

| Skill | What it does | Requires |
|---|---|---|
| [functional-test-case-gen](functional-test-case-gen/) | Traceable functional test cases. Four gated phases: environment → feature understanding → **test-point review (user must approve)** → case expansion. Every oracle must cite `file:line`, otherwise it is marked `UNSURE`. Ships a linter (`check_cases.py`) that rejects vague assertions, ambiguous verbs and fragile selectors. | Python 3.8+ (linter only) |

## 技能列表

| 技能 | 一句话 | 依赖 |
|---|---|---|
| [functional-test-case-gen](functional-test-case-gen/) | 为指定功能生成可追溯的功能测试用例：强制四阶段，每条预期结果都要指回代码行号，查不到就写 `UNSURE` | Python 3.8+（仅自检脚本用） |

## 目录约定 / Layout

每个技能一个子目录，内部结构固定：

```
<skill-name>/
├── SKILL.md       # instructions the agent loads
├── README.md      # human-facing docs
├── references/    # loaded on demand, kept out of context
├── scripts/       # runnable tooling
└── templates/     # starter files
```

## 安装 / Install

```bash
# Linux / macOS
cp -r functional-test-case-gen ~/.dsh/skills/

# Windows
xcopy /E /I functional-test-case-gen "%USERPROFILE%\.dsh\skills\functional-test-case-gen"
```

放好之后，Agent 会在技能目录里看到它，并在任务匹配时加载对应的 `SKILL.md`。

## 新增技能 / Adding a skill

1. 建一个 `<skill-name>/` 子目录，按上面的结构放文件
2. `SKILL.md` 必须以 YAML frontmatter 开头（`name` + `description`，description 要写清"什么时候用"）
3. 在技能列表里加一行

## License

MIT，见 [LICENSE](LICENSE)。
