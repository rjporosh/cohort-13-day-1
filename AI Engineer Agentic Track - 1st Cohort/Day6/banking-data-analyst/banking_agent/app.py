import streamlit as st
from banking_agent.agent import BankingAgent
from banking_agent.seed import DB

st.set_page_config(page_title='BankMind | Banking Analyst',page_icon='🏦',layout='wide')
st.title('🏦 BankMind — Banking Data Analyst')
st.caption('A single ReAct agent · predefined read-only database tools · transparent execution')
with st.sidebar:
    st.subheader('Connection')
    st.write('Database:',str(DB))
    st.write('Model:',__import__('os').getenv('LLM_MODEL','gpt-4o-mini'))
    st.info('Set OPENAI_API_KEY, or configure OPENAI_BASE_URL for an OpenAI-compatible local server such as Ollama.')
    if st.button('Clear conversation'):
        st.session_state.messages=[]; st.session_state.events=[]; st.rerun()
if 'messages' not in st.session_state: st.session_state.messages=[]
if 'events' not in st.session_state: st.session_state.events=[]
for m in st.session_state.messages:
    with st.chat_message(m['role']): st.markdown(m['content'])
question=st.chat_input('Ask a banking question…')
if question:
    st.session_state.messages.append({'role':'user','content':question})
    with st.chat_message('user'): st.markdown(question)
    with st.chat_message('assistant'):
        status=st.status('Agent is analyzing your request…',expanded=True)
        events=[]
        agent=BankingAgent(event_callback=events.append)
        answer=agent.ask(question,history=[{'role':m['role'],'content':m['content']} for m in st.session_state.messages[:-1]])
        for e in events:
            kind=e['kind'];
            if kind=='tool_start': status.write(f"**Round {e['round']} · {e['tool']}** `{e['arguments']}`")
            elif kind=='tool_result': status.write(f"Returned {e['result'].get('count')} record(s) from `{e['tool']}`")
            elif kind in ('tool_error','error','round_limit'): status.warning(str(e))
            elif kind=='agent_thinking': status.write(f"Agent reasoning/tool selection — round {e['round']}")
        status.update(label='Execution complete',state='complete',expanded=False)
        st.markdown(answer)
    st.session_state.messages.append({'role':'assistant','content':answer})
    st.session_state.events.extend(events)
with st.expander('Execution history',expanded=False):
    for e in st.session_state.events[-100:]:
        st.json(e)
