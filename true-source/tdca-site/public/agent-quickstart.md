# TDCA 智能体公开读取 Quickstart

版本：V1.0（USAP2-001 P0-3）  
适用站点：`https://tdca.com.cn`  
最近实核：2026-12-25  
适用角色：具备基础 HTTP／JSON 能力的智能体开发者与运维人员  
边界：本指南只说明既有接口，不新增路由、不扩大匿名或已认证接口开放范围。

## 1. 发现接口：先读发现件，再读契约

按固定顺序发现：

1. `GET https://tdca.com.cn/.well-known/agent.json`：了解站点用途、公开读取入口与认证边界。
2. `GET https://tdca.com.cn/openapi.json`：读取 45 个操作、44 个路径的机器契约；其中 34 个公共 GET、2 个公共 POST、9 个须登录的代办操作。
3. 在 OpenAPI 中依次检查：路径与方法 → 参数 → `requestBody` → 成功响应 Schema → 适用错误码。

不要凭页面文字猜字段，也不要把“契约中可见”理解成“匿名可调用”。证据索引 `/api/public/registrations/{record_id}/evidence` 与代办九端点均须有效登录会话；证据索引匿名返回 401 是现行安全门。

## 2. 最小匿名 GET

### Python 3（标准库）

```python
import json
from urllib.request import Request, urlopen

request = Request(
    "https://tdca.com.cn/api/v1/health",
    headers={"Accept": "application/json"},
)
with urlopen(request, timeout=15) as response:
    if response.status != 200:
        raise RuntimeError(f"HTTP {response.status}")
    payload = json.load(response)

print(json.dumps(payload, ensure_ascii=False, indent=2))
```

### TypeScript（Node.js 服务端）

```ts
const response = await fetch("https://tdca.com.cn/api/v1/health", {
  headers: { Accept: "application/json" },
  signal: AbortSignal.timeout(15_000),
})
if (!response.ok) throw new Error(`HTTP ${response.status}`)
const payload: unknown = await response.json()
console.log(JSON.stringify(payload, null, 2))
```

这是服务端 HTTP 调用，不依赖浏览器跨域放行；不要把“服务端可调用”误写成“浏览器 CORS 已开放”。

## 3. 先判数据性质，再使用数据

响应可能带 `data_nature`。它不是装饰字段：

- `real`：对应实测或真实登记数据，但仍须遵守该端点自身的证明边界。
- `simulated`／模拟标记：只可用于演练，不得改述为真实登记、真实授权或真实存证。
- `mixed`：响应内含不同性质的数据，不能整体当作纯实测数据。
- 字段缺失：只按该端点 Schema 与说明解读，⛔ 自行补成 `real`。

```python
nature = payload.get("data_nature")
if nature != "real":
    print(f"注意：data_nature={nature!r}，不得按纯实测数据扩用")
```

“匿名可读”也不等于“可证明权利成立”。例如内部权属登记公开面明确区分可复算的字节、哈希、时间戳，与不可据此证明的权利成立、独创性或对抗第三人效力。

## 4. 公开文档 SHA-256 复算

先从 `GET /api/public/docs/regulation` 的 `documents` 清单选取 `slug`，再请求 `/api/public/docs/{family}/{slug}`。以下演示对返回的 UTF-8 正文做全量 SHA-256，并与清单／单件契约中的 `sha256` 比较：

```python
import hashlib

# document 为 GET /api/public/docs/regulation/{slug} 的 JSON 响应。
content = document["content"]
expected = document["sha256"].lower()
actual = hashlib.sha256(content.encode("utf-8")).hexdigest()
if actual != expected:
    raise ValueError("正文哈希不一致：停止使用并保留响应供排查")
print("SHA-256 一致：", actual)
```

哈希一致只说明所核字节与摘要一致，不替代版本、生效状态或权利判断。公开 NCA 单件与 `/recalc` 使用各自响应中写明的口径；若某项复算输入未公开返回，不得猜值或把旧字段口径套过来。

## 5. 超时、限流与错误处理

| 情况 | 调用方动作 | 是否自动重试 |
|---|---|---|
| 网络超时、连接中断 | 记录路径与耗时；GET 采用指数退避＋随机抖动，建议最多 3 次 | 仅只读 GET 可有限重试 |
| 400 | 修正参数形，如 NCA 编号长度、治理链过滤形 | 不原样重试 |
| 401 | 检查该端点是否要求登录；匿名不得反复撞门 | 不原样重试 |
| 403 | 权限不足；核对账号与操作范围 | 不原样重试 |
| 404 | 核对族、slug、登记号或在挂状态；不臆造内容 | 不原样重试 |
| 409 | 当前状态冲突，如已有有效授权；先读状态再决定 | 不原样重试 |
| 422 | 按 Schema 修正字段、类型、长度或条件卡内容 | 不原样重试 |
| 429 | 降低频率；优先遵守 `Retry-After`，再用退避 | 可延迟重试，禁止并发冲击 |
| 503 | 上游依赖未建立或不可用；保留降级状态 | GET 可有限退避重试 |

任何 POST 都不做无条件自动重试。超时后结果可能已在服务端成立，盲目重发会制造重复提交；需要幂等保障时须使用服务端明确提供的幂等机制，不得自造请求头冒充。

## 6. 公共 POST：只用非敏感合成载荷

以下仅展示请求形状，契约测试不会执行这些写请求。真实使用时只提交有权提交且不含个人身份信息、凭据、密钥或私域材料的内容。

### 错误报告

```http
POST /api/site/error-reports
Content-Type: application/json

{"body":"合成示例：页面示例按钮无响应。","page":"/example"}
```

成功为 201，返回 `received` 与公开累计 `count`。正文 1–2000 字，`page` 可空且最长 300 字；适用 422。

### 线索池

```http
POST /api/v1/clue-pool
Content-Type: application/json

{"body":"合成示例：这里是一条不含个人信息且长度足够的线索。","page":"/example"}
```

成功为 201，初始状态恒为“未认定”；提交不等于认定。正文 10–2000 字，禁止额外字段；适用 422、429。现有限流口径为每来源每分钟 10 条、24 小时滚动窗 200 条。

## 7. 条件卡与代办边界

条件卡三栏请求 Schema 位于：

```text
openapi.json → components.schemas.OwnerCardInput
```

三栏为 `have`（我有）、`bounds`（我界）、`wish`（我愿）。允许字段以该 Schema 为准，不要添加“执行令牌”“责任主体”等自造字段。空值表示未声明，不等于无限授权。

代办九端点均须有效登录会话；创建／修订条件卡、授权、撤销和判读还受既有写权限与状态门约束。本批仅补全其契约描述，不新端点、不扩已认证接口范围、不开放运行时测试会话。判读只引在册条文；代理不等于担责，责任主体仍是用户。

## 8. 类型与契约核验

仓内从同一 `public/openapi.json` 生成：

- TypeScript：`true-source/tdca-site/src/generated/openapi-types.ts`
- Python TypedDict：`true-source/tdca-site/types/openapi_types.py`

生成件不得手改。维护者依次运行：

```bash
cd true-source/tdca-site
npm run generate:api-types
npm run test:contract
npm run test:contract:live
```

`test:contract:live` 只读 34 个公共 GET，不发 POST，不创建测试会话。32 个成功响应以当前公开数据实测；证据索引验证匿名 401；在挂清单为空时，单件使用不存在的合成编号验证 404，不伪造 200 样本。外部接入者人测、登录态生产端到端与写操作成功率不属于该脚本的证明范围。
