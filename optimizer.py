import itertools

COMPOUNDS = ["SOFT", "MEDIUM", "HARD"]


def stint_time(params, race, compound, first, last):
    """Predicted time of one stint, from lap `first` to lap `last`."""
    n = last - first + 1
    base = race["base"] + params["offset"][compound]
    return (n * base
            + race["slope"] * (first + last) * n / 2
            + params["wear"][compound] * n * (n - 1) / 2)


def search(params, race, pit_loss, min_stint=8, max_stops=2):
    """Try every strategy and return them sorted by total race time."""
    laps = race["laps"]
    plans = []
    for stops in range(1, max_stops + 1):
        for combo in itertools.product(COMPOUNDS, repeat=stops + 1):
            if len(set(combo)) < 2:          # dry-race rule: two different compounds
                continue
            for cuts in itertools.combinations(range(min_stint, laps - min_stint + 1), stops):
                edges = [0, *cuts, laps]
                lengths = [b - a for a, b in zip(edges, edges[1:])]
                if any(L < min_stint or L > min(params["max_stint_seen"][c], laps)
                       for L, c in zip(lengths, combo)):
                    continue
                total = sum(stint_time(params, race, c, a + 1, b)
                            for c, a, b in zip(combo, edges, edges[1:]))
                plans.append((total + stops * pit_loss, combo, cuts))
    return sorted(plans)
