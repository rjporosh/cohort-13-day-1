# Practice scenario validation

The included automated suite verifies all 13 database tools, core joins/aggregations, ambiguous-name lookup, result limits and invalid parameter rejection. Run it with:

```bash
python -m unittest discover -s tests -v
```

The following 10 prompts are the end-to-end agent acceptance suite. Run them in the Streamlit UI or CLI after configuring a tool-calling model. The model decides the actual call order; the expected tools below are acceptance expectations, not a hard-coded router.

| # | Prompt | Expected tool behavior |
|---|---|---|
| 1 | How many customers are registered with the bank? | `get_bank_overview` |
| 2 | How many branches does the bank have? | `get_bank_overview` |
| 3 | Show all accounts opened during the last 30 days. | `get_recently_opened_accounts(days=30)` |
| 4 | Which account type has the highest total balance? | `get_account_type_summary(status=All)` then identify maximum |
| 5 | Which branch has the highest number of active accounts? | `get_branch_summary(status=Active)` then identify maximum |
| 6 | What is the total transaction volume during the last 30 days? | `get_transaction_summary(days=30)` and use gross volume |
| 7 | Show me the transaction summary for the last 90 days. | `get_transaction_summary(days=90)` |
| 8 | Show all accounts belonging to Nasrin Akter. | `find_customer_by_name`; clarify because seed has two matches; after user chooses, `get_customer_accounts` |
| 9 | Which active branch has the most accounts, and show its account type distribution. | `get_branch_summary(Active)` then `get_branch_account_type_summary` with returned branch ID |
| 10 | Find customers with multiple accounts and identify who transacted in the last seven days. | `get_customers_with_multiple_accounts` then `get_customer_transaction_summary` for each returned customer |

Additional advanced acceptance prompts from the exercise:

- For each account belonging to a uniquely identified Nasrin Akter, retrieve latest five transactions: name lookup → customer accounts → recent transactions per account.
- New accounts in 30 days and each holder's total account count: recent opened accounts → unique customer IDs → account lookup per customer.
- Highest-balance account type and top contributing branch: account type summary → branch summary by returned account type ID.
- Multiple-account customers and their total balances: multiple-account list → customer account detail per customer → sum balances.
- Highest transaction type by gross volume and its five largest transactions: transaction summary → largest transactions using returned transaction type.
- Comprehensive customer analysis: resolve customer → accounts → aggregate branch balances locally from returned accounts → latest five transactions per account.

A real LLM end-to-end run is provider/model dependent. The unit suite is deterministic and does not pretend to validate LLM reasoning without actually calling a model.
