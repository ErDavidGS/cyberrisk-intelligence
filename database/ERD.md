# Modelo entidad-relación resumido

```mermaid
erDiagram
 roles ||--o{ users : assigns
 roles ||--o{ role_permissions : grants
 permissions ||--o{ role_permissions : maps
 users ||--o{ sessions : establishes
 users ||--o{ audit_logs : causes
 users ||--o{ notifications : receives
 users ||--o{ generated_reports : generates
 users ||--o{ ai_executions : requests
 users ||--o{ password_resets : requests
 assets ||--o{ asset_vulnerabilities : has
 vulnerabilities ||--o{ asset_vulnerabilities : affects
 assets ||--o{ risk_evaluations : evaluated
 vulnerabilities ||--o{ risk_evaluations : scored
 assets ||--o{ alerts : triggers
 alerts ||--o{ tickets : initiates
```

`kev_entries.cve_id` and `epss_scores.cve_id` are linked logically to `vulnerabilities.cve_id` rather than by restrictive foreign keys, because public external feeds may have identifiers not yet tracked by local inventory. `epss_scores` has unique (`cve_id`, `score_date`). `asset_vulnerabilities` has unique (`asset_id`, `vulnerability_id`). `alerts` and `tickets` use unique `dedup_key`. `sync_runs` and `automation_runs` preserve source processing and scheduling outcomes. `system_settings` stores nonsecret operator configuration only.
