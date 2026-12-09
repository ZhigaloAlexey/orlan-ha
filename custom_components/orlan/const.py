"""Константы интеграции OIB Orlan Security."""

DOMAIN = "orlan"

SITES = {
    "orlan.ua": "https://orlan.ua",
    "lun.ortus.io": "https://lun.ortus.io",
}

CONF_SITE = "site"
CONF_EMAIL = "email"
CONF_PASSWORD = "password"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_MAKE_REQUEST_STATE = "make_request_state"
CONF_REQUEST_STATE_DELAY = "request_state_delay"

DEFAULT_SITE = "https://orlan.ua"
DEFAULT_SCAN_INTERVAL = 60
DEFAULT_MAKE_REQUEST_STATE = False
DEFAULT_REQUEST_STATE_DELAY = 15
CONF_CHANNEL_TIMEOUT = "channel_timeout"
DEFAULT_CHANNEL_TIMEOUT = 6  # минут

STORAGE_KEY = f"{DOMAIN}.arm_states"
STORAGE_KEY_POWER = f"{DOMAIN}.power_states"
STORAGE_VERSION = 1

ARM_STATE_ARMED = "armed_away"
ARM_STATE_ARMED_HOME = "armed_home"
ARM_STATE_DISARMED = "disarmed"
ARM_STATE_UNKNOWN = "unknown"

DISARM_KEYWORDS = [
    "снятие с охраны",
    "снят с охраны",
    "дистанционное снятие",
    "снятие пользовательским",
    "не под охраной",
    "disarming",
    "disarming with a password",
    "disarming with user password",
]

ARM_HOME_KEYWORDS = [
    "остаюсь дома",
    "постановка дома",
    "at home",
]

ARM_KEYWORDS = [
    "постановка под охрану",
    "постановка в охрану",
    "дистанционная постановка",
    "постановка пользовательским",
    "под охраной",
    "arming",
    "automatic arming",
    "quick arming",
    "arming with a password",
    "arming with user password",
    "быстрая постановка",
    "quick arming",
]

IGNORE_CODE_TYPES = {"запрос состояния", "проблема опроса"}

POWER_STATE_OK = "ok"
POWER_STATE_LOST = "lost"
BATTERY_STATE_OK = "ok"
BATTERY_STATE_PROBLEM = "problem"

POWER_LOST_KEYWORDS = [
    "потеря основного питания",
    "отсутствие основного электропитания",
    "mains power loss",
]
POWER_OK_KEYWORDS = [
    "норма основного питания",
    "основное электропитание ппкоп в норме",
    "main power restoral",
    "restore main power",
]
BATTERY_PROBLEM_KEYWORDS = [
    "проблема акб",
    "резервное электропитание ниже нормы",
    "аккумулятор разряжен",
    "battery fault",
    "backup power battery is discharged",
]
BATTERY_OK_KEYWORDS = [
    "норма акб",
    "резервное электропитание в норме",
    "battery restore",
    "backup power restore",
]

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36"
)

EVENT_ZONE_CHANGED = f"{DOMAIN}_zone_changed"
EVENT_ARM_CHANGED = f"{DOMAIN}_arm_changed"
EVENT_NEW_EVENT = f"{DOMAIN}_new_event"

PLATFORMS = ["alarm_control_panel", "binary_sensor", "sensor"]