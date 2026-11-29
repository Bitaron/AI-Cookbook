# Infra

Servers managed with [hostwright](https://github.com/Bitaron/AI-Cookbook/tree/main/hostwright).

| Path | What |
|---|---|
| `inventory.yml` | how to reach each server |
| `servers/<host>.yml` | what each server should run (manifest) |
| `servers/<host>.lock.yml` | exact versions (generated; review its diff) |
| `vault/<host>.yml` | encrypted secrets |
| `roles/` | roles specific to this organisation (win over plugin roles) |
| `runs/` | one folder per plan/apply: the audit trail |

Rules: never change a managed server by hand; every apply needs a committed plan and an approver.
