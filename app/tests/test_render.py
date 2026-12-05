import io
from datetime import date
from docx import Document
from render import *
from schemas import CaseFacts, Composed

def test_contract():
    assert describe_contract(CaseFacts(contract_number='A',contract_date='01.01.2026'))=='№ A от 01.01.2026'

def test_demands():
    c=build_context(CaseFacts(price=1000,violation_type='defect',claim_date='01.01.2026'),Composed(),today=date(2026,6,1))
    assert any('неустойку' in d for d in c['demands']) and any('штраф' in d for d in c['demands'])

def test_attachments():
    a=build_attachments(CaseFacts(documents=['Чек','чек']))
    assert len(a)==len(set(x.lower() for x in a))

def test_missing():
    assert find_missing('[ТРЕБУЕТСЯ УТОЧНЕНИЕ: сумма] [ТРЕБУЕТСЯ УТОЧНЕНИЕ: сумма]')==['сумма']

def test_cleanup():
    assert clean_paragraphs(['Источник: law.pdf','Нормальный абзац [НОРМА-1].'],[])==['Нормальный абзац.']

def test_markers():
    assert strip_markers('[C]Заголовок\n[L]Текст')=='Заголовок\nТекст'

def test_docx():
    d=Document(io.BytesIO(marked_to_docx('[C]Заголовок\n[L]Текст')))
    assert d.paragraphs[0].text=='Заголовок' and d.paragraphs[0].runs[0].bold

def test_pdf():
    raw=marked_to_pdf('[C]Иск\n[L]Текст & данные')
    assert raw.startswith(b'%PDF') and b'%%EOF' in raw[-32:]

def test_markdown():
    assert marked_to_markdown('[C]Иск\n[L]Адрес\n[L]Имя')=='**Иск**\n\nАдрес  \nИмя\n'

def test_duty():
    assert build_context(CaseFacts(price=1000000),Composed())['duty_exempt']
    assert not build_context(CaseFacts(price=1000001),Composed())['duty_exempt']
