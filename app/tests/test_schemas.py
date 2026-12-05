from datetime import date
import pytest
from schemas import CaseFacts, Composed, to_number, to_date, to_bool

def test_parties():
    f=CaseFacts(plaintiff='Иванов Иван',defendant='ООО Магазин')
    assert f.plaintiff.name=='Иванов Иван' and f.defendant.name=='ООО Магазин'

def test_empty():
    f=CaseFacts(court='—',subject='null',violation_type='unknown')
    assert f.court is None and f.subject is None and f.violation_type=='other'

@pytest.mark.parametrize('raw,expected',[('1 500,50',1500.5),('2 тыс.',2000),('0',None),(True,None),(-100,None)])
def test_number(raw,expected):
    assert to_number(raw)==expected

def test_negative_number():
    assert to_number(-100) is None

@pytest.mark.parametrize('raw,expected',[('01.02.2026',date(2026,2,1)),('2026-02-01',date(2026,2,1)),('bad',None)])
def test_date(raw,expected):
    assert to_date(raw)==expected

@pytest.mark.parametrize('raw,expected',[('да',True),('нет',False),('?',None)])
def test_bool(raw,expected):
    assert to_bool(raw) is expected

def test_lists():
    assert CaseFacts(documents=[' чек ',None,'—']).documents==['чек']

def test_composed():
    assert Composed(facts_text='Первый\n\nВторой').facts_text==['Первый','Второй']
