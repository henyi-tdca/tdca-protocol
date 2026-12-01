# 配置面键名清单（CFGDIV-002 项4 · 2026-12-01）

> 只列**键名**，⛔ 值。来源：站机 `/root/tdca/deploy/docker-compose.yml` 环境节＋
> 同目录 `.env` 变量名（取值时点 2026-12-01 17:xx +08）。
> 用途：乙类面机检白名单与运维交接对名用；值一律不出本件。

## 一、环境变量键名（compose 环境节引用）

| 键名 | 所在服务 | 占位化形态（compose 内） | 值落位 |
|---|---|---|---|
| `TDCA_GATEWAY_TOKEN` | gateway | `${TDCA_GATEWAY_TOKEN:?…}` | 站机 `.env` |
| `TDCA_VERDICT_REG_KEY` | gateway | `${TDCA_VERDICT_REG_KEY:?…}` | 站机 `.env` |
| `MOONSHOT_API_KEY` | gateway | `${MOONSHOT_API_KEY:-}` | 站机 `.env` 或空 |
| `DEEPSEEK_API_KEY` | gateway／nl | `${DEEPSEEK_API_KEY:-}` | 站机 `.env` |
| `TDCA_GATEWAY_AUTH` | gateway | 字面值 `"1"`（开关，非密钥） | 编排内 |
| `DATABASE_URL` | gateway | 字面值 sqlite 路径（非密钥） | 编排内 |
| `TDCA_UTILITY_DEPOSIT_MIN_MOU` | gateway | 字面值（阈值，非密钥） | 编排内 |
| `TDCA_AGENT_REG_OPEN` | gateway | 字面值（开关，非密钥） | 编排内 |
| `OPS_FILES_DIR` | gateway | 字面值（容器内路径，非密钥） | 编排内 |

## 二、`.env` 键名（站机 `/root/tdca/deploy/.env`，只名）

- `TDCA_GATEWAY_TOKEN`
- `DEEPSEEK_API_KEY`
- `TDCA_VERDICT_REG_KEY`

（`MOONSHOT_API_KEY` 现时未在 `.env` 置值，compose 以 `:-` 缺省空。）

## 三、凭据形态件（非环境变量，名物登记）

| 名物 | 位置（容器挂载源） | 性质 |
|---|---|---|
| `.htpasswd` | `/root/tdca-site/nginx/.htpasswd` | 内部调试口 basic auth 口令文件 |
| `tls/` | `/root/tdca-site/nginx/tls/` | 站点证书与私钥目录（CN=tdca.com.cn） |
| `.env` | `/root/tdca/deploy/.env` | compose 变量注入文件 |

---
*执行侧（KIMI）· CFGDIV-002 项4 · 2026-12-01（+08）*
