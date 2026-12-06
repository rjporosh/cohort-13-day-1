from .agent import BankingAgent

def main():
    print('\n🏦 BankMind — Single-Agent Banking Data Analyst')
    print('Type your question. Type /exit to quit.\n')
    agent=BankingAgent(event_callback=lambda e: print(f"[{e['kind']}] "+str({k:v for k,v in e.items() if k not in ('kind','timestamp')})))
    while True:
        try: q=input('\nYou> ').strip()
        except (EOFError,KeyboardInterrupt): break
        if q.lower() in {'/exit','exit','quit'}: break
        if q:
            print('\nBankMind> '+agent.ask(q))
if __name__=='__main__': main()
