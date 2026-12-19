import json
import streamlit as st
from rag.database import init_db
from rag.auth import register, login
from rag.ingestion import ingest
from rag.document_manager import list_documents, delete_document
from rag.chat import create_conversation, conversations, messages, save_message, delete_conversation
from rag.retrieval import retrieve
from rag.generation import answer
from rag.config import MODEL

st.set_page_config(page_title='Document RAG Chatbot', page_icon='📚', layout='wide')
init_db()
st.markdown('''<style>.block-container{max-width:1150px;padding-top:2rem}div[data-testid="stMetric"]{background:#eef3f9;border-radius:12px;padding:12px}@media(prefers-color-scheme:dark){div[data-testid="stMetric"]{background:#223047}}</style>''', unsafe_allow_html=True)

def show_sources(sources):
    if sources:
        with st.expander(f'Sources ({len(sources)})'):
            for i, src in enumerate(sources, 1):
                m = src['metadata']
                page = m.get('page_number') or 'N/A'
                st.markdown(f'**[Source {i}] {m["filename"]} | Page {page} | Chunk {m["chunk_index"]} | Similarity {src["similarity"]:.2f}**')
                st.text(src['text'][:1600])

if 'user' not in st.session_state:
    st.session_state.user = None
if not st.session_state.user:
    st.title('📚 Document RAG Chatbot')
    st.caption('Private document questions, powered by local embeddings and Groq.')
    tab1, tab2 = st.tabs(['Log in', 'Register'])
    with tab1:
        with st.form('login'):
            name = st.text_input('Username')
            password = st.text_input('Password', type='password')
            submitted = st.form_submit_button('Log in', use_container_width=True)
        if submitted:
            user = login(name, password)
            if user:
                st.session_state.user = user
                st.rerun()
            else:
                st.error('Invalid username or password.')
    with tab2:
        with st.form('register'):
            name2 = st.text_input('Choose username')
            password2 = st.text_input('Choose password (12+ characters)', type='password')
            confirm = st.text_input('Confirm password', type='password')
            create = st.form_submit_button('Create account', use_container_width=True)
        if create:
            try:
                if password2 != confirm:
                    raise ValueError('Passwords do not match.')
                register(name2, password2)
                st.success('Account created. Log in using the first tab.')
            except Exception as e:
                st.error(str(e))
    st.stop()

uid = st.session_state.user['id']
with st.sidebar:
    st.title('📚 Document RAG')
    st.write(f'👤 **{st.session_state.user["username"]}**')
    if st.button('Log out'):
        st.session_state.clear()
        st.rerun()
    st.divider()
    st.subheader('Upload documents')
    uploads = st.file_uploader('PDF, DOCX or TXT', type=['pdf','docx','txt'], accept_multiple_files=True)
    size = st.slider('Chunk size (words)', 100, 1000, 500, 50)
    overlap = st.slider('Overlap (words)', 0, min(300,size-1), 100, 25)
    if st.button('Process documents', disabled=not uploads, use_container_width=True):
        for file in uploads:
            try:
                with st.spinner(f'Processing {file.name}...'):
                    st.success(ingest(uid, file.name, file.getvalue(), size, overlap))
            except Exception as e:
                st.error(f'{file.name}: {e}')
    docs = list_documents(uid)
    st.metric('Documents', len(docs))
    st.metric('Chunks', sum(d['chunk_count'] for d in docs))
    st.subheader('My documents')
    for d in docs:
        with st.expander(d['filename']):
            st.caption(f'{d["uploaded_at"]} | {d["status"]} | {d["chunk_count"]} chunks')
            confirm = st.checkbox('Confirm deletion', key='confirm_'+d['id'])
            if st.button('Delete document', key='delete_'+d['id'], disabled=not confirm):
                try:
                    delete_document(uid, d['id'])
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    st.divider()
    st.subheader('Retrieval settings')
    top_k = st.slider('Top chunks', 1, 10, 5)
    threshold = st.slider('Minimum similarity', 0.0, 1.0, 0.35, 0.05)
    model_name = st.text_input('Groq model', MODEL)

st.title('Ask your documents')
st.caption('Answers are based on your uploaded files. Verify important conclusions against the cited excerpts.')
left, right = st.columns([1, 2])
with left:
    if st.button('＋ New chat', use_container_width=True):
        st.session_state.conversation_id = create_conversation(uid)
        st.rerun()
with right:
    chats = conversations(uid)
    options = [c['id'] for c in chats]
    if not options:
        st.session_state.conversation_id = create_conversation(uid)
        st.rerun()
    selected = st.session_state.get('conversation_id')
    if selected not in options:
        selected = options[0]
    cid = st.selectbox('Previous conversations', options, index=options.index(selected),
                       format_func=lambda x: next(c['title'] for c in chats if c['id']==x))
    st.session_state.conversation_id = cid
if st.button('Delete selected conversation'):
    delete_conversation(uid, cid)
    st.session_state.pop('conversation_id', None)
    st.rerun()

for message in messages(uid, cid):
    with st.chat_message(message['role']):
        st.markdown(message['content'])
        if message['role'] == 'assistant':
            show_sources(json.loads(message['sources']))

question = st.chat_input('Ask a question about your documents...')
if question:
    save_message(uid, cid, 'user', question)
    with st.chat_message('user'):
        st.markdown(question)
    with st.chat_message('assistant'):
        try:
            with st.spinner('Retrieving and generating answer...'):
                chunks = retrieve(uid, question, top_k, threshold)
                response = answer(question, chunks, model_name)
            st.markdown(response)
            show_sources(chunks)
            save_message(uid, cid, 'assistant', response, chunks)
        except Exception as e:
            st.error(str(e))
    st.rerun()
