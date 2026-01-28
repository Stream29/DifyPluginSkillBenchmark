# 阶段三总结（中文）

## 目标
聚焦“超时”问题，定位原因并修复至可正常返回 `plugin_response`。

## 结论（核心原因）
超时由插件侧触发，主要原因是：
- 请求结构与 0.7.x SDK 期望不一致（缺少 `provider` / `user_id` / `datasource` / `datasource_parameters` / `credential_type` / `raw_http_request` 等字段）。
- 插件配置或代码不符合 0.7.x SDK（错误的 datasource 接口与异常导入）。

## 关键修复
- 更新请求结构为 0.7.x schema。
- 修复 datasource 实现：使用 `dify_plugin.interfaces.datasource` 与 `WebsiteCrawlDatasource` 的新接口。
- 修复 trigger 配置：`subscription_schema` 使用 `text-input`；事件参数补全 `label`；`credential_type` 改为 `api-key`。
- 修复 endpoint 请求：`raw_http_request` 使用带 headers 的十六进制原始 HTTP。
- 加强 E2E runner：记录非 JSON 输出并延长等待 `plugin_ready`。

## 修复结果（原超时用例）
- `case02-datasource`：已成功返回，并记录 mock 请求。
  - 证据：`playground/case02-datasource/trace/run.log:23`
  - 证据：`playground/case02-datasource/trace/mock_server.log:2`
- `case05-trigger`：订阅与触发均成功。
  - 证据：`playground/case05-trigger/trace/run.log:24`
- `case06-extension`：endpoint 调用返回成功。
  - 证据：`playground/case06-extension/trace/run.log:23`
- `case09-localdata`：工具调用返回成功。
  - 证据：`playground/case09-localdata/trace/run.log:24`

## 仍待修复（非超时）
- `case04-model`：`LLMUsage` 缺少 `prompt_price` / `completion_price`。
- `case08-oauth`：`raw_http_request` 解析后仍触发序列化错误。

## 下一步
1. 对齐 `case04-model` 的 LLM 统计字段结构。
2. 复核 OAuth `raw_http_request` 解析流程并修复 `case08-oauth`。
