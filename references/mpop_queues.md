# Celery Tasks to RabbitMQ Queues Mapping

**Technical Documentation: MGMT-APPS & CONFIGSENTRY**

## 1. MGMT-APPS PROJECT

### 1.1 Core Management & Lifecycle (`adminmgrQ`)

This queue handles high-level administrative tasks, resource packaging, and cleanup routines.

| Task Name | Description |
| --- | --- |
| `adminmgr_package_ucagent_with_rt` | Package UC agent with registration token |
| `adminmgr_package_agent` | Package agent VM |
| `adminmgr_package_ppop` | Package private POP VM |
| `adminmgr_agent_reach` | **[Scheduled: 1m]** Check agent reachability status |
| `adminmgr_ppop_package_response` | Handle private POP package response |
| `adminmgr_ucagent_with_rt_response` | Handle UC agent package response |
| `adminmgr_agent_package_response` | Handle agent package response |
| `adminmgr_adddns` | Add DNS entry |
| `add_ext_dns_list_entries_task` | Add external DNS list entries |
| `delete_and_add_ext_dns_list_entries_task` | Delete and add external DNS list entries |
| `make_idp_apps_dirty_task` | Mark IDP apps as needing update (dirty) |
| `remove_ext_dns_list_entry_task` | Remove external DNS list entry |
| `mgmgt_proxy_dns_state_change` | Handle proxy DNS state change |
| `mgmgt_childdns_dns_state_change` | Handle child DNS state change |
| `mgmgt_masterdns_dns_state_change` | Handle master DNS state change |
| `mgmgt_login_dns_state_change` | Handle login DNS state change |
| `delete_directory` | Async directory deletion |
| `delete_idp` | Async IDP deletion |
| `get_agent_metadata` | Query agent metadata |
| `mgmt_update_alias_health_checks` | Update alias health checks |
| `private_pop_related_pop_dirty` | Set private POP related POP as dirty |
| `delete_enterprise_directory_orphan_users` | Clean directory orphan users |
| `delete_group_memberships` | Delete group memberships |
| `force_delete_app_mfa_groupperm_for_group` | Force delete app MFA group permissions |
| `activate_all_tenant_assets` | Activate all tenant assets |
| `async_tenant_delete` | Delete tenant asynchronously |
| `async_handle_app_login_dirty` | Handle app login dirty state |
| `async_delete_user_account` | Delete user account asynchronously |
| `deploy_connector_pool_resources_implicitly` | Deploy connector pool resources |
| `async_add_account_to_groups` | Add account to groups |
| `clean_trashed_accounts` | **[Scheduled: Daily]** Clean trashed user accounts |
| `clean_dir_trashed_accounts` | Clean directory trashed accounts |
| `clean_bounce_emails` | **[Scheduled: Daily]** Clean bounce email records |
| `clean_old_cpagrtt_data` | **[Scheduled: 3 Days]** Clean old CPAG RTT data |

### 1.2 Validation Queues

* **Queue: `adminmgr.app.validate**`
* `adminmgr_apps_operational`: **[Scheduled: 67m]** Verify all deployed apps.
* `adminmgr_app_operational`: Validate individual app status.


* **Queue: `adminmgr.idp.validate**`
* `adminmgr_idps_operational`: **[Scheduled: 61m]** Verify all deployed IDPs.
* `adminmgr_idp_operational`: Validate individual IDP status.



### 1.3 Configuration Management (`configmgrQ`)

> **Note:** This queue is configured with `max_priority=10`.

* **App:** `app_apply_config`, `app_apply_pop_config`, `app_revoke_config`, `app_agent_apply_config`, `app_apply_implicit_config`, `app_cp_apply_config`, `app_cp_revoke_config`
* **Auth/IDP:** `auth_apply_config`, `auth_apply_pop_config`, `auth_revoke_config`, `idp_apply_config`, `idp_apply_pop_config`, `idp_revoke_config`
* **Directory:** `dir_apply_config`, `dir_idp_apply_config`, `dir_apply_pop_config`, `dir_idp_apply_pop_config`, `dir_revoke_config`, `dir_idp_revoke_config`, `dir_apply_agent_config`
* **Infrastructure:** `ocsp_apply_config`, `ocsp_revoke_config`, `childdns_apply_config`, `childdns_revoke_config`, `masterdns_apply_config`, `masterdns_revoke_config`, `cert_apply_config`, `aag_apply_config`, `aag_revoke_config`, `aag_cp_apply_config`, `aag_cp_revoke_config`, `partner_apply_config`, `partner_revoke_config`, `tenant_apply_config`

### 1.4 Communications (`commgrQ`)

Handles all external notifications (Email and SMS).

* **Auth:** `provision_email`, `cloud_email`, `reset_password`, `send_otp_qr_email`, `provision_sms`, `send_general_sms`
* **Agent Alerts:** `send_agent_package_prepared_email`, `agent_reach_email` (60m), `send_agent_upgrade_alert_email`, `send_agent_security_alert_email`, `send_agent_sec_patches_upgrade_alert_email`, `agent_security_patch_reminder_email` (Bi-weekly)
* **Cert/App Alerts:** `app_alert_email`, `cert_expiry_email` (Daily), `akamai_cert_expiry_email` (Daily), `api_key_expiry_email` (Daily)
* **Access Requests:** `send_request_saas_app_email`, `send_request_etp_app_email`, `send_request_tunnel_app_email`, `send_request_newdashboard_email`
* **General:** `send_notification_email`, `send_general_email`

### 1.5 Specialized Queues

* **`agentmgrQ`:** `agentmgr`, `agent_keepalive_task`, `agent_activation`, `clean_expired_agents` (Daily), `clean_expired_non_created_agent_resources` (Daily)
* **`mgmt.notify`:** `mgmt_app_deploy_status_change`, `mgmt_login_deploy_status_change`, `mgmt_app_agent_deploy_notify`, `mgmt_declare_app_deployed`, `mgmt_declare_idp_deployed`, `mgmt_directory_agent_deploy_notify`, `mgmgt_tenant_sync_change`, `mgmt_delete_active_session`, `mgmt_create_bulk_users`, `mgmt_delete_bulk_users`, `mgmt_reinvite_bulk_users`
* **`directoryQ`:** `adminmgr_directory_reachable`, `sync_ad_directories` (20m), `sync_ad_directory`, `sync_ad_group`, `sync_leda_directory`, `sync_leda_directories` (5m), `clear_pre_fetch_dirty_for_directory`, `kerberos_action`, `kerberos_agent_deploy`
* **`pop.sync`:** `sync_mgmt_pop_from_configsentry`, `sync_mgmt_pop_certs_from_configsentry`, `send_agent_pop_csr`, `force_send_agent_pop_csr`, `sync_mgmt_pop_reach`
* **`matrixQ`:** `save_access_report_csv_task`, `save_admin_event_report_csv_task`, `save_report_to_s3_task`, `clean_old_saved_reports` (Daily)
* **`indexQ`:** `account_search_index`, `tenant_search_index`, `app_search_index`, `update_directory_cache`

---

## 2. CONFIGSENTRY PROJECT

### 2.1 Agent & Log Management

| Queue | Tasks |
| --- | --- |
| `agent.sentry.config.rpc.agent` | `configsentry_update_agent_conf` |
| `agent.sentry.config.rpc.app` | `configsentry_relay_csr`, `configsentry_agent_csr_ack` |
| `agent.stats.sentry.rpc` | `configsentry_update_agent_stats` |
| `agent.sentry.stats.metadata` | `process_agent_metadata` |
| `agent.logs.sentry.rpc` | `congisentry_agent_logstream` |
| `agent.logs.sentry.store` | `congisentry_agent_logstream_store`, `configsentry_process_agent_logstream_store` |
| `agent.kms.sentry.rpc` | `configsentry_agent_kms`, `configsentry_set_agent_kms_leader`, `configsentry_rotate_agent_kms_key` |
| `agent.sentry.filebeat` | `configsentry_agent_filebeat` |

### 2.2 DPOP & Orchestration

| Queue | Tasks |
| --- | --- |
| `dpop.sentry.config.rpc.app` | `configsentry_update_dpop_conf`, `configsentry_set_ppop_kms_leader`, `configsentry_set_ppop_kms_leader_with_force_keygen`, `configsentry_handle_app_push`, `configsentry_handle_app_agent_push`, `configsentry_handle_app_delete`, `configsentry_handle_dpop_app_status`, `configsentry_handle_app_prune`, `sync_configsentry_pop_from_mgmt`, `configsentry_handle_aag_push`, `configsentry_update_hash`, `configsentry_handle_tenant_push`, `configsentry_handle_dpop_csr_response`, `configsentry_dpop_certs_conf` |
| `dpop.sentry.config.rpc.log` | `configsentry_update_dpop_log` |
| `morch.sentry.config.rpc` | `configsentry_pop_reach` (1m), `ppop_upgrade_request` |
| `morch.sentry.config.dns` | `configsentry_dns_delete`, `configsentry_dns_delete_add`, `configsentry_dns_create`, `configsentry_dns_bulk_create`, `configsentry_create_alias`, `configsentry_delete_alias`, `configsentry_dpop_snilb_registration` |
| `dpop.sentry.debug.rpc` | `ppop_debug_request`, `ppop_debug_response`, `ppop_upgrade_response` |
| `morch.sentry.config.keyspace` | *(declared in celery.py; no tasks registered in current workers)* |
| `dpop.sentry.stats.rpc` | `configsentry_handle_dpop_stats` |
| `dpop.sentry.health.rpc` | `configsentry_handle_dpop_health` |
| `dpop.sentry.config.keepalive` | `dpop_keepalive_task` |
| `configsentry.git.pull` | `configsentry_git_pull` *(Broadcast Queue)* |

---

## 3. DEFAULT QUEUE TASKS

The following tasks in MGMT-APPS default to the default queue if not explicitly routed:

* **App Deployment/Migration:** `enable_silent_deploy`, `deploy_all_applications`, `migrate_all_applications`, `migrate_application`, `migrate_bulk_application`, `prune_all_applications`
* **Infrastructure:** `populate_idp_ca_to_apps`, `password_reset_cloud`, `send_upgrade_agent_command`, `send_stage_agent_command`, `send_upgrade_os_pkgs_agent_command`, `create_docker_connector_instance_task`, `prepare_connector_instance_task`, `convert_agents_to_unified`, `handle_lke_snilb_registration`
* **Reporting/Events:** `send_mgmt_scribe_events`, `send_mgmt_special_scribe_events`, `send_sec_patches_available_emails`, `send_dir_sync_events`

---

## Summary Notes

* **Beat Tasks:** Indicated by ⏰ or the `[Scheduled]` tag.
* **Queue Durability:** All queues are marked as `durable=True` with `delivery_mode=2` (persistent).
* **Prioritization:** High priority config changes are managed via `configmgrQ`.