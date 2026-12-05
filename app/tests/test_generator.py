import pytest
import generator as g
from schemas import CaseFacts, Composed, VIOLATION_TYPES
from unittest.mock import Mock

@pytest.mark.parametrize('raw,expected',[('{"a":1}',{'a':1}),('text {"a":2}',{'a':2}),('bad',{}),('[1]',{})])
def test_json(raw,expected):
    assert g.parse_json(raw)==expected

def test_queries():
    assert set(g.VIOLATION_QUERIES)==VIOLATION_TYPES

def test_summary():
    assert g.facts_summary(None)=='—'
    assert g.parse_json(g.facts_summary({'a':None,'b':{'x':5}}))=={'b':{'x':5}}

def test_extract(monkeypatch):
    m=Mock(return_value='{"price":"1500,50","subject":"телефон"}')
    monkeypatch.setattr(g,'chat',m)
    assert g.extract_facts('текст').price==1500.5
    assert m.call_args.kwargs['json_mode'] is True

def test_local_metadata(monkeypatch):
    doc=Mock(metadata={'source':'law.pdf','title':'Закон','article':'Статья 18'},page_content='Норма')
    monkeypatch.setattr(g,'get_local_retriever',lambda:Mock(invoke=Mock(return_value=[doc])))
    assert g.search_local('запрос')[0]==dict(tag='НОРМА-1',title='Закон, Статья 18',file='law.pdf',url=None,text='Норма')

def test_web_disabled(monkeypatch):
    monkeypatch.setattr(g,'WEB_SEARCH_ENABLED',False)
    m=Mock(); monkeypatch.setattr(g,'web_search',m)
    assert g.search_web('q')==[]; m.assert_not_called()

@pytest.mark.parametrize('intent,case,expected',[('update',None,'new_case'),('bad',{},'new_case'),('off_topic',None,'off_topic')])
def test_classify(monkeypatch,intent,case,expected):
    monkeypatch.setattr(g,'ask_json',lambda *a,**k:{'intent':intent})
    assert g.classify_intent('text',case)==expected

def test_update(monkeypatch):
    monkeypatch.setattr(g,'classify_intent',lambda *a:'update')
    m=Mock(return_value={'isk':'updated'}); monkeypatch.setattr(g,'generate_case',m)
    assert g.handle_chat('new',[],{'story':'old'})['updated'] is True
    m.assert_called_once_with('old\n\nДополнение пользователя: new')

def test_pipeline(monkeypatch):
    chat=Mock(side_effect=['{"subject":"телефон","price":1000}', '{"facts_text":["Истец купил телефон."],"legal_text":["Правовая норма [НОРМА-1]."]}'])
    monkeypatch.setattr(g,'chat',chat)
    monkeypatch.setattr(g,'search_local',lambda q:[dict(tag='НОРМА-1',title='Статья 18',file='law.pdf',url=None,text='Норма')])
    monkeypatch.setattr(g,'search_web',lambda q:[])
    r=g.generate_case('Купил телефон')
    assert r['facts']['price']==1000 and r['sources'][0]['used']
    assert 'ИСКОВОЕ' in r['isk'].upper() and '[НОРМА-1]' not in r['isk']
    assert chat.call_count==2

def test_off_topic(monkeypatch):
    monkeypatch.setattr(g,'classify_intent',lambda *a:'off_topic')
    assert g.handle_chat('Рецепт',[],None)=={'type':'off_topic','text':g.OFF_TOPIC_TEXT}
