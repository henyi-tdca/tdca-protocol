# TDCA 备份线恢复手册（deploy/RECOVERY-BACKUP.md）

> 依据链：TDCA-HANDOFF-EXEC-L1SI184-GAPFIX-001 令②（恢复演练首办）＋ TDCA-WITNESS-EXEC-L1SI246-GAP2-R-001 附条4（SHA256SUMS 历史绝对路径 cd 比对法记入本册）。
> 落点说明：仓内原无在册恢复手册，本册初立；若智库另有在册手册落点，可归并，本册撤除。
> 性质：运维操作手册（执行侧自用），⛔ 不含凭据值。

## 一、备份线概览

- 每日备份由站机 `daily-site-backup.sh` 执行：库备（tdca.db）＋网关配置（gateway-config.tar.gz）→ SHA256SUMS → 推送备份机 `/root/tdca-inbox/<日期>/`。
- 通报行四要素（每日 07:13 实跑）：件数（库备＋异地分计）／总字节／源／校验与推送结果；FAIL 三态分写。
- 在役生成器：`deploy/backup_line_bot.py`（同 `deploy/backup_db.py` 处；溯源头＝Kimi Work 定时资产 automation_49e6548e-…）。

## 二、恢复演练步骤（隔离面）

1. 取备份机当日实备件（tdca.db＋gateway-config.tar.gz＋SHA256SUMS）到演练目录，逐位核对哈希与推送登记。
2. 演练全程**只读隔离**：`docker run --rm --network none -v <演练目录>:/t:ro`。
3. 库可开校验＋表数／总行数／索引数读数比对，ELAPSED 计时；结果写当日回报。
4. 演练留痕：脚本与日志存演练目录（如站机 `/tmp/recover-drill-<日期>/`）。

## 三、环境真发现（2026-12-09 首办演练实测）

- **备份机自带 python3.6／sqlite 3.26 打不开库**：`mou_records` 表含 GENERATED 列，须 **sqlite ≥ 3.31**。
- 处置定式：改由站机容器执行校验——
  `docker run --rm --network none -v /tmp/recover-drill-<日期>:/t:ro deploy-gateway:frozen-1009 python3 /t/drill_check.py`
- 读数基准（首办）：39 表 · TOTAL_ROWS=5533 · INDEXES=89 → DRILL RESULT: PASS。

## 四、SHA256SUMS 校验口径（附条4 · cd 比对法）

- **历史件**（2026-12-08 及更早生成）：SHA256SUMS 内为**绝对路径**（`/root/backups-daily/…`）。
  - 站机侧：`sha256sum -c SHA256SUMS` 直接可跑（路径恰好存在）。
  - 备份机侧：⛔ 不可直接 `-c`（绝对路径指不到）；**须先 `cd` 落位到实备件所在目录**，再比对——定式：`cd /root/tdca-inbox/<日期> && sha256sum -c SHA256SUMS`，或以 `sha256sum <件名>` 实算逐位对登记值。
- **2026-12-09 起新生成件**：已改为相对路径（`cd "$D" && sha256sum … > SHA256SUMS`），两侧 `sha256sum -c` 直接可跑。
- 历史件不返工重写（凭证链完整性优先）；跨机搬运演练件后哈希须再一致（搬运无损核验）。

## 五、禁项

- ⛔ 业务库读写（演练只读）；⛔ 凭据入册；⛔ 静默修改历史 SHA256SUMS 件。
