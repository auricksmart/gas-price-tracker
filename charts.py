import altair as alt

TEAL = "#08766B"


def week_axis(dates):
    short = (dates.max() - dates.min()).days < 180
    ticks = [dates.min()] if dates.min() == dates.max() else alt.Undefined
    return alt.X(
        "week:T", title="Week of survey",
        axis=alt.Axis(format="%b %d" if short else "%b %Y", tickCount=6,
                      values=ticks, labelOverlap=True, grid=False),
    )


def price_chart(series):
    data = series.rename("price").rename_axis("week").reset_index()
    data["latest"] = data.week == data.week.max()
    low, high = series.min(), series.max()
    margin = max(0.025, (high - low) * 0.12)
    scale = alt.Scale(domain=[max(0, low - margin), high + margin], nice=False)
    base = alt.Chart(data).encode(
        x=week_axis(data.week),
        y=alt.Y("price:Q", title="Regular gasoline ($/gal)", scale=scale,
                axis=alt.Axis(format="$.2f", tickCount=5)),
    )
    fill = alt.Gradient(
        gradient="linear", x1=0, x2=0, y1=0, y2=1,
        stops=[alt.GradientStop(color="#B5E3D9", offset=0),
               alt.GradientStop(color="#F8FCFB", offset=1)],
    )
    shade = base.mark_area(color=fill, clip=True).encode(y2=alt.datum(max(0, low - margin)))
    line = base.mark_line(color=TEAL, strokeWidth=3, clip=True)
    points = base.mark_circle(size=66, color=TEAL).encode(
        tooltip=[
            alt.Tooltip("week:T", title="Week of", format="%b %d, %Y"),
            alt.Tooltip("price:Q", title="Price / gal", format="$.3f"),
        ],
        opacity=alt.condition(
            alt.datum.latest, alt.value(1), alt.value(0.12)
        ),
    )
    return (shade + line + points).properties(height=285).configure_view(stroke=None)


def comparison_chart(histories):
    data = histories.rename_axis("week").reset_index().melt(
        id_vars="week", var_name="area", value_name="price"
    )
    return alt.Chart(data).mark_line(strokeWidth=2.6, point=len(histories) < 5).encode(
        x=week_axis(data.week),
        y=alt.Y(
            "price:Q", title="Regular gasoline ($/gal)", scale=alt.Scale(zero=False),
            axis=alt.Axis(format="$.2f", tickCount=5),
        ),
        color=alt.Color(
            "area:N", title=None, sort=list(histories.columns),
            legend=alt.Legend(orient="bottom", columns=1, labelLimit=235),
        ),
        tooltip=[
            alt.Tooltip("area:N", title="Area"),
            alt.Tooltip("week:T", title="Week of", format="%b %d, %Y"),
            alt.Tooltip("price:Q", title="Price / gal", format="$.3f"),
        ],
    ).properties(height=405).configure_view(stroke=None)


def fuel_chart(data, field, title, number_format):
    return alt.Chart(data).mark_line(color=TEAL, point=True, strokeWidth=2.5).encode(
        x=alt.X("day:T", title="Fill-up date", axis=alt.Axis(tickCount=5, format="%b %d")),
        y=alt.Y(f"{field}:Q", title=title, scale=alt.Scale(zero=False),
                axis=alt.Axis(format=number_format)),
        order=alt.Order("odometer:Q"),
        tooltip=[
            alt.Tooltip("day:T", title="Date", format="%b %d, %Y"),
            alt.Tooltip("odometer:Q", title="Odometer", format=",.0f"),
            alt.Tooltip(f"{field}:Q", title=title, format=number_format),
        ],
    ).properties(height=260).configure_view(stroke=None)
