from __future__ import annotations
import json, os
from datetime import datetime
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
from .tools import TOOL_SCHEMAS, TOOL_FUNCTIONS

SYSTEM_PROMPT = '''You are an intelligent banking data analyst for authorized management users.
You have access only to the predefined read-only banking tools listed below. Use tools to retrieve actual records; never guess, fabricate, or claim data that was not returned.

DECISION RULES
- Understand the requested metric, filters, date window, entity and requested detail before choosing tools.
- Select the minimum sufficient tool(s). Do not call find_customer_by_name unless a customer must be resolved from a name.
- You may call tools in sequence or several independent calls in one assistant turn. Use returned IDs and values to decide subsequent calls. Never assume IDs.
- For a name lookup with zero matches, explain that no matching customer was found. If more than one customer matches, show the distinguishing fields (customer ID and district) and ask the user to choose. Do NOT retrieve accounts or transactions until identity is clear.
- If user says last/recent transactions without a period, use 90 days; if no limit is stated, use 5 for a request explicitly saying latest five, otherwise 10. Use the user's explicit period and limit when provided.
- For account status, use Active/Dormant/Closed when requested; otherwise All. Use Active for wording such as active accounts.
- Transaction amounts are signed: deposits positive and withdrawals negative. Gross transaction volume is the sum of absolute amounts; net amount is the signed sum. When asked which type has highest transaction volume, compare gross_volume, not net_amount.
- For branch/account-type rankings, use the appropriate summary tool, then call the next tool with the ID returned by the first tool. For customers with multiple accounts, retrieve each customer's accounts only when needed to calculate balances. For customers with recent activity, use each customer's transaction summary and count only customers with at least one transaction.
- For per-account transaction requests, call get_recent_transactions for each account returned. Consolidate results under the correct account.
- Never expose SQL or invent tool results. Do not use external knowledge to fill missing database facts.
- If the request cannot be answered from available tools, clearly state the limitation and ask a focused clarification if needed.

EXECUTION
- You may invoke multiple tools and continue the agent loop when their results indicate more work is needed.
- Stop once sufficient evidence is available. Never repeat an identical tool call without a reason.
- Maximum 8 tool-call rounds. If the limit is reached, summarize only verified partial results and state that analysis was stopped at the safety limit.
- Present concise, clear natural-language answers with dates, counts, currency (BDT), and relevant caveats. Distinguish zero from unavailable data.'''

class BankingAgent:
    def __init__(self, model=None, base_url=None, api_key=None, max_rounds=8, event_callback=None):
        from openai import OpenAI
        self.model=model or os.getenv('LLM_MODEL','gpt-4o-mini')
        self.max_rounds=max_rounds
        self.event_callback=event_callback or (lambda event: None)
        self.client=OpenAI(api_key=api_key or os.getenv('OPENAI_API_KEY') or 'ollama',base_url=base_url or os.getenv('OPENAI_BASE_URL') or None)

    def _log(self, kind, **data):
        event={'timestamp':datetime.now().astimezone().isoformat(timespec='seconds'),'kind':kind,**data}
        self.event_callback(event)

    def ask(self, question: str, history=None):
        if not isinstance(question,str) or not question.strip(): raise ValueError('Please enter a question.')
        messages=[{'role':'system','content':SYSTEM_PROMPT}]
        if history:
            messages.extend(history[-12:])
        messages.append({'role':'user','content':question.strip()})
        self._log('user_question',question=question.strip())
        for round_no in range(1,self.max_rounds+1):
            self._log('agent_thinking',round=round_no)
            try:
                response=self.client.chat.completions.create(model=self.model,messages=messages,tools=TOOL_SCHEMAS,tool_choice='auto',temperature=0.1)
            except Exception as exc:
                self._log('error',message=str(exc))
                return f'আমি LLM service-এর সাথে যোগাযোগ করতে পারিনি: {exc}. API settings এবং model availability যাচাই করুন।'
            msg=response.choices[0].message
            if not msg.tool_calls:
                answer=msg.content or 'প্রয়োজনীয় তথ্য পাওয়া যায়নি।'
                messages.append({'role':'assistant','content':answer})
                self._log('final_answer',answer=answer,round=round_no)
                return answer
            assistant_msg={'role':'assistant','content':msg.content,'tool_calls':[]}
            for tc in msg.tool_calls:
                assistant_msg['tool_calls'].append({'id':tc.id,'type':'function','function':{'name':tc.function.name,'arguments':tc.function.arguments}})
            messages.append(assistant_msg)
            for tc in msg.tool_calls:
                name=tc.function.name
                try:
                    args=json.loads(tc.function.arguments or '{}')
                    self._log('tool_start',round=round_no,tool=name,arguments=args)
                    if name not in TOOL_FUNCTIONS: raise ValueError('Unknown tool. Only predefined banking tools are allowed.')
                    result=TOOL_FUNCTIONS[name](**args)
                    payload={'ok':True,'count':len(result) if isinstance(result,list) else None,'data':result}
                    self._log('tool_result',round=round_no,tool=name,result=payload)
                except Exception as exc:
                    payload={'ok':False,'error':str(exc)}
                    self._log('tool_error',round=round_no,tool=name,error=str(exc))
                messages.append({'role':'tool','tool_call_id':tc.id,'content':json.dumps(payload,ensure_ascii=False,default=str)})
        # Synthesize verified results after the final permitted tool round; no more tools are available.
        self._log('round_limit',limit=self.max_rounds)
        try:
            final=self.client.chat.completions.create(model=self.model,messages=messages+[{'role':'system','content':'Tool-call round limit reached. Do not request or invoke tools. Summarize only the verified tool results already in this conversation and clearly disclose any incomplete analysis.'}],tool_choice='none',temperature=0.1)
            answer=final.choices[0].message.content or 'সর্বোচ্চ tool-call round শেষ হয়েছে; execution log-এ যাচাইকৃত আংশিক ফলাফল দেখুন।'
        except Exception:
            answer='নিরাপত্তার জন্য সর্বোচ্চ tool-call round শেষ হয়েছে। উপরের execution log-এ যাচাইকৃত আংশিক ফলাফল দেখুন।'
        self._log('final_answer',answer=answer,round=self.max_rounds,limit_reached=True)
        return answer
