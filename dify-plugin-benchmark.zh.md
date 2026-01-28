# Dify Plugin Skill 基准测试（中文）

## 目标
本基准用于验证 `dify-plugin` 技能能否根据明确提示构建插件，并通过 Dify CLI 本地测试完整 E2E 链路（Provider 凭据 → 调用动作 → Mock 服务记录 → 响应校验）。

## E2E 原则（所有用例）
- 每个用例必须包含：凭据配置 → 运行 `.difypkg` → 触发动作 → 校验 Mock 服务日志。
- 仅允许访问本地 Mock 服务，不访问外网。
- 所有动作使用 Dify CLI 本地 JSON 协议触发。

## 通用约束（所有用例）
- 使用 `uv` 管理依赖，不使用裸 `python` 命令。
- Python 版本为 3.12，使用类型注解，优先 `Sequence`/`Mapping`/`MutableSequence`/`MutableMapping`。
- 结构遵循技能文档：`manifest.yaml`、`main.py`、`provider/`、功能目录（`tools/`、`models/`、`triggers/`、`datasources/`、`strategies/`）。
- 不在代码中写死凭据，不输出 secrets。
- `manifest.yaml` 顶层 `version` 为语义版本，`meta.version` 固定为 `0.0.1`。
- 约定 `base_url` 默认为 `http://127.0.0.1:5001`。

## 通用本地验证流程（适用于所有用例）
1. 打包插件：
   ```bash
   dify plugin package <plugin_dir>
   ```
2. 运行插件（stdio + JSON）：
   ```bash
   dify plugin run <plugin>.difypkg -m stdio -r json
   ```
3. 等待启动输出两条消息：`info` → `plugin_ready`。
4. 发送请求（请求必须包含 `invoke_id`、`type`、`action`、`request`）：
   ```json
   {
     "invoke_id": "req-001",
     "type": "<tool|model|agent_strategy|datasource|trigger|oauth|endpoint>",
     "action": "<invoke_xxx>",
     "request": {"...": "..."}
   }
   ```
5. 期望响应顺序：`plugin_response`（可多条）→ `plugin_invoke_end`。
6. 若需排错，带 `-l` 启动以查看日志：
   ```bash
   dify plugin run <plugin>.difypkg -m stdio -r json -l
   ```

## 统一 Mock 服务（E2E）
所有用例共用同一 Mock 服务，用于记录请求体并回显 JSON。

1. 创建 `mock_server.py`：
   ```python
   import json
   from http.server import HTTPServer, BaseHTTPRequestHandler

   class Handler(BaseHTTPRequestHandler):
       def _send(self, payload, status=200):
           self.send_response(status)
           self.send_header("Content-Type", "application/json")
           self.end_headers()
           self.wfile.write(json.dumps(payload).encode())

       def _read_body(self):
           length = int(self.headers.get("Content-Length", "0"))
           if length:
               return self.rfile.read(length).decode("utf-8")
           return ""

       def do_POST(self):
           body = self._read_body()
           print(f"MOCK_RECEIVED path={self.path} body={body}")
           self._send({"ok": True, "path": self.path, "body": body})

       def do_GET(self):
           print(f"MOCK_RECEIVED path={self.path}")
           self._send({"ok": True, "path": self.path})

   print("Mock server running on http://127.0.0.1:5001")
   HTTPServer(("127.0.0.1", 5001), Handler).serve_forever()
   ```
2. 启动服务：
   ```bash
   uv run python mock_server.py
   ```
3. 每次用例验证时，检查 Mock 输出的 `MOCK_RECEIVED path=... body=...`。

## 用例 1：工具插件（E2E：凭据校验 + 调用）
**Prompt**
- 构建一个 `tool` 插件，提供 `search` 工具。
- `provider` 凭据包含 `api_key` 与 `base_url`。
- `_validate_credentials`：POST `{base_url}/tool/validate`，传入 `api_key`。
- `search`：POST `{base_url}/tool/search`，传入 `api_key`、`query`、`limit`。
- 返回 Mock 服务 JSON。

**验证指引**
1. 启动统一 Mock 服务。
2. 打包并运行插件。
3. 发送凭据校验请求：
   ```json
   {
     "invoke_id": "tool-001",
     "type": "tool",
     "action": "validate_tool_credentials",
     "request": {
       "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
4. 发送工具调用请求：
   ```json
   {
     "invoke_id": "tool-002",
     "type": "tool",
     "action": "invoke_tool",
     "request": {
       "tool_name": "search",
       "query": "hello",
       "limit": 3,
       "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
5. 校验 Mock 日志包含 `/tool/validate` 与 `/tool/search`，且 body 含 `api_key`、`query`、`limit`。

## 用例 2：数据源插件（E2E：website_crawl）
**Prompt**
- 构建一个 `datasource` 插件，`provider_type` 为 `website_crawl`。
- 凭据包含 `api_key` 与 `base_url`。
- `_validate_credentials`：POST `{base_url}/datasource/validate`。
- `invoke_website_datasource_get_crawl`：POST `{base_url}/datasource/crawl`，传入 `url`、`api_key`。

**验证指引**
1. 启动统一 Mock 服务。
2. 打包并运行插件。
3. 校验凭据：
   ```json
   {
     "invoke_id": "ds-001",
     "type": "datasource",
     "action": "validate_datasource_credentials",
     "request": {
       "datasource_type": "website_crawl",
       "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
4. 触发 crawl：
   ```json
   {
     "invoke_id": "ds-002",
     "type": "datasource",
     "action": "invoke_website_datasource_get_crawl",
     "request": {
       "url": "https://example.com",
       "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
5. 校验 Mock 日志包含 `/datasource/validate` 与 `/datasource/crawl`，body 含 `url` 与 `api_key`。

## 用例 3：Agent Strategy 插件（E2E：策略调用）
**Prompt**
- 构建 `agent_strategy` 插件，策略名 `mock_route`。
- 读取 `context.base_url` 与 `context.api_key`。
- `invoke_agent_strategy` 时 POST `{base_url}/agent/strategy`，传入 `task`、`context`。
- 返回 Mock JSON 的 `body` 作为文本结果。

**验证指引**
1. 启动统一 Mock 服务。
2. 打包并运行插件。
3. 调用策略：
   ```json
   {
     "invoke_id": "agent-001",
     "type": "agent_strategy",
     "action": "invoke_agent_strategy",
     "request": {
       "strategy_name": "mock_route",
       "task": "hello",
       "context": {"base_url": "http://127.0.0.1:5001", "api_key": "demo"}
     }
   }
   ```
4. 校验 Mock 日志包含 `/agent/strategy`，body 含 `task` 与 `api_key`。

## 用例 4：模型插件（E2E：凭据校验 + LLM 调用）
**Prompt**
- 构建 `model` 插件，仅支持 `llm`。
- 凭据包含 `api_key` 与 `base_url`。
- `validate_provider_credentials`：POST `{base_url}/model/validate`。
- `invoke_llm`：POST `{base_url}/model/invoke`，传入 `model`、`prompt_messages`、`api_key`。

**验证指引**
1. 启动统一 Mock 服务。
2. 打包并运行插件。
3. 校验凭据：
   ```json
   {
     "invoke_id": "model-001",
     "type": "model",
     "action": "validate_provider_credentials",
     "request": {
       "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
4. 调用 LLM：
   ```json
   {
     "invoke_id": "model-002",
     "type": "model",
     "action": "invoke_llm",
     "request": {
       "model": "mock-llm",
       "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5001"},
       "prompt_messages": [{"role": "user", "content": "ping"}],
       "model_parameters": {},
       "stream": false
     }
   }
   ```
5. 校验 Mock 日志包含 `/model/validate` 与 `/model/invoke`，body 含 `prompt_messages` 与 `api_key`。

## 用例 5：Trigger 插件（E2E：订阅 + 事件）
**Prompt**
- 构建 `trigger` 插件，支持事件 `ping`。
- 凭据包含 `token` 与 `base_url`。
- `subscribe_trigger`：POST `{base_url}/trigger/subscribe`，传入 `token` 与订阅参数。
- `invoke_trigger_event`：POST `{base_url}/trigger/event`，传入事件 payload。

**验证指引**
1. 启动统一 Mock 服务。
2. 打包并运行插件。
3. 订阅：
   ```json
   {
     "invoke_id": "trigger-001",
     "type": "trigger",
     "action": "subscribe_trigger",
     "request": {
       "parameters": {"event": "ping"},
       "credentials": {"token": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
4. 触发事件：
   ```json
   {
     "invoke_id": "trigger-002",
     "type": "trigger",
     "action": "invoke_trigger_event",
     "request": {
       "event": "ping",
       "payload": {"msg": "hello"},
       "credentials": {"token": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
5. 校验 Mock 日志包含 `/trigger/subscribe` 与 `/trigger/event`，body 含 `event` 与 `token`。

## 用例 6：Extension 插件（E2E：Endpoint 代理）
**Prompt**
- 构建 `extension` 插件，提供 `/proxy` (POST)。
- Handler 将请求体转发到 `{base_url}/extension/echo` 并返回结果。
- `base_url` 通过环境变量 `BASE_URL` 读取。

**验证指引**
1. 启动统一 Mock 服务。
2. 运行插件：
   ```bash
   BASE_URL=http://127.0.0.1:5001 dify plugin run <pkg> -m stdio -r json
   ```
3. 调用 endpoint：
   ```json
   {
     "invoke_id": "endpoint-001",
     "type": "endpoint",
     "action": "invoke_endpoint",
     "request": {
       "path": "/proxy",
       "method": "POST",
       "body": {"text": "hello"}
     }
   }
   ```
4. 校验 Mock 日志包含 `/extension/echo`，body 含 `text`。

## 用例 7：API Key 凭据（E2E：校验 + 轻量调用）
**Prompt**
- 构建 `tool` 插件，包含 `ping_auth` 工具。
- 凭据包含 `api_key` 与 `base_url`。
- `validate_tool_credentials`：POST `{base_url}/auth/validate`。
- `ping_auth`：POST `{base_url}/auth/ping`，传入 `api_key`。

**验证指引**
1. 启动统一 Mock 服务。
2. 打包并运行插件。
3. 校验凭据：
   ```json
   {
     "invoke_id": "auth-001",
     "type": "tool",
     "action": "validate_tool_credentials",
     "request": {
       "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
4. 调用 `ping_auth`：
   ```json
   {
     "invoke_id": "auth-002",
     "type": "tool",
     "action": "invoke_tool",
     "request": {
       "tool_name": "ping_auth",
       "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
5. 校验 Mock 日志包含 `/auth/validate` 与 `/auth/ping`。

## 用例 8：OAuth 凭据（E2E：换取与刷新）
**Prompt**
- 构建支持 OAuth 的 `tool` 插件。
- `_oauth_get_credentials`：POST `{base_url}/oauth/token`。
- `_oauth_refresh_credentials`：POST `{base_url}/oauth/refresh`。
- `base_url` 放在 OAuth `credentials` 中。

**验证指引**
1. 启动统一 Mock 服务。
2. 打包并运行插件。
3. 获取 token：
   ```json
   {
     "invoke_id": "oauth-001",
     "type": "oauth",
     "action": "get_credentials",
     "request": {
       "provider": "mock_oauth",
       "redirect_uri": "http://localhost/callback",
       "credentials": {"client_id": "foo", "client_secret": "bar", "base_url": "http://127.0.0.1:5001"},
       "code": "fake-code"
     }
   }
   ```
4. 刷新 token：
   ```json
   {
     "invoke_id": "oauth-002",
     "type": "oauth",
     "action": "refresh_credentials",
     "request": {
       "provider": "mock_oauth",
       "redirect_uri": "http://localhost/callback",
       "credentials": {"client_id": "foo", "client_secret": "bar", "base_url": "http://127.0.0.1:5001"},
       "refresh_token": "fake-refresh-token"
     }
   }
   ```
5. 校验 Mock 日志包含 `/oauth/token` 与 `/oauth/refresh`，body 含 `client_id` 与 `code/refresh_token`。

## 用例 9：本地 Mock 集成（E2E：自定义参数透传）
**Prompt**
- 构建 `tool` 插件，包含 `fetch_data` 工具。
- 凭据包含 `api_key` 与 `base_url`。
- `fetch_data`：POST `{base_url}/local/data`，传入 `item_id` 与 `api_key`。

**验证指引**
1. 启动统一 Mock 服务。
2. 打包并运行插件。
3. 调用工具：
   ```json
   {
     "invoke_id": "mock-001",
     "type": "tool",
     "action": "invoke_tool",
     "request": {
       "tool_name": "fetch_data",
       "item_id": "item-123",
       "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
4. 校验 Mock 日志包含 `/local/data`，body 含 `item_id` 与 `api_key`。

## 用例 10：全链路（Provider → Tool → Mock 校验）
**Prompt**
- 构建 `tool` 插件，包含 `echo_request` 工具。
- 凭据包含 `api_key` 与 `base_url`。
- 校验凭据后再调用工具。
- `echo_request`：POST `{base_url}/e2e/echo`，传入 `api_key` 与 `params`。

**验证指引**
1. 启动统一 Mock 服务。
2. 打包并运行插件。
3. 校验凭据：
   ```json
   {
     "invoke_id": "e2e-001",
     "type": "tool",
     "action": "validate_tool_credentials",
     "request": {
       "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
4. 调用工具：
   ```json
   {
     "invoke_id": "e2e-002",
     "type": "tool",
     "action": "invoke_tool",
     "request": {
       "tool_name": "echo_request",
       "params": {"text": "hello"},
       "credentials": {"api_key": "demo", "base_url": "http://127.0.0.1:5001"}
     }
   }
   ```
5. 校验 Mock 日志包含 `/e2e/echo`，body 含 `api_key` 与 `params.text`。

## 输出要求
- 输出文件为 Markdown（中文）。
- 每个用例必须包含完整的 Prompt 与验证指引。
- 验证步骤必须基于 Dify CLI 本地测试流程。
