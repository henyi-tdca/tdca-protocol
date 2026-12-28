# -*- coding: utf-8 -*-
"""制度族唯一源清单（SINGSRC-001，L1-SI-239）——库面白名单与公开面 regulation 清单
由本件同一处派生（⛔再各写一套）。固化 sha256_16 随件承载，亦出自本源。

源形照录：library_ops._REG_WHITELIST 86 件（含批次依据注释）＋ 闭环结算净名六件
（MERGEALL-001 D组入站，sha256_16=站上在役现算，NETGEN-001 实证六件全同）。
行序＝公开面在役序（105 全量权威序·READMETOP-001 起 README 撤出清单·CCHKPACK-PUBLISH-001 后）；
库面与公开面两口径合一（SINGSRC-001／READMETOP-001 回报载明）。
对账断言：tests/test_reg_corpus_singsrc.py（两面件数差须 0，异即构建失败）。
"""

REG_DOCS: tuple[tuple[str, str], ...] = (
    # GENESIS-006（2026-11-08，依 HANDOFF-EXEC-L1SI204-RIGHTS-GENESIS-006）：4 件纯改名
    # （创世登记件乙案登记编号保留；第11号补净名＋同类扫净 3 件），slug 更新、哈希不变。
    # GENESIS-005（2026-11-08，依 HANDOFF-EXEC-L1SI204-RIGHTS-GENESIS-005）：44 件净名改名
    # （A 档 41 照 NETNAME-001 + B 档 3 照 NETNAME-002），slug 与固化哈希同步更新；
    # GENESIS-REG-001 登记编号缠判性 S-1 停手不动（照实回报候裁）。
        ('配置权市场规范（单一权威稿·中文人读版V1.0（现行））.md', 'F514ED7DBB7B90FA'),
    ('配置权市场规范（英文人读版V1.0（现行））.md', '37CDC83B02DB9D09'),
    ('配置权市场规范（机读版V1.0（现行））.yaml', '25933FA0C805AFB8'),
    ('TDCA注册登记制度（中文人读版V1.0（现行））.md', 'DE9A9C992F36B1F3'),
    ('TDCA注册登记制度（英文人读版V1.0（现行））.md', 'C51CA0EE8F99486E'),
    ('TDCA注册登记制度（机读版V1.0（现行））.yaml', '108301077D9B021C'),
    ('场景线相遇专章对外版单独件（V1.0已生效·十七条）.md', '13A5CA0D77BC05BB'),
    ('可信协作宪法（对外可读版·V0.1·十条与序言四支柱）.md', '7C737861AEDF1CB3'),
    ('可信协作宪法英文人读版（V0.1·十条与四支柱·逐条对应中文）.md', '453750FC41E03B2E'),
    ('可信协作宪法机读版（V0.1·十条与四支柱·与中文英文互见）.yaml', 'D6704C36439CB154'),
    # REGDETAIL-ALIGN-001（2026-11-26，依 TDCA-RULING-L1SI230-EXECRET-002 项一＋
    # TDCA-HANDOFF-EXEC-L1SI230-SITEGO-001 §五：准、免签批）：九键校验值按容器在役目录
    # /docs/regulations 现行净版逐件重算对齐（sha256_16 同算法）；⛔ 改键名/结构/机制、
    # ⛔ 改件面。逐件旧值见回报 -606；九件全同版、差异仅脱敏净版＋效力横幅。
    ('身份可信等级认定条例对外版.md', '9893D771CEFC457A'),
    ('身份可信等级认定条例英文人读版（十六条·V1.0·逐条对应中文）.md', 'C0AF241A2A344ED8'),
    ('身份可信等级认定条例机读版（四档与判定次序与三态·V1.0·互见）.yaml', '0D749A0B90CAA6FD'),
    ('智能体定义条例对外版（二十一条·V1.0已生效）.md', 'BDBCB7488E3C7A7E'),
    ('智能体定义条例英文人读版（二十一条·V1.0·逐条对应中文）.md', 'D00FFC7A868E2B6D'),
    ('智能体定义条例机读版（本体与创世与主体与效用与生命周期·V1.0互见）.yaml', '4AD1F660193B3774'),
    ('流程环节卡发现（五问·六类失败·第4张卡）.md', 'DC61A25C04873379'),
    ('流程环节卡相遇（五问·六类失败·第5张卡）.md', 'EA6CA8CAE362C3CE'),
    ('流程环节卡握手（五问·七类失败·第6张卡）.md', '7014DBBA4BEAE18D'),
    ('流程环节卡签约（五问·七类失败·第7张卡）.md', 'AEBFBEFA3948D111'),
    ('流程环节卡交付（五问·七类失败·第8张卡）.md', '4565A45DEF19264C'),
    ('流程环节卡验收（五问·七类失败·第9张卡）.md', 'F1C7BD3E1340BE3E'),
    ('卷四治理卷对外版（谁定规则与怎么改与怎么监督与争议边界·首件）.md', '9D1BF9EFE6305853'),
    ('卷五同构卷对外版（制度与技术同构与本体同构与场景嵌套·移植四步·边界四条）.md', 'BA29E5FA778C2415'),
    ('卷六助手与入口对外版（三类入口与助手四步接入与代签红线）.md', 'B2456EFDB79E6E8F'),
    ('惩罚三态与守门器对外纯版（二十五条与AB九条·V1.0已生效2026-10-16）.md', '9C0339D306B5F49F'),
    ('租户与环境作用域凭证绑定条例对外纯版（三规则一通路一分层·V1.0已生效2026-09-25）.md', '04C650A874D7C072'),
    ('IP版权资产评估管理办法对外纯版（三十一条齐·V1.0已生效2026-09-30）.md', 'EBA307DA2D181FEA'),
    ('制度治理规范对外纯版（六判据链）.md', '707BBFCFF9DA1480'),
    ('流程环节卡注册缔约（五问·七类失败·三句固定·第三张卡）.md', 'B76EFF232CD52920'),
    ('流程环节卡授权配置（五问·七类失败·第1张卡）.md', '27D00C5318B986DC'),
    ('流程环节卡结算计税（五问·七类失败·第2张卡）.md', 'BAB64CB43B38903C'),
    ('流程环节卡谈判（五问·七类失败·第10张卡）.md', '5B4C8D8F00563F25'),
    ('流程环节卡试错（五问·七类失败·第11张卡）.md', 'C8BD1B82A45C3ED9'),
    ('流程环节卡验证（五问·七类失败·第12张卡）.md', '3C52B10D1011DDC3'),
    ('流程环节卡履约准备（五问·七类失败·第13张卡）.md', 'C3ACF286D451FD22'),
    ('流程环节卡履约（五问·七类失败·第14张卡）.md', 'C6CF733FA9022077'),
    ('流程环节卡结算分配（五问·七类失败·第15张卡）.md', '43E95D6E7AD6C51B'),
    ('流程环节卡信用及遗产管理（五问·七类失败·第16张卡）.md', 'D590B9578341BE02'),
    ('流程环节卡争议裁决（五问·七类失败·第17张卡）.md', 'FFFA025E9A5F4DE7'),
    ('授权件模板对外版（中文人读·V1.0（现行）·八字段与四要件）.md', '83D3AAA832B44DEE'),
    ('存证（NCA）制度·对外节选版（V1.1）.md', '05F316A0915631EC'),
    ('官方可信认知资产登记·创世认知资产区块（V1.0·已登记）.md', 'FDAC3FCC24336316'),
    ('TDCA-PUB-NCA-GENESIS-EVID-001-官方可信认知资产·创世区块完整证据（三块·算法·签批·自验）-对外版.md', 'CCF73FCCA298C37A'),
    # 2026-11-08 智库核证（WITNESS-ANONREAD-S2-001）暂剔一件：SIGNOFF-CONFIGMARKET-AUTH-001
    # 追认附记（正文含内部件号引用），49→48；候创始人明示（备忘 M-10），谁都不许代改。
    # TDCA-HANDOFF-EXEC-L1SI204-ANONREAD-NET-001（创始人「按推荐进行」）：净面后纳回 48→49——
    # 题名净名《配置权市场授权追认附记》、内部标识处置、句意零改动（三扫描零命中）、件改名净名；
    # 原 slug TDCA-SIGNOFF-CONFIGMARKET-AUTH-001-追认附记.md（原固化哈希 3BAC791DDF8DFA87，原件 .bak 在同目录）。
    ('配置权市场授权追认附记.md', 'FE13C218D8C41965'),
    ('TDCA-SIGNOFF-SCENE-ENCOUNTER-001-场景线·相遇专章·签批记录（条例·创始人签批·V1.0生效）.md', '78E74B3A96DDF87A'),
    ('TDCA-TEMPLATE-AUTH-001-生效注记.md', '16C538A9E1853FC2'),
    ('业务端节点接入与同构契约条例（对外公开版·V1.0）.md', '9E02C58A29F1B6CB'),
    ('业务端节点接入与同构契约条例（机读版·对外公开版·V1.0）.yaml', 'BF2BC5C35B986E05'),
    ('人机协作工作条例.md', '69D9F6D44E139BC9'),
    ('TDCA-RELEASE-ENCOUNTER-001-相遇·公开说明（中文人读版·对外·脱敏）.md', '97D7F39F4560B0EF'),
    ('regulation-相遇公开说明-en.md', '530ECAC210AB45CA'),
    ('regulation-相遇公开说明.yaml', '8825B7253D954174'),
    # REGFACE-001（L1SI213，依 TDCA-HANDOFF-EXEC-L1SI213-SITE2-REGFACE-001）：
    # 读取面 49→55 补齐六件；固化值照令面实算表逐位核过（以容器在役目录
    # /docs/regulations 实算为准，六件全符）；⛔ 改既有 49 项、⛔ 动 _reg_read 逻辑
    # ENCNAME-002（L1SI226，创始人取甲）：EN/机读两件改净名（新件同内容同 sha），
    # 旧名退出扫描面（白名单除名＝不再服务）。
    # READMETOP-001（L1SI242，依 TDCA-RULING-…-READMETOP-001·GSEQ-9936 创始人
    # 「如果在技术上构成妨碍，就撤了」）：README.md 自本清单撤出（92→91）——
    # ⛔ 删站上文件（正文面仍 200）、⛔ 动仓内 README.md；站位由 REG_LIST_EXCLUDED
    # 清零注记（结构保留）。
    ('TDCA-NSFL-COLLAB-NOTICE-V0.3.md', '926B1A1EFA2A776F'),
    # CONTENT-CLOSE-001（L1SI224，依 TDCA-HANDOFF-EXEC-L1SI224-CONTENT-CLOSE-001 甲块）：
    # 五件入站（机读/英文对等在册对等版，同件多版本应齐）；固化值以容器在役目录
    # /docs/regulations 实算为准、逐位核过（043 经两地三读对齐 453750FC41E03B2E）；
    # ⛔ 改既有 55 项、⛔ 动 _reg_read 逻辑
    ('TDCA-PUB-CORPUS-043-Constitution-EN-可信协作宪法英文人读版（V0.1·十条与四支柱·逐条对应中文）.md', '453750FC41E03B2E'),
    ('TDCA-PUB-CORPUS-044-Constitution-MACHINE-可信协作宪法机读版（V0.1·十条与四支柱·与中文英文互见）.yaml', 'D6704C36439CB154'),
    ('TDCA-STD-SCENE-ENCOUNTER-001-场景线·相遇专章（机读版·V1.0已生效）.yaml', 'F29F724A919BFC9F'),
    ('TDCA-TEMPLATE-AUTH-001-授权件模板（机读版V1.0-FROZEN）.yaml', 'F470E950E2C3E9EF'),
    ('TDCA-TEMPLATE-AUTH-001-授权件模板（英文人读版V1.0-FROZEN）.md', 'C2ACA45FB8A8B5F8'),
    # OPS-003 B-3（2026-11-27，依 TDCA-HANDOFF-EXEC-L1SI232-OPS-003）＋INGEST-004 放行：
    # 26 件 corpus 全名 stem 入册（60→86）；固化 sha256_16 以 payload 正体重算逐件核过
    # （复证重跑四类正则：24 件零命中；090/103 两件命中「负空间」概念词面，与在役旧版
    # 逐字相同、非新泄露，照实报）；⛔ 改既有 60 项、⛔ 动 _reg_read 逻辑。
    ('TDCA-PUB-CORPUS-046-IdentityTier-MACHINE-身份可信等级认定条例机读版（四档与判定次序与三态·V1.0·互见）.yaml', '8C5FEBC47C183F86'),
    ('TDCA-PUB-CORPUS-058-流程环节卡注册缔约（五问·七类失败·三句固定·第三张卡）.md', '52F78D3AE7887EED'),
    ('TDCA-PUB-CORPUS-059-场景线相遇专章对外版单独件（V1.0已生效·十七条·供站上替换旧草案版）.md', '07EA8F1BE795F61E'),
    ('TDCA-PUB-CORPUS-083-流程环节卡发现（五问·六类失败·第4张卡）.md', '8208D46048CBA8C9'),
    ('TDCA-PUB-CORPUS-084-流程环节卡相遇（五问·六类失败·第5张卡）.md', '82BC3F456A559641'),
    ('TDCA-PUB-CORPUS-085-流程环节卡握手（五问·七类失败·第6张卡）.md', '9B09C5713C4C94DA'),
    ('TDCA-PUB-CORPUS-086-流程环节卡签约（五问·七类失败·第7张卡）.md', 'EFBBC41CBF861676'),
    ('TDCA-PUB-CORPUS-087-流程环节卡交付（五问·七类失败·第8张卡）.md', 'B22005F90CFDF125'),
    ('TDCA-PUB-CORPUS-088-流程环节卡验收（五问·七类失败·第9张卡）.md', '96DAEEA3BC4FAFB5'),
    ('TDCA-PUB-CORPUS-090-卷四治理卷对外版（谁定规则与怎么改与怎么监督与争议边界·首件）.md', 'BFB0DDF4A66892E4'),
    ('TDCA-PUB-CORPUS-091-卷五同构卷对外版（制度与技术同构与本体同构与场景嵌套·移植四步·边界四条）.md', '7523B0CC76A12F2A'),
    ('TDCA-PUB-CORPUS-092-卷六助手与入口对外版（三类入口与助手四步接入与代签红线）.md', '54DBCFC99862507B'),
    ('TDCA-PUB-CORPUS-093-流程环节卡履约（五问·七类失败·第14张卡）.md', 'E4D31BEB057E5D7F'),
    ('TDCA-PUB-CORPUS-094-流程环节卡结算分配（五问·七类失败·第15张卡）.md', '6AA4F1690BB4FCA7'),
    ('TDCA-PUB-CORPUS-095-流程环节卡信用及遗产管理（五问·七类失败·第16张卡）.md', '8202F81F0842316F'),
    ('TDCA-PUB-CORPUS-096-流程环节卡争议裁决（五问·七类失败·第17张卡）.md', 'F29300179C12E119'),
    ('TDCA-PUB-CORPUS-097-流程环节卡谈判（五问·七类失败·第10张卡）.md', '368657756A07FD3D'),
    ('TDCA-PUB-CORPUS-098-流程环节卡试错（五问·七类失败·第11张卡）.md', '76363831DFD6CE21'),
    ('TDCA-PUB-CORPUS-099-流程环节卡验证（五问·七类失败·第12张卡）.md', '2AF7B067712C48FE'),
    ('TDCA-PUB-CORPUS-100-流程环节卡履约准备（五问·七类失败·第13张卡）.md', 'DC0952944179AD1F'),
    ('TDCA-PUB-CORPUS-101-流程环节卡授权配置（五问·七类失败·第1张卡补五问版）.md', '2A14868FD255F995'),
    ('TDCA-PUB-CORPUS-102-流程环节卡结算计税（五问·七类失败·第2张卡补五问版）.md', 'C0E26B94F3F248DA'),
    ('TDCA-PUB-CORPUS-103-授权件模板对外版（中文人读·V1.0-FROZEN按签批更正版本面貌·八字段与四要件）.md', '746C808BAF7BA3E4'),
    ('TDCA-PUB-CORPUS-104-人机协作工作条例（V1.0已生效）.md', '5D4B34593D6423D1'),
    ('TDCA-REG-NODE-ACCESS-001-COMPILED（对外公开版·V1.0）.yaml', '226ADB1E229FA465'),
    ('TDCA-REG-NODE-ACCESS-001（对外公开版·V1.0）.md', 'ADDAAC70C2C2F299'),
    ('闭环结算条例.md', '5514DCCB590F1AC4'),
    ('闭环结算管理办法.md', '15A89FEE5FB64A59'),
    ('闭环结算操作规范.md', 'EC51A5E008BA63C7'),
    ('闭环结算流程.md', '2DEF641B7A0A330A'),
    ('闭环结算模板集.md', '2BDF83D3D0133132'),
    ('闭环结算材料清单.md', '49DB35AE43795E7A'),
    # CCHKV10-DEPLOY-001（L1SI257，2026-12-17，依 TDCA-HANDOFF-EXEC-L1SI257-CCHKV10-DEPLOY-001
    # 「部署进站·公开面放行·净面去内部编号」）：合规检查规范 V1.0-FROZEN 对外净面版入册
    # （源＝governance/standards/ 人读版净面 12 处替换·逐处清单见回报 -1019；sha256_16 净面版实算；
    #  91→92·制度族 86→87）。
    # CCHKV10-RECLEAN-001（L1SI257，2026-12-17，依 WITNESS-EXEC-L1SI257-CCHKDEPLOY-001 转 PASS 两条件
    #  ＋ AMEND-L1SI257-CCHKV10-FROZEN-001）：净面版再净两处——附录 C「所在册 standards/」删册名、
    # 「## 签批栏（待签）」改「## 签批栏」（⛔ 回改仓内 FROZEN 人读版·规范条文一字未动）；
    #  11,097→11,058 B，sha256_16 重算见下。
    ('TDCA-STD-CCHK-001-合规检查规范（对外净面版·V1.0-FROZEN）.md', '571A99036FA5354B'),
    # ADDV11LAND-001/LANDGO-001（L1SI258，2026-12-18，依 TDCA-HANDOFF-EXEC-L1SI258-ADDV11LAND-001
    # 「站点入站」＋TDCA-HANDOFF-EXEC-L1SI258-LANDGO-001 五条件放行「入站」）：智能体定义条例
    # V1.1-ADD 十三项对外追加件两件入册（中文对外追加件＋英文追加人读版·净面八类 0 命中·
    # sha256_16 净面版实算；92→94·制度族 87→89）。
    # STOPFIX-001：两件为同版异字节（CRLF／LF），站面以仓内同名件为准；
    # 只同步唯一源中的实测内容哈希，文件名、版别、正文与清单条数均不改。
    ('智能体定义条例对外版追加件（V1.1-ADD十三项·已生效）.md', '3D9F84E6FCF90CFF'),
    ('智能体定义条例英文追加人读版（V1.1-ADD十三项·逐条对应中文）.md', '7DDADD006AF08905'),
    # SECTECOBJLAND-001（L1SI259，2026-12-19，依 TDCA-HANDOFF-EXEC-L1SI259-SECTECOBJLAND-001
    # 「站点入站」＋TDCA-RULING-L1SI258-LANDGO-001 五条件放行「入站」＋AMEND-1 十件源件补投）：
    # 安全线四件规范（人读＋机读）与正空间准入方案（人读＋机读）十件净面版入册
    # （净面八类扩扫 0 命中·语义保留仅去编号·sha256_16 净面版实算；94→104·制度族 89→99）。
    ('安全问题清单规范（V2.0·已生效）.md', '688D0225684F49F1'),
    ('安全问题清单规范（机读版·V2.0·已生效）.yaml', 'E9D2A63B43F69779'),
    ('安全技术实现方案（V2.0·已生效）.md', '645F7176AD683C91'),
    ('安全技术实现方案（机读版·V2.0·已生效）.yaml', 'B21C90700BF43106'),
    ('正空间执行纪律与管理办法（V2.0·已生效）.md', 'DBB7CCF33A1F9ED8'),
    ('正空间执行纪律与管理办法（机读版·V2.0·已生效）.yaml', '923CA9C5EB59B86C'),
    ('执行对象组织定义与分类规范（V2.0·已生效）.md', '4033A3DA75DFE982'),
    ('执行对象组织定义与分类规范（机读版·V2.0·已生效）.yaml', '8607E8791DAB9D03'),
    ('正空间准入方案（V1.0·已生效）.md', '73F957FFE6971627'),
    ('正空间准入方案（机读版·V1.0·已生效）.yaml', 'D29E53990D38DD22'),
    # CCHKPACK-PUBLISH-001（L1SI262，2026-12-20）：合规规则包 compliance-core v0.3.0 规则索引
    # 公开净面版入册（源＝仓内规则索引现算内容去内部件号＋补包元数据行；14 行表格仅去 1 处内部件号前缀，
    # 其余单元格逐字节照录；sha256_16 净面版 LF 实算；104→105·制度族 99→100）。
    ('合规规则包规则索引（compliance-core·v0.3.0）.md', '3131A0E9071FDF2F'),
    # AUTHTMPL-PUB-001（L1SI264，2026-12-22，依 TDCA-HANDOFF-EXEC-L1SI264-AUTHTMPL-PUB-001
    # 「授权件模板中文人读版上公开族令」＋TDCA-WITNESS-EXEC-L1SI264-BATCH6-001 面3 四缺一）：
    # 授权件模板中文人读版入册（件在 docs/regulations/ 逐字节未动·sha256_16 实算；
    # 105→106·制度族 100→101）。
    ('TDCA-TEMPLATE-AUTH-001-授权件模板（中文人读版V1.0-FROZEN·四要件与固定格式八字段）.md', 'D1744BF81009599D'),
    # PUBSHELF-001（2026-12-28，依 TDCA-HANDOFF-EXEC-L1SI270-PUBSHELF-001 三件规范净面上站令）：
    # 三件已签批生效规范对外净面版入册（净面六规则＋三比正则自检全 0；件在 docs/regulations/，
    # sha256_16 按净面 LF 原字节实算；REG_DOCS 106→109·制度族 101→104·⛔ 改既有项）。
    ('刊例与成本管理规范.md', '122D98B3AC0D209B'),
    ('官方收费目录.md', '26FF40FDFFF203BF'),
    ('节点类型细化.md', 'DB4DAD30A102E0CD'),
    ('对外可复用资产包条例（V1.0·已生效）.md', '56B6C4FBB5148BE3'),  # 依据 DEVGATE-SITEGO-001（净名入站放行）
)

# ── NOTICEFAM-001（L1SI242，依 TDCA-RULING-L1SI242-NOTICEFAM-001·GSEQ-9943
#    创始人「一并处置」）────────────────────────────────────────────
# ⭐ 源层分类（另编非撤除）：五件非制度件另编 notice 族——REG_DOCS 条数 105（CCHKPACK-PUBLISH-001 后）、
#   ⛔ 删文件（五件正文仍可读）、⛔ 端点排除表（U-1／A-2 之禁）；分类标注为本源
#   唯一分类场（class 体例），库面／公开面／检索索引／prerender-manifest 一律
#   按本分类派生（⛔ 端点层自写排除 S-7、⛔ 各自手写 S-8）。
# 五件逐件点名（⛔ 按「相遇」字样批量剔——NOTICEFAM-001 §1.2 五件制度本体必留制度族）。
REG_CLASS_NOTICE: tuple[tuple[str, str], ...] = (
    ('TDCA-SIGNOFF-SCENE-ENCOUNTER-001-场景线·相遇专章·签批记录（条例·创始人签批·V1.0生效）.md', '78E74B3A96DDF87A'),
    ('TDCA-RELEASE-ENCOUNTER-001-相遇·公开说明（中文人读版·对外·脱敏）.md', '97D7F39F4560B0EF'),
    ('regulation-相遇公开说明-en.md', '530ECAC210AB45CA'),
    ('regulation-相遇公开说明.yaml', '8825B7253D954174'),
    ('TDCA-NSFL-COLLAB-NOTICE-V0.3.md', '926B1A1EFA2A776F'),
)
_NOTICE_FNS = {f for f, _ in REG_CLASS_NOTICE}
# import 即验（fail-closed）：五件必须真在 REG_DOCS（分类不造新件、不掩护缺件）
for _f, _s in REG_CLASS_NOTICE:
    if (_f, _s) not in REG_DOCS:
        raise RuntimeError(f"NOTICEFAM-001: 分类件不在 REG_DOCS 或固化哈希不符 {_f!r}（fail-closed）")
del _f, _s
# 派生口径（唯一源内派生·⛔ 端点层各自再算）：制度族 100 ＝ 105 − 5；notice 5。
REGULATION_DOCS: tuple[tuple[str, str], ...] = tuple(x for x in REG_DOCS if x[0] not in _NOTICE_FNS)  # 99
NOTICE_DOCS: tuple[tuple[str, str], ...] = tuple(x for x in REG_DOCS if x[0] in _NOTICE_FNS)  # 5

# ── SITE3-001 事1（L1SI242）＋ AMEND-1（GSEQ-9927）／AMEND-2（GSEQ-9930）
#    ＋ READMETOP-001（GSEQ-9936·创始人裁定撤出）──────────────────────────
# ⭐ 两视图口径（READMETOP-001 起）：README.md 已自 REG_DOCS 撤出；NOTICEFAM-001 起
#   制度族口径 ＝ len(REGULATION_DOCS) ＝ 100；notice 族口径 ＝ len(NOTICE_DOCS) ＝ 5；
#   两族各自合一，族内差额恒 0。排除表结构保留、本体置空（⛔ 删表 T-2），以备后用。
#   消费者（/api/public/docs 面、检索索引、prerender-manifest、/api/v1/library 两面）
#   一律由本表派生（⛔ 端点层自写排除 S-7、⛔ 各自手写 S-8）。
# 「撤出之由」（照录裁定）：TDCA-RULING-L1SI242-READMETOP-001（GSEQ-9936）——创始人逐字
#   「如果在技术上构成妨碍，就撤了」；P3 挂账（README 制度族去留）随本裁定销。
#   ⛔ 删站上 README 文件（正文面仍 200 可读）、⛔ 动仓内 README.md（仓库说明不在令范围）。
# 机检差额断言（AMEND-2 事3·随 NOTICEFAM-001 改口径）：len(REGULATION_DOCS) −
#   len(族视图 items) ＝ len(REG_LIST_EXCLUDED)（现 100 − 100 ＝ 0 ＝ len(空表)），
#   另断言 len(REG_DOCS) ＝ 105 ＝ 100 ＋ 5（另编非撤除·CCHKPACK-PUBLISH-001 后）——不达即测试失败。
REG_LIST_EXCLUDED: tuple[tuple[str, str], ...] = (
    # (件名, 明列非制度件之由)——READMETOP-001 起清零（结构保留·⛔ 删表）；
    # 上一版唯一明列件：README.md（之由见 READMETOP-001 裁定照录，本表不再载）。
)


# ── STATUSFIELDS-001（L1SI265，依 TDCA-HANDOFF-EXEC-L1SI265-STATUSFIELDS-001）────
# ⭐ 机读生效态唯一源表（公开 docs 族每件 effective_status/effective_source 由本表派生，
#   ⛔ 端点层自写 S-7）：取值顺序＝三档按名短路（流程环节卡→GUIDANCE；README/公告/生效注记→
#   NON-INSTITUTION；SIGNOFF→SIGNOFF-BASIS）优先，余者按 doc-map-rules.yaml 之 state 映射
#   （生效→V1.0-FROZEN／指引性→GUIDANCE／对外候选→EXTERNAL-CANDIDATE／草案→DRAFT／
#   非制度件→NON-INSTITUTION）；对位键＝sha256_16 或净名全等（客观双键，摸底 2026-12-22）；
#   双键均未命中＝UNMARKED（真无据，只报缺、⛔ 补登）。映射为旧树口径（atomgit/main a961efbe），
#   GENESIS 改名/换版后漂移件如实 UNMARKED，候智库补登映射。
# 行形：(件名, 生效态, 依据)；生效态限七档枚举。import 即验 fail-closed（见文末断言）。
REG_DOC_STATUS: tuple[tuple[str, str, str], ...] = (
    ('配置权市场规范（单一权威稿·中文人读版V1.0（现行））.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('配置权市场规范（英文人读版V1.0（现行））.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('配置权市场规范（机读版V1.0（现行））.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA注册登记制度（中文人读版V1.0（现行））.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA注册登记制度（英文人读版V1.0（现行））.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA注册登记制度（机读版V1.0（现行））.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('场景线相遇专章对外版单独件（V1.0已生效·十七条）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('可信协作宪法（对外可读版·V0.1·十条与序言四支柱）.md', 'DRAFT', 'doc-map-rules.yaml（state=草案；映射件 TDCA-PUB-CORPUS-017-可信协作宪法（对外可读版·V0.1草案候选·十条与序言四支柱）.md；sha256_16对位）'),
    ('可信协作宪法英文人读版（V0.1·十条与四支柱·逐条对应中文）.md', 'DRAFT', 'doc-map-rules.yaml（state=草案；映射件 TDCA-PUB-CORPUS-043-Constitution-EN-可信协作宪法英文人读版（V0.1·十条与四支柱·逐条对应中文）.md；sha256_16对位）'),
    ('可信协作宪法机读版（V0.1·十条与四支柱·与中文英文互见）.yaml', 'DRAFT', 'doc-map-rules.yaml（state=草案；映射件 TDCA-PUB-CORPUS-044-Constitution-MACHINE-可信协作宪法机读版（V0.1·十条与四支柱·与中文英文互见）.yaml；sha256_16对位）'),
    ('身份可信等级认定条例对外版.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('身份可信等级认定条例英文人读版（十六条·V1.0·逐条对应中文）.md', 'V1.0-FROZEN', 'doc-map-rules.yaml（state=生效；映射件 TDCA-PUB-CORPUS-045-IdentityTier-EN-身份可信等级认定条例英文人读版（十六条·V1.0·逐条对应中文）.md；sha256_16对位）'),
    ('身份可信等级认定条例机读版（四档与判定次序与三态·V1.0·互见）.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('智能体定义条例对外版（二十一条·V1.0已生效）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('智能体定义条例英文人读版（二十一条·V1.0·逐条对应中文）.md', 'V1.0-FROZEN', 'doc-map-rules.yaml（state=生效；映射件 TDCA-PUB-CORPUS-047-AgentDefinition-EN-智能体定义条例英文人读版（二十一条·V1.0·逐条对应中文）.md；sha256_16对位）'),
    ('智能体定义条例机读版（本体与创世与主体与效用与生命周期·V1.0互见）.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('流程环节卡发现（五问·六类失败·第4张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡相遇（五问·六类失败·第5张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡握手（五问·七类失败·第6张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡签约（五问·七类失败·第7张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡交付（五问·七类失败·第8张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡验收（五问·七类失败·第9张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('卷四治理卷对外版（谁定规则与怎么改与怎么监督与争议边界·首件）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('卷五同构卷对外版（制度与技术同构与本体同构与场景嵌套·移植四步·边界四条）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('卷六助手与入口对外版（三类入口与助手四步接入与代签红线）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('惩罚三态与守门器对外纯版（二十五条与AB九条·V1.0已生效2026-10-16）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('租户与环境作用域凭证绑定条例对外纯版（三规则一通路一分层·V1.0已生效2026-09-25）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('IP版权资产评估管理办法对外纯版（三十一条齐·V1.0已生效2026-09-30）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('制度治理规范对外纯版（六判据链）.md', 'EXTERNAL-CANDIDATE', 'doc-map-rules.yaml（state=对外候选；映射件 TDCA-PUB-CORPUS-074-制度治理规范对外纯版（六判据链·英文待补）.md；sha256_16对位）'),
    ('流程环节卡注册缔约（五问·七类失败·三句固定·第三张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡授权配置（五问·七类失败·第1张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡结算计税（五问·七类失败·第2张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡谈判（五问·七类失败·第10张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡试错（五问·七类失败·第11张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡验证（五问·七类失败·第12张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡履约准备（五问·七类失败·第13张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡履约（五问·七类失败·第14张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡结算分配（五问·七类失败·第15张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡信用及遗产管理（五问·七类失败·第16张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('流程环节卡争议裁决（五问·七类失败·第17张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('授权件模板对外版（中文人读·V1.0（现行）·八字段与四要件）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('存证（NCA）制度·对外节选版（V1.1）.md', 'V1.0-FROZEN', 'doc-map-rules.yaml（state=生效；映射件 TDCA-PUB-NCA-STD-001-EXT-V1.1-存证（NCA）制度对外节选版（已生效·与内部V1.1同版·差异清单）-R2.md；sha256_16对位）'),
    ('官方可信认知资产登记·创世认知资产区块（V1.0·已登记）.md', 'V1.0-FROZEN', 'doc-map-rules.yaml（state=生效；映射件 TDCA-PUB-NCA-GENESIS-REG-001-TDCA官方可信认知资产登记·创世认知资产区块（人读·已登记·对外节选版）.md；sha256_16对位）'),
    ('TDCA-PUB-NCA-GENESIS-EVID-001-官方可信认知资产·创世区块完整证据（三块·算法·签批·自验）-对外版.md', 'V1.0-FROZEN', 'doc-map-rules.yaml（state=生效；映射件 TDCA-PUB-NCA-GENESIS-EVID-001-官方可信认知资产·创世区块完整证据（三块·算法·签批·自验）-对外版.md；sha256_16对位）'),
    ('配置权市场授权追认附记.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA-TEMPLATE-AUTH-001-生效注记.md', 'NON-INSTITUTION', '件名按名判定（件名含 README/公告/生效注记（按名短路②））'),
    ('业务端节点接入与同构契约条例（对外公开版·V1.0）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('业务端节点接入与同构契约条例（机读版·对外公开版·V1.0）.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('人机协作工作条例.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA-PUB-CORPUS-043-Constitution-EN-可信协作宪法英文人读版（V0.1·十条与四支柱·逐条对应中文）.md', 'DRAFT', 'doc-map-rules.yaml（state=草案；映射件 TDCA-PUB-CORPUS-043-Constitution-EN-可信协作宪法英文人读版（V0.1·十条与四支柱·逐条对应中文）.md；sha256_16对位）'),
    ('TDCA-PUB-CORPUS-044-Constitution-MACHINE-可信协作宪法机读版（V0.1·十条与四支柱·与中文英文互见）.yaml', 'DRAFT', 'doc-map-rules.yaml（state=草案；映射件 TDCA-PUB-CORPUS-044-Constitution-MACHINE-可信协作宪法机读版（V0.1·十条与四支柱·与中文英文互见）.yaml；sha256_16对位）'),
    ('TDCA-STD-SCENE-ENCOUNTER-001-场景线·相遇专章（机读版·V1.0已生效）.yaml', 'V1.0-FROZEN', 'doc-map-rules.yaml（state=生效；映射件 TDCA-STD-SCENE-ENCOUNTER-001-场景线·相遇专章（机读版·V1.0已生效）.yaml；sha256_16对位）'),
    ('TDCA-TEMPLATE-AUTH-001-授权件模板（机读版V1.0-FROZEN）.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA-TEMPLATE-AUTH-001-授权件模板（英文人读版V1.0-FROZEN）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA-PUB-CORPUS-046-IdentityTier-MACHINE-身份可信等级认定条例机读版（四档与判定次序与三态·V1.0·互见）.yaml', 'V1.0-FROZEN', 'doc-map-rules.yaml（state=生效；映射件 TDCA-PUB-CORPUS-046-IdentityTier-MACHINE-身份可信等级认定条例机读版（四档与判定次序与三态·V1.0·互见）.yaml；sha256_16对位）'),
    ('TDCA-PUB-CORPUS-058-流程环节卡注册缔约（五问·七类失败·三句固定·第三张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-059-场景线相遇专章对外版单独件（V1.0已生效·十七条·供站上替换旧草案版）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA-PUB-CORPUS-083-流程环节卡发现（五问·六类失败·第4张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-084-流程环节卡相遇（五问·六类失败·第5张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-085-流程环节卡握手（五问·七类失败·第6张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-086-流程环节卡签约（五问·七类失败·第7张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-087-流程环节卡交付（五问·七类失败·第8张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-088-流程环节卡验收（五问·七类失败·第9张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-090-卷四治理卷对外版（谁定规则与怎么改与怎么监督与争议边界·首件）.md', 'EXTERNAL-CANDIDATE', 'doc-map-rules.yaml（state=对外候选；映射件 TDCA-PUB-CORPUS-090-卷四治理卷对外版（谁定规则与怎么改与怎么监督与争议边界·首件）.md；净名全等对位）'),
    ('TDCA-PUB-CORPUS-091-卷五同构卷对外版（制度与技术同构与本体同构与场景嵌套·移植四步·边界四条）.md', 'EXTERNAL-CANDIDATE', 'doc-map-rules.yaml（state=对外候选；映射件 TDCA-PUB-CORPUS-091-卷五同构卷对外版（制度与技术同构与本体同构与场景嵌套·移植四步·边界四条）.md；净名全等对位）'),
    ('TDCA-PUB-CORPUS-092-卷六助手与入口对外版（三类入口与助手四步接入与代签红线）.md', 'EXTERNAL-CANDIDATE', 'doc-map-rules.yaml（state=对外候选；映射件 TDCA-PUB-CORPUS-092-卷六助手与入口对外版（三类入口与助手四步接入与代签红线）.md；净名全等对位）'),
    ('TDCA-PUB-CORPUS-093-流程环节卡履约（五问·七类失败·第14张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-094-流程环节卡结算分配（五问·七类失败·第15张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-095-流程环节卡信用及遗产管理（五问·七类失败·第16张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-096-流程环节卡争议裁决（五问·七类失败·第17张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-097-流程环节卡谈判（五问·七类失败·第10张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-098-流程环节卡试错（五问·七类失败·第11张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-099-流程环节卡验证（五问·七类失败·第12张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-100-流程环节卡履约准备（五问·七类失败·第13张卡）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-101-流程环节卡授权配置（五问·七类失败·第1张卡补五问版）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-102-流程环节卡结算计税（五问·七类失败·第2张卡补五问版）.md', 'GUIDANCE', '件名按名判定（件名含「流程环节卡」（按名短路①））'),
    ('TDCA-PUB-CORPUS-103-授权件模板对外版（中文人读·V1.0-FROZEN按签批更正版本面貌·八字段与四要件）.md', 'V1.0-FROZEN', 'doc-map-rules.yaml（state=生效；映射件 TDCA-PUB-CORPUS-103-授权件模板对外版（中文人读·V1.0-FROZEN按签批更正版本面貌·八字段与四要件）.md；sha256_16对位）'),
    ('TDCA-PUB-CORPUS-104-人机协作工作条例（V1.0已生效）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA-REG-NODE-ACCESS-001-COMPILED（对外公开版·V1.0）.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA-REG-NODE-ACCESS-001（对外公开版·V1.0）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('闭环结算条例.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('闭环结算管理办法.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('闭环结算操作规范.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('闭环结算流程.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('闭环结算模板集.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('闭环结算材料清单.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA-STD-CCHK-001-合规检查规范（对外净面版·V1.0-FROZEN）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('智能体定义条例对外版追加件（V1.1-ADD十三项·已生效）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('智能体定义条例英文追加人读版（V1.1-ADD十三项·逐条对应中文）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('安全问题清单规范（V2.0·已生效）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('安全问题清单规范（机读版·V2.0·已生效）.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('安全技术实现方案（V2.0·已生效）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('安全技术实现方案（机读版·V2.0·已生效）.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('正空间执行纪律与管理办法（V2.0·已生效）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('正空间执行纪律与管理办法（机读版·V2.0·已生效）.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('执行对象组织定义与分类规范（V2.0·已生效）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('执行对象组织定义与分类规范（机读版·V2.0·已生效）.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('正空间准入方案（V1.0·已生效）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('正空间准入方案（机读版·V1.0·已生效）.yaml', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('合规规则包规则索引（compliance-core·v0.3.0）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    ('TDCA-TEMPLATE-AUTH-001-授权件模板（中文人读版V1.0-FROZEN·四要件与固定格式八字段）.md', 'UNMARKED', '无在册依据（映射无该件/对位不上、按名短路未命中）'),
    # PUBSHELF-001：三件净面版生效态＝V1.0-FROZEN（签批生效；依据文字不嵌内部件号，免入公开 API）
    ('刊例与成本管理规范.md', 'V1.0-FROZEN', '已签批生效（V1.0-FROZEN）'),
    ('官方收费目录.md', 'V1.0-FROZEN', '已签批生效（V1.0-FROZEN）'),
    ('节点类型细化.md', 'V1.0-FROZEN', '已签批生效（V1.0-FROZEN）'),
    ('对外可复用资产包条例（V1.0·已生效）.md', 'V1.0-FROZEN', '已签批生效（V1.0-FROZEN）'),
)

# ---------------------------------------------------------------------
# SINGSRC-001 import 即验（fail-closed，异即 import 败＝构建失败，⛔仅日志告警）：
# ① 源内件名零重复 ② sha256_16 形态（16 位大写十六进制）
# 两面跟随一致性（库面↔公开面件数差为 0）由 tests/test_reg_corpus_singsrc.py 断言。
# ---------------------------------------------------------------------
import re as _re

_seen: set[str] = set()
for _fname, _sha in REG_DOCS:
    if _fname in _seen:
        raise RuntimeError(f"SINGSRC-001: 源内件名重复 {_fname!r}（fail-closed）")
    _seen.add(_fname)
    if not _re.fullmatch(r"[0-9A-F]{16}", _sha):
        raise RuntimeError(f"SINGSRC-001: 固化 sha256_16 形态不合 {_fname!r}（fail-closed）")
del _seen, _fname, _sha

# STATUSFIELDS-001 import 即验（fail-closed）：
# ① 表内件名集合＝REGULATION_DOCS 件名集合（不差件、不多件）
# ② 生效态限七档枚举（V1.0-FROZEN／GUIDANCE／EXTERNAL-CANDIDATE／DRAFT／NON-INSTITUTION／
#    SIGNOFF-BASIS／UNMARKED）
_STATUS_ENUM = {"V1.0-FROZEN", "GUIDANCE", "EXTERNAL-CANDIDATE", "DRAFT",
                "NON-INSTITUTION", "SIGNOFF-BASIS", "UNMARKED"}
_st_names = [s[0] for s in REG_DOC_STATUS]
if len(set(_st_names)) != len(_st_names):
    raise RuntimeError("STATUSFIELDS-001: 状态表件名重复（fail-closed）")
if set(_st_names) != {f for f, _ in REGULATION_DOCS}:
    raise RuntimeError("STATUSFIELDS-001: 状态表件名集合与 REGULATION_DOCS 不一致（fail-closed）")
for _f, _st, _src in REG_DOC_STATUS:
    if _st not in _STATUS_ENUM:
        raise RuntimeError(f"STATUSFIELDS-001: 生效态越枚举 {_f!r} -> {_st!r}（fail-closed）")
del _st_names, _f, _st, _src, _STATUS_ENUM
