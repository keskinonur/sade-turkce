#!/usr/bin/env python3
"""Skill'i tek bir Markdown dosyasında birleştirir.

Skill klasörü yüklenemeyen yerler içindir: ChatGPT özel GPT'leri, Claude Projects,
Google AI Studio. Dosya SKILL.md gövdesini ve başvuru dosyalarını içerir. Betikler yoktur.

Kullanım:
    python3 araclar/tek_dosya.py sade-turkce-tam.md
"""

import json
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SKILL = KOK / "skills" / "sade-turkce"
BASVURU_SIRASI = ("sozluk.md", "yapay-zeka-kaliplari.md", "ornekler.md", "proje-sozlugu.md")

ON_SOZ = """# Sade Türkçe (STE-TR), tek dosya sürümü {surum}

Bu dosya sade-turkce skill'inin tek dosyalık kopyasıdır. Kaynak: https://github.com/keskinonur/sade-turkce

Bu sürümde betikler yoktur. Talimatlar `scripts/denetle.py` ya da `scripts/cikar.py` çalıştırmanı istediğinde bu adımı atla. Yerine "Kontrol listesi" bölümünü elle uygula. "references/..." diye anılan dosyalar bu dosyanın sonundaki bölümlerdir.

"""


def govde(metin):
    """YAML başlığını atar."""
    return re.sub(r"\A---\n.*?\n---\n", "", metin, count=1, flags=re.S).strip()


def bir_alt_duzey(metin):
    """Başvuru dosyasının başlıklarını bir düzey indirir; ana başlıkla çakışmasın."""
    satirlar = []
    kod = False
    for satir in metin.splitlines():
        if satir.lstrip().startswith(("```", "~~~")):
            kod = not kod
        if not kod and re.match(r"#{1,5} ", satir):
            satir = "#" + satir
        satirlar.append(satir)
    return "\n".join(satirlar)


def olustur():
    surum = json.loads((KOK / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    parcalar = [ON_SOZ.format(surum=surum), govde((SKILL / "SKILL.md").read_text(encoding="utf-8"))]
    adlar = list(BASVURU_SIRASI) + sorted(
        p.name for p in (SKILL / "references").glob("*.md") if p.name not in BASVURU_SIRASI)
    for ad in adlar:
        metin = (SKILL / "references" / ad).read_text(encoding="utf-8").strip()
        parcalar.append(f"---\n\n# Ek: references/{ad}\n\n{bir_alt_duzey(metin)}")
    return "\n\n".join(parcalar) + "\n"


def main():
    if len(sys.argv) != 2:
        print("Kullanım: python3 araclar/tek_dosya.py CIKTI.md", file=sys.stderr)
        sys.exit(2)
    Path(sys.argv[1]).write_text(olustur(), encoding="utf-8")


if __name__ == "__main__":
    main()
