from dataclasses import dataclass

from database import get_connection, initialize_database


@dataclass(frozen=True)
class DemoListing:
    key: str
    seller: str
    item_name: str
    category: str
    price: int
    quantity: int


DEMO_LISTINGS = (
    DemoListing('weapon-01', '별빛공방', '새벽빛 롱소드', '무기', 18000, 3),
    DemoListing('weapon-02', '별빛공방', '달그림자 단검', '무기', 24500, 2),
    DemoListing('weapon-03', '별빛공방', '바람결 장궁', '무기', 32000, 2),
    DemoListing('weapon-04', '별빛공방', '서리꽃 지팡이', '무기', 48000, 1),
    DemoListing('armor-01', '별빛공방', '은빛 수호자의 투구', '방어구', 12500, 4),
    DemoListing('armor-02', '별빛공방', '숲지기의 가죽 갑옷', '방어구', 21000, 3),
    DemoListing('armor-03', '별빛공방', '별가루 마법사 로브', '방어구', 36000, 2),
    DemoListing('armor-04', '별빛공방', '여명 기사의 방패', '방어구', 28500, 2),
    DemoListing('consumable-01', '달빛연금술사', '상급 체력 회복 물약', '소비', 500, 120),
    DemoListing('consumable-02', '달빛연금술사', '상급 마나 회복 물약', '소비', 650, 90),
    DemoListing('consumable-03', '달빛연금술사', '신속의 비약', '소비', 2400, 30),
    DemoListing('consumable-04', '달빛연금술사', '귀환의 주문서', '소비', 1200, 50),
    DemoListing('material-01', '모험가상회', '정제된 미스릴 원석', '기타', 1800, 60),
    DemoListing('material-02', '모험가상회', '달빛 마력 결정', '기타', 4500, 24),
    DemoListing('material-03', '모험가상회', '고대 유적의 파편', '기타', 7500, 15),
    DemoListing('material-04', '모험가상회', '황금 단풍잎', '기타', 12000, 8),
)


def seed_market_demo():
    initialize_database()
    connection = get_connection()
    added = 0
    try:
        with connection:
            connection.execute('BEGIN IMMEDIATE')
            connection.execute(
                """CREATE TABLE IF NOT EXISTS demo_market_entries (
                    catalog_key TEXT PRIMARY KEY,
                    listing_id INTEGER NOT NULL UNIQUE
                        REFERENCES listings(listing_id),
                    seller TEXT NOT NULL REFERENCES users(username)
                )"""
            )
            for item in DEMO_LISTINGS:
                existing = connection.execute(
                    'SELECT listing_id FROM demo_market_entries WHERE catalog_key = ?',
                    (item.key,),
                ).fetchone()
                if existing is not None:
                    continue
                user = connection.execute(
                    'SELECT username FROM users WHERE username = ?',
                    (item.seller,),
                ).fetchone()
                if user is not None:
                    owned = connection.execute(
                        'SELECT 1 FROM demo_market_entries WHERE seller = ? LIMIT 1',
                        (item.seller,),
                    ).fetchone()
                    if owned is None:
                        raise RuntimeError(
                            f'{item.seller}: 같은 이름의 기존 계정이 있어 데모 상품을 추가하지 않았습니다.'
                        )
                else:
                    connection.execute(
                        'INSERT INTO users (username, balance) VALUES (?, 0)',
                        (item.seller,),
                    )
                cursor = connection.execute(
                    """INSERT INTO listings (
                        seller, item_name, category, price, quantity, stock_reserved
                    ) VALUES (?, ?, ?, ?, ?, 1)""",
                    (item.seller, item.item_name, item.category, item.price, item.quantity),
                )
                connection.execute(
                    'INSERT INTO demo_market_entries (catalog_key, listing_id, seller) VALUES (?, ?, ?)',
                    (item.key, cursor.lastrowid, item.seller),
                )
                added += 1
        return added
    finally:
        connection.close()


if __name__ == '__main__':
    added = seed_market_demo()
    print(f'데모 상품 {added}종 추가 완료 (기존 상품은 변경하지 않았습니다.)')
