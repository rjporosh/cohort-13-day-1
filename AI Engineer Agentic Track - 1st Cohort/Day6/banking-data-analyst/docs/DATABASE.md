# Database setup and BankDemo integration

## Included development database

The original BankDemo SQL setup script was not present in the request attachments. The repository therefore creates its own SQLite version of the five logical tables:

- `Customers(CustomerID, CustomerName, District, RegistrationDate)`
- `Accounts(AccountNumber, CustomerID, AccountTypeID, BranchID, AccOpeningDate, AccStatus, CurrentBalance)`
- `AccountTypes(AccountTypeID, AccountType)`
- `Branches(BranchID, BranchName, City)`
- `Transactions(TransactionID, AccountNumber, TransactionDate, TransactionType, TransactionAmount, Narration)`

Create or recreate the sample database with `python -m banking_agent.seed`. The seed uses generated names/records and current-relative dates. It intentionally contains two Nasrin Akter rows in different districts to test ambiguity handling.

## Connecting the supplied BankDemo database

The actual script/schema is needed to map the real column names, data types, date semantics and database engine. Once it is supplied:

1. Confirm the engine (SQL Server, MySQL, PostgreSQL, etc.) and exact table/column names.
2. Update only the trusted database adapter and fixed query implementations in `banking_agent/database.py` and `banking_agent/tools.py` to the actual schema/dialect.
3. Preserve the public tool names, parameter validation, result keys and tool schemas so the agent prompt and UI remain unchanged.
4. Configure a dedicated SELECT-only database login. Do not use an owner/admin credential.
5. Verify date-window boundaries, status values, currency precision and transaction sign conventions against the original script.
6. Run the full unit and scenario test suite against a non-production copy.

Do not point this sample SQLite application at a live banking database without authentication, authorization, audit logging, PII controls, operational review and security testing. `BANK_DB_PATH` selects the SQLite file only; it is not a generic connection string.
