from collections import Counter

import pytest
from fastapi.testclient import TestClient

import database
from main import app
from seed_market_demo import DEMO_LISTINGS, seed_market_demo


def test_market_seed_preserves_purchases_and_existing_data(tmp_path, monkeypatch):
    monkeypatch.setattr(database, 'DB_PATH', tmp_path / 'market.db')
    with TestClient(app) as client:
        assert seed_market_demo() == 16
        assert Counter(item.category for item in DEMO_LISTINGS) == {
            '무기': 4, '방어구': 4, '소비': 4, '기타': 4,
        }
        account = {'username': 'catalog_buyer', 'password': 'CatalogBuyer!2026'}
        assert client.post('/auth/signup', json=account).status_code == 201
        login = client.post('/auth/login', json=account)
        assert login.status_code == 200
        headers = {'Authorization': 'Bearer ' + login.json()['access_token']}
        connection = database.get_connection()
        try:
            with connection:
                connection.execute('UPDATE users SET balance = 1000000 WHERE username = ?', ('catalog_buyer',))
                connection.execute(
                    'INSERT INTO inventory_items (username, item_name, quantity) VALUES (?, ?, ?)',
                    ('catalog_buyer', '보존할 개인 아이템', 7),
                )
        finally:
            connection.close()
        response = client.get('/listings', params={'keyword': '새벽빛 롱소드'})
        assert response.status_code == 200, response.text
        item = response.json()['listings'][0]
        assert item['seller'] == '별빛공방'
        purchase = client.post(
            f"/listings/{item['listing_id']}/purchase",
            headers=headers, json={'quantity': 1},
        )
        assert purchase.status_code == 201, purchase.text
        trade_id = purchase.json()['trade_id']
        assert client.post(f'/trades/{trade_id}/receive', headers=headers).status_code == 200

        def snapshot():
            connection = database.get_connection()
            try:
                return {
                    table: [tuple(row) for row in connection.execute(f'SELECT * FROM {table} ORDER BY rowid')]
                    for table in ('users', 'listings', 'inventory_items', 'trades',
                                  'trade_payouts', 'trade_item_receipts', 'user_credentials', 'demo_market_entries')
                }
            finally:
                connection.close()

        before = snapshot()
        assert seed_market_demo() == 0
        assert snapshot() == before
        for category in ('무기', '방어구', '소비', '기타'):
            result = client.get('/listings', params={'category': category})
            assert result.status_code == 200
            assert result.json()['total'] == 4


def test_market_seed_rolls_back_on_existing_username(tmp_path, monkeypatch):
    monkeypatch.setattr(database, 'DB_PATH', tmp_path / 'collision.db')
    database.initialize_database()
    connection = database.get_connection()
    try:
        with connection:
            connection.execute('INSERT INTO users (username, balance) VALUES (?, ?)', ('별빛공방', 12345))
    finally:
        connection.close()
    with pytest.raises(RuntimeError, match='기존 계정'):
        seed_market_demo()
    connection = database.get_connection()
    try:
        assert connection.execute('SELECT COUNT(*) FROM listings').fetchone()[0] == 0
        assert connection.execute('SELECT balance FROM users WHERE username = ?', ('별빛공방',)).fetchone()[0] == 12345
    finally:
        connection.close()
