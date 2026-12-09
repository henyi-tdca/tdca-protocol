"""CCHK 合规检查器（一期）。

规则包 schema（八栏）与 fail-closed 加载器（四硬约束 L1–L4）。

承 TDCA-REG-L1SI246-CCHKPACK-PROMOTE-001（V1.0-FROZEN）：
- 编译不即生效（G-1）；核验三档（G-3）：unverified 拒装、mirror 封顶 yellow；
- 两栏并置（G-4）：本工具之判定输出为检查五态，制度三态归智库侧裁定栏；
- 阈值机判（G-5）：规则内任何数值必须来自条文或数据，不许人拍入硬闸。

PR-1 范围：schema ＋ 加载器 ＋ 5 样例规则 ＋ fixtures。
PR-2 范围：CLI ＋ 五态报告 ＋ NCA 写入（evaluator/report 随 PR-2）。
"""

__version__ = "0.1.0"
