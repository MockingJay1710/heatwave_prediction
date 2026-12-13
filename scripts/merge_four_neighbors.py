"""Fusionner les quatre CSV voisins sans appeler l'API.

Exemple : python scripts/merge_four_neighbors.py
Ajouter --nantes-file data/weather_nantes_daily.csv pour les notebooks à cinq points.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from download_four_neighbors import (
    DAILY_COLUMNS, DATA_DIR, NEIGHBORS, VARIABLES, aggregate_hourly,
)


def read_point(path, name, *, select_point=False):
    """Vérifier le schéma, les jours et la cellule d'un point."""
    data = pd.read_csv(path)
    missing = set(DAILY_COLUMNS) - set(data.columns)
    if missing:
        raise ValueError(f"{path} : colonnes manquantes : {', '.join(sorted(missing))}.")
    if select_point:
        data = data.loc[data["point"] == name].copy()
    if data.empty or not data["point"].eq(name).all():
        raise ValueError(f"{path} doit contenir le point {name} uniquement.")
    data = data[DAILY_COLUMNS].copy()
    data["date"] = pd.to_datetime(data["date"], format="%Y-%m-%d", errors="raise")
    if data["date"].isna().any() or data["date"].duplicated().any():
        raise ValueError(f"{path} : dates manquantes ou dupliquées.")
    data = data.sort_values("date").reset_index(drop=True)
    expected = pd.date_range(data["date"].min(), data["date"].max(), freq="D")
    if not pd.DatetimeIndex(data["date"]).equals(expected):
        raise ValueError(f"{path} : journées manquantes.")
    numeric = data.drop(columns=["date", "point"]).apply(pd.to_numeric, errors="raise")
    if not np.isfinite(numeric.to_numpy()).all():
        raise ValueError(f"{path} : valeurs météo ou coordonnées manquantes/non finies.")
    data[numeric.columns] = numeric
    if len(data[["lat", "lon"]].drop_duplicates()) != 1:
        raise ValueError(f"{path} : plusieurs cellules ERA5 pour {name}.")
    return data


def read_nantes_hourly(path, utc_offset_hours):
    """Recalculer Nantes depuis l'archive horaire, sans inventer d'heures absentes."""
    hourly = pd.read_csv(path, usecols=["time", "lat", "lon", *VARIABLES])
    if hourly.empty:
        raise ValueError(f"{path} : archive horaire vide.")
    local_times = pd.to_datetime(hourly["time"], errors="raise")
    if local_times.dt.tz is not None:
        raise ValueError("L'archive doit avoir des heures sans fuseau ; préciser son décalage UTC.")
    # L'archive existante emploie UTC+1 fixe, vérifié contre les vents UTC du
    # précédent dataset à cinq points. Ne pas appliquer les changements DST.
    hourly["time"] = pd.to_datetime(local_times, utc=True) - pd.Timedelta(hours=utc_offset_hours)
    times = hourly["time"]
    if times.isna().any() or times.duplicated().any() or not times.eq(times.dt.floor("h")).all():
        raise ValueError(f"{path} : heures absentes, dupliquées ou non entières.")
    numeric = hourly[[*VARIABLES, "lat", "lon"]].apply(pd.to_numeric, errors="raise")
    if not np.isfinite(numeric.to_numpy()).all():
        raise ValueError(f"{path} : valeurs horaires manquantes ou non finies.")
    hourly[numeric.columns] = numeric
    cells = hourly[["lat", "lon"]].drop_duplicates()
    if len(cells) != 1:
        raise ValueError(f"{path} : plusieurs cellules ERA5 pour Nantes.")
    dates = times.dt.normalize()
    counts = dates.value_counts()
    complete_dates = counts.index[counts.eq(24)]
    hourly = hourly.loc[dates.isin(complete_dates)].sort_values("time")
    if hourly.empty:
        raise ValueError(f"{path} : aucune journée UTC complète.")
    daily = aggregate_hourly(hourly, "nantes", cells["lat"].iloc[0], cells["lon"].iloc[0])
    expected = pd.date_range(daily["date"].min(), daily["date"].max(), freq="D")
    if not pd.DatetimeIndex(daily["date"]).equals(expected):
        raise ValueError(f"{path} : journées UTC incomplètes au milieu de l'archive.")
    print(f"Nantes : {len(daily)} journées UTC complètes ; "
          f"{len(counts) - len(complete_dates)} journées incomplètes exclues.")
    return daily


def merge_neighbors(input_dir, nantes_file=None, *, nantes_hourly_file=None,
                    nantes_utc_offset_hours=None, intersection=False):
    """Concaténer les points avec une ligne par jour et par point."""
    tables = [read_point(input_dir / f"weather_{name}_daily.csv", name)
              for name in NEIGHBORS]
    if nantes_file is not None:
        # Accepte aussi un ancien CSV à cinq points, en ne gardant que Nantes.
        tables.insert(0, read_point(nantes_file, "nantes", select_point=True))
    if nantes_hourly_file is not None:
        if nantes_file is not None or nantes_utc_offset_hours is None:
            raise ValueError("Choisir une seule source Nantes et préciser le décalage UTC horaire.")
        tables.insert(0, read_nantes_hourly(nantes_hourly_file, nantes_utc_offset_hours))
    if intersection:
        common_dates = pd.Index(tables[0]["date"])
        for data in tables[1:]:
            common_dates = common_dates.intersection(data["date"])
        if common_dates.empty:
            raise ValueError("Aucune date commune à tous les points.")
        tables = [data.loc[data["date"].isin(common_dates)].reset_index(drop=True)
                  for data in tables]
    reference_dates = tables[0]["date"]
    cells = set()
    for data in tables:
        name = data["point"].iloc[0]
        if not data["date"].equals(reference_dates):
            raise ValueError(f"{name} : la période diffère de celle des autres points.")
        cell = (data["lat"].iloc[0], data["lon"].iloc[0])
        if cell in cells:
            raise ValueError("Certains points correspondent à la même cellule ERA5.")
        cells.add(cell)
    return pd.concat(tables, ignore_index=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=DATA_DIR,
                        help="Dossier des quatre fichiers weather_<point>_daily.csv.")
    nantes_source = parser.add_mutually_exclusive_group()
    nantes_source.add_argument("--nantes-file", type=Path,
                              help="Inclure Nantes depuis un CSV quotidien du même format.")
    nantes_source.add_argument("--nantes-hourly-file", type=Path,
                              help="Recalculer Nantes depuis le CSV horaire existant.")
    parser.add_argument("--nantes-utc-offset-hours", type=int, choices=range(-14, 15),
                        help="Décalage UTC fixe des heures Nantes (1 pour l'archive existante).")
    parser.add_argument("--intersection", action="store_true",
                        help="Ne garder que les journées complètes communes à tous les points.")
    parser.add_argument("--output", type=Path,
                        help="Chemin du CSV fusionné.")
    args = parser.parse_args(argv)
    if args.nantes_hourly_file is not None and args.nantes_utc_offset_hours is None:
        parser.error("--nantes-hourly-file nécessite --nantes-utc-offset-hours.")
    if args.nantes_hourly_file is None and args.nantes_utc_offset_hours is not None:
        parser.error("--nantes-utc-offset-hours nécessite --nantes-hourly-file.")
    filename = ("weather_five_points_daily.csv" if args.nantes_file is not None or args.nantes_hourly_file is not None
                else "weather_four_neighbors_daily.csv")
    output = args.output or args.input_dir / filename
    inputs = [args.input_dir / f"weather_{name}_daily.csv" for name in NEIGHBORS]
    if args.nantes_file is not None:
        inputs.append(args.nantes_file)
    if args.nantes_hourly_file is not None:
        inputs.append(args.nantes_hourly_file)
    if output.resolve() in {path.resolve() for path in inputs}:
        parser.error("Le fichier de sortie ne doit pas écraser un fichier d'entrée.")
    try:
        data = merge_neighbors(
            args.input_dir, args.nantes_file, nantes_hourly_file=args.nantes_hourly_file,
            nantes_utc_offset_hours=args.nantes_utc_offset_hours, intersection=args.intersection,
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        data.to_csv(output, index=False, date_format="%Y-%m-%d")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Erreur : {exc}\n")
    print(f"Fichier enregistré : {output} ({len(data)} lignes)")
    print(f"Période commune : {data['date'].min().date()} au {data['date'].max().date()} ; "
          f"{data['date'].nunique()} jours par point.")


if __name__ == "__main__":
    main()
