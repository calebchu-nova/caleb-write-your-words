#!/usr/bin/env python3
"""用不同的假資料測 check.py。用法：python3 tests/test_check.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check import check

TABLE = "獎金 500,000 歐元；一梯 8 週\n估計 700 萬｜不公開\n營收 300 萬美元｜作者核准公開"
CASES = [  # (情境, 草稿, 應不應該擋)
    ("正常貼文", "一梯 8 週，獎金 500000 歐元。", False),
    ("條列編號不算數字", "1. 先聽\n2. 再問", False),
    ("英文單字裡剛好有 arr、safe", "Safety first, carry on and arrive.", False),
    ("募資資訊", "他們正在募資。", True),
    ("英文財務詞緊接中文", "公司ARR很高", True),
    ("聯絡信箱", "寫信到 someone@example.com", True),
    ("核對表沒有的數字", "超過 9999 人使用。", True),
    ("中文數字沒有來源", "有三萬人用過。", True),
    ("核對表標不公開的數字", "大約 700 萬。", True),
    ("一般提到募資", "這是歐洲的新創募資年會。", False),
    ("營收和金額同一句", "上個月營收二十萬美元。", True),
    ("作者核准的營收", "去年營收 300 萬美元。", False),
    ("核准的是別的金額", "去年營收 500,000 美元。", True),
    ("名稱裡的數字", "a16z 也投早期。", False),
    ("口語的千萬不要", "千萬不要放棄，幾百個理由都一樣。", False),
]

failed = 0
for name, text, should_block in CASES:
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "核對表.md").write_text(TABLE, encoding="utf-8")
        Path(tmp, "threads.md").write_text(text, encoding="utf-8")
        ok = bool(check(tmp)) == should_block
    failed += not ok
    print("通過" if ok else "失敗", name)
print(f"{len(CASES) - failed}/{len(CASES)} 通過")
sys.exit(1 if failed else 0)
