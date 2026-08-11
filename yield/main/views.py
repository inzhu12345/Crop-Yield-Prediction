from django.shortcuts import render
from django.http import JsonResponse

import pandas as pd
import numpy as np
import joblib
import json

from pathlib import Path
from functools import lru_cache


BASE_DIR = Path(__file__).resolve().parent

DATA_PATH = BASE_DIR / "data" / "c2000_2026.csv"
YIELD_PATH = DATA_PATH
STATION_PATH = BASE_DIR / "data" / "station_to_district_mapping.csv"
EXTRA_CLIMATE_PATH = BASE_DIR / "data" / "FINAL_DATASET_WITH_SOIL.xlsx"
TRANSLATIONS_PATH = BASE_DIR / "data" / "name_translations.json"

MODEL_PATH = BASE_DIR / "models" / "xgb_yield_model.pkl"
COLUMNS_PATH = BASE_DIR / "models" / "xgb_model_columns.pkl"
LOCAL_FACTORS_PATH = BASE_DIR / "models" / "feature_importance_local.json"

xgb_model = joblib.load(MODEL_PATH)
xgb_columns = joblib.load(COLUMNS_PATH)


# =========================
# PAGES
# =========================

def index(request):
    return render(request, "main/index.html")


def climate_view(request):
    return render(request, "main/climate.html")


def yield_map_view(request):
    return render(request, "main/yield_map.html")


def farmer_view(request):
    return render(request, "main/farmer.html")


def analytics_view(request):
    return render(request, "main/analytics.html")


# =========================
# LANG + TRANSLATIONS
# =========================

def normalize_lang(request):
    lang = request.GET.get("lang", "kk")
    if lang not in ["kk", "ru", "en"]:
        lang = "kk"
    return lang


@lru_cache(maxsize=1)
def load_name_translations():
    if not TRANSLATIONS_PATH.exists():
        return {
            "regions": {},
            "districts": {},
            "stations": {}
        }

    with open(TRANSLATIONS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def translit_ru_to_en(text):
    if not text:
        return ""

    table = {
        "А": "A", "а": "a", "Б": "B", "б": "b", "В": "V", "в": "v",
        "Г": "G", "г": "g", "Д": "D", "д": "d", "Е": "E", "е": "e",
        "Ё": "Yo", "ё": "yo", "Ж": "Zh", "ж": "zh", "З": "Z", "з": "z",
        "И": "I", "и": "i", "Й": "Y", "й": "y", "К": "K", "к": "k",
        "Л": "L", "л": "l", "М": "M", "м": "m", "Н": "N", "н": "n",
        "О": "O", "о": "o", "П": "P", "п": "p", "Р": "R", "р": "r",
        "С": "S", "с": "s", "Т": "T", "т": "t", "У": "U", "у": "u",
        "Ф": "F", "ф": "f", "Х": "Kh", "х": "kh", "Ц": "Ts", "ц": "ts",
        "Ч": "Ch", "ч": "ch", "Ш": "Sh", "ш": "sh", "Щ": "Shch", "щ": "shch",
        "Ы": "Y", "ы": "y", "Э": "E", "э": "e", "Ю": "Yu", "ю": "yu",
        "Я": "Ya", "я": "ya", "Ь": "", "ь": "", "Ъ": "", "ъ": "",
        "Ә": "A", "ә": "a", "Ғ": "G", "ғ": "g", "Қ": "K", "қ": "k",
        "Ң": "N", "ң": "n", "Ө": "O", "ө": "o", "Ұ": "U", "ұ": "u",
        "Ү": "U", "ү": "u", "Һ": "H", "һ": "h", "І": "I", "і": "i",
    }

    return "".join(table.get(ch, ch) for ch in str(text))


def auto_translate_name(text, lang):
    if not text:
        return ""

    text = str(text)

    if lang == "ru":
        return text

    if lang == "en":
        name = text
        name = name.replace(" район", " District")
        name = name.replace("ский", "")
        name = name.replace("ская", "")
        name = name.replace("ской", "")
        name = name.replace("г.", "")
        return translit_ru_to_en(name).strip()

    if lang == "kk":
        name = text
        name = name.replace(" район", " ауданы")
        name = name.replace("ский", "")
        name = name.replace("ская", "")
        name = name.replace("ской", "")
        return name.strip()

    return text


def translate_name(category, name, lang):
    if not name:
        return ""

    name = str(name)
    translations = load_name_translations()
    item = translations.get(category, {}).get(name)

    if item:
        return item.get(lang) or item.get("ru") or name

    return auto_translate_name(name, lang)


def translate_region(region, lang):
    return translate_name("regions", region, lang)


def translate_district(district, lang):
    return translate_name("districts", district, lang)


def translate_station(station, lang):
    return translate_name("stations", station, lang)


def translated_location(region, district, station=None, lang="kk"):
    data = {
        "region": region,
        "region_name": region,
        "region_display": translate_region(region, lang),
        "region_kk": translate_region(region, "kk"),
        "region_ru": translate_region(region, "ru"),
        "region_en": translate_region(region, "en"),

        "district": district,
        "district_name": district,
        "district_display": translate_district(district, lang),
        "district_kk": translate_district(district, "kk"),
        "district_ru": translate_district(district, "ru"),
        "district_en": translate_district(district, "en"),
    }

    if station is not None:
        data.update({
            "station": station,
            "station_name": station,
            "station_display": translate_station(station, lang),
            "station_kk": translate_station(station, "kk"),
            "station_ru": translate_station(station, "ru"),
            "station_en": translate_station(station, "en"),
        })

    return data


# =========================
# DATA HELPERS
# =========================

def clean_year(df):
    df = df.copy()
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df = df.dropna(subset=["year"])
    df["year"] = df["year"].astype(int)
    return df


@lru_cache(maxsize=1)
def load_data():
    df = pd.read_csv(DATA_PATH)
    return clean_year(df)


@lru_cache(maxsize=1)
def cached_stations():
    return pd.read_csv(STATION_PATH)


@lru_cache(maxsize=1)
def cached_climate_main():
    df = pd.read_csv(YIELD_PATH)
    return clean_year(df)


@lru_cache(maxsize=1)
def cached_climate_extra():
    df = pd.read_excel(EXTRA_CLIMATE_PATH)
    return clean_year(df)


@lru_cache(maxsize=1)
def load_local_factors():
    if not LOCAL_FACTORS_PATH.exists():
        return {}

    with open(LOCAL_FACTORS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_local_factors(year, region, district):
    all_factors = load_local_factors()
    key = f"{year}__{region}__{district}"
    return all_factors.get(key, [])


def safe_float(value, digits=2):
    try:
        if pd.isna(value):
            return None
        return round(float(value), digits)
    except Exception:
        return None


def predict_for_year(df, year, test):
    X_test = test.drop(columns=["yield_district", "yield_region"], errors="ignore")

    for col in xgb_columns:
        if col not in X_test.columns:
            X_test[col] = np.nan

    X_test = X_test[xgb_columns]
    return xgb_model.predict(X_test)


# =========================
# CLIMATE MAP API
# =========================

def get_climate_map(request):
    try:
        lang = normalize_lang(request)
        year = int(request.GET.get("year", 2025))

        stations = cached_stations()
        climate_main = cached_climate_main()
        climate_extra = cached_climate_extra()

        climate_main = climate_main[climate_main["year"] == year].copy()

        southwest = climate_extra[
            climate_extra["region_name"].isin([
                "Атырауская область",
                "Мангистауская область"
            ])
        ].copy()

        southwest = southwest[southwest["year"] == year].copy()

        climate = pd.concat([climate_main, southwest], ignore_index=True)
        climate = climate.drop_duplicates(subset=["region_name", "district"])

        result = []

        for _, station in stations.iterrows():
            region = station.get("region_name")
            district = station.get("district")
            station_name = station.get("station_name", "")

            climate_row = climate[
                (climate["region_name"] == region) &
                (climate["district"] == district)
            ]

            if climate_row.empty:
                continue

            c = climate_row.iloc[0]

            lat = pd.to_numeric(station.get("lat"), errors="coerce")
            lon = pd.to_numeric(station.get("lon"), errors="coerce")

            if pd.isna(lat) or pd.isna(lon):
                continue

            result.append({
                **translated_location(region, district, station_name, lang),

                "station_id": int(station["station_id"]) if pd.notna(station.get("station_id")) else None,
                "year": year,
                "lat": float(lat),
                "lon": float(lon),

                "temp_apr": safe_float(c.get("temp_Apr")),
                "temp_may": safe_float(c.get("temp_May")),
                "temp_jun": safe_float(c.get("temp_Jun")),
                "temp_jul": safe_float(c.get("temp_Jul")),
                "temp_aug": safe_float(c.get("temp_Aug")),

                "precip_apr": safe_float(c.get("precip_Apr")),
                "precip_may": safe_float(c.get("precip_May")),
                "precip_jun": safe_float(c.get("precip_Jun")),
                "precip_jul": safe_float(c.get("precip_Jul")),
                "precip_aug": safe_float(c.get("precip_Aug")),

                "spi_season": safe_float(c.get("SPI_season")),
                "ndvi_season": safe_float(c.get("ndvi_season_mean"), 3),
            })

        return JsonResponse(result, safe=False)

    except Exception as e:
        return JsonResponse({
            "error": str(e),
            "type": type(e).__name__
        }, status=500)


# =========================
# YIELD MAP API
# =========================

def get_yield_map(request):
    lang = normalize_lang(request)
    year = int(request.GET.get("year", 2025))

    df = load_data()
    test = df[df["year"] == year].copy()

    if test.empty:
        return JsonResponse([], safe=False)

    preds = predict_for_year(df, year, test)

    result = []

    for i, (_, row) in enumerate(test.iterrows()):
        lat = pd.to_numeric(row.get("lat"), errors="coerce")
        lon = pd.to_numeric(row.get("lon"), errors="coerce")

        if pd.isna(lat) or pd.isna(lon):
            continue

        region = row.get("region_name", "")
        district = row.get("district", "")

        actual = None
        difference = None

        if year != 2026 and pd.notna(row.get("yield_district")):
            actual = float(row["yield_district"])
            difference = float(preds[i]) - actual

        result.append({
            **translated_location(region, district, None, lang),

            "year": int(row["year"]),
            "lat": float(lat),
            "lon": float(lon),

            "predicted": safe_float(preds[i]),
            "actual": None if actual is None else safe_float(actual),
            "difference": None if difference is None else safe_float(difference),

            "temp_jun": safe_float(row.get("temp_Jun")),
            "precip_jun": safe_float(row.get("precip_Jun")),
            "ndvi_season": safe_float(row.get("ndvi_season_mean"), 3),
            "spi_season": safe_float(row.get("SPI_season")),

            "factors": get_local_factors(year, region, district)
        })

    return JsonResponse(result, safe=False)


def get_region_yield_map(request):
    lang = normalize_lang(request)
    year = int(request.GET.get("year", 2025))

    df = load_data()
    test = df[df["year"] == year].copy()

    if test.empty:
        return JsonResponse([], safe=False)

    preds = predict_for_year(df, year, test)
    test["predicted"] = preds

    if "yield_region" in test.columns:
        test["actual"] = test["yield_region"]
    elif "yield_district" in test.columns:
        test["actual"] = test["yield_district"]
    else:
        test["actual"] = np.nan

    region_df = (
        test.groupby("region_name", as_index=False)
        .agg({
            "predicted": "mean",
            "actual": "mean",
            "lat": "mean",
            "lon": "mean"
        })
    )

    result = []

    for _, row in region_df.iterrows():
        actual = None
        difference = None

        if year != 2026 and pd.notna(row.get("actual")):
            actual = float(row["actual"])
            difference = float(row["predicted"]) - actual

        result.append({
            "region": row["region_name"],
            "region_display": translate_region(row["region_name"], lang),
            "lat": float(row["lat"]),
            "lon": float(row["lon"]),
            "predicted": safe_float(row["predicted"]),
            "actual": None if actual is None else safe_float(actual),
            "difference": None if difference is None else safe_float(difference),
            "year": year
        })

    return JsonResponse(result, safe=False)

# =========================
# FARMER API
# =========================

def farmer_predict(request):
    lang = normalize_lang(request)

    year = int(request.GET.get("year", 2026))
    region = request.GET.get("region")
    district = request.GET.get("district")

    area_ha = float(request.GET.get("area_ha", 0))
    nitrogen = float(request.GET.get("nitrogen", 0))
    phosphorus = float(request.GET.get("phosphorus", 0))
    potassium = float(request.GET.get("potassium", 0))

    df = load_data()

    row = df[
        (df["year"] == year) &
        (df["region_name"] == region) &
        (df["district"] == district)
    ].copy()

    if row.empty:
        error_text = {
            "kk": "Бұл аудан/жыл бойынша дерек табылмады",
            "ru": "Данные по этому району/году не найдены",
            "en": "No data found for this district/year",
        }
        return JsonResponse({"error": error_text.get(lang, error_text["kk"])}, status=404)

    row = row.iloc[[0]].copy()

    row["nitrogen"] = nitrogen
    row["phosphorus"] = phosphorus
    row["potassium"] = potassium
    row["npk_total"] = nitrogen + phosphorus + potassium

    pred = float(predict_for_year(df, year, row)[0])
    total_tons = pred * area_ha / 10
    npk_total = nitrogen + phosphorus + potassium

    if npk_total <= 0:
        pred = pred * 0.80
    elif npk_total < 10:
        pred = pred * 0.90
    elif npk_total > 60:
         pred = pred * 0.97
    district_avg = df[
        (df["region_name"] == region) &
        (df["district"] == district) &
        (df["year"] < 2026)
    ]["yield_district"].mean()

    if pd.isna(district_avg) or district_avg == 0:
        district_avg = None
        difference_value = None
        difference_percent = None
    else:
        difference_value = pred - district_avg
        difference_percent = (difference_value / district_avg) * 100

    if lang == "ru":
        level = (
            "Высокая урожайность" if pred >= 20 else
            "Хорошая урожайность" if pred >= 15 else
            "Средняя урожайность" if pred >= 10 else
            "Низкая урожайность"
        )

        if difference_percent is None:
            comparison_text = "Недостаточно данных для сравнения со средним значением района"
        elif difference_percent > 10:
            comparison_text = "Выше средней нормы района"
        elif difference_percent < -10:
            comparison_text = "Ниже средней нормы района"
        else:
            comparison_text = "Близко к средней норме района"

    elif lang == "en":
        level = (
            "High yield" if pred >= 20 else
            "Good yield" if pred >= 15 else
            "Average yield" if pred >= 10 else
            "Low yield"
        )

        if difference_percent is None:
            comparison_text = "Not enough data to compare with the district average"
        elif difference_percent > 10:
            comparison_text = "Above the district average"
        elif difference_percent < -10:
            comparison_text = "Below the district average"
        else:
            comparison_text = "Close to the district average"

    else:
        level = (
            "Жоғары өнімділік" if pred >= 20 else
            "Жақсы өнімділік" if pred >= 15 else
            "Орташа өнімділік" if pred >= 10 else
            "Төмен өнімділік"
        )

        if difference_percent is None:
            comparison_text = "Аудандық орташа мәнмен салыстыруға дерек жеткіліксіз"
        elif difference_percent > 10:
            comparison_text = "Аудандық орташа нормадан жоғары"
        elif difference_percent < -10:
            comparison_text = "Аудандық орташа нормадан төмен"
        else:
            comparison_text = "Аудандық орташа нормаға жақын"

    if pred >= 18:
        risk_level = {"kk": "Төмен тәуекел", "ru": "Низкий риск", "en": "Low risk"}[lang]
        risk_color = "green"
    elif pred >= 10:
        risk_level = {"kk": "Орташа тәуекел", "ru": "Средний риск", "en": "Medium risk"}[lang]
        risk_color = "orange"
    else:
        risk_level = {"kk": "Жоғары тәуекел", "ru": "Высокий риск", "en": "High risk"}[lang]
        risk_color = "red"

    spi_value = safe_float(row["SPI_season"].iloc[0], 2) if "SPI_season" in row.columns else None
    ndvi_value = safe_float(row["ndvi_season_mean"].iloc[0], 3) if "ndvi_season_mean" in row.columns else None
    temp_value = safe_float(row["temp_season_mean"].iloc[0], 1) if "temp_season_mean" in row.columns else None
    precip_value = safe_float(row["precip_season"].iloc[0], 1) if "precip_season" in row.columns else None

    prev_data = df[
        (df["region_name"] == region) &
        (df["district"] == district) &
        (df["year"] == year - 1)
    ]

    if not prev_data.empty:
        prev_yield = safe_float(prev_data["yield_district"].mean())
        if prev_yield is not None and prev_yield != 0:
            yearly_change = safe_float(((pred - prev_yield) / prev_yield) * 100)
        else:
            yearly_change = None
    else:
        prev_yield = None
        yearly_change = None

    district_display = translate_district(district, lang)

    if lang == "ru":
        ai_analysis = f"{district_display}: прогноз {pred:.2f} ц/га. NDVI={ndvi_value}, SPI={spi_value}. "
        ai_analysis += (
            "Агроклиматические условия выглядят благоприятными." if pred >= 18 else
            "Условия выращивания находятся на среднем уровне." if pred >= 10 else
            "Обнаружен повышенный риск снижения урожайности."
        )
    elif lang == "en":
        ai_analysis = f"{district_display}: predicted yield is {pred:.2f} c/ha. NDVI={ndvi_value}, SPI={spi_value}. "
        ai_analysis += (
            "Agroclimatic conditions look favorable." if pred >= 18 else
            "Moderate growing conditions detected." if pred >= 10 else
            "High yield reduction risk detected."
        )
    else:
        ai_analysis = f"{district_display} бойынша болжамды өнімділік {pred:.2f} ц/га. NDVI={ndvi_value}, SPI={spi_value}. "
        ai_analysis += (
            "Агроклиматтық жағдай қолайлы." if pred >= 18 else
            "Өсіру жағдайы орташа деңгейде." if pred >= 10 else
            "Өнім төмендеу қаупі жоғары."
        )

    return JsonResponse({
        **translated_location(region, district, None, lang),
        "year": year,
        "area_ha": area_ha,
        "predicted_yield": safe_float(pred),
        "total_tons": safe_float(total_tons),
        "level": level,
        "npk_total": safe_float(npk_total),
        "district_average": safe_float(district_avg),
        "difference_value": safe_float(difference_value),
        "difference_percent": safe_float(difference_percent),
        "comparison_text": comparison_text,
        "risk_level": risk_level,
        "risk_color": risk_color,
        "spi_value": spi_value,
        "ndvi_value": ndvi_value,
        "temp_value": temp_value,
        "precip_value": precip_value,
        "previous_yield": prev_yield,
        "yearly_change": yearly_change,
        "ai_analysis": ai_analysis,
    })


# =========================
# CLIMATE HISTORY API
# =========================

def get_climate_history(request):
    lang = normalize_lang(request)

    region = request.GET.get("region")
    district = request.GET.get("district")

    climate_main = cached_climate_main()
    climate_extra = cached_climate_extra()

    southwest = climate_extra[
        climate_extra["region_name"].isin([
            "Атырауская область",
            "Мангистауская область"
        ])
    ].copy()

    climate = pd.concat([climate_main, southwest], ignore_index=True)

    data = climate[
        (climate["region_name"] == region) &
        (climate["district"] == district)
    ].copy()

    data = data.sort_values("year")

    result = []

    for _, row in data.iterrows():
        result.append({
            **translated_location(region, district, None, lang),
            "year": int(row["year"]),
            "spi": safe_float(row.get("SPI_season")),
            "precip": safe_float(row.get("precip_season"), 1),
        })

    return JsonResponse(result, safe=False)


# =========================
# GEOJSON API
# =========================

def district_geojson(request):
    geo_path = BASE_DIR / "static" / "main" / "geo" / "kz_districts.geojson"

    if not geo_path.exists():
        return JsonResponse({
            "error": "GeoJSON файл табылмады",
            "path": str(geo_path)
        }, status=404)

    with open(geo_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return JsonResponse(data, safe=False)


# =========================
# ANALYTICS API
# =========================

def analytics_api(request):
    lang = normalize_lang(request)

    all_df = load_data().copy()

    year = request.GET.get("year", "2025")
    region = request.GET.get("region", "all")
    month = request.GET.get("month", "season")

    data = all_df.copy()

    if year and year != "all":
        data = data[data["year"] == int(year)]

    if region and region != "all":
        data = data[data["region_name"] == region]

    def col_mean(df, col, digits=2):
        if col not in df.columns:
            return None
        return safe_float(df[col].mean(), digits)

    metrics = {
        "avg_yield": col_mean(data, "yield_district"),
        "max_yield": safe_float(data["yield_district"].max()) if "yield_district" in data.columns else None,
        "min_yield": safe_float(data["yield_district"].min()) if "yield_district" in data.columns else None,
        "avg_ndvi": col_mean(data, "ndvi_season_mean", 3),
        "avg_spi": col_mean(data, "SPI_season", 3),
        "district_count": int(data["district"].nunique()) if "district" in data.columns else 0,
        "record_count": int(len(data)),
    }

    yearly_df = all_df.copy()

    if region and region != "all":
        yearly_df = yearly_df[yearly_df["region_name"] == region]

    yearly = (
        yearly_df.groupby("year")
        .agg({
            "yield_district": "mean",
            "ndvi_season_mean": "mean",
            "SPI_season": "mean"
        })
        .reset_index()
        .dropna()
        .sort_values("year")
    )

    agg_dict = {}

    for col in [
        "yield_district",
        "ndvi_season_mean",
        "SPI_season",
        "temp_Jun",
        "precip_Jun",
        "temp_Jul",
        "precip_Jul",
        "soil_fertility_score",
        "npk_total"
    ]:
        if col in data.columns:
            agg_dict[col] = "mean"

    if agg_dict:
        district_avg = (
            data.groupby("district")
            .agg(agg_dict)
            .reset_index()
            .dropna(subset=["district"])
        )
    else:
        district_avg = pd.DataFrame(columns=["district"])

    if "yield_district" in district_avg.columns:
        district_avg = district_avg.sort_values("yield_district", ascending=False)

    district_avg["district_display"] = district_avg["district"].apply(
        lambda x: translate_district(x, lang)
    )

    region_avg = (
        data.groupby("region_name")
        .agg({
            "yield_district": "mean",
            "ndvi_season_mean": "mean",
            "SPI_season": "mean"
        })
        .reset_index()
        .dropna()
        .sort_values("yield_district", ascending=False)
    )

    region_avg["region_display"] = region_avg["region_name"].apply(
        lambda x: translate_region(x, lang)
    )

    district_ndvi = (
        data.groupby("district")["ndvi_season_mean"]
        .mean()
        .reset_index()
        .dropna()
        .sort_values("ndvi_season_mean", ascending=False)
    )

    district_ndvi["district_display"] = district_ndvi["district"].apply(
        lambda x: translate_district(x, lang)
    )

    district_spi = (
        data.groupby("district")["SPI_season"]
        .mean()
        .reset_index()
        .dropna()
        .sort_values("SPI_season", ascending=True)
    )

    district_spi["district_display"] = district_spi["district"].apply(
        lambda x: translate_district(x, lang)
    )

    months = [
        ("Apr", {"kk": "Сәуір", "ru": "Апрель", "en": "April"}),
        ("May", {"kk": "Мамыр", "ru": "Май", "en": "May"}),
        ("Jun", {"kk": "Маусым", "ru": "Июнь", "en": "June"}),
        ("Jul", {"kk": "Шілде", "ru": "Июль", "en": "July"}),
        ("Aug", {"kk": "Тамыз", "ru": "Август", "en": "August"}),
    ]

    monthly = []

    for m, label in months:
        monthly.append({
            "month": m,
            "month_label": label.get(lang, label["kk"]),
            "temp": col_mean(data, f"temp_{m}"),
            "precip": col_mean(data, f"precip_{m}"),
            "ndvi": col_mean(data, f"ndvi_{m}", 3),
            "spi": col_mean(data, f"SPI_{m}", 3),
        })

    monthly_district = []

    if month != "season":
        temp_col = f"temp_{month}"
        precip_col = f"precip_{month}"
        ndvi_col = f"ndvi_{month}"
        spi_col = f"SPI_{month}"

        month_agg = {}

        for col in [temp_col, precip_col, ndvi_col, spi_col]:
            if col in data.columns:
                month_agg[col] = "mean"

        if month_agg:
            month_df = (
                data.groupby("district")
                .agg(month_agg)
                .reset_index()
                .dropna(subset=["district"])
            )

            month_df["district_display"] = month_df["district"].apply(
                lambda x: translate_district(x, lang)
            )

            for _, row in month_df.iterrows():
                monthly_district.append({
                    "district": row["district"],
                    "district_display": row["district_display"],
                    "temp": safe_float(row.get(temp_col)),
                    "precip": safe_float(row.get(precip_col)),
                    "ndvi": safe_float(row.get(ndvi_col), 3),
                    "spi": safe_float(row.get(spi_col), 3),
                })

    compare_data = []
    error_data = []

    compare_source = data.dropna(subset=["yield_district"]).copy()

    if not compare_source.empty:
        preds = predict_for_year(all_df, 2025, compare_source)

        for i, (_, row) in enumerate(compare_source.iterrows()):
            actual = float(row["yield_district"])
            predicted = float(preds[i])
            diff = predicted - actual

            compare_data.append({
                "actual": safe_float(actual),
                "predicted": safe_float(predicted),
                "region": row.get("region_name", ""),
                "region_display": translate_region(row.get("region_name", ""), lang),
                "district": row.get("district", ""),
                "district_display": translate_district(row.get("district", ""), lang),
            })

            error_data.append({
                "error": safe_float(diff),
                "region": row.get("region_name", ""),
                "region_display": translate_region(row.get("region_name", ""), lang),
                "district": row.get("district", ""),
                "district_display": translate_district(row.get("district", ""), lang),
            })

    top_districts = district_avg.head(5).to_dict(orient="records")

    low_districts = (
        district_avg.tail(5)
        .sort_values("yield_district")
        .to_dict(orient="records")
        if "yield_district" in district_avg.columns
        else []
    )

    drought_risk = district_spi.head(10).to_dict(orient="records")

    sample_factors = []

    if not data.empty:
        sample_row = data.iloc[0]
        sample_factors = get_local_factors(
            int(sample_row["year"]),
            sample_row.get("region_name", ""),
            sample_row.get("district", "")
        )

    regions_raw = sorted(all_df["region_name"].dropna().unique().tolist())

    regions = [
        {
            "value": r,
            "label": translate_region(r, lang),
            "kk": translate_region(r, "kk"),
            "ru": translate_region(r, "ru"),
            "en": translate_region(r, "en"),
        }
        for r in regions_raw
    ]

    years = sorted(all_df["year"].dropna().unique().astype(int).tolist())

    return JsonResponse({
        "filters": {
            "year": year,
            "region": region,
            "month": month
        },
        "metrics": metrics,
        "years": years,
        "regions": regions,
        "yearly": yearly.to_dict(orient="records"),
        "region_avg": region_avg.to_dict(orient="records"),
        "district_avg": district_avg.to_dict(orient="records"),
        "district_ndvi": district_ndvi.to_dict(orient="records"),
        "district_spi": district_spi.to_dict(orient="records"),
        "monthly": monthly,
        "monthly_district": monthly_district,
        "compare": compare_data,
        "errors": error_data,
        "factors": sample_factors,
        "top_districts": top_districts,
        "low_districts": low_districts,
        "drought_risk": drought_risk,
    }, safe=False)