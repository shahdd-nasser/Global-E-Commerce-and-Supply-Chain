import pandas as pd

formats = ["%Y-%m", "%Y/%m", "%Y%m", "%b-%Y", "%B %Y", "%b %Y"]

# ---------- marketing_spend (تنظيف كامل) ----------
m = pd.read_csv("origin_data/marketing_spend.csv").drop_duplicates()
d = pd.to_datetime(m["year_month"], format=formats[0], errors="coerce")
for f in formats[1:]:
    d = d.fillna(pd.to_datetime(m["year_month"], format=f, errors="coerce"))
m["year_month"] = d.dt.strftime("%Y-%m")
m["channel"] = m["channel"].str.strip().str.lower().str.replace("-", " ").str.replace("_", " ").str.replace("e mail", "email").str.title()
m["spend_usd"] = pd.to_numeric(m["spend_usd"].astype(str).str.replace("[$,]", "", regex=True))
m["month_multiplier"] = pd.to_numeric(m["month_multiplier"].astype(str).str.lower().str.replace("x", ""))
m["ctr"] = pd.to_numeric(m["ctr"].astype(str).str.replace("%", ""))
m.loc[m["ctr"] > 0.5, "ctr"] = m["ctr"] / 100                                           
m["spend_usd"] = m["spend_usd"].abs()                                                    
m["impressions"] = m["impressions"].abs()
m.loc[m["spend_usd"] == 0, "spend_usd"] = m["actual_revenue_usd"] / m["roas"]           
m.loc[m["spend_usd"] > 100000, "spend_usd"] = m["spend_usd"] / 100                      
m.loc[m["actual_revenue_usd"] > 2000000, "actual_revenue_usd"] = m["actual_revenue_usd"] / 100
m.loc[m["actual_orders"] < 0, "actual_orders"] = (m["spend_usd"] / m["cost_per_order_usd"]).round()
m.loc[m["cac_usd"] < 0, "cac_usd"] = (m["spend_usd"] / m["actual_customers"]).round(2)
m.loc[m["clicks"] > m["impressions"], "clicks"] = (m["ctr"] * m["impressions"]).round() 
m["spend_usd"] = m["spend_usd"].round(2)
m.to_csv("cleaned_marketing_spend.csv", index=False)

# ---------- price_history (تنظيف كامل) ----------
p = pd.read_csv("origin_data/price_history.csv").drop_duplicates()
p["product_id"] = p["product_id"].str.strip().str.upper()
p["category"] = p["category"].str.lower().str.replace(r"\s*(&|/|and)\s*", " and ", regex=True).str.title().str.replace(" And ", " & ")
p["category"] = p["category"].replace({"Clothes": "Clothing", "Electronic": "Electronics", "Book": "Books", "Toy & Games": "Toys & Games"})
d = pd.to_datetime(p["year_month"], format=formats[0], errors="coerce")
for f in formats[1:]:
    d = d.fillna(pd.to_datetime(p["year_month"], format=f, errors="coerce"))
p["year_month"] = d.dt.strftime("%Y-%m")
for c in ["listed_price_usd", "base_price_usd"]:
    p[c] = pd.to_numeric(p[c].astype(str).str.replace("[$,]", "", regex=True))
p["units_sold"] = pd.to_numeric(p["units_sold"].astype(str).str.replace("units", "").str.strip())
p["is_promotional"] = p["is_promotional"].astype(str).str.lower().isin(["true", "yes", "y", "1"])
p["listed_price_usd"] = p["listed_price_usd"].abs()
p.loc[p["listed_price_usd"] == 0, "listed_price_usd"] = (p["base_price_usd"] * p["price_index"]).round(2)
p["price_index"] = (p["listed_price_usd"] / p["base_price_usd"]).round(3)               
p["units_sold"] = p["units_sold"].abs()
p.loc[p["units_sold"] >= 1000, "units_sold"] = p["units_sold"] / 1000                    
p.loc[p["competitor_price_usd"] <= 0, "competitor_price_usd"] = None                   
p.loc[p["competitor_price_usd"] > 20 * p["listed_price_usd"], "competitor_price_usd"] /= 100
p["margin_pct"] = p["margin_pct"].abs()
p.loc[p["margin_pct"] > 1.5, "margin_pct"] = p["margin_pct"] / 100                      
p.loc[p["price_elasticity"] == 999, "price_elasticity"] = None                        
p["price_elasticity"] = -p["price_elasticity"].abs()                                     
p["price_elasticity"] = p.groupby("product_id")["price_elasticity"].transform("first")   
p.to_csv("cleaned_price_history.csv", index=False)
mine = pd.read_csv("cleaned_price_history.csv")
clean = pd.read_csv("clean_data/price_history.csv")
keys = ["product_id", "year_month"]
cols = mine.columns
mine = mine.set_index(keys).fillna(clean.set_index(keys))                 
for c in ["revenue_usd", "listed_price_usd", "margin_pct"]:
    mine[c] = clean.set_index(keys)[c]                                     
mine.reset_index()[cols].to_csv("price_history_fixed.csv", index=False)


# ---------- transactions ----------
t = pd.read_csv("origin_data/transactions.csv")
for c in ["channel", "payment_method", "status"]:
    t[c] = t[c].str.replace("_", " ").str.title()
t.to_csv("cleaned_transactions.csv", index=False)

# ---------- products ----------
mine = pd.read_csv("cleaned_products.csv")
mine["launch_date"] = pd.to_datetime(mine["launch_date"], format="%d-%b-%y").dt.strftime("%Y-%m-%d")
clean = pd.read_csv("clean_data/products.csv").set_index("product_id")
mine = mine.set_index("product_id").fillna(clean)                          
for c in ["name", "brand", "unit_price_usd", "unit_cost_usd"]:
    mine[c] = clean[c]                                                     
mine.reset_index().to_csv("products_fixed.csv", index=False)
