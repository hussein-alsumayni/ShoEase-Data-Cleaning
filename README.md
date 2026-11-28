<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:2c5364,100:00c6ff&height=200&section=header&text=ShopEase%20Data%20Cleaning&fontSize=44&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=Dirty%20data%20%E2%86%92%20Clean%20data%20with%20Pandas%20and%20NumPy&descAlignY=60&descSize=18" width="100%" alt="header"/>

<p>
<img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
<img src="https://img.shields.io/badge/Pandas-2.x-150458?style=for-the-badge&logo=pandas&logoColor=white" alt="Pandas"/>
<img src="https://img.shields.io/badge/NumPy-1.24%2B-013243?style=for-the-badge&logo=numpy&logoColor=white" alt="NumPy"/>
<img src="https://img.shields.io/badge/Rows-10,020-00c6ff?style=for-the-badge" alt="Rows"/>
<img src="https://img.shields.io/badge/Level-Beginner%20%E2%86%92%20Intermediate-2ea44f?style=for-the-badge" alt="Level"/>
</p>

<h3>A hands-on practice dataset: 10,020 messy e-commerce orders, one script to clean them.</h3>

<a href="#-quick-start"><b>Quick Start</b></a> &nbsp;•&nbsp;
<a href="#-whats-dirty"><b>What's Dirty</b></a> &nbsp;•&nbsp;
<a href="#-before--after"><b>Before / After</b></a> &nbsp;•&nbsp;
<a href="#-project-structure"><b>Structure</b></a>

</div>

<br/>

## 📊 At a Glance

<div align="center">
<table>
  <tr>
    <td align="center"><h2>10,020</h2>raw rows</td>
    <td align="center"><h2>16</h2>columns</td>
    <td align="center"><h2>9,990</h2>analysis-ready rows</td>
    <td align="center"><h2>0</h2>missing values</td>
  </tr>
</table>
</div>

## 🧪 What's Dirty

<table>
  <thead>
    <tr><th>Area</th><th>Problem injected</th><th>How it is handled</th></tr>
  </thead>
  <tbody>
    <tr><td>🔤 <b>Text</b></td><td>Extra spaces, UPPER / lower case, <code>m</code>/<code>f</code>, <code>cancelled</code> vs <code>canceled</code></td><td><code>str.strip()</code>, <code>str.title()</code>, <code>map()</code></td></tr>
    <tr><td>🕳️ <b>Missing</b></td><td>Empty strings, <code>null</code>, <code>N/A</code>, <code>not available</code></td><td>Inferred from related columns when possible, else <code>Unknown</code> / median</td></tr>
    <tr><td>🏷️ <b>Discount</b></td><td>Mixed <code>0.1</code> and <code>10%</code></td><td>Converted to a 0–1 float with <code>np.where</code></td></tr>
    <tr><td>📅 <b>Dates</b></td><td>4 formats: ISO, <code>DD/MM/YYYY</code>, <code>DD-MM-YYYY</code>, <code>Mar 24 2026</code></td><td>Explicit <code>pd.to_datetime(format=…)</code> per format</td></tr>
    <tr><td>⚠️ <b>Outliers</b></td><td>Negative / zero quantity &amp; price, age 150, rating 0 or 6</td><td>Restored from the product price / <code>TotalAmount</code>; impossible ages and ratings re-estimated</td></tr>
    <tr><td>🔗 <b>Logic</b></td><td>Delivery before order, delivered without a date, total ≠ qty × price × (1 − discount)</td><td>Total recomputed; impossible delivery dates re-estimated</td></tr>
    <tr><td>♊ <b>Duplicates</b></td><td>20 exact duplicate rows</td><td><code>drop_duplicates()</code>; 10 rows with unknown <code>OrderDate</code> removed</td></tr>
  </tbody>
</table>

## 🔄 Before → After

<table>
  <thead><tr><th>Column</th><th>🧼 Raw</th><th>✨ Cleaned</th></tr></thead>
  <tbody>
<tr><td><b>OrderDate</b></td><td><code>&quot;25/01/2026&quot;</code></td><td><code>2026-01-25 00:00:00</code></td></tr>
<tr><td><b>Gender</b></td><td><code>&quot;MALE&quot;</code></td><td><code>Male</code></td></tr>
<tr><td><b>Discount</b></td><td><code>&quot;5%&quot;</code></td><td><code>0.05</code></td></tr>
<tr><td><b>PaymentMethod</b></td><td><code>&quot;mastercard&quot;</code></td><td><code>Mastercard</code></td></tr>
  </tbody>
</table>

> Only the columns that changed are shown, from a real row from the dataset (OrderID <code>15370</code>).

## 🚀 Quick Start

```bash
git clone https://github.com/<al-sumayni>/shopease-data-cleaning.git
cd shopease-data-cleaning
pip install pandas numpy

python src/clean_shopease.py                      # clean the default raw file
python src/clean_shopease.py path/to/your.csv     # or any file with the same columns
```

Output → `data/cleaned/shopease_cleaned.csv`

<details>
<summary><b>🧩 Use it inside your own code</b></summary>

```python
import pandas as pd

df = pd.read_csv("data/raw/shopease_dirty_medium.csv", dtype=str, keep_default_na=False)
# dtype=str  → pandas does not change anything before you inspect it
```
</details>

## 🗂️ Project Structure

```text
shopease-data-cleaning/
├── data/
│   ├── raw/shopease_dirty_medium.csv      # messy input  (10,020 × 16)
│   └── cleaned/shopease_cleaned.csv       # analysis-ready (9,990 × 16)
├── src/
│   └── clean_shopease.py                  # the cleaning pipeline
└── README.md
```

## ✅ What "analysis-ready" means here

<table>
  <tr><th>Column</th><th>Fix</th></tr>
  <tr><td><code>UnitPrice</code> (0 / negative)</td><td>Restored from the product's usual price</td></tr>
  <tr><td><code>Product</code> (missing)</td><td>Recovered from <code>Category + UnitPrice</code> (unique pair)</td></tr>
  <tr><td><code>Quantity</code> (0 / negative)</td><td>Recomputed from <code>TotalAmount ÷ (Price × (1 − Discount))</code></td></tr>
  <tr><td><code>Discount</code> (missing)</td><td>Inferred from <code>TotalAmount</code> (matches a standard rate)</td></tr>
  <tr><td><code>TotalAmount</code> (mismatch)</td><td>Recomputed as <code>Qty × Price × (1 − Discount)</code></td></tr>
  <tr><td><code>CustomerAge</code></td><td>Impossible values → missing → median</td></tr>
  <tr><td><code>CustomerID</code>, <code>City</code>, <code>PaymentMethod</code></td><td><code>Unknown</code> (cannot be inferred)</td></tr>
  <tr><td><code>DeliveryDate</code></td><td>Delivered orders: <code>OrderDate</code> + median delivery time (same hour). Pending / canceled: <code>Not Delivered</code></td></tr>
  <tr><td><code>Rating</code></td><td>Delivered orders: median rating of the product. Pending / canceled: <code>0</code> (= not rated, exclude when averaging)</td></tr>
</table>

<br/>

<div align="center">

**Suspicious values are flagged, never silently "fixed". Integrity first.** 🛡️

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:00c6ff,50:2c5364,100:0f2027&height=100&section=footer" width="100%" alt="footer"/>

</div>
