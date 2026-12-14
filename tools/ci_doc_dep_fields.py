#!/usr/bin/env python3
"""ci_doc_dep_fields —— DEPV4-001 C 段：制度类文件两字段（depends_on/conforms_to）缺项提示。

强度：提示（恒 exit 0），⛔ 阻断合并（存量多，强阻断会瘫）。
触发面：只查调用方给出的「本次变更或新增」文件列表（CI 内由 git diff 供名），⛔ 扫全库存量。
制度类判定：文件名含 规范/规则/条例/办法/白皮书 且位于 docs/ 下之 .md/.yaml 正文件。
用法：python3 tools/ci_doc_dep_fields.py <file...>  （或经 stdin 逐行供名）
"""
import re
import sys

KW = re.compile(r"(规范|规则|条例|办法|白皮书)")
FIELDS = ("depends_on", "conforms_to")


def is_institutional(path: str) -> bool:
    if not path.startswith("docs/"):
        return False
    if not path.endswith((".md", ".yaml", ".yml")):
        return False
    name = path.rsplit("/", 1)[-1]
    return bool(KW.search(name))


def head_text(path: str, limit: int = 30) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[:limit])
    except OSError:
        return ""


def main() -> int:
    args = sys.argv[1:]
    if not args:
        args = [ln.strip() for ln in sys.stdin if ln.strip()]
    hints = 0
    for p in args:
        if not is_institutional(p):
            continue
        head = head_text(p)
        missing = [fld for fld in FIELDS if not re.search(rf"^\s*{fld}\s*:", head, re.M)]
        if missing:
            hints += 1
            print(f"HINT {p} missing:{'+'.join(missing)}")
        else:
            print(f"OK   {p}")
    print(f"ci_doc_dep_fields: {hints} hint(s), non-blocking (exit 0)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
