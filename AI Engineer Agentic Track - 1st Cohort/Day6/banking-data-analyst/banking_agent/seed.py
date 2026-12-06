"""Create a disposable BankDemo SQLite database with synthetic sample data."""
from pathlib import Path
import sqlite3, random
from datetime import date, timedelta

DB = Path(__file__).resolve().parent.parent / "data" / "bankdemo.db"

def seed():
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists(): DB.unlink()
    db = sqlite3.connect(DB)
    db.executescript('''
    PRAGMA foreign_keys=ON;
    CREATE TABLE Customers(CustomerID INTEGER PRIMARY KEY, CustomerName TEXT NOT NULL, District TEXT, RegistrationDate TEXT NOT NULL);
    CREATE TABLE Branches(BranchID INTEGER PRIMARY KEY, BranchName TEXT NOT NULL, City TEXT NOT NULL);
    CREATE TABLE AccountTypes(AccountTypeID INTEGER PRIMARY KEY, AccountType TEXT NOT NULL);
    CREATE TABLE Accounts(AccountNumber TEXT PRIMARY KEY, CustomerID INTEGER NOT NULL REFERENCES Customers, AccountTypeID INTEGER NOT NULL REFERENCES AccountTypes, BranchID INTEGER NOT NULL REFERENCES Branches, AccOpeningDate TEXT NOT NULL, AccStatus TEXT NOT NULL CHECK(AccStatus IN ('Active','Dormant','Closed')), CurrentBalance REAL NOT NULL DEFAULT 0);
    CREATE TABLE Transactions(TransactionID INTEGER PRIMARY KEY, AccountNumber TEXT NOT NULL REFERENCES Accounts, TransactionDate TEXT NOT NULL, TransactionType TEXT NOT NULL, TransactionAmount REAL NOT NULL, Narration TEXT);
    CREATE INDEX ix_accounts_customer ON Accounts(CustomerID);
    CREATE INDEX ix_accounts_opening ON Accounts(AccOpeningDate);
    CREATE INDEX ix_transactions_account_date ON Transactions(AccountNumber, TransactionDate DESC);
    ''')
    customers=[(1,'Nasrin Akter','Dhaka','2021-04-12'),(2,'Nasrin Akter','Chattogram','2022-08-03'),(3,'Rahim Uddin','Dhaka','2020-01-15'),(4,'Fatema Begum','Gazipur','2023-05-22'),(5,'Sakib Hasan','Dhaka','2019-11-09'),(6,'Nusrat Jahan','Sylhet','2024-02-10'),(7,'Tanvir Ahmed','Dhaka','2025-06-18'),(8,'Mina Khatun','Khulna','2022-03-01')]
    branches=[(1,'Gulshan Branch','Dhaka'),(2,'Motijheel Branch','Dhaka'),(3,'Agrabad Branch','Chattogram'),(4,'Sylhet Branch','Sylhet')]
    types=[(1,'Savings'),(2,'Current'),(3,'Fixed Deposit'),(4,'Student')]
    db.executemany('INSERT INTO Customers VALUES(?,?,?,?)',customers); db.executemany('INSERT INTO Branches VALUES(?,?,?)',branches); db.executemany('INSERT INTO AccountTypes VALUES(?,?)',types)
    today=date.today()
    accounts=[]
    specs=[(1,1,1,0,'Active',125000),(1,2,1,4,'Active',85000),(2,1,2,10,'Active',310000),(3,2,2,45,'Active',450000),(3,1,1,5,'Dormant',20000),(4,1,3,20,'Active',700000),(5,3,1,70,'Active',150000),(5,2,2,2,'Active',90000),(6,4,4,15,'Active',12000),(7,1,1,12,'Closed',0),(8,3,3,1,'Active',225000),(8,1,4,100,'Active',65000),(2,2,3,3,'Active',175000)]
    for i,(cid,tid,bid,ago,status,balance) in enumerate(specs,1):
        accounts.append((f'010100001{i:04d}',cid,tid,bid,(today-timedelta(days=ago)).isoformat(),status,balance))
    db.executemany('INSERT INTO Accounts VALUES(?,?,?,?,?,?,?)',accounts)
    random.seed(42); tx=[]; tid=1
    for acc in accounts:
        acct=acc[0]
        for j in range(12):
            days=random.randint(0,110); amount=round(random.uniform(500,25000),2)
            typ=random.choice(['Deposit','Withdrawal','Transfer'])
            signed=amount if typ=='Deposit' else -amount
            tx.append((tid,acct,(today-timedelta(days=days)).isoformat(),typ,signed,random.choice(['Cash deposit','ATM withdrawal','Online transfer','Salary credit','Utility payment']))); tid+=1
    db.executemany('INSERT INTO Transactions VALUES(?,?,?,?,?,?)',tx)
    db.commit(); db.close()
    print(f'Created {DB} with {len(customers)} customers, {len(accounts)} accounts, {len(tx)} transactions.')
if __name__=='__main__': seed()
