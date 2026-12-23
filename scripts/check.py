#!/usr/bin/env python3
"""檢查草稿資料夾。用法：python3 scripts/check.py drafts/<資料夾>
✗ 一定要處理；？ 要問作者是不是故意寫的；△ 是提醒。
作者說可以，就在核對表加一列，寫上該詞、數字和「作者核准公開」。"""
import re
import sys
from pathlib import Path

ZH = "一二兩三四五六七八九十百千萬億"
HAN = re.compile(r"[\u4e00-\u9fff]")
CONTACT = re.compile(r"@[\w.-]+\.\w+|09\d{8}")
FINANCE = re.compile(r"估值|投資比例|正在募資|募資中|(?<![A-Za-z])(?:SAFE|ARR|MRR)(?![A-Za-z])", re.I)
SENSITIVE = re.compile(r"募資|營收|成本")  # 同一句有金額或比例才問，否則只提醒
AMOUNT = re.compile(rf"[\d{ZH}][\d,.{ZH}]*\s*(?:萬|億|美元|歐元|元|%|k\b|M\b)", re.I)
NUMBER = re.compile(r"(?<![A-Za-z\d,.])\d[\d,.]*(?![A-Za-z\d])")  # a16z 這類名稱不算
ZH_NUMBER = re.compile(rf"(?<![幾數上{ZH}])[{ZH}]*[百千萬億][{ZH}]*(?=多?(?:個|人|位|家|件|美元|歐元|元|次))")


def clean(n):
    return n.replace(",", "").rstrip(".")


def drafts_in(folder):
    return [p for p in (Path(folder) / "threads.md", Path(folder) / "ig.md") if p.exists()]


def check(folder):
    """回傳一定要處理的問題。"""
    table_file = Path(folder) / "核對表.md"
    if not table_file.exists() or not drafts_in(folder):
        return ["需要 核對表.md，以及 threads.md 或 ig.md"]
    rows = table_file.read_text(encoding="utf-8").splitlines()
    usable = "\n".join(r for r in rows if "不公開" not in r)  # 標不公開的數字不放行
    table = {clean(n) for n in NUMBER.findall(usable)}
    approved = [r for r in rows if "作者核准公開" in r]

    def allowed(word, sentence):
        needed = [word] + [m.strip() for m in AMOUNT.findall(sentence)]
        return any(all(x in r for x in needed) for r in approved)

    errors = []
    for draft in drafts_in(folder):
        for i, line in enumerate(draft.read_text(encoding="utf-8").splitlines(), 1):
            where = f"{draft.name}:{i}"
            errors += [f"{where} 含聯絡方式「{w}」" for w in CONTACT.findall(line)]
            for sentence in re.split(r"[。！？!?]", line):
                words = FINANCE.findall(sentence)
                if AMOUNT.search(sentence):
                    words += SENSITIVE.findall(sentence)
                errors += [f"？{where} 提到「{w}」：{sentence.strip()}｜是故意寫的嗎？"
                           for w in dict.fromkeys(words) if not allowed(w, sentence)]
            text = re.sub(r"^\s*\d+[.、]\s", "", line)  # 條列編號不算
            errors += [f"{where} 數字 {n} 不在核對表，請補來源或問作者" for n in NUMBER.findall(text) if clean(n) not in table]
            errors += [f"{where} 中文數字 {n} 不在核對表，請補來源或問作者" for n in ZH_NUMBER.findall(text) if n not in usable]
    return errors


def remind(folder):
    """回傳提醒。門檻參考作者 6 篇舊文（430–1,613 字、平均句長 21–40 字、都有原話）。"""
    notes = []
    for draft in drafts_in(folder):
        text = draft.read_text(encoding="utf-8")
        for w in sorted(set(SENSITIVE.findall(text))):
            notes.append(f"{draft.name} 提到「{w}」，確認是一般說法")
        if draft.name != "threads.md":
            continue
        lengths = [len(HAN.findall(s)) for s in re.split(r"[。！？!?\n]+", text)]
        lengths = [n for n in lengths if n > 1]
        average = sum(lengths) / len(lengths) if lengths else 0
        if sum(lengths) < 430:
            notes.append(f"只有 {sum(lengths)} 字，比作者舊文都短，故事可能沒講完")
        if average < 20:
            notes.append(f"平均句長 {average:.0f} 字，太碎，不像作者")
        if not re.search(r"「[^」]{4,}」", text):
            notes.append("沒有任何原話，問作者有沒有真實對話可以放")
    return notes


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    found = check(sys.argv[1])
    for e in found:
        print(e if e.startswith("？") else "✗ " + e)
    for n in remind(sys.argv[1]):
        print("△", n)
    print(f"{len(found)} 個問題")
    sys.exit(1 if found else 0)
