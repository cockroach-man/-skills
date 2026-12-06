# -skills

用来装一些测试 Agent 用到的 skill。

## 技能列表

| 技能 | 一句话 | 依赖 |
|---|---|---|
| [functional-test-case-gen](functional-test-case-gen/) | 为指定功能生成可追溯的功能测试用例：强制四阶段，每条预期结果都要指回代码行号，查不到就写 `UNSURE` | Python 3.8+（仅自检脚本用） |

## 目录约定

每个技能一个子目录，内部结构固定：

```
<skill-name>/
├── SKILL.md       # Agent 读取的指令主体
├── README.md      # 给人看的说明
├── references/    # 按需加载的参考文档（不占上下文）
├── scripts/       # 可执行工具
└── templates/     # 模板文件
```

## 安装

把需要的技能目录整体拷进 DSH 的技能目录：

```bash
# Linux / macOS
cp -r functional-test-case-gen ~/.dsh/skills/

# Windows
xcopy /E /I functional-test-case-gen "%USERPROFILE%\.dsh\skills\functional-test-case-gen"
```

放好之后，Agent 会在技能目录里看到它，并在任务匹配时加载对应的 `SKILL.md`。

## 新增技能

1. 建一个 `<skill-name>/` 子目录，按上面的结构放文件
2. `SKILL.md` 必须以 YAML frontmatter 开头（`name` + `description`，description 要写清"什么时候用"）
3. 在上面的技能列表里加一行

## License

MIT，见 [LICENSE](LICENSE)。
