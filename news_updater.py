#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Met à jour news_lock.json à partir du calendrier Forex Factory."""

import json
import logging
import os
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from urllib.request import Request, urlopen


NEWS_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
NEWS_FILE = Path(__file__).resolve().parent / "news_lock.json"

WATCHED_CURRENCIES = {
    "USD", "EUR", "GBP", "JPY", "CAD",
    "AUD", "CHF", "CNY", "NZD"
}

HIGH_IMPACT = "High"
MINUTES_BEFORE = 30
MINUTES_AFTER = 30
FETCH_ATTEMPTS = 3
FETCH_TIMEOUT_SECONDS = 15


# ==========================================
# LOGGING FICHIER
# ==========================================

LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "news_updater.log"

logging.basicConfig(
    filename=str(LOG_FILE),
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8",
)


def log_info(msg):
    print(msg)
    logging.info(msg)


def log_warning(msg):
    print(msg)
    logging.warning(msg)


def log_error(msg):
    print(msg)
    logging.error(msg)


# ==========================================
# UTILITAIRES
# ==========================================

def utc_now():
    return datetime.now(timezone.utc)


def iso_utc(value):
    return (
        value.astimezone(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def parse_event_date(date_string):
    """Parse une date ISO avec fuseau explicite."""
    if not isinstance(date_string, str) or not date_string.strip():
        raise ValueError("date absente ou invalide")

    parsed = datetime.fromisoformat(
        date_string.strip().replace("Z", "+00:00")
    )

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("date sans fuseau horaire")

    return parsed.astimezone(timezone.utc)


def read_state() -> Optional[dict]:
    """Lit le news_lock.json existant sans lever d'exception."""
    try:
        if not NEWS_FILE.exists():
            return None
        with NEWS_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


# ==========================================
# TÉLÉCHARGEMENT DU CALENDRIER
# ==========================================

def fetch_news():
    """Télécharge le calendrier avec 3 tentatives."""
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; NewsCalendarUpdater/1.0)"
    }

    last_error = None

    for attempt in range(1, FETCH_ATTEMPTS + 1):
        try:
            request = Request(NEWS_URL, headers=headers)

            with urlopen(
                request,
                timeout=FETCH_TIMEOUT_SECONDS
            ) as response:

                if response.status != 200:
                    raise RuntimeError(
                        f"HTTP status {response.status}"
                    )

                payload = response.read().decode("utf-8")

            data = json.loads(payload)

            if not isinstance(data, list):
                raise ValueError(
                    "format du calendrier inattendu : liste attendue"
                )

            return data

        except Exception as exc:
            last_error = exc

            log_warning(
                f"[NEWS] Échec téléchargement "
                f"{attempt}/{FETCH_ATTEMPTS}: {exc}"
            )

            if attempt < FETCH_ATTEMPTS:
                delay = 2 ** (attempt - 1)
                time.sleep(delay)

    raise RuntimeError(
        f"Impossible de récupérer le calendrier après "
        f"{FETCH_ATTEMPTS} tentatives: {last_error}"
    )


# ==========================================
# ÉCRITURE ATOMIQUE
# ==========================================

def write_state_atomic(state):
    """Évite qu'EA lise un JSON partiellement écrit."""
    NEWS_FILE.parent.mkdir(parents=True, exist_ok=True)

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(NEWS_FILE.parent),
            prefix=NEWS_FILE.name + ".",
            suffix=".tmp",
            delete=False,
        ) as temp_file:

            temp_path = temp_file.name

            json.dump(
                state,
                temp_file,
                ensure_ascii=False,
                indent=2
            )

            temp_file.flush()
            os.fsync(temp_file.fileno())

        os.replace(temp_path, NEWS_FILE)
        return True

    except Exception as exc:
        log_error(f"[NEWS] Erreur écriture fichier: {exc}")

        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass

        return False


# ==========================================
# GESTION DES ERREURS SANS FAUX BLACKOUT
# ==========================================

def write_error_state(now, reason):
    """
    En cas d'erreur (fetch, date invalide...), on n'écrit PAS
    blackout=true, sauf si un vrai blackout est déjà actif et
    encore dans le futur (on le conserve tel quel, sans le repousser).

    Cela évite que l'EA ajoute post_news_cooldown_minutes sur une
    erreur système et que les timeouts répétés prolongent le verrou.
    """
    existing = read_state()

    if isinstance(existing, dict) and existing.get("blackout") is True:
        end_value = existing.get("blackout_end")
        if isinstance(end_value, str):
            try:
                end_dt = parse_event_date(end_value)
                if end_dt > now:
                    # Vrai blackout encore actif : on le conserve,
                    # sans modifier sa date de fin.
                    kept = dict(existing)
                    kept["status"] = "ERROR"
                    kept["updated_at"] = iso_utc(now)
                    kept["error"] = str(reason)
                    log_warning(
                        f"[NEWS] Erreur '{reason}' mais blackout réel "
                        f"déjà actif jusqu'à {existing.get('blackout_end')} "
                        f"— conservé sans extension."
                    )
                    return write_state_atomic(kept)
            except Exception:
                pass

    # Aucun blackout réel actif : on écrit blackout=false.
    state = {
        "blackout": False,
        "blackout_end": iso_utc(now),
        "event_title": None,
        "event_time": None,
        "country": None,
        "status": "ERROR",
        "updated_at": iso_utc(now),
        "active_events_count": 0,
        "error": str(reason),
    }

    log_error(
        f"[NEWS] Erreur '{reason}' — blackout=false "
        f"(pas de faux verrou pour l'EA)."
    )

    return write_state_atomic(state)


# ==========================================
# NORMALISATION
# ==========================================

def normalize_currency(event):
    return str(
        event.get("country", "")
    ).strip().upper()


# ==========================================
# MISE À JOUR DU CALENDRIER
# ==========================================

def update_news():
    now = utc_now()

    # 1. Récupération du calendrier
    try:
        events = fetch_news()

    except Exception as exc:
        return write_error_state(
            now,
            f"fetch error: {exc}"
        )

    active_events = []
    invalid_events = []

    # 2. Analyse des événements
    for event in events:

        if not isinstance(event, dict):
            continue

        impact = str(
            event.get("impact", "")
        ).strip().lower()

        if impact != HIGH_IMPACT.lower():
            continue

        currency = normalize_currency(event)

        if currency not in WATCHED_CURRENCIES:
            continue

        title = str(
            event.get("title", "Unknown event")
        )

        raw_date = event.get("date")

        try:
            event_time = parse_event_date(raw_date)

        except Exception as exc:
            invalid_events.append(
                f"{title} ({currency}): {exc}"
            )
            continue

        blackout_start = (
            event_time - timedelta(minutes=MINUTES_BEFORE)
        )

        blackout_end = (
            event_time + timedelta(minutes=MINUTES_AFTER)
        )

        if blackout_start <= now <= blackout_end:
            active_events.append({
                "title": title,
                "country": currency,
                "event_time": event_time,
                "blackout_end": blackout_end,
            })

    # 3. Date invalide sur un événement High : plus de faux blackout
    if invalid_events:
        reason = "; ".join(invalid_events)

        log_error(
            f"[NEWS] {len(invalid_events)} événement(s) "
            f"High avec date invalide."
        )

        for entry in invalid_events:
            log_error(f"  - {entry}")

        return write_error_state(
            now,
            f"invalid High-impact event dates: {reason}"
        )

    # 4. Blackout normal si un vrai événement est actif
    if active_events:

        selected = max(
            active_events,
            key=lambda item: item["blackout_end"]
        )

        state = {
            "blackout": True,
            "blackout_end": iso_utc(
                selected["blackout_end"]
            ),
            "event_title": selected["title"],
            "event_time": iso_utc(
                selected["event_time"]
            ),
            "country": selected["country"],
            "status": "OK",
            "updated_at": iso_utc(now),
            "active_events_count": len(active_events),
        }

        log_info(
            f"[NEWS] BLACKOUT actif: "
            f"{selected['title']} "
            f"({selected['country']}) "
            f"jusqu'à {state['blackout_end']} "
            f"| événements actifs: {len(active_events)}"
        )

        return write_state_atomic(state)

    # 5. Aucun événement actif
    state = {
        "blackout": False,
        "blackout_end": iso_utc(now),
        "event_title": None,
        "event_time": None,
        "country": None,
        "status": "OK",
        "updated_at": iso_utc(now),
        "active_events_count": 0,
    }

    log_info(
        "[NEWS] Aucun événement High surveillé "
        "dans la fenêtre de blackout."
    )

    return write_state_atomic(state)


# ==========================================
# EXÉCUTION
# ==========================================

if __name__ == "__main__":

    success = update_news()

    raise SystemExit(0 if success else 1)