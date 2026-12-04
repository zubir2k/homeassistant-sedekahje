"""Constants for the Sedekah Je integration."""
from __future__ import annotations

from datetime import timedelta

DOMAIN = "sedekahje"
VERSION = "0.1.13"

CONF_ENTITY_ID = "entity_id"
CONF_STATE = "state"
CONF_CATEGORY = "category"
CONF_JUMAAT_REMINDER = "jumaat_reminder"
CONF_JUMAAT_TIME = "jumaat_time"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_ENTITY_ID = "zone.home"

DEFAULT_JUMAAT_REMINDER = True
DEFAULT_JUMAAT_TIME = "12:00:00"
DEFAULT_SCAN_INTERVAL_HOURS = 24
DEFAULT_UPDATE_INTERVAL = timedelta(hours=DEFAULT_SCAN_INTERVAL_HOURS)

JUMAAT_NOTIFICATION_ID = "sedekahje_jumaat"
ATTR_QR_ENTITY_ID = "qr_entity_id"

SERVICE_NEXT_RANDOM = "next_random"
SERVICE_SEND_JUMAAT_REMINDER = "send_jumaat_reminder"
