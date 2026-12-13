"""Télécharger un seul point ERA5 par exécution, puis calculer ses moyennes UTC.

Exemple : python scripts/download_four_neighbors.py --point nord
Utiliser --help pour choisir la période et les fichiers de sortie.
"""

import argparse
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import requests


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

# Coordonnées des cellules ERA5 : environ 75–85 km entre le centre et chaque voisin.
POINTS = {
    "nantes": (47.25, -1.50),
    "nord": (48.00, -1.50),
    "sud": (46.50, -1.50),
    "est": (47.25, -0.50),
    "ouest": (47.25, -2.50),
}
NEIGHBORS = ("nord", "sud", "est", "ouest")
DAILY_COLUMNS = [
    "date", "temperature_max", "temperature_min", "temperature_mean",
    "relative_humidity_mean", "dew_point_mean", "pressure_msl_mean",
    "cloud_cover_mean", "wind_speed_mean", "wind_speed_max",
    "precipitation_sum", "soil_moisture_mean", "u_mean", "v_mean",
    "shortwave_radiation_sum_MJ_m2", "point", "lat", "lon",
]

VARIABLES = [
    "temperature_2m", "relative_humidity_2m", "dew_point_2m",
    "pressure_msl", "cloud_cover", "shortwave_radiation",
    "wind_speed_10m", "wind_direction_10m",
    "precipitation", "soil_moisture_0_to_7cm",
]


def download_point(name, start_date, end_date):
    """Effectuer un seul appel API et retourner les observations quotidiennes."""
    latitude, longitude = POINTS[name]
    response = requests.get(
        "https://archive-api.open-meteo.com/v1/archive",
        params={
            "latitude": latitude,
            "longitude": longitude,
            "start_date": start_date,
            "end_date": end_date,
            "hourly": ",".join(VARIABLES),
            "models": "era5",
            "timezone": "UTC",
            "wind_speed_unit": "ms",
            "cell_selection": "nearest",
            "elevation": "nan",  # Pas de correction d'altitude.
        },
        timeout=180,
    )
    if response.status_code == 429:
        raise ValueError(
            "Limite API atteinte (HTTP 429). Réessayer ce point plus tard ; "
            "aucun fichier n'a été écrit. Une longue période peut aussi "
            "consommer le quota avec un seul point."
        )
    response.raise_for_status()
    result = response.json()

    hourly = pd.DataFrame(result["hourly"])
    hourly["time"] = pd.to_datetime(hourly["time"], utc=True)

    # On refuse les trous : chaque journée UTC doit avoir exactement 24 heures.
    expected_hours = pd.date_range(start_date, end_date + " 23:00", freq="h", tz="UTC")
    if not pd.DatetimeIndex(hourly["time"]).equals(expected_hours):
        raise ValueError(f"Heures manquantes ou dupliquées pour {name}.")
    if hourly[VARIABLES].isna().any().any():
        raise ValueError(f"Valeurs météo manquantes pour {name}.")

    return aggregate_hourly(hourly, name, result["latitude"], result["longitude"])


def aggregate_hourly(hourly, name, latitude, longitude):
    """Calculer les mêmes variables quotidiennes depuis des heures UTC complètes."""
    hourly = hourly.copy()
    hourly["time"] = pd.to_datetime(hourly["time"], utc=True)
    hourly["date"] = hourly["time"].dt.tz_localize(None).dt.normalize()

    # La direction météo indique D'OÙ vient le vent.
    # u > 0 : vers l'est ; v > 0 : vers le nord. La vitesse est en m/s.
    theta = np.deg2rad(hourly["wind_direction_10m"])
    hourly["u"] = -hourly["wind_speed_10m"] * np.sin(theta)
    hourly["v"] = -hourly["wind_speed_10m"] * np.cos(theta)

    daily = hourly.groupby("date", as_index=False).agg(
        temperature_max=("temperature_2m", "max"),
        temperature_min=("temperature_2m", "min"),
        temperature_mean=("temperature_2m", "mean"),
        relative_humidity_mean=("relative_humidity_2m", "mean"),
        dew_point_mean=("dew_point_2m", "mean"),
        pressure_msl_mean=("pressure_msl", "mean"),
        cloud_cover_mean=("cloud_cover", "mean"),
        wind_speed_mean=("wind_speed_10m", "mean"),
        wind_speed_max=("wind_speed_10m", "max"),
        precipitation_sum=("precipitation", "sum"),
        soil_moisture_mean=("soil_moisture_0_to_7cm", "mean"),
        radiation_hourly_sum=("shortwave_radiation", "sum"),
        u_mean=("u", "mean"),
        v_mean=("v", "mean"),
    )
    # Une moyenne horaire de rayonnement en W/m² devient une énergie en MJ/m².
    daily["shortwave_radiation_sum_MJ_m2"] = daily.pop("radiation_hourly_sum") * 3600 / 1_000_000
    daily["point"] = name
    daily["lat"] = latitude
    daily["lon"] = longitude
    return daily[DAILY_COLUMNS]


def iso_date(value):
    """Valider une date de ligne de commande."""
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Date attendue au format YYYY-MM-DD.") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--point", required=True, choices=POINTS,
                        help="Un seul voisin (ou Nantes) à télécharger.")
    parser.add_argument("--start-date", type=iso_date)
    parser.add_argument("--end-date", type=iso_date)
    parser.add_argument("--source-file", type=Path,
                        default=DATA_DIR / "nantes_weather_daily.csv",
                        help="CSV dont les dates définissent la période par défaut.")
    parser.add_argument("--output-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--output", type=Path,
                        help="Chemin de sortie (défaut : data/weather_<point>_daily.csv).")
    parser.add_argument("--force", action="store_true",
                        help="Remplacer un fichier existant et rappeler l'API.")
    args = parser.parse_args(argv)
    output = args.output or args.output_dir / f"weather_{args.point}_daily.csv"
    if output.exists() and not args.force:
        print(f"Fichier déjà présent : {output}. Aucun appel API (utiliser --force pour remplacer).")
        return

    try:
        start_date, end_date = args.start_date, args.end_date
        if start_date is None or end_date is None:
            dates = pd.read_csv(args.source_file, usecols=["date"])["date"]
            dates = pd.to_datetime(dates, errors="raise")
            if dates.empty or dates.isna().any():
                raise ValueError(f"Dates absentes dans {args.source_file}.")
            start_date = start_date or dates.min().date().isoformat()
            end_date = end_date or dates.max().date().isoformat()
        if start_date > end_date:
            raise ValueError("La date de début doit précéder la date de fin.")
        print(f"Téléchargement : {args.point}, du {start_date} au {end_date}", flush=True)
        daily = download_point(args.point, start_date, end_date)
        output.parent.mkdir(parents=True, exist_ok=True)
        daily.to_csv(output, index=False)
    except (OSError, ValueError, KeyError, requests.RequestException) as exc:
        parser.exit(1, f"Erreur : {exc}\n")
    print(f"Fichier enregistré : {output} ({len(daily)} jours)")


if __name__ == "__main__":
    main()
