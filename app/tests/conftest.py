import os
import uuid
import pytest
from unittest.mock import patch

@pytest.fixture
def db(monkeypatch):
    import storage
    import psycopg
    from psycopg import sql
    from psycopg.rows import dict_row
    url = os.getenv('TEST_DATABASE_URL')
    if not url:
        pytest.fail('Set TEST_DATABASE_URL to a dedicated test PostgreSQL database')
    schema = 'test_' + uuid.uuid4().hex
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
    def connect():
        return psycopg.connect(url, row_factory=dict_row, options=f'-c search_path={schema}')
    monkeypatch.setattr(storage, 'connect', connect)
    monkeypatch.setattr(storage, 'ADMIN_EMAILS', [])
    try:
        storage.init_db(attempts=1)
        yield storage
    finally:
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))

@pytest.fixture
def api(db):
    from fastapi.testclient import TestClient
    with patch('storage.init_db'):
        import main
    with TestClient(main.app) as client:
        yield client, main

@pytest.fixture
def auth(api):
    client, _ = api
    r = client.post('/auth/register', json={'email':'test@example.com','password':'secret123'})
    assert r.status_code == 200
    return {'Authorization': 'Bearer ' + r.json()['access_token']}
