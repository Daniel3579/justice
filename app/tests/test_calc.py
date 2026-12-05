from datetime import date
import pytest
from calc import money, refund_amount, calc_penalty, fmt_date
from schemas import CaseFacts
TODAY = date(2026,6,1)

def test_money():
    assert money('1234.565') == '1 234,57 руб.'

def test_date():
    assert fmt_date(TODAY) == '01.06.2026'
    assert fmt_date(None) is None

def test_refund():
    assert refund_amount(CaseFacts(price=100,paid_amount=80)) == 80
    assert refund_amount(CaseFacts(price=100)) == 100

@pytest.mark.parametrize('kind,fields,days,amount,capped',[
 ('delay_goods',dict(paid_amount=100000,deadline_date='01.05.2026'),31,15500,False),
 ('delay_goods',dict(paid_amount=1000,deadline_date='01.01.2025'),516,1000,True),
 ('delay_service',dict(price=10000,deadline_date='20.05.2026'),12,3600,False),
 ('delay_service',dict(price=1000,deadline_date='01.01.2025'),516,1000,True),
 ('defect',dict(price=50000,claim_date='01.05.2026'),21,10500,False),
 ('refund_refusal',dict(price=1000,claim_date='01.01.2026'),141,1410,False),
])
def test_penalty(kind,fields,days,amount,capped):
    r=calc_penalty(CaseFacts(violation_type=kind,**fields),TODAY)
    assert r['available'] and r['days']==days
    assert r['amount']==pytest.approx(amount) and r['capped']==capped

@pytest.mark.parametrize('fields,fragment',[(dict(claim_date='01.05.2026'),'цена'),(dict(price=100),'претензии'),(dict(price=100,claim_date='01.06.2026'),'не наступила')])
def test_missing(fields,fragment):
    r=calc_penalty(CaseFacts(violation_type='defect',**fields),TODAY)
    assert not r['available'] and any(fragment in x for x in r['missing'])

def test_other():
    assert calc_penalty(CaseFacts(),TODAY)=={'applicable':False}
