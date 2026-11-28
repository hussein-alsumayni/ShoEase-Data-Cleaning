"""
ShopEase - تنظيف جاهز للتحليل (pandas + numpy فقط)
Usage (from the repo root):
    python src/clean_shopease.py                    # default raw file
    python src/clean_shopease.py path/to/file.csv   # any other file
Output: data/cleaned/shopease_cleaned.csv  (نفس الـ 16 عمودًا الأصلية فقط)
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FILE_NAME = sys.argv[1] if len(sys.argv) > 1 else ROOT / "data/raw/shopease_dirty_medium.csv"
OUT_NAME = ROOT / "data/cleaned/shopease_cleaned.csv"
OUT_NAME.parent.mkdir(parents=True, exist_ok=True)
REPORT = []                                   # (الخطوة, عدد الصفوف المتأثرة)
def log(step, n): REPORT.append((step, int(n)))

# ───────── 1) القراءة (كل شيء نص حتى لا يتغير أي شيء قبل الفحص) ─────────
df = pd.read_csv("shopease_dirty_medium.csv", dtype=str, keep_default_na=False)
COLS = list(df.columns)
n0 = len(df)

# ───────── 2) توحيد "لا شيء" إلى NaN ─────────
MISSING = {"", "null", "n/a", "na", "nan", "none", "not available"}
for c in COLS:
    s = df[c].str.strip()
    df[c] = s.mask(s.str.lower().isin(MISSING), np.nan)

# ───────── 3) النصوص ─────────
df["Gender"] = df["Gender"].str.lower().map({"m": "Male", "male": "Male", "f": "Female", "female": "Female"})
for c in ["City", "Category", "Product", "PaymentMethod"]:
    df[c] = df[c].str.title()
df["OrderStatus"] = df["OrderStatus"].str.lower().replace({"cancelled": "canceled"})

# ───────── 4) الأرقام ─────────
for c in ["CustomerAge", "Quantity", "UnitPrice", "Rating", "TotalAmount"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
d = df["Discount"]
is_pct = d.str.endswith("%", na=False)
d_num = pd.to_numeric(d.str.rstrip("%"), errors="coerce")
df["Discount"] = np.where(is_pct, d_num / 100, d_num)           # "10%" → 0.10

# ───────── 5) التواريخ (صيغة صريحة لكل نوع) ─────────
s = df["OrderDate"]
parsed = pd.to_datetime(s, format="%Y-%m-%d %H:%M:%S", errors="coerce")
for fmt in ["%d/%m/%Y", "%d-%m-%Y", "%b %d %Y"]:
    parsed = parsed.fillna(pd.to_datetime(s, format=fmt, errors="coerce"))
df["OrderDate"] = parsed
df["DeliveryDate"] = pd.to_datetime(df["DeliveryDate"], format="%Y-%m-%d %H:%M:%S", errors="coerce")

# ───────── 6) المكررات ─────────
df = df.drop_duplicates().reset_index(drop=True)
log("حذف صفوف مكررة تمامًا", n0 - len(df))

# ───────── 7) الإصلاح بالاستنتاج من أعمدة مرتبطة ─────────
# 7.1 UnitPrice <= 0 : سعر المنتج ثابت في البيانات → نأخذه من المنتج نفسه
good = df[df.UnitPrice > 0]
price_of = good.groupby("Product").UnitPrice.agg(lambda x: x.mode().iloc[0])
bad_p = (df.UnitPrice <= 0) | df.UnitPrice.isna()
fix = df.loc[bad_p, "Product"].map(price_of)
df.loc[bad_p, "UnitPrice"] = fix.where(fix.notna(), df.loc[bad_p, "UnitPrice"])
log("UnitPrice (0 / سالب) ← سعر المنتج المعتاد", (fix.notna()).sum())

# 7.2 Product مفقود : (Category + UnitPrice) يحدد المنتج بشكل وحيد
g = good.dropna(subset=["Product"]).groupby(["Category", "UnitPrice"]).Product.agg(["nunique", "first"])
lookup = g[g["nunique"] == 1]["first"]
miss_prod = df.Product.isna() & (df.UnitPrice > 0)
keys = pd.MultiIndex.from_frame(df.loc[miss_prod, ["Category", "UnitPrice"]])
rec = pd.Series(lookup.reindex(keys).values, index=df.index[miss_prod])
df.loc[rec.index, "Product"] = rec
log("Product مفقود ← من (Category + UnitPrice)", rec.notna().sum())

# 7.3 Quantity <= 0 : الكمية = Total ÷ (Price × (1 − Discount)) إذا كانت عددًا صحيحًا 1..4
bad_q = (df.Quantity <= 0) | df.Quantity.isna()
q_imp = df.TotalAmount / (df.UnitPrice * (1 - df.Discount))
ok_q = bad_q & ((q_imp - q_imp.round()).abs() < 0.01) & q_imp.round().between(1, 4)
df.loc[ok_q, "Quantity"] = q_imp[ok_q].round()
log("Quantity (0 / سالب) ← من TotalAmount", ok_q.sum())
still = (df.Quantity <= 0) | df.Quantity.isna()
neg = still & (df.Quantity < 0)
df.loc[neg, "Quantity"] = df.loc[neg, "Quantity"].abs()
log("Quantity سالب متبقٍ ← القيمة المطلقة", neg.sum())
zero = (df.Quantity <= 0) | df.Quantity.isna()
df.loc[zero, "Quantity"] = 1
log("Quantity صفر متبقٍ ← 1 (الوسيط)", zero.sum())

# 7.4 Discount مفقود : نستنتجه من الإجمالي إذا طابق نسبة قياسية
allowed = np.array([0, .05, .1, .15, .2])
d_imp = 1 - df.TotalAmount / (df.Quantity * df.UnitPrice)
d_round = pd.Series(allowed[np.abs(d_imp.values[:, None] - allowed).argmin(axis=1)], index=df.index)
ok_d = df.Discount.isna() & ((d_imp - d_round).abs() < 0.002)
df.loc[ok_d, "Discount"] = d_round[ok_d]
log("Discount مفقود ← من TotalAmount", ok_d.sum())
rest = df.Discount.isna()
df.loc[rest, "Discount"] = df.Discount.mode().iloc[0]
log("Discount مفقود متبقٍ ← الأكثر تكرارًا", rest.sum())

# 7.5 TotalAmount لا يطابق المعادلة → نعيد حسابه
expected = (df.Quantity * df.UnitPrice * (1 - df.Discount)).round(1)
bad_t = (df.TotalAmount - expected).abs() > 0.1
df.loc[bad_t, "TotalAmount"] = expected[bad_t]
log("TotalAmount لا يطابق Qty×Price×(1−Disc) ← أُعيد حسابه", bad_t.sum())

# 7.6 Product ما زال مفقودًا
rest = df.Product.isna(); df.loc[rest, "Product"] = "Unknown"
log("Product متبقٍ ← Unknown", rest.sum())

# 7.7 CustomerAge: قيم مستحيلة → مفقود ثم الوسيط
bad_a = (df.CustomerAge < 15) | (df.CustomerAge > 100)
df.loc[bad_a, "CustomerAge"] = np.nan
log("CustomerAge مستحيل (<15 أو >100) → مفقود", bad_a.sum())
m = df.CustomerAge.isna()
df.loc[m, "CustomerAge"] = df.CustomerAge.median()
log("CustomerAge مفقود ← الوسيط", m.sum())

# 7.8 نصوص لا يمكن استنتاجها
for c in ["CustomerID", "City", "PaymentMethod"]:
    m = df[c].isna(); df.loc[m, c] = "Unknown"
    log(f"{c} مفقود ← Unknown", m.sum())

# 7.9 التواريخ
m = df.OrderDate.isna()
df = df[~m].reset_index(drop=True)
log("حذف صفوف OrderDate غير معروف (not available)", m.sum())
delivered = df.OrderStatus == "delivered"
m = df.DeliveryDate < df.OrderDate
df.loc[m, "DeliveryDate"] = pd.NaT
log("DeliveryDate قبل OrderDate (مستحيل) → يُقدَّر مع المفقود", m.sum())

# 7.10 DeliveryDate لطلبات delivered : OrderDate + الوسيط المعتاد (نفس الساعة، كما في البيانات)
typical_days = (df.DeliveryDate - df.OrderDate)[delivered].dt.days.median()
est = df.OrderDate + pd.Timedelta(days=typical_days)
m = delivered & df.DeliveryDate.isna()
df.loc[m, "DeliveryDate"] = est[m]
log(f"DeliveryDate مفقود لطلب delivered ← OrderDate + {typical_days:.0f} أيام (الوسيط)", m.sum())
# pending / canceled لم يُسلَّم أصلًا: تاريخ مختلق سيكون غير منطقي → نص صريح
m = df.DeliveryDate.isna()
df["DeliveryDate"] = df.DeliveryDate.dt.strftime("%Y-%m-%d %H:%M:%S")
df.loc[m, "DeliveryDate"] = "Not Delivered"
log("DeliveryDate لطلب pending/canceled ← 'Not Delivered'", m.sum())

# 7.11 Rating: خارج 1-5 → مفقود، ثم وسيط المنتج لطلبات delivered
m = df.Rating.notna() & ~df.Rating.between(1, 5)
df.loc[m, "Rating"] = np.nan
log("Rating خارج 1-5 → مفقود ثم يُقدَّر", m.sum())
prod_med = df.groupby("Product").Rating.transform("median").fillna(df.Rating.median()).round()
m = delivered & df.Rating.isna()
df.loc[m, "Rating"] = prod_med[m]
log("Rating مفقود لطلب delivered ← وسيط المنتج", m.sum())
m = df.Rating.isna()
df.loc[m, "Rating"] = 0
log("Rating لطلب pending/canceled ← 0 (= لا تقييم)", m.sum())
df["Rating"] = df.Rating.astype(int)

# ───────── 8) الأنواع النهائية ─────────
df["CustomerAge"] = df.CustomerAge.round().astype(int)
df["Quantity"] = df.Quantity.astype(int)
df = df[COLS]

# ───────── 9) تحقق ─────────
assert df.shape[1] == 16
assert set(df.Gender) <= {"Male", "Female"} and set(df.OrderStatus) <= {"delivered", "pending", "canceled"}
assert df.Discount.between(0, 1).all() and (df.Quantity > 0).all() and (df.UnitPrice > 0).all()
assert ((df.TotalAmount - df.Quantity * df.UnitPrice * (1 - df.Discount)).abs() <= 0.1).all()
assert df.isna().sum().sum() == 0 and not (df.astype(str).apply(lambda c: c.str.strip()) == "").any().any()

print(f"{n0} → {len(df)} صف | {df.shape[1]} عمود\n")
for step, n in REPORT: print(f"{n:>6}  {step}")
print("\nقيم مفقودة:", int(df.isna().sum().sum()), "| Rating = 0 (لا تقييم):", int((df.Rating == 0).sum()), "| Not Delivered:", int((df.DeliveryDate == "Not Delivered").sum()))
df.to_csv(OUT_NAME, index=False)
print("\nتم الحفظ →", OUT_NAME)
