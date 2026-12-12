import psycopg
import streamlit as st
import streamlit.components.v1 as components
import requests, uuid, html
from datetime import datetime
from pathlib import Path
st.set_page_config(page_title='AI Customer Assistant',layout='wide',initial_sidebar_state='collapsed')
CSS='''<style>
.stApp{background:#f7f9fd;color:#111b38} header[data-testid="stHeader"]{display:none} .block-container{max-width:1450px;padding:1rem 1.5rem!important} [data-testid="stSidebar"]{display:none} .hero{background:linear-gradient(110deg,#123f87,#09265d);color:white;padding:22px 28px;border-radius:17px 17px 8px 8px;display:flex;align-items:center;gap:22px;margin-bottom:14px}.hero h1{font-size:clamp(18px,2vw,30px);color:white;margin:0;padding:0}.hero p{margin:6px 0 0;color:#e5edff;font-size:18px}.hero .cart{font-size:42px;background:#ffffff20;border-radius:12px;padding:8px 16px}.bags{margin-left:auto;font-size:42px} [data-testid="stVerticalBlockBorderWrapper"]{border:1px solid #d6e1f7!important;border-radius:16px!important;background:#f0f4fc;padding:8px!important} 
[data-testid="stButton"] button,
[data-testid="stDownloadButton"] button {
    width: 100%;
    min-height: 42px;
    border: 1px solid #b9cbee;
    border-radius: 9px;
    background: #ffffff;
    color: #14264a;
    font-weight: 600;
}
[data-testid="stButton"] button:hover:not(:disabled),
[data-testid="stDownloadButton"] button:hover:not(:disabled) {
    background: #e1eaff;
    color: #12458d;
    border-color: #779bd9;
}
.stTextInput input{background:white;color:#14264a}.stTextInput label{color:#14264a}.chathead{display:flex;align-items:center;gap:12px;padding:12px;border-bottom:1px solid #d5e0f6;font-size:20px;font-weight:700}.online{font-size:13px;color:#167c36}.tag{margin-left:auto;background:#dfe7fc;color:#17448b;padding:8px;border-radius:10px;font-size:12px}.chatbody{height:clamp(300px,49vh,570px);overflow-y:auto;background:#fcfdff;padding:18px 14px;border-radius:10px}.msg{display:flex;gap:10px;align-items:flex-start;margin-bottom:18px}.msg.user{flex-direction:row-reverse}.avatar{flex:none;width:42px;height:42px;border-radius:50%;background:#e1ebff;display:grid;place-items:center;font-size:24px}.bubble{background:linear-gradient(130deg,#edf1fc,#e3e9f8);border-radius:15px;padding:13px 17px;white-space:pre-wrap;overflow-wrap:anywhere;color:#101b35;font-size:16px}.user .bubble{background:linear-gradient(120deg,#1451a4,#0a347c);color:white}.msgcontent{max-width:76%}.stamp{font-size:12px;color:#586b8c;margin:5px 8px}.user .stamp{text-align:right}.agent{color:#244b93;font-size:12px}.stForm{border:0!important;padding:0!important} [data-testid="stFormSubmitButton"] button{background:#10448e;color:white;border-radius:10px;width:100%;min-height:42px} .sideheading{font-size:21px;font-weight:750;color:#122344;margin:6px 0}.sep{border-top:1px solid #d1dcf2;margin:10px 0} .stCaption{color:#536582}

[data-testid="stFormSubmitButton"] button:not(:disabled) {
    background-color: #10448e !important;
    border-color: #10448e !important;
    color: #ffffff !important;
}
[data-testid="stFormSubmitButton"] button:not(:disabled):is(:hover, :focus-visible, :active) {
    background-color: #09265d !important;
    border-color: #09265d !important;
    color: #ffffff !important;
}
[data-testid="stFormSubmitButton"] button:focus-visible {
    outline: 2px solid #3974c2;
    outline-offset: 2px;
}
</style>'''
st.markdown(CSS,unsafe_allow_html=True)
st.markdown('<div class="hero"><div class="cart">🛒</div><div><h1>Enhancing E-commerce Customer Service with Agent-powered AI Chatbots</h1><p>AI-powered Multi-Agent Customer Support (Orders | Policies | FAQs)</p></div><div class="bags">🛍️</div></div>',unsafe_allow_html=True)
def now():return datetime.now().strftime('%I:%M %p')
def reset():
 st.session_state.messages=[dict(role='assistant',text='Hello! 👋\nHow can I assist you today? You can ask about your orders, returns, refunds, shipping or any store policy.',time=now())];st.session_state.sid=str(uuid.uuid4())
 st.session_state.chat_context = {}

def authenticate_customer(login_id, password):
    settings = dict(st.secrets["customer_db"])
    with psycopg.connect(**settings, connect_timeout=5) as connection:
        row = connection.execute(
            """
            SELECT customer_id, order_customer_id
            FROM public.customer_users
            WHERE customer_id = %s
              AND password_hash = public.crypt(%s, password_hash)
            """,
            (login_id, password),
        ).fetchone()
    if row is None:
        return None
    return {"login_id": row[0], "order_customer_id": row[1]}


def load_order_ids(customer_id):
    settings = dict(st.secrets["customer_db"])
    with psycopg.connect(**settings, connect_timeout=5) as connection:
        rows = connection.execute(
            """
            SELECT DISTINCT order_id
            FROM public.orders
            WHERE customer_id = %s AND order_id IS NOT NULL
            ORDER BY order_id DESC
            """,
            (customer_id,),
        ).fetchall()
    return [str(row[0]) for row in rows]


def sign_out():
    reset()
    st.session_state.pop('authenticated_customer', None)
    st.session_state.pop('order_id', None)
    st.session_state.pop('order_id_picker', None)
    st.session_state.pop('customer_order_options', None)

account = st.session_state.get('authenticated_customer')
if account is None:
    _, login_column, _ = st.columns([1, 2, 1])
    with login_column:
        with st.container(border=True):
            st.header('Customer sign-in')
            st.write('Sign in to view your orders and get support.')
            with st.form('customer_login', clear_on_submit=True):
                entered_id = st.text_input('Customer ID', placeholder='e.g. CUST001')
                entered_password = st.text_input('Password', type='password')
                submitted = st.form_submit_button('Sign in', use_container_width=True)
            if submitted:
                entered_id = entered_id.strip().upper()
                try:
                    account = authenticate_customer(entered_id, entered_password)
                except (psycopg.Error, KeyError, TypeError, OSError, st.errors.StreamlitSecretNotFoundError):
                    st.error('Sign-in is temporarily unavailable. Check the database connection.')
                else:
                    if account is None:
                        st.error('Customer ID or password is incorrect.')
                    else:
                        reset()
                        st.session_state['authenticated_customer'] = account
                        st.rerun()
            st.caption('Capstone demo accounts only')
    st.stop()

customer = account['order_customer_id']
if 'messages' not in st.session_state:reset()
left,right=st.columns([1,3],gap='small')
question=None
with left:
 with st.container(border=True):
  st.markdown('<div class="sideheading">👤 Customer Details</div>',unsafe_allow_html=True)
  st.text_input('Customer ID', value=account['login_id'], disabled=True)
  if 'customer_order_options' not in st.session_state:
   try:
    st.session_state.customer_order_options = load_order_ids(customer)
   except (psycopg.Error, KeyError, TypeError, OSError, st.errors.StreamlitSecretNotFoundError):
    st.caption('The order list is unavailable. You can still enter an Order ID.')
  if 'customer_order_options' in st.session_state:
   options = st.session_state.customer_order_options
   order_id = st.selectbox(
    'Order ID',
    ['', *options],
    format_func=lambda value: value or 'Select an order',
    disabled=not options,
    key='order_id_picker',
   )
   if not options:
    st.caption('No orders found for this customer.')
  else:
   order_id = st.text_input('Order ID', placeholder='e.g. ORD1003', key='order_id')
  st.markdown('<div class="sep"></div><div class="sideheading">⚡ Quick Actions</div>',unsafe_allow_html=True)
  for label, q in [
   ('📦 Track My Order', 'Where is my order?'),
   ('🚚 Delivery Status', 'What is my delivery status?'),
   ('↩️ Return an Item', 'Show my delivered items for return'),
   ('💳 Refund Status', 'What is my refund status?'),
   ('🛍️ Product Enquiry', 'Can you help me find a product?'),
    ]:
   
   if st.button(label, use_container_width=True):
    if label in ('📦 Track My Order', '🚚 Delivery Status', '💳 Refund Status'):
     selected_order = order_id.strip().upper()
     if selected_order:
      question = f'{q.rstrip("?")} for {selected_order}?'
     else:
      st.warning('Enter an Order ID above.')
    elif label == '↩️ Return an Item':
     selected_order = order_id.strip().upper()
     question = f'Check return eligibility for {selected_order}' if selected_order else q
    else:
     question = q

  policy_pdf = Path(__file__).with_name('store_policy.pdf')
  pdf_exists = policy_pdf.is_file()

  st.download_button(
   '📄 Store Policies & FAQs',
   data=policy_pdf.read_bytes() if pdf_exists else b'',
   file_name='E-Commerce_Customer_Service_Policy.pdf',
   mime='application/pdf',
   use_container_width=True,
   disabled=not pdf_exists,
  )
  st.markdown('<div class="sep"></div>',unsafe_allow_html=True)
  st.button('🗑 Clear Conversation',on_click=reset,use_container_width=True)
  st.button('Sign out', on_click=sign_out, use_container_width=True)
  with st.expander('Connection settings'):
    demo = st.toggle('Demo mode', value=False)
    url = st.text_input(
    'n8n webhook URL',
    value='http://localhost:5678/webhook/ecommerce-capstone-chat',
    )
  st.caption('Demo mode • Sample data only' if demo else 'Live mode • Backend not verified')
with right:
 with st.container(border=True):
  st.markdown('<div class="chathead"><span class="avatar">🤖</span>AI Customer Assistant <span class="online">● '+('Demo' if demo else 'Live mode')+'</span><span class="tag">▱ Multi-Agent (Orders + RAG)</span></div>',unsafe_allow_html=True)
  panel=st.empty()
  with st.form('send',clear_on_submit=True):
   a,b=st.columns([10,1]);typed=a.text_input('Message',placeholder='Type your message here...',label_visibility='collapsed');sent=b.form_submit_button('➤',use_container_width=True)
  if sent and typed.strip():question=typed.strip()
  if question:
   st.session_state.messages.append(dict(role='user',text=question,time=now()))
   agent=''
   if demo:
    q=question.lower()
    if any(x in q for x in ['return','policy','policies','shipping','faq']):reply='This is a sample policy response. In the connected application, I will retrieve the applicable policy from our knowledge base.';agent='RAG Policy Agent (demo)'
    elif 'refund' in q:reply='Please provide your order ID so I can check your refund status.';agent='E-commerce AI Agent (demo)'
    elif 'order' in q or 'delivery' in q:reply='Sample order ORD1001 has been shipped and is expected to be delivered on Dec 9, 2026.\n\n📦 Tracking No: TRK987654\n🚚 Courier: Bluedart\n\nIs there anything else I can help you with?';agent='E-commerce AI Agent (demo)'
    else:reply='Please tell me which product you are interested in.';agent='E-commerce AI Agent (demo)'
   elif not url.strip():reply='Please configure the n8n webhook URL in Connection settings.'
   else:
    try:
     with st.spinner('Contacting assistant...'):
      context = st.session_state.pop('chat_context', {})
      payload = {
       'chatInput': question,
       'customerId': customer.strip().upper(),
       'sessionId': st.session_state.sid,
       'action': 'sendMessage',
       'context': context,
      }
      r = requests.post(url, json=payload, timeout=60)
      r.raise_for_status()
      data = r.json()
      if isinstance(data, list):
       data = data[0] if data else {}
      if isinstance(data, dict) and isinstance(data.get('context'), dict):
       st.session_state.chat_context = data['context']
      if isinstance(data,dict):reply=str(data.get('output') or data.get('reply') or data.get('message') or 'No response field returned.');agent=str(data.get('agent',''))
      else:reply=str(data)
    except Exception as e:reply='Unable to connect to n8n: '+str(e)
   st.session_state.messages.append(dict(role='assistant',text=reply,time=now(),agent=agent))
  parts=[]
  for m in st.session_state.messages:
   role=m['role'];avatar='👤' if role=='user' else '🤖';agent=m.get('agent','');parts.append(f'<div class="msg {role}"><div class="avatar">{avatar}</div><div class="msgcontent"><div class="bubble">{html.escape(m["text"])}</div><div class="stamp">{html.escape(m["time"])}'+(f' · <span class="agent">{html.escape(agent)}</span>' if agent else '')+'</div></div></div>')
  with panel.container():
    components.html(
      CSS
      + """
      <style>
        html, body { margin: 0; height: 100%; }
        .chatbody { position: relative; height: 100%; box-sizing: border-box; }
      </style>
      """
      + '<div class="chatbody" id="chat-history">'
      + ''.join(parts)
      + '</div>'
      + """
      <script>
        const chat = document.getElementById('chat-history');
        const latest = chat.lastElementChild;
        if (latest) {
          chat.scrollTop = latest.offsetTop;
        }
      </script>
      """,
      height=440,
  )
