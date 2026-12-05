# # news_updater.py
# import requests
# import json
# import datetime
# from pathlib import Path

# # ==========================================
# # CONFIGURATION
# # ==========================================
# NEWS_FILE = Path(__file__).resolve().parent / "news_lock.json"
# MINUTES_BEFORE = 30
# MINUTES_AFTER = 30
# IMPACT_LEVEL = "High"

# # On surveille les devises majeures. 
# # USD est le plus critique pour XAUUSD et BTCUSD.
# CURRENCIES = ["USD", "EUR", "GBP", "JPY"]

# def fetch_news():
#     """Récupère le calendrier économique de la semaine (ForexFactory)"""
#     url = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
#     headers = {"User-Agent": "Mozilla/5.0"}
#     try:
#         response = requests.get(url, headers=headers, timeout=10)
#         response.raise_for_status()
#         return response.json()
#     except Exception as e:
#         print(f"[ERROR] Impossible de récupérer les news: {e}")
#         return []

# def update_lock_file():
#     news_data = fetch_news()
#     now = datetime.datetime.now(datetime.timezone.utc)
    
#     blackout_active = False
#     blackout_end = None
#     active_event = None

#     for event in news_data:
#         # Filtrer par impact (High = Rouge) et par devise
#         if event.get("impact") != IMPACT_LEVEL:
#             continue
#         if event.get("country") not in CURRENCIES:
#             continue

#         # Convertir l'heure de la news en UTC (le flux ForexFactory donne l'heure EST/EDT)
#         try:
#             event_time = datetime.datetime.fromisoformat(event["date"])
#             event_time_utc = event_time.astimezone(datetime.timezone.utc)
#         except Exception:
#             continue

#         # Calculer la fenêtre de blocage
#         start_window = event_time_utc - datetime.timedelta(minutes=MINUTES_BEFORE)
#         end_window = event_time_utc + datetime.timedelta(minutes=MINUTES_AFTER)

#         # Si l'heure actuelle est DANS la fenêtre
#         if start_window <= now <= end_window:
#             blackout_active = True
#             blackout_end = end_window
#             active_event = event
#             break # On s'arrête à la première news active

#     # Préparer le fichier JSON pour l'EA
#     if blackout_active:
#         lock_data = {
#             "blackout": True,
#             "blackout_end": blackout_end.isoformat(),
#             "event_title": active_event.get("title"),
#             "event_time": event_time_utc.isoformat(),
#             "country": active_event.get("country")
#         }
#         print(f"[{now.strftime('%H:%M:%S')}] 🚫 BLACKOUT ACTIF : {lock_data['country']} {lock_data['event_title']} (jusqu'à {lock_data['blackout_end']})")
#     else:
#         lock_data = {
#             "blackout": False,
#             "blackout_end": now.isoformat()
#         }
#         print(f"[{now.strftime('%H:%M:%S')}] ✅ Aucune news bloquante. Le trading est autorisé.")

#     # Écriture du fichier
#     with open(NEWS_FILE, "w", encoding="utf-8") as f:
#         json.dump(lock_data, f, indent=4)

# if __name__ == "__main__":
#     update_lock_file()



import requests
import json
import datetime
import os
import tempfile
import time

from pathlib import Path

# ==========================================
# CONFIGURATION
# ==========================================

NEWS_FILE = Path(__file__).resolve().parent / "news_lock.json"

NEWS_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"

MINUTES_BEFORE = 30
MINUTES_AFTER = 30

IMPACT_LEVEL = "High"

# Couverture élargie pour XAUUSD et BTCUSD
CURRENCIES = [
    "USD",
    "EUR",
    "GBP",
    "JPY",
    "CAD",
    "AUD",
    "CHF",
    "CNY",
    "NZD"
]

REQUEST_TIMEOUT = 15
MAX_RETRIES = 3

# En cas de panne, verrouillage temporaire de sécurité.
# Le prochain téléchargement réussi rétablira l'état normal.
ERROR_LOCK_HOURS = 24

UTC = datetime.timezone.utc


# ==========================================
# FETCH NEWS
# ==========================================

def fetch_news():
    """
    Récupère le calendrier ForexFactory.
    Effectue plusieurs tentatives en cas d'échec.
    """

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    last_error = None

    for attempt in range(MAX_RETRIES):

        try:

            response = requests.get(
                NEWS_URL,
                headers=headers,
                timeout=REQUEST_TIMEOUT
            )

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, list):
                raise ValueError(
                    "Format du calendrier économique invalide"
                )

            return data

        except (
            requests.RequestException,
            ValueError
        ) as error:

            last_error = error

            print(
                f"[WARNING] Tentative {attempt + 1}/"
                f"{MAX_RETRIES} échouée : {error}"
            )

            if attempt < MAX_RETRIES - 1:
                time.sleep(2 ** attempt)

    raise RuntimeError(
        f"Impossible de récupérer les actualités : {last_error}"
    )


# ==========================================
# DATE CONVERSION
# ==========================================

def parse_event_date(date_string):
    """
    Convertit une date ISO 8601 en UTC.

    Le flux ForexFactory fournit un décalage
    explicite, par exemple -05:00 ou -04:00.

    Aucune supposition sur le fuseau local
    de la machine n'est effectuée.
    """

    if not date_string:
        raise ValueError("Date de l'événement absente")

    event_time = datetime.datetime.fromisoformat(
        date_string.replace("Z", "+00:00")
    )

    if event_time.tzinfo is None:
        raise ValueError(
            "Date sans fuseau horaire explicite"
        )

    return event_time.astimezone(UTC)


# ==========================================
# ATOMIC JSON WRITE
# ==========================================

def write_lock_file(lock_data):
    """
    Écriture sécurisée :
    fichier temporaire puis remplacement atomique.
    """

    NEWS_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temp_path = None

    try:

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=NEWS_FILE.parent,
            suffix=".tmp",
            delete=False
        ) as temp_file:

            json.dump(
                lock_data,
                temp_file,
                indent=4,
                ensure_ascii=False
            )

            temp_file.flush()
            os.fsync(temp_file.fileno())

            temp_path = Path(temp_file.name)

        os.replace(
            temp_path,
            NEWS_FILE
        )

    finally:

        if temp_path and temp_path.exists():
            temp_path.unlink()


# ==========================================
# ERROR LOCK
# ==========================================

def activate_error_lock(now, reason):
    """
    Bloque les nouvelles entrées si les données
    économiques ne peuvent pas être vérifiées.
    """

    lock_data = {
        "blackout": True,
        "blackout_end": (
            now + datetime.timedelta(
                hours=ERROR_LOCK_HOURS
            )
        ).isoformat(),
        "event_title": "NEWS DATA UNAVAILABLE",
        "event_time": now.isoformat(),
        "country": "SYSTEM",
        "status": "ERROR",
        "updated_at": now.isoformat(),
        "error": str(reason)
    }

    try:

        write_lock_file(lock_data)

        print(
            "[CRITICAL] NEWS LOCK ACTIVÉ : "
            "données économiques indisponibles."
        )

    except Exception as write_error:

        print(
            f"[CRITICAL] Impossible d'écrire le verrou : "
            f"{write_error}"
        )

    return False


# ==========================================
# UPDATE LOCK FILE
# ==========================================

def update_lock_file():

    now = datetime.datetime.now(UTC)

    # ======================================
    # 1. DOWNLOAD
    # ======================================

    try:

        news_data = fetch_news()

    except Exception as error:

        return activate_error_lock(
            now,
            error
        )

    # ======================================
    # 2. FILTER RELEVANT EVENTS
    # ======================================

    active_events = []

    invalid_events = []

    for event in news_data:

        if not isinstance(event, dict):
            continue

        if event.get("impact") != IMPACT_LEVEL:
            continue

        if event.get("country") not in CURRENCIES:
            continue

        try:

            event_time_utc = parse_event_date(
                event.get("date")
            )

        except (ValueError, TypeError) as error:

            invalid_events.append({
                "title": event.get("title"),
                "country": event.get("country"),
                "error": str(error)
            })

            continue

        # ==================================
        # 3. CALCULATE BLACKOUT WINDOW
        # ==================================

        start_window = (
            event_time_utc -
            datetime.timedelta(
                minutes=MINUTES_BEFORE
            )
        )

        end_window = (
            event_time_utc +
            datetime.timedelta(
                minutes=MINUTES_AFTER
            )
        )

        if start_window <= now <= end_window:

            active_events.append({
                "title": event.get("title"),
                "country": event.get("country"),
                "event_time": event_time_utc,
                "blackout_end": end_window
            })

    # ======================================
    # 4. DATA QUALITY CHECK
    # ======================================

    # Ne pas autoriser le trading si une annonce
    # pertinente ne peut pas être interprétée.

    if invalid_events:

        return activate_error_lock(
            now,
            f"{len(invalid_events)} événement(s) "
            "avec date invalide"
        )

    # ======================================
    # 5. ACTIVE BLACKOUT
    # ======================================

    if active_events:

        # On retient l'événement dont la fenêtre
        # de blocage se termine le plus tard.

        latest_event = max(
            active_events,
            key=lambda event: event["blackout_end"]
        )

        blackout_end = latest_event["blackout_end"]

        lock_data = {
            "blackout": True,
            "blackout_end": blackout_end.isoformat(),
            "event_title": latest_event["title"],
            "event_time": latest_event["event_time"].isoformat(),
            "country": latest_event["country"],
            "status": "OK",
            "updated_at": now.isoformat(),
            "active_events_count": len(active_events)
        }

        print(
            f"[{now.strftime('%H:%M:%S')}] "
            f"BLACKOUT ACTIF | "
            f"{len(active_events)} événement(s) | "
            f"Fin : {blackout_end.isoformat()}"
        )

        for event in active_events:

            print(
                f"  - {event['country']} : "
                f"{event['title']}"
            )

    # ======================================
    # 6. NO ACTIVE BLACKOUT
    # ======================================

    else:

        lock_data = {
            "blackout": False,
            "blackout_end": now.isoformat(),
            "status": "OK",
            "updated_at": now.isoformat()
        }

        print(
            f"[{now.strftime('%H:%M:%S')}] "
            "Aucune actualité High bloquante."
        )

    # ======================================
    # 7. WRITE JSON
    # ======================================

    try:

        write_lock_file(lock_data)

    except Exception as error:

        print(
            f"[CRITICAL] Échec écriture JSON : {error}"
        )

        return False

    return True


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":

    success = update_lock_file()

    if not success:
        print("[NEWS UPDATER] Mise à jour non validée.")
