from unittest.mock import Mock, MagicMock
import pytest

def test_config():
    import config as c
    assert c.CHROMA_DB_PATH.is_absolute() and c.DOCUMENTS_PATH.is_absolute()
    assert 0<=c.CHUNK_OVERLAP<c.CHUNK_SIZE and c.TOP_K_LOCAL>0

def test_clean_text():
    from db import clean_text
    assert clean_text('КонсультантПлюс\nСтатья 1.\n\n\nТекст   нормы')=='Статья 1.\n\nТекст нормы'

def test_split_articles():
    from db import split_articles
    parts=split_articles('Введение\nСтатья 1. Первая\nТекст\nСтатья 23.1. Вторая\nТекст')
    assert len(parts)==3 and parts[2][0]=='Статья 23.1. Вторая'

def test_retriever(monkeypatch):
    import retriever as r
    store=Mock(); loader=Mock(return_value=store)
    monkeypatch.setattr(r,'_store',None); monkeypatch.setattr(r,'load_chroma_db',loader)
    r.get_local_retriever(); r.get_local_retriever(); loader.assert_called_once()
    r.drop_store(); r.get_store(); assert loader.call_count==2

def test_indexer(monkeypatch):
    import indexer as i
    store=Mock(); monkeypatch.setattr(i,'_state',dict(state='running'))
    monkeypatch.setattr(i,'load_documents',lambda:['a']*201); monkeypatch.setattr(i,'get_store',lambda:store)
    i._run(); assert i.status()['state']=='done' and i.status()['chunks']==201
    assert store.add_documents.call_count==2

def test_web_retry(monkeypatch):
    import web_search as w
    ddgs=MagicMock(); ddgs.__enter__.return_value.text.side_effect=[RuntimeError('fail'),[{'title':'ok'}]]
    monkeypatch.setattr(w,'DDGS',lambda **k:ddgs); monkeypatch.setattr(w.time,'sleep',lambda _:None)
    assert w.web_search('q',retries=1)==[{'title':'ok'}]

def test_llm_think(monkeypatch):
    import llm
    from langchain_core.prompts import ChatPromptTemplate
    monkeypatch.setattr(llm,'_supports_think',True)
    ok=Mock(status_code=200); ok.json.return_value={'message':{'content':'<think>x</think>Ответ'}}
    payloads=[]
    def post(p):
        payloads.append(dict(p)); return Mock(status_code=400,text='think unsupported') if len(payloads)==1 else ok
    monkeypatch.setattr(llm,'_post',post)
    assert llm.chat(ChatPromptTemplate.from_messages([('human','{x}')]),{'x':'hi'})=='Ответ'
    assert payloads[0]['think'] is False and 'think' not in payloads[1]

def test_llm_error(monkeypatch):
    import llm
    from langchain_core.prompts import ChatPromptTemplate
    monkeypatch.setattr(llm,'_post',Mock(return_value=Mock(status_code=500,text='boom')))
    with pytest.raises(llm.LLMError): llm.chat(ChatPromptTemplate.from_messages([('human','hi')]),{})

def test_indexer_error(monkeypatch):
    import indexer as i
    monkeypatch.setattr(i,'_state',dict(state='running'))
    monkeypatch.setattr(i,'load_documents',Mock(side_effect=RuntimeError('bad PDF')))
    i._run(); assert i.status()['state']=='error' and i.status()['error']=='bad PDF'

def test_mailer(monkeypatch):
    import mailer as m
    monkeypatch.setattr(m,'SMTP_HOST','smtp.example.com'); monkeypatch.setattr(m,'SMTP_PORT',465)
    monkeypatch.setattr(m,'SMTP_FROM','sender@example.com')
    smtp=MagicMock(); monkeypatch.setattr(m.smtplib,'SMTP_SSL',smtp)
    m.send_reset_email('a@example.com','http://example.com/reset')
    msg=smtp.return_value.__enter__.return_value.send_message.call_args.args[0]
    assert msg['To']=='a@example.com' and 'http://example.com/reset' in msg.get_content()
