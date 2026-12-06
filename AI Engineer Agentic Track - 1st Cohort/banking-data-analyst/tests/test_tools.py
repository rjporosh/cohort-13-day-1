import unittest
from banking_agent.seed import seed
from banking_agent import tools

class BankingToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): seed()
    def test_overview(self):
        r=tools.get_bank_overview(); self.assertEqual(r['total_customers'],8); self.assertEqual(r['total_accounts'],13)
    def test_customer_ambiguous(self):
        self.assertEqual(len(tools.find_customer_by_name('Nasrin Akter')),2)
    def test_customer_accounts(self):
        self.assertEqual(len(tools.get_customer_accounts(1)),2)
    def test_account_summary(self):
        r=tools.get_account_type_summary('All'); self.assertTrue(r); self.assertIn('total_balance',r[0])
    def test_branch_summary_active(self):
        r=tools.get_branch_summary('Active'); self.assertTrue(r); self.assertGreaterEqual(r[0]['account_count'],1)
    def test_branch_account_type(self):
        r=tools.get_branch_account_type_summary(1,'Active'); self.assertEqual(len(r),4)
    def test_customer_txn_summary(self):
        r=tools.get_customer_transaction_summary(1,30); self.assertIsInstance(r,list)
    def test_recent_txn_limit(self):
        r=tools.get_recent_transactions('0101000010001',90,5); self.assertLessEqual(len(r),5)
    def test_transaction_volume_absolute(self):
        r=tools.get_transaction_summary(30); self.assertTrue(all(x['gross_volume']>=0 for x in r))
    def test_multi_account_customers(self):
        r=tools.get_customers_with_multiple_accounts(2); self.assertTrue(all(x['account_count']>=2 for x in r))
    def test_branch_by_type(self):
        r=tools.get_branch_summary_by_account_type(1); self.assertEqual(len(r),4)
    def test_largest_txns(self):
        r=tools.get_largest_transactions(30,'Deposit',5); self.assertLessEqual(len(r),5)
    def test_invalid_status(self):
        with self.assertRaises(ValueError): tools.get_branch_summary('Bogus')
    def test_invalid_days(self):
        with self.assertRaises(ValueError): tools.get_transaction_summary(-1)

if __name__=='__main__': unittest.main()
