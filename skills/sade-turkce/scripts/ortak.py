"""denetle.py ve cikar.py betiklerinin ortak parçaları.

Yalnız Python 3 standart kütüphanesini kullanır.
"""

import sys
from pathlib import Path

REF_DIR = Path(__file__).resolve().parent.parent / "references"

# Simge olarak yazılan birimler. Kelime birimleri (dakika, gün) cikar.py içindedir.
SEMBOL_BIRIMLER = (
    "mm", "cm", "dm", "km", "m", "µm", "μm", "kg", "g", "mg", "N", "kN", "Nm", "MPa", "GPa",
    "Pa", "kPa", "bar", "mbar", "psi", "V", "kV", "mV", "A", "mA", "Ah", "mAh", "W", "kW",
    "kWh", "MW", "kVA", "Ω", "kΩ", "J", "kJ", "Hz", "kHz", "MHz", "rpm", "d/dk", "dev/dk",
    "devir/dk", "devir/dakika", "°C", "°F", "°", "K", "s", "sn", "ms", "dk", "h", "L", "l",
    "ml", "mL", "lt", "dB", "dBA", "lux", "lx", "kB", "KB", "MB", "GB", "TB", "min", "gr", "Kw",
    "TL", "EUR", "USD", "€", "$", "₺",
)


def kucuk(s):
    """Türkçe küçük harf: I -> ı, İ -> i."""
    return s.replace("I", "ı").replace("İ", "i").lower()


def utf8_ayarla():
    """Windows konsolunda da UTF-8 okuyup yazar."""
    for akis in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(akis, "reconfigure"):
            akis.reconfigure(encoding="utf-8")


def hata_ile_cik(mesaj):
    print(f"Hata: {mesaj}", file=sys.stderr)
    sys.exit(2)


def dosya_oku(yol):
    """Dosyayı ya da "-" için standart girdiyi okur. Okunamazsa 2 ile çıkar."""
    try:
        if str(yol) == "-":
            return sys.stdin.read().lstrip("\ufeff")
        return Path(yol).read_text(encoding="utf-8-sig")
    except OSError as e:
        hata_ile_cik(f"{yol} okunamadı ({e.strerror}).")
    except UnicodeDecodeError:
        hata_ile_cik(f"{yol} UTF-8 değil.")
