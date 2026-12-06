# Tool catalog

All tools are fixed functions registered through `TOOL_SCHEMAS`. The model cannot submit SQL, table names, columns, joins, or arbitrary predicates.

| Tool | Required inputs | Purpose |
|---|---|---|
| `get_bank_overview` | none | Counts customers, branches, accounts and account types |
| `find_customer_by_name` | `name` | Partial, case-insensitive customer lookup; multiple rows are a clarification condition |
| `get_customer_accounts` | `customer_id` | Account number/type/branch/opening date/status/balance |
| `get_recently_opened_accounts` | `days`; optional `status` | Accounts opened in a period with customer and branch detail |
| `get_account_type_summary` | optional `status` | Count, total and average balance by account type |
| `get_branch_summary` | optional `status` | Count and total balance by branch |
| `get_branch_account_type_summary` | `branch_id`; optional `status` | Account-type distribution for a branch |
| `get_customer_transaction_summary` | `customer_id`, `days` | Count and signed/net plus absolute/gross amount by transaction type |
| `get_recent_transactions` | `account_no`, `days`; optional `limit` | Recent transaction detail |
| `get_transaction_summary` | `days` | Bank-wide count, net amount and gross volume by transaction type |
| `get_branch_summary_by_account_type` | `account_type_id` | Balance contribution grouped by branch for one account type |
| `get_customers_with_multiple_accounts` | optional `min_accounts` | Customers meeting an account-count threshold |
| `get_largest_transactions` | `days`, `txn_type`; optional `limit` | Largest matching transactions ranked by absolute amount |

Defaults and validation are implemented in `banking_agent/tools.py`. Date windows are restricted to 1–3650 days; result limits are 1–100; statuses are restricted to Active, Dormant, Closed or All.

## Amount semantics

`TransactionAmount` is signed. `net_amount = SUM(TransactionAmount)` and `gross_volume = SUM(ABS(TransactionAmount))`. Ranking transaction type by volume must use `gross_volume`. Ranking individual transactions by size uses `ABS(TransactionAmount)`.
