# TDCA-ASSERT-L1SI257-CCHK-002 · **《合规检查规范》V1.0-FROZEN 断言集（升版）**（`16` 断言 ＋ `4` 负例 ／ **对象＝`V1.0-FROZEN`（十三字段／`effective_date`）** ／ 自检 **`16`／`16`**・负例 **`4`／`4`**）（所在册 `checks/`）

> 件号：**TDCA-ASSERT-L1SI257-CCHK-002**（所在册 `checks/`） ｜ 版本：**V2.0** ｜ 日期：**2026-12-17**（+08） ｜ 所在册 **checks/**
> 性质：机验断言集（内部件 · ⛔ 外发）｜操作类型：**Check** ｜会话框：**L1-SI-257**
> 来处（创始人本框逐字）：「**补**」（补 `V1.0-FROZEN` 之断言升版）
> 对象：`TDCA-STD-CCHK-001-合规检查规范（人读版）V1.0-FROZEN.md` ＋ `（机读版）V1.0-FROZEN.yaml`（所在册 `standards/`）｜参照 `TDCA-AMEND-L1SI257-CCHKV10-D1D5-001`（所在册 `amendments/`）
> 依据：`TDCA-ASSERT-L1SI257-CCHK-001`（所在册 `checks/`·旧版对 `V0.2-DRAFT`）｜`TDCA-SIGNOFF-L1SI257-CCHKV10-001`（所在册 `decisions/`）
> 已查册：`_tdca_family_lookup_v1.py 合规检查 规则元结构 修订` → **命中 `67` 条**（`decisions 46`／`assessments 6`／`checks 6`／`handoffs 4`／`amendments 2`／`standards 2`／`proposals 1`）
> 所引最新表述件：`TDCA-STD-CCHK-001-合规检查规范（人读版）V1.0-FROZEN`（所在册 `standards/`）
> 时区 `+08` ｜ ⛔ 不含凭据值与人名

---

## 一、一句

旧断言集对象是 `V0.2-DRAFT`（十一字段／`effective_from`）⟹ **⛔ 直跑 FROZEN**。本件**按已生效的 `V1.0-FROZEN` 重出断言**：`16` 条正向 ＋ `4` 条负例；校验器 `.tdca-nca/scripts/_l1si257_cchk_assert_v2.py` 自检 **`16`／`16` ｜ `4`／`4` ｜ `SELFCHECK=PASS`**。

## 二、断言 `16` 条（逐条 · 对象 FROZEN）

| # | 断言（可机判文本/字段判） |
|---:|---|
| `B-01` | 文首具 `V1.0-FROZEN` 且标「已签批」 |
| `B-02` | 有 `effective_date`；除 `⛔` 警示行外**无** `effective_from` |
| `B-03` | 具 `actor`；schema 标「强制 `9`／元数据 `4`」 |
| `B-04` | 第七条第（三）款句在（未到 `effective_date`：可读·可列·可报；⛔ 出红 ⛔ 出绿） |
| `B-05` | 「黄区放行不是豁免」＋「红区才无豁免」 |
| `B-06` | 第九条权威序句在（⛔ 两序并存） |
| `B-07` | 第十五条引 `TDCA-REG-L1SI246-CCHKPACK-PROMOTE-001`（所在册 `regulations/`）＋ ⛔ 另立第二套 |
| `B-08` | 「自签批之日起施行」＋ `2026-12-17` |
| `B-09` | `trigger` 必须写全 |
| `B-10` | `2027-03-01` ＋ 「更新／停用状态核验」 |
| `B-11` | 回归样例表 ＋ `FIX-001`~`003` 移出主表 |
| `B-12` | 附录 C 第 `4` 点口径（备案为接入前置义务·密评同步＋定期） |
| `B-13` | 机读版 `version=V1.0-FROZEN`／`status=frozen-effective` |
| `B-14` | 机读版 `signature.status=signed` 且 `effective_date=2026-12-17` |
| `B-15` | 机读版 `rule_schema_fields` 计数 `13` 且 `effective_date` 在 mandatory |
| `B-16` | 追加件具第二十三条／第二十四条 ＋ SLA `30` |

## 三、负例 `4` 条（证检测力）

| # | 变异 | 期望 |
|---:|---|---|
| `M-01` | 把受验文本 `effective_date` 换回 `effective_from` | `B-02` 必 `False` |
| `M-02` | 删「黄区放行不是豁免」 | `B-05` 必 `False` |
| `M-03` | 机读版 `version` 改 `V0.2-DRAFT` | `B-13` 必 `False` |
| `M-04` | 追加件「第二十四条」改「第二十五条」 | `B-16` 必 `False` |

## 四、判性与边界

| 事 | 定 |
|---|---|
| 自检 | **`16`／`16` ｜ `4`／`4` ｜ `SELFCHECK=PASS`**（本侧出件前自检） |
| 机验归属 | **正式机验仍须执行侧跑**（照步③之例）；本侧自检 ⛔ 充正式核证 |
| 旧版处置 | `TDCA-ASSERT-L1SI257-CCHK-001`（所在册 `checks/`·对 `V0.2-DRAFT`）**留档不动**（追加制）；`V1.0-FROZEN` 以本件为准 |
| ⛔ | 改 `V1.0-FROZEN` 原件 ｜ 以本件充正式核证 ｜ 对外 |

**如实两条**：① 本断言集**只验文本／机读字段一致**，**⛔ 验检查器实现**；② `4` 条负例为**最小检测力证**，**⛔ 全覆盖**（异审后 `B-11`／`B-16` 已改严：三词＋「移出主表」句；锚 `SLA ＝ 30 天` ＋ `0` 容忍）。⚠️ **覆盖缺口**：五值中第十八条三件与「首批罪名 `5`~`8`」**未设断言**（如实标注）。

## 五、四问（判据 `C-22`／`C-23`）

| 问 | 答 |
|---|---|
| 物在否 | 本件在 `checks/`；机读 `yaml` 同册；校验器在 `.tdca-nca/scripts/` |
| 数据留否 | 可复现（脚本可重跑）／能判别（`16`／`4` 逐条）／能调用（执行侧可即依本件跑正式机验） |
| 值守记否 | 已入链 |
| 规矩改否 | ⛔ 改在册他件 |

---

*Reasonix（智库侧）· `L1-SI-257` · Check（`V1.0-FROZEN` 断言集升版）· `2026-12-17`（+08）*
