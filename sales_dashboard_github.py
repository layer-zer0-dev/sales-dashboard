import os
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# ---------- 日本語フォント自動設定 ----------
def set_japanese_font():
    # 優先候補（環境に合わせて追加可）
    candidates = ["Meiryo", "Yu Gothic", "MS Gothic", "Noto Sans CJK JP", "IPAPGothic"]
    found = None
    for cand in candidates:
        for fpath in fm.findSystemFonts():
            if cand.lower() in fpath.lower():
                try:
                    font_name = fm.FontProperties(fname=fpath).get_name()
                    plt.rcParams["font.family"] = font_name
                    plt.rcParams["font.size"] = 11
                    plt.rcParams["axes.unicode_minus"] = False
                    found = font_name
                    break
                except Exception:
                    continue
        if found:
            break
    if not found:
        st.warning("日本語フォントが見つかりませんでした。表示がおかしい場合は Meiryo 等をインストールしてください。")

set_japanese_font()

# ---------- 設定 ----------
st.title("売上データ分析アプリ（固定CSVをリポジトリから読み込み）")

# デフォルトのCSVパス（リポジトリ内に置いておく想定）
DEFAULT_CSV_PATH = os.path.join("data", "sales_data_sample.csv")

# 1) まずリポジトリ内の固定ファイルを読み込もうとする
df = None
if os.path.exists(DEFAULT_CSV_PATH):
    try:
        df = pd.read_csv(DEFAULT_CSV_PATH, encoding="utf-8-sig")
        st.success(f"リポジトリ内のデータを読み込みました： {DEFAULT_CSV_PATH}")
    except Exception as e:
        st.error(f"CSVの読み込みに失敗しました（{e}）")

# 2) ユーザーが別ファイルをアップロードしたらそちらを優先
uploaded_file = st.file_uploader("（任意）別のCSVをアップロードして上書き表示する場合はここにアップロード", type="csv")
if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file, encoding="utf-8-sig")
        st.info("アップロードしたCSVで表示しています（ローカルファイルは置き換えられません）。")
    except Exception as e:
        st.error(f"アップロードCSVの読み込みに失敗しました（{e}）")

# 3) データがない場合は案内
if df is None:
    st.info("リポジトリ内に data/sales_data_sample.csv が見つかりません。\\\n"
            "・まずは GitHub リポジトリに CSV を置く（推奨）か、\\\n"
            "・ここでファイルをアップロードしてください。")
    st.stop()

# 4) データプレビュー
st.subheader("📄 データプレビュー（先頭5行）")
st.dataframe(df.head())

# 5) 日付処理と月列の作成
df["日付"] = pd.to_datetime(df["日付"])
df["月"] = df["日付"].dt.to_period("M").astype(str)

# 6) 顧客フィルタ
customers = df["顧客名"].unique().tolist()
selected_customer = st.selectbox("顧客を選択してください", ["すべて"] + sorted(customers))

filtered_df = df if selected_customer == "すべて" else df[df["顧客名"] == selected_customer]

# 7) 月ごとの売上集計（表）
monthly_sales = filtered_df.groupby("月")["売上額"].sum().reset_index()
st.subheader("📊 月ごとの売上額合計（表）")
st.dataframe(monthly_sales)

# 8) 月ごとの棒グラフ（matplotlib + st.pyplot）
st.subheader("📈 月ごとの売上棒グラフ")
fig, ax = plt.subplots(figsize=(8, 5))
monthly_sales.set_index("月")["売上額"].plot(kind="bar", ax=ax)
ax.set_xlabel("月")
ax.set_ylabel("売上額")
title = f"{selected_customer} の月ごとの売上額合計" if selected_customer != "すべて" else "全顧客の月ごとの売上額合計"
ax.set_title(title)
plt.tight_layout()
st.pyplot(fig)

# 9) 商品別売上の円グラフ
product_sales = filtered_df.groupby("商品名")["売上額"].sum()
st.subheader("🥧 商品別売上額合計（円グラフ）")
fig2, ax2 = plt.subplots(figsize=(6, 6))
product_sales.plot(kind="pie", autopct="%.1f%%", ax=ax2)
ax2.set_ylabel("")
ax2.set_title("商品別売上構成")
plt.tight_layout()
st.pyplot(fig2)

# 10) CSVのダウンロード（ユーザが結果をダウンロードできるように）
st.subheader("⬇️ 集計結果をダウンロード")
st.download_button(
    label="月ごとの売上（CSV）をダウンロード",
    data=monthly_sales.to_csv(index=False, encoding="utf-8-sig"),
    file_name=f"monthly_sales_{selected_customer if selected_customer!='すべて' else 'all'}_{pd.Timestamp.now().strftime('%Y%m%d')}.csv",
    mime="text/csv"
)
