import unittest, json
from types import SimpleNamespace as NS
from banking_agent.agent import BankingAgent

def tool_message(name, args, call_id='call_1'):
    return NS(tool_calls=[NS(id=call_id,function=NS(name=name,arguments=json.dumps(args)))],content=None)
def final_message(text): return NS(tool_calls=None,content=text)
def response(message): return NS(choices=[NS(message=message)])

class FakeCompletions:
    def __init__(self, sequence): self.sequence=list(sequence); self.calls=0
    def create(self, **kwargs):
        self.calls+=1
        return response(self.sequence.pop(0))
class AgentLoopTests(unittest.TestCase):
    def build_agent(self, sequence, events):
        a=BankingAgent.__new__(BankingAgent); a.model='mock'; a.max_rounds=8; a.event_callback=events.append
        a.client=NS(chat=NS(completions=FakeCompletions(sequence)))
        return a
    def test_tool_call_then_final_answer(self):
        events=[]; a=self.build_agent([tool_message('get_bank_overview',{}),final_message('There are 8 customers.')],events)
        answer=a.ask('How many customers?')
        self.assertIn('8 customers',answer)
        self.assertTrue(any(e['kind']=='tool_result' and e['tool']=='get_bank_overview' for e in events))
        self.assertTrue(any(e['kind']=='final_answer' for e in events))
    def test_sequential_tool_calls_use_agent_loop(self):
        events=[]
        seq=[tool_message('find_customer_by_name',{'name':'Nasrin Akter'},'c1'),tool_message('get_customer_accounts',{'customer_id':1},'c2'),final_message('Customer has two accounts.')]
        a=self.build_agent(seq,events); answer=a.ask('Show accounts for Nasrin Akter in Gulshan district customer 1')
        self.assertIn('two accounts',answer)
        names=[e['tool'] for e in events if e['kind']=='tool_start']
        self.assertEqual(names,['find_customer_by_name','get_customer_accounts'])
    def test_round_cap_and_no_tool_synthesis(self):
        events=[]; seq=[tool_message('get_bank_overview',{},f'c{i}') for i in range(8)]+[final_message('Partial verified summary.')]
        a=self.build_agent(seq,events); answer=a.ask('Give me the overview')
        self.assertIn('Partial verified summary',answer)
        self.assertTrue(any(e['kind']=='round_limit' for e in events))

if __name__=='__main__': unittest.main()
