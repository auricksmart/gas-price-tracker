from eia_client import AREAS


def prices_csv(histories, sample):
    """Convert one or several area columns to one observation per row."""
    rows = histories.rename_axis("week").reset_index().melt(
        id_vars="week", var_name="area_code", value_name="usd_per_gallon"
    ).dropna()
    rows.insert(2, "area", rows.area_code.map(AREAS))
    rows["source"] = "Fictional sample" if sample else "U.S. EIA"
    rows = rows.sort_values(["week", "area_code"])
    return rows.to_csv(index=False, date_format="%Y-%m-%d", float_format="%.3f").encode("utf-8-sig")


def fillups_csv(log):
    rows = log.drop(columns="id").rename(columns={
        "day": "date", "price": "usd_per_gallon", "odometer": "odometer_miles",
        "full": "full_tank", "cost": "cost_usd", "miles": "interval_miles",
        "per_mile": "usd_per_mile",
    })
    rows["interval_miles"] = rows["interval_miles"].astype("Int64")
    rows["cost_usd"] = rows["cost_usd"].map("{:.2f}".format)
    return rows.to_csv(index=False, float_format="%.3f").encode("utf-8-sig")
