#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# =============================================================================
# TDCA 制度水印
# FC-ID: TDCA-FC-OPS-001 | 目标函数: 构建产物归属核验（TREE-ISOLATE-001 块C-2）
# 约束矩阵: FRONTEND-ROLLBACK-001 口径四条#2——以内容特征判树别，⛔ 以壳 title/目录名判
# 判据（两树互斥实测：新 dist nav-more=1/home-portal=0；旧 bundle nav-more=0/home-portal=1）：
#   tdca-site      树：产物含 testid 'nav-more'（页内 MORE_GROUPS 导航）
#   tdca-frontend  树：产物含 'home-portal'（旧壳落地页 testid）且无 'nav-more'
# 注意：「工具货架」等词面两树均有（频道页入口），⛔ 作判据（初版误用已自纠）
# 停手线：两特征同现/同无（不可稳定区分）⟹ 判 unknown 退出 1，改文件清单哈希比对，⛔ 硬套
# 用法: check-artifact-attribution.py <dist目录>
# 输出: 归属判定（ATTR:...）＋退出码 0（tdca-site）/ 1（其他或不可判）
# 嵌入: 发布前必跑；发布后回报必附本器输出（口径四条#4）
# =============================================================================
import re
import sys
from pathlib import Path

FEAT_SITE = "nav-more"      # tdca-site 页内导航 testid（旧树产物无）
FEAT_LEGACY = "home-portal"  # 旧壳落地页 testid（tdca-site 产物无）


def main() -> int:
    if len(sys.argv) != 2:
        print("用法: check-artifact-attribution.py <dist目录>", file=sys.stderr)
        return 64
    dist = Path(sys.argv[1])
    if not dist.is_dir():
        print(f"❌ dist 目录不存在: {dist}")
        return 66

    index_html = dist / "index.html"
    if not index_html.is_file():
        print("❌ 缺 index.html")
        return 66
    m = re.search(r"assets/index-[^\"']+\.js", index_html.read_text(encoding="utf-8", errors="replace"))
    main_bundle = m.group(0) if m else None

    corpus = ""
    for js in sorted(dist.glob("assets/*.js")):
        try:
            corpus += js.read_text(encoding="utf-8", errors="replace")
        except OSError:
            pass

    has_site = FEAT_SITE in corpus
    has_legacy = FEAT_LEGACY in corpus

    print(f"main_bundle: {main_bundle}")
    if has_site and not has_legacy:
        print("ATTR:tdca-site")
        print("VERDICT:PASS（属在役树产物）")
        return 0
    if has_legacy and not has_site:
        print("ATTR:tdca-frontend（旧树产物·⛔ 禁发）")
        print("VERDICT:FAIL")
        return 1
    print("ATTR:unknown（特征不可稳定区分·停手，改文件清单哈希比对）")
    print("VERDICT:FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
