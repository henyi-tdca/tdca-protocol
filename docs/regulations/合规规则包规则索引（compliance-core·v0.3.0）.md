# CCHK 规则索引（人读页）


- 规则包：`compliance-core` v0.3.0（frozen-effective）
- 规则数：**14**（本表数据行数同源一致）
- 包元数据：包名 `compliance-core`｜版本 `0.3.0`｜状态 `frozen-effective`｜规则数 `14`｜摘要值 `sha256:57007c7d07a1ee5ffc98b08f723a1cbc4242514069a3e4a99b693a79dcf43427`

| 规则号 | 题名 | 法源 | 条文 | 版本 | 核验档 | 失败级 | 归属 | 要素类 | 法源层 | 适用环 |
|---|---|---|---|---|---|---|---|---|---|---|
| CCHK-CON-001 | 电子签名须符合可靠电子签名要件（sig.type／证书链／时间戳三要件） | 中华人民共和国电子签名法 | 第十三、十四条 | 2019-04-23 | mirror | yellow | machine | none | interp | 签约 |
| CCHK-CON-002 | 仲裁条款须符合新仲裁法第 27—28 条要件（意思表示／仲裁事项／仲裁机构） | 中华人民共和国仲裁法 | 第二十七、二十八条 | 2026-03-01 | mirror | yellow | machine | none | interp | 签约 |
| CCHK-CON-003 | B2B 付款账期不得超过 60 日 | 保障中小企业款项支付条例 | 第九条 | 2025-06-01 | mirror | yellow | machine | none | interp | 签约、结算计税 |
| CCHK-CON-004 | 计费口径须卡时/核时双计量＋Token 明示＋单价非空 | 工业和信息化办公厅关于规范互联网数据中心业务计费管理工作的通知 | 二（三）（四） | 2026-09-24 | verified | yellow | machine | none | interp | 结算计税 |
| CCHK-CON-005 | 格式条款须显著提示＋单独同意（形式面；实质效力归 human） | 中华人民共和国民法典 | 第四百九十六条 | 2021-01-01 | mirror | yellow | machine | none | interp | 签约 |
| CCHK-CON-006 | 智能体创世声明六要素齐备且要素闭合（含负空间款） | 智能体定义条例（经《TDCA适用法律文献清单》九组索引在册） | 第八条 | V1.0已生效 | verified | red | machine | agent | interp | 签约 |
| CCHK-CON-007 | 准据法与争议解决地须明列（形式明确性） | 中华人民共和国涉外民事关系法律适用法 | 第三、四十一条 | 2011-04-01 | mirror | yellow | machine | none | interp | 签约 |
| CCHK-CON-008 | 版权/数据资产须挂登记凭证（通过附免责句） | 中华人民共和国民法典 | 第一百二十七条 | 2021-01-01 | mirror | yellow | machine | none | meta | 授权配置 |
| CCHK-CON-009 | 退出数据处置＋撤销程序两条款须俱在 | 信用及遗产管理 | §三 | 2026-11-03 | verified | yellow | machine | none | interp | 信用及遗产管理 |
| CCHK-CON-010 | AI 生成内容责任分配条款与训练数据来源记录须俱在 | 最高人民法院关于依法审理涉人工智能纠纷案件的意见 | 二（八） | 2026-09-07 | verified | yellow | machine | none | interp | 签约 |
| CCHK-SELF-001 | 引用法条版本须与在册版本快照一致（cited.version==registry.current） | 国家法律法规数据库（版本核验源） | 版本对照 | 2026-12-09 | mirror | yellow | machine | none | interp | 制度发布前 |
| CCHK-SELF-002 | 制度件不得将已废止法名援引为现行依据 | 民法典（援引纪律） | 使用须知 1 | 2021-01-01 | verified | yellow | machine | none | interp | 制度发布前 |
| CCHK-SELF-003 | 跨文档同一事实多取值并存须报 yellow（逐键列示） | 跨文档同一事实一致性（智库侧核证实践） | 同一事实键取值唯一 | 2026-12-09 | verified | yellow | machine | none | interp | 制度发布前 |
| CCHK-SELF-004 | 规则包内不得含 verification_level=unverified 之规则 | 外部法规与政策入库规范 | §四 | 2026-12-09 | verified | red | machine | none | negspace | 装载时 |
