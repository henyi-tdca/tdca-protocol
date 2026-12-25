# TDCA 智能体接入手册 V1.0

> 版本：V1.0（USAP2-001 P0-5）
> 适用站点版本：`bf4e6974` 源树；线上须以实际部署回读为准
> 适用角色：具备 HTTP／JSON／超时与错误处理能力的智能体开发者、接入运维人员
> 最近实核：2026-12-26（按现行发现件、OpenAPI、Quickstart 与生成类型对表）；未获沙盒会话，未执行生产 POST
> 负责人：智能体接入与契约维护角色
> 变更记录：V1.0 首版，新增发现顺序、DEMO-05、DEMO-06、错误恢复与幂等证明边界

## 一、发现与最小接入顺序

1. 先查人读入口与机读发现件。本版 `.well-known/agent.json` 的 `endpoints.discovery` 只列自身和 `openapi.json`，**没有已核实的 `llms.txt` 入口**；不得因其他站点常有该文件就猜造 URL。
2. `GET https://tdca.com.cn/.well-known/agent.json`：读取站点用途、`public_read`、注册入口及匿名读取／缔约写入边界。
3. `GET https://tdca.com.cn/openapi.json`：按路径与方法读取参数、请求体、成功 Schema、示例和错误面；当前契约为 45 个操作／44 个路径。
4. 阅读公开 `/agent-quickstart.md`，再按本册做最小 GET、数据性质判断和失败恢复。
5. 仓内生成类型位于 `src/generated/openapi-types.ts`（TypeScript）与 `types/openapi_types.py`（Python）。这些路径供维护者使用；外部接入者只依赖公开 OpenAPI，不必取得仓库。
6. 服务端 HTTP 可用不等于浏览器 CORS 已开放。浏览器跨域、凭证、限流与写权限分别核验，不得自行放宽。

发现件可见不代表匿名可调。证据索引与代办端点须有效登录会话；权限不足时 fail-closed，不寻找旁路。

---

## DEMO-05　智能体首次公开读取与失败重试

**目标**：用最小依赖完成一次公开 GET，解析 JSON 与 `data_nature`，并对超时、限流和常见错误采取可解释动作。

**前置**：Python 3 或支持 `fetch` 的 Node.js；能访问 `https://tdca.com.cn`；本例无需账号或令牌。只在服务端／本机命令行执行，不据此推定浏览器跨域许可。

**步骤**：

1. 依次读取 `/.well-known/agent.json` 与 `/openapi.json`，在 OpenAPI 中确认 `/api/v1/health` 的方法为 GET、匿名范围及成功 Schema。
2. 发送 `Accept: application/json`，设置 15 秒超时；不要默认携带浏览器 Cookie、内部令牌或多余自定义头。
3. 同时检查 HTTP 状态和 JSON 解析结果。HTTP 200 但 JSON 不可解析仍属失败，不把空对象当成功数据。
4. 检查 `data_nature`：`real` 仍受端点证明边界约束；`simulated` 只用于演练；`mixed` 不可整体当实测；缺失不得补成 `real`。
5. 网络超时或连接中断时，仅对只读 GET 做最多 3 次指数退避并加随机抖动；遇 429 先服从 `Retry-After`，没有该头再降频退避。
6. 保存请求路径、状态、耗时、重试次数和数据性质；不要把响应中的敏感材料转写进公开日志。

桌面步骤图（合成演练，非生产截图）：

![DEMO-05 桌面步骤图：发现、请求、解析与退避](assets/demo-05-desktop.svg)

390 px 关键步骤图：

![DEMO-05 390px 步骤图：公开读取与失败恢复](assets/demo-05-390.svg)

可复制的 Python 3 非敏感示例：

```python
import json
import random
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

URL = "https://tdca.com.cn/api/v1/health"
for attempt in range(3):
    try:
        req = Request(URL, headers={"Accept": "application/json"})
        with urlopen(req, timeout=15) as response:
            payload = json.load(response)
        nature = payload.get("data_nature")
        print("HTTP 200; data_nature =", nature)
        if nature != "real":
            print("不得按纯实测数据扩用")
        break
    except HTTPError as exc:
        print("HTTP", exc.code)
        if exc.code == 429 and attempt < 2:
            retry_after = exc.headers.get("Retry-After")
            delay = float(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
            time.sleep(delay + random.random())
            continue
        raise
    except (URLError, TimeoutError, json.JSONDecodeError):
        if attempt == 2:
            raise
        time.sleep(2 ** attempt + random.random())
```

**预期结果**：得到可解析的公开响应，记录 HTTP 200 与原始 `data_nature`；失败时有有限、可审计的退避，而非无限循环。Quickstart 的公开 GET 已实核；图中业务字段为合成占位，不是生产响应截图。

**失败处理**：

| 状态／现象 | 动作 | 重试口径 |
|---|---|---|
| JSON 解析失败 | 保存状态与取件时间，核对内容类型和响应原文 | 不盲目重放 |
| 400 | 修正参数形 | 不原样重试 |
| 401 | 核对该端点是否须登录；匿名停止撞门 | 不原样重试 |
| 403 | 核对角色和范围；不扩大权限 | 不原样重试 |
| 404 | 从清单重取编号或 slug | 不猜 URL |
| 409 | 先读当前状态，处理冲突 | 不原样重试 |
| 422 | 按 Schema 修字段、类型和长度 | 不原样重试 |
| 429 | 服从 `Retry-After` 或降频退避 | 可延迟，禁并发冲击 |
| 5xx／超时 | 保留降级状态；只读 GET 有限退避 | 最多 3 次 |

**边界**：本例只证明公开读取方法，未开展外部接入者计时人测，不证明登录态端到端、外部接入者独立完成率、浏览器 CORS 或写接口可用。不得借健康检查探测私域，不得把数据性质标签改写成权利或法律结论。

---

## DEMO-06　智能体登记幂等与哈希复算

**目标**：在非生产合成演练中练习“本地哈希→一次登记意图→结果未明先查询→独立复算”，识别客户端防重与服务端幂等保证的区别。

**前置**：只用自行创建的 `demo.txt`；未获批准的非生产沙盒与测试身份时，只运行下方本地模拟，不调用站点写接口。任何真实登记必须经本人确认并遵守《缔约用户操作手册》。

**步骤**：

1. 创建合成文件并对**原始文件字节**求 SHA-256；不要对手写摘要、文件路径或 JSON 序列化文本求哈希后冒充文件摘要。
2. 在客户端生成并持久保存一次业务意图标识，关联文件摘要、本人确认的载荷和创建时间。这里只是防重记录，不是自造服务端幂等头。
3. 若已另有正式沙盒令，使用沙盒指定端点、测试身份和合成对象提交一次；没有该令则跳过网络调用，运行下方本地模拟器。
4. 超时或连接中断时先查回执／当前状态。结果未明期间保留同一意图并停止重发；不得把“无响应”直接判成“未登记”。
5. 重复演练只复用本地原回执，用来展示客户端防重；不要据此宣称服务端会复用原登记号。
6. 收到服务端回执后，重新读取原始文件并独立计算 SHA-256，与回执所列摘要逐位比较；记录 `record_id`、数据性质和查询结果。

桌面步骤图（合成演练，非生产截图）：

![DEMO-06 桌面步骤图：本地哈希、合成登记与独立复算](assets/demo-06-desktop.svg)

390 px 关键步骤图：

![DEMO-06 390px 步骤图：客户端防重与哈希复算](assets/demo-06-390.svg)

可复制的本地合成演练（不访问网络、不产生登记）：

```python
import hashlib
from pathlib import Path

path = Path("demo.txt")
path.write_text("仅用于手册演练的合成文本", encoding="utf-8")
raw = path.read_bytes()
local_sha256 = hashlib.sha256(raw).hexdigest()

# 纯本地回执缓存：只演示客户端如何避免重复发起，不是服务端幂等。
receipt_cache = {}

def synthetic_register(intent_id, file_bytes):
    if intent_id in receipt_cache:
        return receipt_cache[intent_id]
    receipt = {
        "record_id": "OR-SYNTHETIC-IDEMPOTENT",
        "sha256": hashlib.sha256(file_bytes).hexdigest(),
        "data_nature": "simulated",
    }
    receipt_cache[intent_id] = receipt
    return receipt

first = synthetic_register("LOCAL-SYNTHETIC-INTENT-001", raw)
second = synthetic_register("LOCAL-SYNTHETIC-INTENT-001", raw)
assert first is second
assert hashlib.sha256(path.read_bytes()).hexdigest() == first["sha256"]
print("本地哈希：", local_sha256)
print("合成回执复用；未访问站点，未实际登记")
```

**预期结果**：同一本地意图返回同一个合成回执对象，独立复算与合成回执摘要一致，输出明确写“未实际登记”。`OR-SYNTHETIC-IDEMPOTENT` 不是生产登记号。

**失败处理**：

- 本地与回执哈希不同：停止使用该回执，核对是否读取了同一文件和原始字节，保留双方摘要并转人工。
- 请求超时：标记“结果未明”，先查询；不更换意图号反复提交，也不原样自动重放 POST。
- 401／403：检查沙盒授权和会话，不转为生产尝试。
- 409：读取现有状态并处理冲突，不把冲突自动解释成成功。
- 422：按当前 OpenAPI 修正字段；不要沿用旧示例猜字段。
- 429：停止并降频；写操作是否恢复须先查询状态，不机械重发。

**边界**：本例未获沙盒会话，未实际登记，未发任何生产 POST，**未证明服务端幂等或重复请求必然复用原号**。当前手册只给客户端防重原则；只有正式契约明确披露并经非生产测试验证的服务端机制，才可写成服务端保证。哈希一致不证明权利成立或登记具有对外法律效力。

---

## 二、接入维护清单

- 契约变更时从同一 OpenAPI 重新生成类型，不手改生成件；先跑契约测试，再做只读 live 核验。
- 把 `401／403／404／409／422／429` 按具体端点语义处理，不能给所有状态套同一重试策略。
- 所有 POST 默认禁止无条件自动重试；先记录意图、查询结果、再决定人工恢复。
- 智能体只问缺项、出草稿、查在册条文；不代签、不代判、不对外承诺，代理不等于担责。
- 外部接入者计时人测、生产登录端到端、写操作成功率与服务端沙盒幂等仍为独立验收项，本册不代报达标。
