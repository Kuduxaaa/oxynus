# 3. Feature parity matrix (maintain in the repository)

State of the working tree at the commits in the Verification log. `Yes` is backed by tests named there; `No` means not available in that interface. The table below is generated and machine-checked: it is rendered from `backend/app/mcp/capabilities.py`, which must name every REST route, MCP tool and resource and interface API call (or exempt it with a reason). Regenerate with `python -m scripts.parity` from `backend/`; `backend/tests/test_parity.py` fails when an entry point is missing from the manifest or this file is stale.

Parity means coherent data, behavior and contracts for permitted operations, not identical unrestricted access from every interface.

<!-- parity:generated - edit backend/app/mcp/capabilities.py, then run `python -m scripts.parity` in backend/ -->

| Capability | GUI | CLI | REST | MCP | Tests | Policy |
|---|---|---|---|---|---|---|
| System and engine information | Yes | No | Yes | Yes | Yes | Read-only |
| Vault list / details | Yes | No | Yes | Yes | Yes | Required |
| Vault lifecycle | Yes | No | Yes | Yes | Yes | Delete flagged destructive |
| Scope and policy review | Yes | No | Yes | Yes | Yes | Enforced on backend |
| Targets | Yes | No | Yes | Yes | Yes | Scope-checked |
| Proxy lifecycle and settings | Yes (CA download via `ca_cert_url`) | Standalone `ph proxy` | Yes | Yes | Yes | Loopback default |
| Upstream TLS verification | Yes (Proxy settings > Upstream TLS; one-click host exception on a failed request) | `ph proxy` / `ph scan`: --insecure-host, -k, --ca-bundle | Yes | No (not exposed: widening TLS exceptions stays a user decision) | Yes | Verify by default; exceptions explicit |
| Capture inspection | Yes | No | Yes | Yes (redacted) | Yes | Masked in GUI; MCP redacted by policy |
| Intercept | Yes (rule tester not wired) | No | Yes | Yes (redacted, masked values restored on forward) | Yes | Required |
| Manual request workspace (replay) | Yes | No | Yes | Yes (redacted, `from_flow_id` restores masked values) | Yes | Scope-checked |
| Signature validation | Yes | `ph template validate` | Yes | Yes | Yes | Required |
| Signature library | Yes | `ph template list`, `ph template info` (read-only) | Yes | Yes | Yes | Built-ins read-only |
| Scan job lifecycle | Yes | Standalone `ph scan` | Yes | Yes (headers and logs redacted) | Yes | Scope-checked |
| Findings and evidence | Yes | No | Yes | Yes (evidence and PoC redacted) | Yes | Required |
| Live updates | Yes | No | Yes | Yes (resource updates for 2026-07-28 clients; older clients poll resources) | Yes | Same event bus; notifications carry URIs only |
| Redaction policies (MCP, export) | Yes (Settings > Privacy; the download menu follows the export policy) | N/A: set by the user in the interface | Yes | No (deliberately absent: agents cannot widen their own access) | Yes | User only; refused for MCP |
| Payload collections | No (interface planned with the Intruder workspace) | No | Yes | Yes | Yes | Vault-isolated; global reachable everywhere |
| Payload items | No (selection menu action planned) | No | Yes | Yes (redacted, captured selections masked whole) | Yes | Stored as given; MCP redacted by policy |
| Payload import and export | No (planned) | No | Yes | Yes (export redacted) | Yes | Size limits enforced on backend |
| Asset inventory | No | No | No | No | No | Schema only |
| Bounty program read sync | Planned | Planned | Planned | Planned | Planned | Required |
| Report drafting | Planned | Planned | Planned | Planned | Planned | Required |
| External report submission | Planned | Optional | Planned | Planned (human handoff) | Planned | Explicit approval |

## Entry points

Checked against the code: 92 REST routes, 76 MCP tools and resources, 50 interface calls. Every one is named below or exempted.

| Capability | REST | MCP | GUI (`resources.ts` / links) | Tests |
|---|---|---|---|---|
| System and engine information | `GET /system/info` | `system_info` | `systemApi.info` | `test_api.py`<br>`test_mcp.py` |
| Vault list / details | `GET /vaults`<br>`GET /vaults/{vault_id}` | `vault_list`<br>`vault_get`<br>`phantom://vaults`<br>`phantom://vault/{vault_id}` | `vaultsApi.list`<br>`vaultsApi.get` | `test_api.py`<br>`test_mcp.py`<br>`test_mcp_resources.py` |
| Vault lifecycle | `POST /vaults`<br>`DELETE /vaults/{vault_id}` | `vault_create`<br>`vault_delete` | `vaultsApi.create`<br>`vaultsApi.remove` | `test_api.py`<br>`test_mcp.py` |
| Scope and policy review | `PATCH /vaults/{vault_id}` | `vault_update` | `vaultsApi.update` | `test_scope.py`<br>`test_mcp.py` |
| Targets | `GET /vaults/{vault_id}/targets`<br>`POST /vaults/{vault_id}/targets`<br>`PATCH /vaults/{vault_id}/targets/{target_id}`<br>`DELETE /vaults/{vault_id}/targets/{target_id}` | `target_list`<br>`target_get`<br>`target_create`<br>`target_update`<br>`target_delete` | `targetsApi.list`<br>`targetsApi.create`<br>`targetsApi.update`<br>`targetsApi.remove` | `test_api.py`<br>`test_mcp.py` |
| Proxy lifecycle and settings | `GET /proxy/status`<br>`POST /proxy/start`<br>`POST /proxy/stop`<br>`PUT /proxy/vault`<br>`GET /proxy/settings`<br>`PUT /proxy/settings`<br>`GET /proxy/ca.pem` | `proxy_status`<br>`proxy_start`<br>`proxy_stop`<br>`proxy_set_vault`<br>`proxy_settings_get`<br>`proxy_settings_update`<br>`proxy_ca_certificate`<br>`phantom://proxy/status` | `proxyApi.status`<br>`proxyApi.start`<br>`proxyApi.stop`<br>`proxyApi.setVault`<br>`proxyApi.settings`<br>`proxyApi.saveSettings` | `test_proxy_settings.py`<br>`test_mcp.py` |
| Upstream TLS verification | `GET /proxy/tls`<br>`PUT /proxy/tls` | - | `proxyApi.tls`<br>`proxyApi.saveTls` | `test_upstream_tls.py`<br>`test_tls_policy.py`<br>`upstreamTls.spec.ts` |
| Capture inspection | `GET /vaults/{vault_id}/flows`<br>`GET /vaults/{vault_id}/flows/hosts`<br>`GET /vaults/{vault_id}/flows/{flow_id}`<br>`GET /vaults/{vault_id}/flows/{flow_id}/body/{part}`<br>`DELETE /vaults/{vault_id}/flows` | `flow_list`<br>`flow_hosts`<br>`flow_get`<br>`flow_body`<br>`flow_clear`<br>`phantom://vault/{vault_id}/flows/recent` | `proxyApi.flows`<br>`proxyApi.flow`<br>`proxyApi.hosts`<br>`proxyApi.clear`<br>`link:PProxyDetail:/vaults/{}/flows/{}/body/{}` | `test_proxy_content.py`<br>`test_mcp.py`<br>`test_mcp_redaction.py` |
| Intercept | `GET /proxy/intercept`<br>`PUT /proxy/intercept`<br>`PUT /proxy/intercept/rules`<br>`POST /proxy/intercept/rules/test`<br>`POST /proxy/intercept/release`<br>`GET /proxy/intercept/items/{item_id}`<br>`POST /proxy/intercept/items/{item_id}/forward`<br>`POST /proxy/intercept/items/{item_id}/drop` | `intercept_get`<br>`intercept_update`<br>`intercept_list`<br>`intercept_get_item`<br>`intercept_forward`<br>`intercept_drop`<br>`intercept_release_all`<br>`intercept_rules_get`<br>`intercept_rules_set`<br>`intercept_rules_test`<br>`phantom://intercept/queue` | `interceptApi.state`<br>`interceptApi.update`<br>`interceptApi.item`<br>`interceptApi.forward`<br>`interceptApi.drop`<br>`interceptApi.release`<br>`interceptApi.saveRules` | `test_proxy_intercept.py`<br>`test_proxy_intercept_rules.py`<br>`test_intercept_rules.py`<br>`test_mcp.py`<br>`test_mcp_redaction.py` |
| Manual request workspace (replay) | `POST /vaults/{vault_id}/replay` | `flow_replay` | `proxyApi.replay` | `test_proxy_content.py`<br>`test_mcp.py`<br>`test_mcp_redaction.py` |
| Signature validation | `POST /signatures/validate` | `signature_validate` | `signaturesApi.validate` | `test_api.py`<br>`test_mcp.py` |
| Signature library | `GET /signatures`<br>`POST /signatures`<br>`GET /signatures/{signature_pk}`<br>`PATCH /signatures/{signature_pk}`<br>`DELETE /signatures/{signature_pk}` | `signature_list`<br>`signature_get`<br>`signature_create`<br>`signature_update`<br>`signature_set_active`<br>`signature_delete` | `signaturesApi.list`<br>`signaturesApi.get`<br>`signaturesApi.create`<br>`signaturesApi.update`<br>`signaturesApi.remove` | `test_api.py`<br>`test_mcp.py` |
| Scan job lifecycle | `GET /engines`<br>`GET /vaults/{vault_id}/scans`<br>`POST /vaults/{vault_id}/scans`<br>`GET /vaults/{vault_id}/scans/{scan_id}`<br>`POST /vaults/{vault_id}/scans/{scan_id}/cancel`<br>`DELETE /vaults/{vault_id}/scans/{scan_id}` | `engine_list`<br>`scan_list`<br>`scan_start`<br>`scan_get`<br>`scan_logs`<br>`scan_cancel`<br>`scan_delete`<br>`phantom://vault/{vault_id}/scan/{scan_id}` | `scansApi.engines`<br>`scansApi.list`<br>`scansApi.get`<br>`scansApi.create`<br>`scansApi.cancel`<br>`scansApi.remove` | `test_workflows.py`<br>`test_engines.py`<br>`test_mcp.py` |
| Findings and evidence | `GET /vaults/{vault_id}/findings`<br>`POST /vaults/{vault_id}/findings`<br>`GET /vaults/{vault_id}/findings/{finding_id}`<br>`PATCH /vaults/{vault_id}/findings/{finding_id}`<br>`DELETE /vaults/{vault_id}/findings/{finding_id}` | `finding_list`<br>`finding_get`<br>`finding_create`<br>`finding_update`<br>`finding_delete`<br>`phantom://vault/{vault_id}/findings` | `findingsApi.list`<br>`findingsApi.create`<br>`findingsApi.update`<br>`findingsApi.remove` | `test_api.py`<br>`test_mcp.py`<br>`test_mcp_redaction.py` |
| Live updates | `WS /ws` | `subscriptions/listen` | `link:realtime:/ws` | `test_api.py`<br>`test_mcp_resources.py` |
| Redaction policies (MCP, export) | `GET /settings/redaction`<br>`PUT /settings/redaction` | - | `settingsApi.redaction`<br>`settingsApi.saveRedaction` | `test_redaction_settings.py`<br>`test_mcp_redaction.py`<br>`test_redaction.py`<br>`test_body_export.py` |
| Payload collections | `GET /payloads/collections`<br>`POST /payloads/collections`<br>`GET /payloads/categories`<br>`GET /payloads/collections/{collection_id}`<br>`PATCH /payloads/collections/{collection_id}`<br>`DELETE /payloads/collections/{collection_id}`<br>`POST /payloads/collections/{collection_id}/duplicate`<br>`POST /payloads/collections/{collection_id}/archive`<br>`POST /payloads/collections/{collection_id}/restore`<br>`GET /vaults/{vault_id}/payloads/collections`<br>`POST /vaults/{vault_id}/payloads/collections`<br>`GET /vaults/{vault_id}/payloads/categories`<br>`GET /vaults/{vault_id}/payloads/collections/{collection_id}`<br>`PATCH /vaults/{vault_id}/payloads/collections/{collection_id}`<br>`DELETE /vaults/{vault_id}/payloads/collections/{collection_id}`<br>`POST /vaults/{vault_id}/payloads/collections/{collection_id}/duplicate`<br>`POST /vaults/{vault_id}/payloads/collections/{collection_id}/archive`<br>`POST /vaults/{vault_id}/payloads/collections/{collection_id}/restore` | `payload_collection_list`<br>`payload_collection_get`<br>`payload_categories`<br>`payload_collection_create`<br>`payload_collection_update`<br>`payload_collection_duplicate`<br>`payload_collection_archive`<br>`payload_collection_delete` | - | `test_payload_api.py`<br>`test_payload_isolation.py`<br>`test_mcp_payloads.py` |
| Payload items | `GET /payloads/collections/{collection_id}/items`<br>`POST /payloads/collections/{collection_id}/items`<br>`PATCH /payloads/collections/{collection_id}/items`<br>`POST /payloads/collections/{collection_id}/items/delete`<br>`POST /payloads/collections/{collection_id}/items/normalize`<br>`PATCH /payloads/collections/{collection_id}/items/{item_id}`<br>`DELETE /payloads/collections/{collection_id}/items/{item_id}`<br>`GET /vaults/{vault_id}/payloads/collections/{collection_id}/items`<br>`POST /vaults/{vault_id}/payloads/collections/{collection_id}/items`<br>`PATCH /vaults/{vault_id}/payloads/collections/{collection_id}/items`<br>`POST /vaults/{vault_id}/payloads/collections/{collection_id}/items/delete`<br>`POST /vaults/{vault_id}/payloads/collections/{collection_id}/items/normalize`<br>`PATCH /vaults/{vault_id}/payloads/collections/{collection_id}/items/{item_id}`<br>`DELETE /vaults/{vault_id}/payloads/collections/{collection_id}/items/{item_id}` | `payload_items_list`<br>`payload_items_append`<br>`payload_items_update`<br>`payload_items_delete`<br>`payload_items_normalize` | - | `test_payload_api.py`<br>`test_payload_isolation.py`<br>`test_payload_parsing.py`<br>`test_mcp_payloads.py` |
| Payload import and export | `POST /payloads/import/preview`<br>`POST /payloads/collections/{collection_id}/import`<br>`GET /payloads/collections/{collection_id}/export`<br>`POST /vaults/{vault_id}/payloads/import/preview`<br>`POST /vaults/{vault_id}/payloads/collections/{collection_id}/import`<br>`GET /vaults/{vault_id}/payloads/collections/{collection_id}/export` | `payload_import_preview`<br>`payload_import`<br>`payload_export` | - | `test_payload_transfer.py`<br>`test_payload_parsing.py`<br>`test_mcp_payloads.py` |

## Exemptions

| Interface | Entry point | Reason |
|---|---|---|
| REST | `GET /system/health` | Liveness probe for the launcher and Docker health checks; not a user capability. |
