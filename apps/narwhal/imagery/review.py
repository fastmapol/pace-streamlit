"""Choose a deterministic review queue without modifying validation data."""
import math


def review_rows(population, focus="", selected_ids=(), review_ids=(), scope="Automatic", percent=5):
    if scope in ("Best |error|", "Worst |error|"):
        count = math.ceil(len(population) * percent / 100)
        # At matchup level absolute error is both absolute bias and RMSD.
        return population.assign(_abs_error=population.error.abs()).sort_values(
            ["_abs_error", "time", "station", "uid"],
            ascending=[scope == "Best |error|", True, True, True],
            kind="stable").head(count).drop(columns="_abs_error")
    if scope == "Highlighted":
        return population[population.uid.isin(selected_ids)].sort_values(
            ["time", "station", "uid"], kind="stable")
    # Explicit chart/table selections take precedence over station and ranks.
    chosen = population[population.uid.isin(review_ids)]
    if chosen.empty and focus:
        chosen = population[population.station.eq(focus)]
    if chosen.empty:
        chosen = population[population.uid.isin(selected_ids)]
    return chosen.sort_values(["time", "station", "uid"], kind="stable")


def active_uid(rows, requested):
    ids = rows.uid.tolist()
    return requested if requested in ids else (ids[0] if ids else None)
