"""Deterministic synthetic Iranian e-commerce & logistics dataset generator.

Generates `backend/data/datapilot_synthetic.sqlite` for the fictional company
ParsKala Express (پارس‌کالا اکسپرس). All entities, names, orders, payments,
shipments, and returns are 100% synthetic with fixed seed `20260401` and fixed
demo reference date `2026-03-31` (covering 12 months: 2025-04-01 to 2026-03-31).
All monetary amounts are stored as integer **Toman (IRT)** (`*_toman`).
"""
from __future__ import annotations

import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 20260401
REFERENCE_DATE = date(2026, 3, 31)
START_DATE = date(2025, 4, 1)
TOTAL_ORDERS = 7200

DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "datapilot_synthetic.sqlite"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS returns;
DROP TABLE IF EXISTS shipments;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS delivery_zones;

CREATE TABLE delivery_zones (
    zone_id              INTEGER PRIMARY KEY,
    zone_code            TEXT NOT NULL UNIQUE,
    zone_name_en         TEXT NOT NULL,
    zone_name_fa         TEXT NOT NULL,
    region_group         TEXT NOT NULL,
    sla_hours            INTEGER NOT NULL,
    base_shipping_toman  INTEGER NOT NULL
);

CREATE TABLE customers (
    customer_id          INTEGER PRIMARY KEY,
    customer_code        TEXT NOT NULL UNIQUE,
    full_name_fa         TEXT NOT NULL,
    full_name_en         TEXT NOT NULL,
    segment              TEXT NOT NULL CHECK (segment IN ('retail', 'loyal', 'vip')),
    zone_id              INTEGER NOT NULL REFERENCES delivery_zones(zone_id),
    signup_date          TEXT NOT NULL
);

CREATE TABLE products (
    product_id           INTEGER PRIMARY KEY,
    sku                  TEXT NOT NULL UNIQUE,
    product_name_fa      TEXT NOT NULL,
    product_name_en      TEXT NOT NULL,
    category_code        TEXT NOT NULL,
    category_fa          TEXT NOT NULL,
    category_en          TEXT NOT NULL,
    unit_price_toman     INTEGER NOT NULL,
    unit_cost_toman      INTEGER NOT NULL
);

CREATE TABLE orders (
    order_id             INTEGER PRIMARY KEY,
    order_number         TEXT NOT NULL UNIQUE,
    customer_id          INTEGER NOT NULL REFERENCES customers(customer_id),
    zone_id              INTEGER NOT NULL REFERENCES delivery_zones(zone_id),
    order_date           TEXT NOT NULL,
    order_month          TEXT NOT NULL,
    status               TEXT NOT NULL CHECK (status IN ('completed', 'returned', 'cancelled', 'processing')),
    channel              TEXT NOT NULL CHECK (channel IN ('mobile_app', 'web', 'marketplace')),
    gross_amount_toman   INTEGER NOT NULL,
    discount_toman       INTEGER NOT NULL,
    shipping_fee_toman   INTEGER NOT NULL,
    net_amount_toman     INTEGER NOT NULL
);

CREATE TABLE order_items (
    item_id              INTEGER PRIMARY KEY,
    order_id             INTEGER NOT NULL REFERENCES orders(order_id),
    product_id           INTEGER NOT NULL REFERENCES products(product_id),
    quantity             INTEGER NOT NULL,
    unit_price_toman     INTEGER NOT NULL,
    discount_toman       INTEGER NOT NULL,
    line_total_toman     INTEGER NOT NULL
);

CREATE TABLE payments (
    payment_id           INTEGER PRIMARY KEY,
    order_id             INTEGER NOT NULL REFERENCES orders(order_id),
    payment_method       TEXT NOT NULL CHECK (payment_method IN ('online_gateway', 'wallet', 'bnpl', 'cod')),
    payment_status       TEXT NOT NULL CHECK (payment_status IN ('paid', 'refunded', 'failed', 'pending')),
    paid_amount_toman    INTEGER NOT NULL,
    paid_at              TEXT NOT NULL
);

CREATE TABLE shipments (
    shipment_id          INTEGER PRIMARY KEY,
    order_id             INTEGER NOT NULL UNIQUE REFERENCES orders(order_id),
    zone_id              INTEGER NOT NULL REFERENCES delivery_zones(zone_id),
    carrier              TEXT NOT NULL CHECK (carrier IN ('ParsPost', 'TipaxPro', 'KalaExpress', 'JetBar')),
    dispatched_at        TEXT NOT NULL,
    promised_delivery_at TEXT NOT NULL,
    delivered_at         TEXT,
    delivery_hours       REAL,
    sla_hours            INTEGER NOT NULL,
    is_delayed           INTEGER NOT NULL CHECK (is_delayed IN (0, 1)),
    delay_hours          REAL NOT NULL,
    shipment_status      TEXT NOT NULL CHECK (shipment_status IN ('delivered', 'in_transit', 'cancelled'))
);

CREATE TABLE returns (
    return_id            INTEGER PRIMARY KEY,
    order_id             INTEGER NOT NULL REFERENCES orders(order_id),
    item_id              INTEGER NOT NULL REFERENCES order_items(item_id),
    product_id           INTEGER NOT NULL REFERENCES products(product_id),
    return_date          TEXT NOT NULL,
    return_reason        TEXT NOT NULL CHECK (return_reason IN ('size_mismatch', 'damaged_in_transit', 'defective', 'not_as_described', 'changed_mind')),
    return_status        TEXT NOT NULL CHECK (return_status IN ('refunded', 'approved', 'rejected')),
    refund_amount_toman  INTEGER NOT NULL
);

CREATE INDEX idx_orders_month ON orders(order_month);
CREATE INDEX idx_orders_date ON orders(order_date);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_zone ON orders(zone_id);
CREATE INDEX idx_order_items_order ON order_items(order_id);
CREATE INDEX idx_order_items_product ON order_items(product_id);
CREATE INDEX idx_shipments_zone ON shipments(zone_id);
CREATE INDEX idx_shipments_status ON shipments(shipment_status);
CREATE INDEX idx_returns_order ON returns(order_id);
CREATE INDEX idx_returns_product ON returns(product_id);
"""

# (zone_code, name_en, name_fa, region_group, sla_hours, base_shipping_toman, order_weight, delay_prob)
ZONES = [
    ("tehran_central", "Tehran Central", "تهران مرکزی", "Capital", 24, 45_000, 0.30, 0.055),
    ("tehran_suburbs", "Tehran Suburbs & Karaj", "حومه تهران و کرج", "Capital Metro", 36, 55_000, 0.16, 0.115),
    ("isfahan", "Isfahan", "اصفهان", "Central", 48, 70_000, 0.12, 0.105),
    ("mashhad", "Mashhad & Khorasan", "مشهد و خراسان", "Northeast", 48, 75_000, 0.11, 0.135),
    ("shiraz", "Shiraz & Fars", "شیراز و فارس", "South-Central", 48, 75_000, 0.09, 0.150),
    ("tabriz", "Tabriz & Azerbaijan", "تبریز و آذربایجان", "Northwest", 60, 80_000, 0.08, 0.165),
    ("ahvaz_south", "Ahvaz & South", "اهواز و جنوب", "Southwest", 72, 95_000, 0.08, 0.285),
    ("rasht_north", "Rasht & North", "رشت و شمال", "North", 60, 85_000, 0.06, 0.225),
]

CATEGORIES = {
    "electronics": ("الکترونیک و دیجیتال", "Electronics & Digital"),
    "home_appliances": ("لوازم خانگی", "Home Appliances"),
    "fashion": ("مد و پوشاک", "Fashion & Apparel"),
    "beauty_health": ("زیبایی و سلامت", "Beauty & Health"),
    "supermarket": ("سوپرمارکت و مصرفی", "Supermarket & FMCG"),
    "sports_outdoor": ("ورزش و سفر", "Sports & Outdoor"),
}

PRODUCT_TEMPLATES = [
    # electronics (16)
    ("electronics", "هندزفری بی‌سیم مدل A20", "Wireless Earbuds A20", 1_450_000),
    ("electronics", "پاوربانک ۲۰۰۰۰ میلی‌آمپر توربو", "Turbo Powerbank 20000mAh", 1_850_000),
    ("electronics", "ساعت هوشمند سری اولترا", "Smartwatch Ultra Series", 4_900_000),
    ("electronics", "اسپیکر بلوتوثی قابل حمل", "Portable Bluetooth Speaker", 2_650_000),
    ("electronics", "کیبورد مکانیکی بی‌سیم", "Wireless Mechanical Keyboard", 3_800_000),
    ("electronics", "موس ارگونومیک بی‌سیم", "Ergonomic Wireless Mouse", 1_150_000),
    ("electronics", "شارژر سریع ۶۵ وات گان", "65W GaN Fast Charger", 1_320_000),
    ("electronics", "هارد اکسترنال ۱ ترابایت", "External HDD 1TB", 5_400_000),
    ("electronics", "مانیتور ۲۴ اینچ اداری", "24-inch Office Monitor", 11_800_000),
    ("electronics", "مودم همراه 4G پرسرعت", "4G Portable LTE Modem", 3_100_000),
    ("electronics", "وب‌کم فول‌اچ‌دی استریم", "Full HD Stream Webcam", 2_250_000),
    ("electronics", "تبلت دانشجویی ۱۰ اینچ", "10-inch Student Tablet", 13_500_000),
    ("electronics", "روتر دو بانده وای‌فای ۶", "Dual-Band WiFi 6 Router", 4_200_000),
    ("electronics", "کابل تایپ‌سی بافته ۱.۵ متری", "Braided USB-C Cable 1.5m", 320_000),
    ("electronics", "دوربین امنیتی خانگی هوشمند", "Smart Home Security Camera", 2_950_000),
    ("electronics", "پایه خنک‌کننده لپ‌تاپ پرو", "Pro Laptop Cooling Pad", 980_000),
    # home_appliances (14)
    ("home_appliances", "اسپرسوساز نیمه‌صنعتی خانگی", "Home Espresso Machine", 8_900_000),
    ("home_appliances", "سرخ‌کن بدون روغن ۶ لیتری", "6L Air Fryer Pro", 7_400_000),
    ("home_appliances", "جاروبرقی سطلی کم‌صدا", "Silent Canister Vacuum", 9_600_000),
    ("home_appliances", "کتری برقی شیشه‌ای دماسنج‌دار", "Glass Electric Kettle", 1_950_000),
    ("home_appliances", "اتو بخار سرامیکی ۲۴۰۰ وات", "2400W Ceramic Steam Iron", 3_250_000),
    ("home_appliances", "تصفیه‌کننده هوا هوشمند", "Smart Air Purifier", 10_400_000),
    ("home_appliances", "مخلوط‌کن و آسیاب دو کاره", "2-in-1 Blender & Grinder", 2_850_000),
    ("home_appliances", "چای‌ساز دیجیتال لمسی", "Digital Touch Tea Maker", 4_150_000),
    ("home_appliances", "سشوار حرفه‌ای موتور سنگین", "Pro Salon Hair Dryer", 2_450_000),
    ("home_appliances", "ترازوی دیجیتال هوشمند بدن", "Smart Body Composition Scale", 1_120_000),
    ("home_appliances", "بخارگر دستی لباس", "Handheld Garment Steamer", 2_350_000),
    ("home_appliances", "ساندویچ‌ساز چهارخانه گرانیتی", "Granite 4-Slot Sandwich Maker", 2_100_000),
    ("home_appliances", "پنکه ایستاده کنترل‌دار", "Remote Standing Tower Fan", 4_800_000),
    ("home_appliances", "مایکروویو ۲۵ لیتر گریل‌دار", "25L Grill Microwave", 11_200_000),
    # fashion (15)
    ("fashion", "کتانی دویدن سبک مردانه", "Lightweight Running Sneakers", 2_350_000),
    ("fashion", "هودی دورس پنبه‌ای پاییزه", "Cotton Fleece Autumn Hoodie", 1_280_000),
    ("fashion", "شلوار جین اسلیم فیت کلاسیک", "Classic Slim-Fit Jeans", 1_450_000),
    ("fashion", "کیف دوشی چرم مصنوعی روزمره", "Daily Faux Leather Crossbody", 960_000),
    ("fashion", "مانتو کتان بهاره مینیمال", "Minimal Spring Linen Coat", 1_890_000),
    ("fashion", "پیراهن آکسفورد مردانه", "Men's Oxford Dress Shirt", 1_150_000),
    ("fashion", "کوله پشتی لپ‌تاپ ضدآب", "Waterproof Laptop Backpack", 1_750_000),
    ("fashion", "عینک آفتابی پلاریزه شهری", "Urban Polarized Sunglasses", 890_000),
    ("fashion", "کفش چرم رسمی دست‌دوز", "Handcrafted Leather Dress Shoes", 3_400_000),
    ("fashion", "شال نخی طرح هندسی", "Geometric Cotton Scarf", 480_000),
    ("fashion", "تیشرت پنبه‌ای یقه گرد پک دوتایی", "2-Pack Cotton Crew T-Shirt", 740_000),
    ("fashion", "کاپشن بادی ضدباد زمستانی", "Winter Windproof Puffer Jacket", 3_150_000),
    ("fashion", "ساعت مچی بند استیل کلاسیک", "Classic Steel Strap Watch", 2_750_000),
    ("fashion", "ست ورزشی باشگاهی تنفسی", "Breathable Gym Tracksuit", 1_620_000),
    ("fashion", "صندل طبی تابستانی", "Ergonomic Summer Sandals", 690_000),
    # beauty_health (14)
    ("beauty_health", "سرم ویتامین سی روشن‌کننده", "Vitamin C Brightening Serum", 680_000),
    ("beauty_health", "ضدآفتاب بی‌رنگ SPF50 سبک", "Invisible Lightweight SPF50 Sunscreen", 540_000),
    ("beauty_health", "ماسک مو ترمیم‌کننده آرگان", "Argan Repair Hair Mask", 490_000),
    ("beauty_health", "ریش‌تراش برقی ضدآب", "Waterproof Electric Trimmer", 2_650_000),
    ("beauty_health", "مسواک برقی اولتراسونیک", "Ultrasonic Electric Toothbrush", 2_150_000),
    ("beauty_health", "ادوپرفیوم ۱۰۰ میل چوبی", "100ml Woody Eau de Parfum", 2_450_000),
    ("beauty_health", "کرم مرطوب‌کننده هیالورونیک", "Hyaluronic Hydrating Cream", 620_000),
    ("beauty_health", "شامپو ضدریزش کافئین", "Caffeine Anti-Hairloss Shampoo", 360_000),
    ("beauty_health", "میسلارواتر پاک‌کننده پوست حساس", "Sensitive Skin Micellar Water", 310_000),
    ("beauty_health", "فشارسنج دیجیتال بازویی", "Digital Upper-Arm BP Monitor", 2_280_000),
    ("beauty_health", "تب‌سنج مادون قرمز بدون تماس", "Non-Contact IR Thermometer", 1_050_000),
    ("beauty_health", "ژل شستشوی صورت کنترل چربی", "Oil-Control Facial Cleanser", 390_000),
    ("beauty_health", "بالم لب ترمیم‌کننده پپتید", "Peptide Repair Lip Balm", 240_000),
    ("beauty_health", "اتو مو سرامیکی حرفه‌ای", "Ceramic Pro Hair Straightener", 2_190_000),
    # supermarket (14)
    ("supermarket", "قهوه اسپرسو دانه ۱ کیلوگرمی", "1kg Espresso Coffee Beans", 920_000),
    ("supermarket", "روغن زیتون فرابکر ۷۵۰ میل", "750ml Extra Virgin Olive Oil", 640_000),
    ("supermarket", "چای سیاه ممتاز گیلان ۵۰۰ گرم", "500g Premium Gilan Black Tea", 380_000),
    ("supermarket", "پودر لباسشویی ماشینی ۵ کیلویی", "5kg Machine Laundry Detergent", 460_000),
    ("supermarket", "عسل طبیعی کوهستان ۹۰۰ گرم", "900g Natural Mountain Honey", 790_000),
    ("supermarket", "بسته ۱۰ تایی ماکارونی سبوس‌دار", "10-Pack Whole Wheat Pasta", 390_000),
    ("supermarket", "مغز گردوی تازه ایرانی ۱ کیلو", "1kg Fresh Iranian Walnuts", 1_150_000),
    ("supermarket", "برنج هاشمی گیلان ۵ کیلوگرمی", "5kg Hashemi Gilan Rice", 1_350_000),
    ("supermarket", "قرص ماشین ظرفشویی ۴۰ عددی", "40-Count Dishwasher Tablets", 680_000),
    ("supermarket", "زعفران سرگل ممتاز مثقالی", "1-Mesghal Premium Saffron", 520_000),
    ("supermarket", "رب گوجه‌فرنگی شیشه‌ای پک ۶ تایی", "6-Pack Glass Jar Tomato Paste", 450_000),
    ("supermarket", "دستمال کاغذی اقتصادی بسته ۱۰ تایی", "10-Box Facial Tissue Pack", 490_000),
    ("supermarket", "شیره خرمای ارگانیک ۸۰۰ گرم", "800g Organic Date Syrup", 270_000),
    ("supermarket", "مایع ظرفشویی ۴ لیتری لیمو", "4L Lemon Dishwashing Liquid", 310_000),
    # sports_outdoor (12)
    ("sports_outdoor", "چادر مسافرتی ۴ نفره ضدآب", "4-Person Waterproof Camping Tent", 3_950_000),
    ("sports_outdoor", "مت یوگا و پیلاتس ۶ میلی‌متری", "6mm Non-Slip Yoga Mat", 650_000),
    ("sports_outdoor", "فلاسک استیل کوهنوردی ۱ لیتر", "1L Vacuum Steel Flask", 780_000),
    ("sports_outdoor", "ست دمبل متغیر ۲۰ کیلویی", "20kg Adjustable Dumbbell Set", 2_650_000),
    ("sports_outdoor", "کفش کوهنوردی نیم‌ساق گورتکس", "Mid-Cut Hiking Boots", 3_450_000),
    ("sports_outdoor", "چراغ قوه شارژی کمپینگ", "Rechargeable Camping Lantern", 590_000),
    ("sports_outdoor", "کیسه خواب چهارفصل الیاف سبک", "4-Season Lightweight Sleeping Bag", 2_250_000),
    ("sports_outdoor", "راکت بدمینتون کربن جفتی", "Carbon Badminton Racket Pair", 1_380_000),
    ("sports_outdoor", "طناب سرعتی بلبرینگی ورزشی", "Bearing Speed Jump Rope", 340_000),
    ("sports_outdoor", "کوله کوهنوردی ۵۰ لیتری", "50L Trekking Backpack", 2_890_000),
    ("sports_outdoor", "قمقمه ورزشی تریتان ۱ لیتری", "1L Tritan Sports Bottle", 360_000),
    ("sports_outdoor", "صندلی تاشو کمپینگ آلومینیومی", "Aluminum Folding Camp Chair", 1_120_000),
]

FIRST_NAMES_FA_EN = [
    ("علی", "Ali"), ("سارا", "Sara"), ("محمد", "Mohammad"), ("نگار", "Negar"),
    ("رضا", "Reza"), ("مریم", "Maryam"), ("حسین", "Hossein"), ("نازنین", "Nazanin"),
    ("مهدی", "Mehdi"), ("فاطمه", "Fatemeh"), ("امیر", "Amir"), ("الناز", "Elnaz"),
    ("پویا", "Pouya"), ("مینا", "Mina"), ("کیان", "Kian"), ("هانیه", "Hanieh"),
    ("سهراب", "Sohrab"), ("پریا", "Pariya"), ("آرش", "Arash"), ("شیوا", "Shiva"),
    ("بهرام", "Bahram"), ("ترانه", "Taraneh"), ("نیما", "Nima"), ("مهسا", "Mahsa"),
]

LAST_NAMES_FA_EN = [
    ("رضایی", "Rezaei"), ("حسینی", "Hosseini"), ("کریمی", "Karimi"), ("محمدی", "Mohammadi"),
    ("موسوی", "Mousavi"), ("احمدی", "Ahmadi"), ("جعفری", "Jafari"), ("صادقی", "Sadeghi"),
    ("اکبری", "Akbari"), ("قاسمی", "Ghasemi"), ("رحیمی", "Rahimi"), ("طاهری", "Taheri"),
    ("شریفی", "Sharifi"), ("نوری", "Nouri"), ("فرهادی", "Farhadi"), ("زارعی", "Zarei"),
    ("باقری", "Bagheri"), ("مرادی", "Moradi"), ("کاظمی", "Kazemi"), ("سلیمانی", "Soleimani"),
]

# Monthly order share weights (2025-04 to 2026-03)
# Engineered seasonal pattern: autumn uptick, Esfand/Pre-Norooz peak in 2026-02,
# followed by a realistic ~14% post-Norooz contraction in 2026-03.
MONTH_WEIGHTS = {
    "2025-04": 0.72,
    "2025-05": 0.76,
    "2025-06": 0.80,
    "2025-07": 0.84,
    "2025-08": 0.90,
    "2025-09": 0.98,
    "2025-10": 1.06,
    "2025-11": 1.18,  # Yalda / Black Friday campaigns
    "2025-12": 1.12,
    "2026-01": 1.16,
    "2026-02": 1.38,  # Esfand pre-Norooz peak
    "2026-03": 1.18,  # Post-Norooz contraction
}


def _month_category_weights(month: str) -> dict[str, float]:
    base = {
        "electronics": 0.24,
        "home_appliances": 0.18,
        "fashion": 0.22,
        "beauty_health": 0.13,
        "supermarket": 0.15,
        "sports_outdoor": 0.08,
    }
    if month == "2026-02":
        # Pre-Norooz electronics, home appliances, and fashion surge
        base["electronics"] = 0.29
        base["home_appliances"] = 0.22
        base["fashion"] = 0.23
        base["supermarket"] = 0.10
        base["beauty_health"] = 0.10
        base["sports_outdoor"] = 0.06
    elif month == "2026-03":
        # Post-peak contraction concentrated in electronics & home_appliances
        base["electronics"] = 0.19
        base["home_appliances"] = 0.13
        base["fashion"] = 0.22
        base["supermarket"] = 0.20
        base["beauty_health"] = 0.15
        base["sports_outdoor"] = 0.11
    return base


def _weighted_choice(rng: random.Random, items: list, weights: list[float]):
    return rng.choices(items, weights=weights, k=1)[0]


def seed_database(db_path: Path = DEFAULT_DB_PATH) -> dict[str, int]:
    rng = random.Random(SEED)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    conn.executescript(SCHEMA_SQL)

    # 1. Delivery Zones
    zone_rows = []
    zone_meta: dict[int, tuple] = {}
    for idx, z in enumerate(ZONES, start=1):
        code, name_en, name_fa, region_group, sla_hours, base_ship, weight, delay_prob = z
        zone_rows.append((idx, code, name_en, name_fa, region_group, sla_hours, base_ship))
        zone_meta[idx] = {
            "code": code,
            "sla_hours": sla_hours,
            "base_ship": base_ship,
            "weight": weight,
            "delay_prob": delay_prob,
        }
    conn.executemany(
        """INSERT INTO delivery_zones
           (zone_id, zone_code, zone_name_en, zone_name_fa, region_group, sla_hours, base_shipping_toman)
           VALUES (?,?,?,?,?,?,?)""",
        zone_rows,
    )

    # 2. Customers (1,800 synthetic profiles with ~44%+ repeat probability via skewed customer sampling)
    num_customers = 1800
    customer_rows = []
    customer_zone: dict[int, int] = {}
    customer_weights: list[float] = []
    zone_ids = list(zone_meta.keys())
    zone_weights = [zone_meta[z]["weight"] for z in zone_ids]

    for cid in range(1, num_customers + 1):
        fn_fa, fn_en = rng.choice(FIRST_NAMES_FA_EN)
        ln_fa, ln_en = rng.choice(LAST_NAMES_FA_EN)
        zid = _weighted_choice(rng, zone_ids, zone_weights)
        r_seg = rng.random()
        if r_seg < 0.14:
            seg = "vip"
            cw = 5.5
        elif r_seg < 0.48:
            seg = "loyal"
            cw = 2.8
        else:
            seg = "retail"
            cw = 0.75
        signup_offset = rng.randint(0, 320)
        signup = (START_DATE - timedelta(days=rng.randint(30, 360)) + timedelta(days=signup_offset))
        if signup > REFERENCE_DATE - timedelta(days=5):
            signup = REFERENCE_DATE - timedelta(days=rng.randint(5, 60))
        customer_rows.append((
            cid,
            f"PKC-{cid:04d}",
            f"{fn_fa} {ln_fa}",
            f"{fn_en} {ln_en}",
            seg,
            zid,
            signup.isoformat(),
        ))
        customer_zone[cid] = zid
        customer_weights.append(cw)

    conn.executemany(
        """INSERT INTO customers
           (customer_id, customer_code, full_name_fa, full_name_en, segment, zone_id, signup_date)
           VALUES (?,?,?,?,?,?,?)""",
        customer_rows,
    )

    # 3. Products (85 products across 6 categories)
    product_rows = []
    products_by_cat: dict[str, list[dict]] = {c: [] for c in CATEGORIES}
    for pid, (cat_code, name_fa, name_en, price) in enumerate(PRODUCT_TEMPLATES, start=1):
        cat_fa, cat_en = CATEGORIES[cat_code]
        margin_ratio = rng.uniform(0.58, 0.78)
        cost = int(round(price * margin_ratio / 1000.0) * 1000)
        sku = f"PK-{cat_code[:3].upper()}-{pid:03d}"
        product_rows.append((pid, sku, name_fa, name_en, cat_code, cat_fa, cat_en, price, cost))
        products_by_cat[cat_code].append({
            "product_id": pid,
            "category_code": cat_code,
            "unit_price": price,
            "return_bias": 1.0,
        })

    # Make specific products noticeably higher return candidates for rich operational insights
    # (e.g., running sneakers, slim-fit jeans, wireless earbuds, air fryer)
    for cat_list in products_by_cat.values():
        for idx_p, prod in enumerate(cat_list):
            if idx_p in (0, 2) and prod["category_code"] == "fashion":
                prod["return_bias"] = 2.6
            elif idx_p == 0 and prod["category_code"] == "electronics":
                prod["return_bias"] = 2.1
            elif idx_p == 1 and prod["category_code"] == "home_appliances":
                prod["return_bias"] = 1.9

    conn.executemany(
        """INSERT INTO products
           (product_id, sku, product_name_fa, product_name_en, category_code, category_fa, category_en, unit_price_toman, unit_cost_toman)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        product_rows,
    )

    # Precompute all dates in [2025-04-01, 2026-03-31] with monthly weights
    all_dates: list[date] = []
    date_weights: list[float] = []
    cur = START_DATE
    while cur <= REFERENCE_DATE:
        m = cur.strftime("%Y-%m")
        w = MONTH_WEIGHTS[m]
        # Slight weekend (Thu/Fri in Iran) online shopping boost
        if cur.weekday() in (3, 4):
            w *= 1.12
        all_dates.append(cur)
        date_weights.append(w)
        cur += timedelta(days=1)

    # Assign orders across dates deterministically
    sampled_dates = rng.choices(all_dates, weights=date_weights, k=TOTAL_ORDERS)
    sampled_dates.sort()

    customer_ids = list(range(1, num_customers + 1))
    channels = ["mobile_app", "web", "marketplace"]
    channel_weights = [0.56, 0.29, 0.15]
    payment_methods = ["online_gateway", "wallet", "bnpl", "cod"]
    payment_weights = [0.58, 0.17, 0.15, 0.10]
    carriers = ["ParsPost", "TipaxPro", "KalaExpress", "JetBar"]

    orders_rows = []
    items_rows = []
    payments_rows = []
    shipments_rows = []
    returns_rows = []

    item_id = 1
    payment_id = 1
    shipment_id = 1
    return_id = 1

    cat_keys = list(CATEGORIES.keys())
    cat_return_prob = {
        "fashion": 0.165,
        "electronics": 0.095,
        "home_appliances": 0.082,
        "sports_outdoor": 0.070,
        "beauty_health": 0.045,
        "supermarket": 0.022,
    }
    cat_return_reasons = {
        "fashion": [("size_mismatch", 0.58), ("changed_mind", 0.22), ("not_as_described", 0.15), ("defective", 0.05)],
        "electronics": [("defective", 0.46), ("not_as_described", 0.24), ("damaged_in_transit", 0.18), ("changed_mind", 0.12)],
        "home_appliances": [("damaged_in_transit", 0.42), ("defective", 0.36), ("not_as_described", 0.14), ("changed_mind", 0.08)],
        "sports_outdoor": [("size_mismatch", 0.34), ("damaged_in_transit", 0.28), ("not_as_described", 0.22), ("changed_mind", 0.16)],
        "beauty_health": [("damaged_in_transit", 0.45), ("not_as_described", 0.35), ("changed_mind", 0.20)],
        "supermarket": [("damaged_in_transit", 0.62), ("not_as_described", 0.26), ("defective", 0.12)],
    }

    for oid, odate in enumerate(sampled_dates, start=1):
        omonth = odate.strftime("%Y-%m")
        cid = _weighted_choice(rng, customer_ids, customer_weights)
        zid = customer_zone[cid] if rng.random() < 0.94 else _weighted_choice(rng, zone_ids, zone_weights)
        zinfo = zone_meta[zid]
        channel = _weighted_choice(rng, channels, channel_weights)

        # Build 1 to 3 items per order
        num_items = _weighted_choice(rng, [1, 2, 3], [0.52, 0.34, 0.14])
        cat_w_map = _month_category_weights(omonth)
        cat_w = [cat_w_map[c] for c in cat_keys]

        order_gross = 0
        order_discount = 0
        order_items_tmp = []
        chosen_pids = set()

        for _ in range(num_items):
            cat = _weighted_choice(rng, cat_keys, cat_w)
            candidates = products_by_cat[cat]
            prod = rng.choice(candidates)
            if prod["product_id"] in chosen_pids and len(candidates) > 1:
                prod = rng.choice(candidates)
            chosen_pids.add(prod["product_id"])

            qty = 1 if prod["unit_price"] >= 2_000_000 else _weighted_choice(rng, [1, 2, 3], [0.68, 0.24, 0.08])
            line_gross = prod["unit_price"] * qty
            disc_rate = _weighted_choice(rng, [0.0, 0.05, 0.10, 0.15], [0.58, 0.20, 0.15, 0.07])
            if omonth in ("2025-11", "2026-02"):
                disc_rate = min(0.20, disc_rate + (0.05 if rng.random() < 0.45 else 0.0))
            line_disc = int(round(line_gross * disc_rate / 1000.0) * 1000)
            line_total = line_gross - line_disc

            order_gross += line_gross
            order_discount += line_disc
            order_items_tmp.append((item_id, oid, prod, qty, prod["unit_price"], line_disc, line_total))
            item_id += 1

        # Free shipping threshold at 2,500,000 Toman
        shipping_fee = 0 if (order_gross - order_discount) >= 2_500_000 else zinfo["base_ship"]
        order_net = (order_gross - order_discount) + shipping_fee

        # Order status
        days_since_ref = (REFERENCE_DATE - odate).days
        if days_since_ref <= 2 and rng.random() < 0.45:
            status = "processing"
        elif rng.random() < 0.055:
            status = "cancelled"
        else:
            # Determine if returned based on primary item category
            primary_prod = order_items_tmp[0][2]
            p_ret = min(0.32, cat_return_prob[primary_prod["category_code"]] * primary_prod["return_bias"])
            status = "returned" if rng.random() < p_ret else "completed"

        order_num = f"PK-{odate.strftime('%y%m')}-{oid:05d}"
        orders_rows.append((
            oid, order_num, cid, zid, odate.isoformat(), omonth,
            status, channel, order_gross, order_discount, shipping_fee, order_net
        ))

        for it_tuple in order_items_tmp:
            it_id, _, prod, qty, up, ld, lt = it_tuple
            items_rows.append((it_id, oid, prod["product_id"], qty, up, ld, lt))

        # Payment
        pmethod = _weighted_choice(rng, payment_methods, payment_weights)
        order_ts = datetime(odate.year, odate.month, odate.day, rng.randint(8, 22), rng.randint(0, 59))
        if status == "cancelled":
            pstatus = "failed" if pmethod != "cod" and rng.random() < 0.6 else "refunded"
            paid_amt = 0 if pstatus == "failed" else order_net
        elif status == "returned":
            pstatus = "refunded"
            paid_amt = order_net
        elif status == "processing" and pmethod == "cod":
            pstatus = "pending"
            paid_amt = 0
        else:
            pstatus = "paid"
            paid_amt = order_net
        payments_rows.append((
            payment_id, oid, pmethod, pstatus, paid_amt,
            (order_ts + timedelta(minutes=rng.randint(1, 15))).strftime("%Y-%m-%dT%H:%M:%S")
        ))
        payment_id += 1

        # Shipment
        if zinfo["code"] in ("tehran_central", "tehran_suburbs"):
            carrier = _weighted_choice(rng, ["JetBar", "KalaExpress", "TipaxPro", "ParsPost"], [0.42, 0.33, 0.15, 0.10])
        elif zinfo["code"] in ("ahvaz_south", "rasht_north"):
            carrier = _weighted_choice(rng, ["ParsPost", "TipaxPro", "KalaExpress"], [0.50, 0.35, 0.15])
        else:
            carrier = _weighted_choice(rng, ["KalaExpress", "TipaxPro", "ParsPost"], [0.40, 0.35, 0.25])

        sla_h = zinfo["sla_hours"]
        dispatch_dt = order_ts + timedelta(hours=rng.randint(3, 18))
        promised_dt = dispatch_dt + timedelta(hours=sla_h)

        if status == "cancelled":
            shipments_rows.append((
                shipment_id, oid, zid, carrier,
                dispatch_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                promised_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                None, None, sla_h, 0, 0.0, "cancelled"
            ))
        elif status == "processing":
            shipments_rows.append((
                shipment_id, oid, zid, carrier,
                dispatch_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                promised_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                None, None, sla_h, 0, 0.0, "in_transit"
            ))
        else:
            # Delivered
            delay_p = zinfo["delay_prob"]
            if omonth == "2026-02":
                delay_p = min(0.45, delay_p * 1.25)  # Pre-Norooz carrier congestion
            if carrier == "ParsPost":
                delay_p = min(0.48, delay_p * 1.18)
            elif carrier == "JetBar":
                delay_p = max(0.02, delay_p * 0.65)

            delayed = 1 if rng.random() < delay_p else 0
            if delayed:
                extra_h = round(rng.uniform(4.0, sla_h * 0.85), 1)
                deliv_h = round(sla_h + extra_h, 1)
                delay_h = extra_h
            else:
                deliv_h = round(rng.uniform(max(6.0, sla_h * 0.35), sla_h * 0.96), 1)
                delay_h = 0.0

            deliv_dt = dispatch_dt + timedelta(hours=deliv_h)
            shipments_rows.append((
                shipment_id, oid, zid, carrier,
                dispatch_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                promised_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                deliv_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                deliv_h, sla_h, delayed, delay_h, "delivered"
            ))
        shipment_id += 1

        # Returns (only for status == 'returned')
        if status == "returned":
            # Return 1 item (or occasionally 2 items to test 1:N join fan-out handling!)
            ret_items = order_items_tmp[:1] if (len(order_items_tmp) == 1 or rng.random() < 0.82) else order_items_tmp[:2]
            for it_tuple in ret_items:
                it_id, _, prod, _, _, _, line_total = it_tuple
                reasons_spec = cat_return_reasons[prod["category_code"]]
                reason = _weighted_choice(rng, [r[0] for r in reasons_spec], [r[1] for r in reasons_spec])
                ret_status = _weighted_choice(rng, ["refunded", "approved", "rejected"], [0.80, 0.14, 0.06])
                refund_amt = 0 if ret_status == "rejected" else line_total
                ret_date = min(REFERENCE_DATE, odate + timedelta(days=rng.randint(3, 14)))
                returns_rows.append((
                    return_id, oid, it_id, prod["product_id"],
                    ret_date.isoformat(), reason, ret_status, refund_amt
                ))
                return_id += 1

    conn.executemany(
        """INSERT INTO orders
           (order_id, order_number, customer_id, zone_id, order_date, order_month, status, channel,
            gross_amount_toman, discount_toman, shipping_fee_toman, net_amount_toman)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        orders_rows,
    )
    conn.executemany(
        """INSERT INTO order_items
           (item_id, order_id, product_id, quantity, unit_price_toman, discount_toman, line_total_toman)
           VALUES (?,?,?,?,?,?,?)""",
        items_rows,
    )
    conn.executemany(
        """INSERT INTO payments
           (payment_id, order_id, payment_method, payment_status, paid_amount_toman, paid_at)
           VALUES (?,?,?,?,?,?)""",
        payments_rows,
    )
    conn.executemany(
        """INSERT INTO shipments
           (shipment_id, order_id, zone_id, carrier, dispatched_at, promised_delivery_at,
            delivered_at, delivery_hours, sla_hours, is_delayed, delay_hours, shipment_status)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        shipments_rows,
    )
    conn.executemany(
        """INSERT INTO returns
           (return_id, order_id, item_id, product_id, return_date, return_reason, return_status, refund_amount_toman)
           VALUES (?,?,?,?,?,?,?,?)""",
        returns_rows,
    )

    conn.commit()
    counts = {
        "delivery_zones": len(zone_rows),
        "customers": len(customer_rows),
        "products": len(product_rows),
        "orders": len(orders_rows),
        "order_items": len(items_rows),
        "payments": len(payments_rows),
        "shipments": len(shipments_rows),
        "returns": len(returns_rows),
    }
    conn.close()
    return counts


if __name__ == "__main__":
    summary = seed_database()
    print("Seeded DataPilot AI synthetic database at:", DEFAULT_DB_PATH)
    for k, v in summary.items():
        print(f"  {k}: {v:,}")
