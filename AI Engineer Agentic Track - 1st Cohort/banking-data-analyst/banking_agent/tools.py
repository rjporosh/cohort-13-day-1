"""Predefined banking data tools. No arbitrary SQL interface is exposed to the model."""
from __future__ import annotations
from datetime import date
from .database import rows

VALID_STATUSES={'Active','Dormant','Closed','All'}
def _days(value, default=None):
    if value is None: value=default
    if isinstance(value,bool) or not isinstance(value,int) or not 1 <= value <= 3650: raise ValueError('days must be an integer between 1 and 3650')
    return value
def _status(value='All'):
    value=value or 'All'
    normalized={s.lower():s for s in VALID_STATUSES}.get(str(value).lower())
    if not normalized: raise ValueError("status must be Active, Dormant, Closed, or All")
    return normalized
def _limit(value, default=10):
    value=default if value is None else value
    if isinstance(value,bool) or not isinstance(value,int) or not 1 <= value <= 100: raise ValueError('limit must be an integer between 1 and 100')
    return value
def _status_clause(status, col='a.AccStatus'):
    return ('',()) if status=='All' else (f' AND {col}=?',(status,))

def get_bank_overview():
    r=rows('''SELECT (SELECT COUNT(*) FROM Customers) total_customers,(SELECT COUNT(*) FROM Branches) total_branches,(SELECT COUNT(*) FROM Accounts) total_accounts,(SELECT COUNT(*) FROM AccountTypes) total_account_types''')
    return r[0]

def find_customer_by_name(name: str):
    if not isinstance(name,str) or not name.strip() or len(name)>120: raise ValueError('name must be a non-empty string up to 120 characters')
    return rows('''SELECT CustomerID AS customer_id, CustomerName AS customer_name, District AS district, RegistrationDate AS registration_date FROM Customers WHERE CustomerName LIKE ? COLLATE NOCASE ORDER BY CustomerName, District''',(f'%{name.strip()}%',))

def get_customer_accounts(customer_id: int):
    if isinstance(customer_id,bool) or not isinstance(customer_id,int) or customer_id<1: raise ValueError('customer_id must be a positive integer')
    return rows('''SELECT a.AccountNumber AS account_number, at.AccountType AS account_type, b.BranchName AS branch_name, a.AccOpeningDate AS opening_date, a.AccStatus AS account_status, a.CurrentBalance AS current_balance FROM Accounts a JOIN AccountTypes at ON at.AccountTypeID=a.AccountTypeID JOIN Branches b ON b.BranchID=a.BranchID WHERE a.CustomerID=? ORDER BY a.AccOpeningDate DESC''',(customer_id,))

def get_recently_opened_accounts(days: int, status: str='All'):
    days=_days(days); status=_status(status); clause,params=_status_clause(status)
    return rows('''SELECT a.AccountNumber AS account_number,c.CustomerID AS customer_id,c.CustomerName AS customer_name,b.BranchName AS branch_name,at.AccountType AS account_type,a.AccOpeningDate AS opening_date,a.AccStatus AS account_status,a.CurrentBalance AS current_balance FROM Accounts a JOIN Customers c ON c.CustomerID=a.CustomerID JOIN Branches b ON b.BranchID=a.BranchID JOIN AccountTypes at ON at.AccountTypeID=a.AccountTypeID WHERE date(a.AccOpeningDate)>=date('now', ?)'''+clause+''' ORDER BY a.AccOpeningDate DESC''',(f'-{days} days',)+params)

def get_account_type_summary(status: str='All'):
    status=_status(status); clause,params=_status_clause(status)
    return rows('''SELECT at.AccountTypeID AS account_type_id,at.AccountType AS account_type,COUNT(a.AccountNumber) AS account_count,COALESCE(SUM(a.CurrentBalance),0) AS total_balance,COALESCE(AVG(a.CurrentBalance),0) AS average_balance FROM AccountTypes at LEFT JOIN Accounts a ON a.AccountTypeID=at.AccountTypeID'''+(f' AND a.AccStatus=?' if status!='All' else '')+''' GROUP BY at.AccountTypeID,at.AccountType ORDER BY total_balance DESC''',params)

def get_branch_summary(status: str='All'):
    status=_status(status)
    return rows('''SELECT b.BranchID AS branch_id,b.BranchName AS branch_name,b.City AS city,COUNT(a.AccountNumber) AS account_count,COALESCE(SUM(a.CurrentBalance),0) AS total_balance FROM Branches b LEFT JOIN Accounts a ON a.BranchID=b.BranchID'''+( ' AND a.AccStatus=?' if status!='All' else '')+''' GROUP BY b.BranchID,b.BranchName,b.City ORDER BY account_count DESC,total_balance DESC''', (status,) if status!='All' else ())

def get_branch_account_type_summary(branch_id: int, status: str='All'):
    if isinstance(branch_id,bool) or not isinstance(branch_id,int) or branch_id<1: raise ValueError('branch_id must be a positive integer')
    status=_status(status)
    return rows('''SELECT at.AccountTypeID AS account_type_id,at.AccountType AS account_type,COUNT(a.AccountNumber) AS account_count,COALESCE(SUM(a.CurrentBalance),0) AS total_balance,COALESCE(AVG(a.CurrentBalance),0) AS average_balance FROM AccountTypes at LEFT JOIN Accounts a ON a.AccountTypeID=at.AccountTypeID AND a.BranchID=?'''+(' AND a.AccStatus=?' if status!='All' else '')+''' GROUP BY at.AccountTypeID,at.AccountType ORDER BY total_balance DESC''',(branch_id,status) if status!='All' else (branch_id,))

def get_customer_transaction_summary(customer_id: int, days: int):
    if isinstance(customer_id,bool) or not isinstance(customer_id,int) or customer_id<1: raise ValueError('customer_id must be a positive integer')
    days=_days(days)
    return rows('''SELECT t.TransactionType AS transaction_type,COUNT(*) AS transaction_count,SUM(t.TransactionAmount) AS net_amount,SUM(ABS(t.TransactionAmount)) AS gross_volume FROM Transactions t JOIN Accounts a ON a.AccountNumber=t.AccountNumber WHERE a.CustomerID=? AND date(t.TransactionDate)>=date('now', ?) GROUP BY t.TransactionType ORDER BY gross_volume DESC''',(customer_id,f'-{days} days'))

def get_recent_transactions(account_no: str, days: int, limit: int=10):
    if not isinstance(account_no,str) or not account_no.strip() or len(account_no)>40: raise ValueError('account_no must be a non-empty string up to 40 characters')
    days=_days(days); limit=_limit(limit)
    return rows('''SELECT TransactionDate AS transaction_date,TransactionType AS transaction_type,TransactionAmount AS transaction_amount,Narration AS narration FROM Transactions WHERE AccountNumber=? AND date(TransactionDate)>=date('now', ?) ORDER BY TransactionDate DESC,TransactionID DESC LIMIT ?''',(account_no.strip(),f'-{days} days',limit))

def get_transaction_summary(days: int):
    days=_days(days)
    return rows('''SELECT TransactionType AS transaction_type,COUNT(*) AS transaction_count,SUM(TransactionAmount) AS net_amount,SUM(ABS(TransactionAmount)) AS gross_volume FROM Transactions WHERE date(TransactionDate)>=date('now', ?) GROUP BY TransactionType ORDER BY gross_volume DESC''',(f'-{days} days',))

def get_branch_summary_by_account_type(account_type_id: int):
    if isinstance(account_type_id,bool) or not isinstance(account_type_id,int) or account_type_id<1: raise ValueError('account_type_id must be a positive integer')
    return rows('''SELECT b.BranchID AS branch_id,b.BranchName AS branch_name,b.City AS city,COUNT(a.AccountNumber) AS account_count,COALESCE(SUM(a.CurrentBalance),0) AS total_balance FROM Branches b LEFT JOIN Accounts a ON a.BranchID=b.BranchID AND a.AccountTypeID=? GROUP BY b.BranchID,b.BranchName,b.City ORDER BY total_balance DESC''',(account_type_id,))

def get_customers_with_multiple_accounts(min_accounts: int=2):
    if isinstance(min_accounts,bool) or not isinstance(min_accounts,int) or not 2<=min_accounts<=100: raise ValueError('min_accounts must be an integer between 2 and 100')
    return rows('''SELECT c.CustomerID AS customer_id,c.CustomerName AS customer_name,c.District AS district,COUNT(a.AccountNumber) AS account_count FROM Customers c JOIN Accounts a ON a.CustomerID=c.CustomerID GROUP BY c.CustomerID,c.CustomerName,c.District HAVING COUNT(a.AccountNumber)>=? ORDER BY account_count DESC,c.CustomerName''',(min_accounts,))

def get_largest_transactions(days: int, txn_type: str, limit: int=5):
    days=_days(days); limit=_limit(limit)
    if not isinstance(txn_type,str) or not txn_type.strip() or len(txn_type)>60: raise ValueError('txn_type must be a non-empty string up to 60 characters')
    return rows('''SELECT t.TransactionDate AS transaction_date,t.TransactionType AS transaction_type,t.TransactionAmount AS transaction_amount,ABS(t.TransactionAmount) AS transaction_volume,t.Narration AS narration,t.AccountNumber AS account_number,c.CustomerName AS customer_name FROM Transactions t JOIN Accounts a ON a.AccountNumber=t.AccountNumber JOIN Customers c ON c.CustomerID=a.CustomerID WHERE date(t.TransactionDate)>=date('now', ?) AND t.TransactionType=? COLLATE NOCASE ORDER BY ABS(t.TransactionAmount) DESC,t.TransactionDate DESC LIMIT ?''',(f'-{days} days',txn_type.strip(),limit))

# The model receives only these explicitly declared operations.
TOOL_FUNCTIONS={f.__name__:f for f in [get_bank_overview,find_customer_by_name,get_customer_accounts,get_recently_opened_accounts,get_account_type_summary,get_branch_summary,get_branch_account_type_summary,get_customer_transaction_summary,get_recent_transactions,get_transaction_summary,get_branch_summary_by_account_type,get_customers_with_multiple_accounts,get_largest_transactions]}
PARAMS={
'get_bank_overview':{},'find_customer_by_name':{'name':{'type':'string','description':'Full or partial customer name'}},'get_customer_accounts':{'customer_id':{'type':'integer'}},
'get_recently_opened_accounts':{'days':{'type':'integer'},'status':{'type':'string','enum':['Active','Dormant','Closed','All']}},
'get_account_type_summary':{'status':{'type':'string','enum':['Active','Dormant','Closed','All']}},'get_branch_summary':{'status':{'type':'string','enum':['Active','Dormant','Closed','All']}},
'get_branch_account_type_summary':{'branch_id':{'type':'integer'},'status':{'type':'string','enum':['Active','Dormant','Closed','All']}},'get_customer_transaction_summary':{'customer_id':{'type':'integer'},'days':{'type':'integer'}},
'get_recent_transactions':{'account_no':{'type':'string'},'days':{'type':'integer'},'limit':{'type':'integer'}},'get_transaction_summary':{'days':{'type':'integer'}},
'get_branch_summary_by_account_type':{'account_type_id':{'type':'integer'}},'get_customers_with_multiple_accounts':{'min_accounts':{'type':'integer'}},'get_largest_transactions':{'days':{'type':'integer'},'txn_type':{'type':'string'},'limit':{'type':'integer'}}}
REQUIRED={'get_bank_overview':[],'find_customer_by_name':['name'],'get_customer_accounts':['customer_id'],'get_recently_opened_accounts':['days'],'get_account_type_summary':[],'get_branch_summary':[],'get_branch_account_type_summary':['branch_id'],'get_customer_transaction_summary':['customer_id','days'],'get_recent_transactions':['account_no','days'],'get_transaction_summary':['days'],'get_branch_summary_by_account_type':['account_type_id'],'get_customers_with_multiple_accounts':[],'get_largest_transactions':['days','txn_type']}
TOOL_DESCRIPTIONS={
'get_bank_overview':'Count total customers, branches, accounts and account types.',
'find_customer_by_name':'Find customer records by full or partial name. Returns customer ID, name, district and registration date; may return multiple matches.',
'get_customer_accounts':'List every account for a customer ID, including account number, type, branch, opening date, status and current balance.',
'get_recently_opened_accounts':'List accounts opened within the last N days, optionally filtered by status. Includes customer and account details.',
'get_account_type_summary':'Aggregate account count, total balance and average balance by account type, optionally filtered by status.',
'get_branch_summary':'Aggregate account count and total balance by branch, optionally filtered by status.',
'get_branch_account_type_summary':'Aggregate account count and balances by account type within one branch ID, optionally filtered by status.',
'get_customer_transaction_summary':'Summarize a customer transactions in the last N days by type, with count, signed net amount and absolute gross volume.',
'get_recent_transactions':'Return recent transaction date, type, signed amount and narration for one account within a date window, up to a limit.',
'get_transaction_summary':'Summarize bank-wide transactions in the last N days by type, including count, signed net amount and absolute gross volume.',
'get_branch_summary_by_account_type':'Group total account balance by branch for one account type ID.',
'get_customers_with_multiple_accounts':'Find customers with at least the requested number of accounts; returns customer IDs, names, districts and account counts.',
'get_largest_transactions':'Find the largest transactions of a given type in a date window, ranked by absolute transaction amount; includes account and customer details.'}
TOOL_SCHEMAS=[{'type':'function','function':{'name':name,'description':TOOL_DESCRIPTIONS[name],'parameters':{'type':'object','properties':props,'required':REQUIRED[name],'additionalProperties':False}}} for name,props in PARAMS.items()]
