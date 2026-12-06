#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""功能测试用例自检：可追溯性、正反配比、预期取证、含糊词、交互动词与选择器。

用法：
    python check_cases.py .qa/<feature>/04-cases.csv

退出码：0 = 通过；1 = 有问题（逐条列出）。
"""

import csv
import re
import sys
from collections import defaultdict

# Windows 控制台默认 cp936，会把中文输出成乱码
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REQUIRED = [
    "TP_ID", "TC_ID", "标题", "优先级", "前置条件", "步骤", "测试数据",
    "操作选择器", "选择器来源",
    "预期_UI", "预期_API", "预期_DB", "代码出处", "测试方法", "类型",
    "需求来源", "可自动化",
]

METHODS = ["等价类", "边界值", "判定表", "因果图", "正交", "pairwise",
           "状态迁移", "场景法", "错误推测"]

VAGUE = ["正常显示", "显示正常", "正常返回", "符合预期", "正确显示", "无异常",
         "应该", "合理", "较快", "如预期", "正常"]

# 规范动词：长词优先，避免「右键单击」被算成「单击」
CANON_VERBS = ["右键单击", "取消勾选", "滚轮滚动", "选择下拉项", "切换开关",
               "拖拽", "悬停", "移出", "长按", "键入", "粘贴", "勾选",
               "双击", "单击", "按下", "上传"]
CANON_RE = re.compile("|".join(sorted(map(re.escape, CANON_VERBS), key=len, reverse=True)))

# 禁用动词（有歧义）
FORBIDDEN_VERBS = [
    ("点击", "单击 / 双击 / 右键单击"),
    ("hover", "悬停"),
    ("输入", "键入 / 粘贴"),
    ("选择", "勾选 / 选择下拉项"),
    ("选中", "勾选"),
    ("打开", "单击 / 切换开关"),
    ("触发", "写明具体动作"),
    ("点一下", "单击"),
    ("按住", "长按"),
]

# 稳定选择器形态
SELECTOR_OK = [
    r"\[data-testid=[^\]]+\]",
    r"#[\w-]+",
    r"\[name=[^\]]+\]",
    r"\[aria-label=[^\]]+\]",
    r"role=\w+\[name=[^\]]+\]",
    r"text=[^\s；]+",
    r"\[type=[\w]+\]",
]
SELECTOR_OK_RE = re.compile("|".join(SELECTOR_OK))
SELECTOR_BAD = [":nth-child", ":nth-of-type", "//", "xpath"]

EXPECTED_COLS = ["预期_UI", "预期_API", "预期_DB"]
EVIDENCE_RE = re.compile(r"[\w./\\-]+\.[A-Za-z0-9]+:\d+")
TC_RE = re.compile(r"^TC-TP(\d{2})-\d{2}$")
TP_RE = re.compile(r"^TP-\d{2}$")
PAIR_RE = re.compile(r"^(\d+)\s*:\s*(.+)$")
STEP_ITEM_RE = re.compile(r"^(\d+)\.\s*(.+)$", re.S)


def load(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def scan_steps(steps):
    """返回 (规范动作数, 禁用动词命中列表)。"""
    hits = CANON_RE.findall(steps)
    cleaned = CANON_RE.sub(" ", steps)
    bad = [(w, hint) for w, hint in FORBIDDEN_VERBS if w in cleaned]
    return len(hits), bad


def split_steps(tag, steps, errs):
    """把步骤拆成 [(序号, 动作, 本步预期)]；同时校验序号与「→」。"""
    parts = [p.strip() for p in re.split(r"[；;]", steps) if p.strip()]
    if not parts:
        errs.append(f"{tag}：步骤为空")
        return []
    out = []
    for idx, p in enumerate(parts, 1):
        m = STEP_ITEM_RE.match(p)
        if not m:
            errs.append(f"{tag}：步骤第 {idx} 段缺少序号，需形如「1. 动作 → 本步预期」")
            continue
        body = m.group(2)
        if "→" not in body:
            errs.append(f"{tag}：步骤 {m.group(1)} 只有动作、没有「→ 本步预期」（无变化写「→ （无变化）」）")
            action, exp = body, ""
        else:
            action, exp = body.split("→", 1)
        out.append((m.group(1), action.strip(), exp.strip()))
    return out


def check_selectors(tag, sel_cell, src_cell, steps, verb_count, errs):
    sel_cell = (sel_cell or "").strip()
    src_cell = (src_cell or "").strip()

    if sel_cell.upper().startswith("N/A"):
        if verb_count > 0:
            errs.append(f"{tag}：步骤里有 {verb_count} 个前台操作，操作选择器却写了 N/A")
        elif ":" not in sel_cell or len(sel_cell.split(":", 1)[1].strip()) < 4:
            errs.append(f"{tag}：操作选择器写了 N/A 但没给理由")
        return

    if not sel_cell:
        if verb_count > 0:
            errs.append(f"{tag}：有 {verb_count} 个前台操作，但操作选择器为空")
        return

    pairs = [p.strip() for p in re.split(r"[；;]", sel_cell) if p.strip()]
    for p in pairs:
        m = PAIR_RE.match(p)
        if not m:
            errs.append(f"{tag}：操作选择器需形如「步骤号:选择器」，实际 {p!r}")
            continue
        sel = m.group(2).strip()
        if not SELECTOR_OK_RE.search(sel):
            errs.append(f"{tag}：选择器 {sel!r} 形态不规范（应用 data-testid / #id / [name=] / [aria-label=] / role=[name=] / text=）")
        for bad in SELECTOR_BAD:
            if bad in sel:
                errs.append(f"{tag}：选择器 {sel!r} 含脆弱写法「{bad}」，加一行就失效")
        if sel not in steps:
            errs.append(f"{tag}：选择器 {sel!r} 没有出现在步骤里，步骤与选择器对不上")

    if verb_count != len(pairs):
        errs.append(f"{tag}：步骤里有 {verb_count} 个前台操作，操作选择器给了 {len(pairs)} 个")

    if verb_count > 0 and not EVIDENCE_RE.search(src_cell):
        errs.append(f"{tag}：选择器来源需形如 path/to/frontend.vue:行号，实际 {src_cell!r}")


def main():
    if len(sys.argv) != 2:
        print("用法: python check_cases.py <cases.csv>")
        return 1

    path = sys.argv[1]
    try:
        rows = load(path)
    except FileNotFoundError:
        print(f"FAIL 找不到文件：{path}")
        return 1

    if not rows:
        print("FAIL 文件为空，没有用例行")
        return 1

    missing = [c for c in REQUIRED if c not in rows[0]]
    if missing:
        for c in missing:
            print(f"FAIL 表头缺少列：{c}")
        return 1

    errs = []
    seen_tc = set()
    per_tp = defaultdict(lambda: {"正": 0, "反": 0})
    tp_order = []

    for i, r in enumerate(rows, start=2):  # 第 2 行是第一条数据
        tp = (r.get("TP_ID") or "").strip()
        tc = (r.get("TC_ID") or "").strip()
        tag = f"第{i}行 {tc or '(无编号)'}"

        # 编号
        if not TP_RE.match(tp):
            errs.append(f"{tag}：TP_ID 格式应为 TP-01（两位数字），实际 {tp!r}")
        if not TC_RE.match(tc):
            errs.append(f"{tag}：TC_ID 格式应为 TC-TP01-01，实际 {tc!r}")
        else:
            if "TP-" + TC_RE.match(tc).group(1) != tp:
                errs.append(f"{tag}：TC_ID 前缀与 TP_ID 不一致（{tc} vs {tp}）")
            if tc in seen_tc:
                errs.append(f"{tag}：TC_ID 重复")
            seen_tc.add(tc)

        # 必填
        for col in ["标题", "前置条件", "步骤", "测试数据", "需求来源", "可自动化"]:
            if not (r.get(col) or "").strip():
                errs.append(f"{tag}：{col} 为空")

        # 优先级
        pr = (r.get("优先级") or "").strip()
        if pr not in {"P0", "P1", "P2", "P3"}:
            errs.append(f"{tag}：优先级应为 P0–P3，实际 {pr!r}")

        # 类型
        typ = (r.get("类型") or "").strip()
        if typ not in {"正", "反"}:
            errs.append(f"{tag}：类型应为「正」或「反」，实际 {typ!r}")
        else:
            per_tp[tp][typ] += 1
        if tp not in tp_order:
            tp_order.append(tp)

        # 测试方法
        m = (r.get("测试方法") or "").strip()
        tokens = [t.strip() for t in re.split(r"[、,/；;]", m) if t.strip()]
        if not tokens:
            errs.append(f"{tag}：测试方法为空")
        for t in tokens:
            if not any(k in t for k in METHODS):
                errs.append(f"{tag}：未知测试方法 {t!r}（可用：{'、'.join(METHODS)}）")

        # 交互动词与选择器
        steps = r.get("步骤") or ""
        parsed = split_steps(tag, steps, errs)
        # 动词只看动作部分，预期里的「勾选」「选中」不算操作
        actions = " ".join(a for _, a, _ in parsed)
        verb_count, bad_verbs = scan_steps(actions)
        for w, hint in bad_verbs:
            errs.append(f"{tag}：步骤含歧义动词「{w}」，改用：{hint}")
        check_selectors(tag, r.get("操作选择器"), r.get("选择器来源"), steps, verb_count, errs)

        # 预期结果：至少两维，且每维要么有具体值、要么写 N/A+理由
        used = 0
        for col in EXPECTED_COLS:
            v = (r.get(col) or "").strip()
            if not v:
                errs.append(f"{tag}：{col} 为空（不适用请写 N/A: 理由）")
                continue
            if v.upper().startswith("N/A"):
                if ":" not in v or len(v.split(":", 1)[1].strip()) < 4:
                    errs.append(f"{tag}：{col} 写了 N/A 但没给理由")
                continue
            used += 1
            hits = []
            for w in sorted(VAGUE, key=len, reverse=True):
                if w in v and not any(w in h for h in hits):
                    hits.append(w)
            for w in hits:
                errs.append(f"{tag}：{col} 含不可判定词「{w}」——预期必须是具体值")
        if used < 2:
            errs.append(f"{tag}：预期结果只有 {used} 维有具体值，至少需要 2 维（UI/API/DB）")

        # 出处
        ev = (r.get("代码出处") or "").strip()
        if not ev:
            errs.append(f"{tag}：代码出处为空")
        elif not EVIDENCE_RE.search(ev):
            errs.append(f"{tag}：代码出处需形如 path/to/file:行号，实际 {ev!r}")

    # 每个测试点正反都要有
    for tp in tp_order:
        c = per_tp[tp]
        if c["正"] == 0:
            errs.append(f"{tp}：缺少正向用例")
        if c["反"] == 0:
            errs.append(f"{tp}：缺少反向用例")

    total = len(rows)
    pos = sum(c["正"] for c in per_tp.values())
    neg = sum(c["反"] for c in per_tp.values())

    if errs:
        for e in errs:
            print(f"FAIL {e}")
        print(f"\n结论：FAIL —— {len(errs)} 个问题，{len(tp_order)} 个测试点 / {total} 条用例")
        return 1

    detail = "  ".join(f"{tp}(正{c['正']}/反{c['反']})" for tp, c in sorted(per_tp.items()))
    print(f"PASS 检查通过：{len(tp_order)} 个测试点 / {total} 条用例（正 {pos} / 反 {neg}）")
    print(f"     分布：{detail}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
