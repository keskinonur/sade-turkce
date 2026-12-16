"""Sade Türkçe skill testleri. Yalnız standart kütüphane kullanır.

Çalıştırma: python3 -m unittest discover -s tests -v
"""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SKILL = KOK / "skills" / "sade-turkce"
BETIK = SKILL / "scripts"
ORNEK = KOK / "tests" / "ornekler"


def calistir(betik, *argumanlar):
    return subprocess.run(
        [sys.executable, str(BETIK / betik), *map(str, argumanlar)],
        capture_output=True, text=True, encoding="utf-8",
    )


def denetle_metin(metin, *secenekler):
    """Metni denetler. (çıkış kodu, bulgular, özet) döndürür."""
    sonuc = subprocess.run(
        [sys.executable, str(BETIK / "denetle.py"), "-", "--json", *secenekler],
        input=metin, capture_output=True, text=True, encoding="utf-8",
    )
    veri = json.loads(sonuc.stdout)
    return sonuc.returncode, veri["bulgular"], veri["ozet"]


def karsilastir_metin(kaynak, sade):
    """İki metni karşılaştırır. (çıkış kodu, rapor) döndürür."""
    with tempfile.TemporaryDirectory() as klasor:
        k, s = Path(klasor) / "kaynak.md", Path(klasor) / "sade.md"
        k.write_text(kaynak, encoding="utf-8")
        s.write_text(sade, encoding="utf-8")
        sonuc = calistir("cikar.py", k, "--karsilastir", s)
    return sonuc.returncode, sonuc.stdout


class OnBilgiTesti(unittest.TestCase):
    def setUp(self):
        metin = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.on_bilgi = metin.split("---")[1]

    def alan(self, ad):
        m = re.search(rf"^{ad}: (.*)$", self.on_bilgi, re.M)
        self.assertIsNotNone(m, f"{ad} alanı yok")
        return m.group(1).strip()

    def test_ad_kurallara_uyar(self):
        ad = self.alan("name")
        self.assertRegex(ad, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(ad), 64)
        self.assertEqual(ad, SKILL.name)

    def test_aciklama_claude_ai_sinirinda(self):
        # claude.ai yükleme sayfası 200 karakter sınırı yazıyor; açık standart 1024.
        self.assertLessEqual(len(self.alan("description")), 200)

    def test_on_bilgi_alanlari_standartta(self):
        # Agent Skills standardının izin verdiği üst düzey alanlar
        izinli = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
        alanlar = set(re.findall(r"^([A-Za-z][\w-]*):", self.on_bilgi, re.M))
        self.assertTrue(alanlar <= izinli, f"standart dışı alan: {alanlar - izinli}")
        self.assertTrue(self.alan("description"))
        self.assertNotIn("--", self.alan("name"))

    def test_skill_govdesi_kisa(self):
        # Standart, SKILL.md gövdesini 500 satırın altında tutmayı önerir.
        satir = len((SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines())
        self.assertLess(satir, 500)

    def test_eklenti_dosyalari_tutarli(self):
        eklenti = json.loads((KOK / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        pazar = json.loads((KOK / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertRegex(eklenti["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(eklenti["name"], self.alan("name"))
        self.assertEqual(eklenti["license"], self.alan("license"))
        self.assertIn(eklenti["name"], [p["name"] for p in pazar["plugins"]])

    def test_sapkali_harf_yok(self):
        # evals/ içindeki senaryolar bilerek şapkalı girdi içerebilir.
        belgeler = [d for d in SKILL.rglob("*.md") if "evals" not in d.parts]
        for dosya in belgeler + [KOK / "README.md", KOK / "CHANGELOG.md"]:
            metin = dosya.read_text(encoding="utf-8")
            temiz = re.sub(r"`[^`]*`", "", metin)
            self.assertNotRegex(temiz, "[âîûÂÎÛ]", f"{dosya.name} şapkalı harf içeriyor")


class DenetimTesti(unittest.TestCase):
    def test_skill_dosyalari_temiz(self):
        for dosya in [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md")), KOK / "README.md"]:
            sonuc = calistir("denetle.py", dosya)
            self.assertEqual(sonuc.returncode, 0, sonuc.stdout)
            self.assertIn("HATA: 0", sonuc.stdout)

    def test_kotu_metin_yakalanir(self):
        sonuc = calistir("denetle.py", ORNEK / "kotu.md")
        self.assertEqual(sonuc.returncode, 1)
        for kod in ("H2", "C4", "C3", "C6", "C7", "Y1", "K3", "K5"):
            self.assertIn(f"] {kod} ", sonuc.stdout, f"{kod} bulunamadı")

    def test_temiz_ornek_bulgu_vermez(self):
        sonuc = calistir("denetle.py", ORNEK / "sade.md")
        self.assertIn("HATA: 0  UYARI: 0", sonuc.stdout)

    def test_standart_girdi(self):
        sonuc = subprocess.run(
            [sys.executable, str(BETIK / "denetle.py"), "-"],
            input="Sistem veri toplamaktadır.", capture_output=True, text=True, encoding="utf-8",
        )
        self.assertIn("toplamaktadır", sonuc.stdout)


class KarsilastirmaTesti(unittest.TestCase):
    def test_degisen_ve_eksik_degerler(self):
        sonuc = calistir("cikar.py", ORNEK / "kaynak.md", "--karsilastir", ORNEK / "sade.md")
        self.assertEqual(sonuc.returncode, 1)
        self.assertIn("0,2 mm", sonuc.stdout)
        self.assertIn("12 dakika", sonuc.stdout)
        self.assertIn("0,5 mm", sonuc.stdout)

    def test_ayni_metin_temiz(self):
        sonuc = calistir("cikar.py", ORNEK / "kaynak.md", "--karsilastir", ORNEK / "kaynak.md")
        self.assertEqual(sonuc.returncode, 0, sonuc.stdout)

    def test_esanlamli_supesi(self):
        sonuc = calistir("cikar.py", ORNEK / "kaynak.md")
        self.assertIn("makine", sonuc.stdout)
        self.assertIn("ünite", sonuc.stdout)


class BilgiKorumaTesti(unittest.TestCase):
    """cikar.py --karsilastir: değer ve uyarı kaybı."""

    def hata(self, kaynak, sade, *beklenen):
        kod, rapor = karsilastir_metin(kaynak, sade)
        self.assertEqual(kod, 1, rapor)
        for b in beklenen:
            self.assertIn(b, rapor)

    def temiz(self, kaynak, sade):
        kod, rapor = karsilastir_metin(kaynak, sade)
        self.assertEqual(kod, 0, rapor)
        self.assertNotIn("[UYARI]", rapor)
        return rapor

    def test_eksi_isareti(self):
        self.hata("Ortam -20 °C olur.", "Ortam 20 °C olur.", "[HATA] -20 °C")
        self.hata("-20 °C altında durur.", "20 °C altında durur.", "[HATA] -20 °C")
        self.hata("Alt sınır (-5 bar).", "Alt sınır (5 bar).", "[HATA] -5 bar")
        self.temiz("Ortam eksi 20 °C olur.", "Ortam -20 °C olur.")

    def test_aralik_tiresi_eksi_degildir(self):
        self.temiz("Ortam 10-20 °C olur.", "Ortam 10 °C ile 20 °C arasıdır.")
        self.temiz("Oran %5-%10 olur.", "Oran %5 ile %10 arasıdır.")
        self.temiz("Ortam -20 ile 40 °C arasıdır.", "Ortam -20 °C ile 40 °C arasıdır.")

    def test_arti_eksi_isareti(self):
        self.hata("Boy 10±0,2 mm.", "Boy 10 mm, sapma 0,2 mm.", "[HATA] ±0,2 mm")

    def test_ondalik_ve_binlik(self):
        self.temiz("Boşluk 0.005 mm.", "Boşluk 0,005 mm.")
        self.temiz("Tutar 1.250,50 TL.", "Tutar 1250,5 TL.")
        self.temiz("Tutar 1,250.50 TL.", "Tutar 1.250,50 TL.")
        self.temiz("Kalıp 20.000 vuruş yapar.", "Kalıp 20000 vuruş yapar.")
        self.hata("Boşluk 0.005 mm.", "Boşluk 5 mm.", "[HATA] 0.005 mm")

    def test_birim_kaybi_ve_degisimi(self):
        self.hata("Cıvatayı 45 Nm ile sıkın.", "Cıvatayı 45 ile sıkın.", "[HATA] 45 Nm")
        self.hata("Boy 10 mm.", "Boy 10 cm.", "[HATA] 10 mm")
        self.hata("Hız 10 mm/s.", "Hız 10 mm/dk.", "[HATA] 10 mm/s")
        self.hata("Kasa 5 adet parça alır.", "Kasa 5 kg parça alır.", "[HATA] 5 adet")

    def test_birimin_farkli_yazimi_temiz(self):
        self.temiz("Süre 12 dakikadır.", "Süre 12 dk.")
        self.temiz("İş 3 gün içinde biter.", "İş 3 günde biter.")
        self.temiz("Cihaz 2026 yılında alındı.", "Cihaz 2026'da alındı.")
        self.temiz("5 adet deneme vuruşu yapılır.", "5 deneme vuruşu yapın.")

    def test_birim_eklenirse_uyarir(self):
        kod, rapor = karsilastir_metin("Torku 45 yapın.", "Torku 45 Nm yapın.")
        self.assertEqual(kod, 0)
        self.assertIn("birim eklenmiş", rapor)

    def test_tekrarli_sayilar(self):
        self.hata("Besleme 24 V. Test 24 saat sürer.", "Besleme 24 V.", "[HATA] 24 saat")
        # Aynı değerin ikinci geçişi meşru bir tekrar olabilir: UYARI
        kod, rapor = karsilastir_metin("Boy 10 mm. En 10 mm.", "Boy 10 mm.")
        self.assertEqual(kod, 0)
        self.assertIn("[UYARI] 10 mm: kaynakta 2 kez, sade metinde 1 kez", rapor)

    def test_yuzde(self):
        self.temiz("Fire 5 % arttı.", "Fire %5 arttı.")
        self.temiz("Fire yüzde 5 arttı.", "Fire %5 arttı.")
        self.hata("Fire 5 % arttı.", "Fire 5 arttı.", "[HATA] %5")
        self.hata("Fire %30 azaldı.", "Fire azaldı.", "[HATA] %30")

    def test_baglamli_tek_hane(self):
        self.hata("Hat 3 durdu.", "Hat 5 durdu.", "[HATA] hat 3")
        self.hata("Vana 4 kapalı.", "Vana kapalı.", "[HATA] vana 4")
        self.hata("Şalteri 0 konumuna getirin.", "Şalteri 1 konumuna getirin.", "[HATA] konum 0")
        self.temiz("Bakımda hat 3'te duruş oldu.", "Duruş 3. hatta oldu.")
        self.temiz("Kutuda 3 parça var.", "Kutuda üç parça var.")

    def test_carpi_isaretli_olcu(self):
        self.hata("Levha 10x20 mm.", "Levha 10x30 mm.", "[HATA] 20 mm")

    def test_baglanti_metni_bozulmaz(self):
        self.hata("Bkz. [kılavuz](https://ornek.com/a) 45 Nm.", "Bkz. kılavuz.", "[HATA] 45 Nm")

    def test_cok_kelimeli_esanlamli(self):
        with tempfile.TemporaryDirectory() as klasor:
            dosya = Path(klasor) / "a.md"
            dosya.write_text("Tork 45 Nm olur. Sıkma momenti tabloda yazar. Pano ve elektrik dolabı kilitli.",
                             encoding="utf-8")
            cikti = calistir("cikar.py", dosya).stdout
            self.assertIn("tork (1)", cikti)
            self.assertIn("sıkma momen (1)", cikti)
            self.assertIn("elektrik dolab (1)", cikti)
            dosya.write_text("Taşıyıcı bant durdu.", encoding="utf-8")  # kendi içinde iki kez sayılmaz
            self.assertNotIn("taşıyıcı bant (1)", calistir("cikar.py", dosya).stdout)

    def test_uyari_seviyesi(self):
        kod, rapor = karsilastir_metin("DİKKAT: Kapağı açmayın.", "UYARI: Kapağı açmayın.")
        self.assertEqual(kod, 0, rapor)
        self.assertIn("[BİLGİ] Bir uyarının seviyesi yükseltilmiş", rapor)
        self.hata("UYARI: Kapağı açmayın.", "DİKKAT: Kapağı açmayın.", "seviyesi düşürülmüş")
        self.hata("UYARI: a.\n\nNOT: b.", "UYARI: a.", "eksik uyarı")
        self.hata("TEHLİKE: a.\n\nNOT: b.", "UYARI: a.\n\nUYARI: b.", "seviyesi düşürülmüş")

    def test_vitrin_ornegi_kendi_denetiminden_gecer(self):
        for dosya in (KOK / "README.md", SKILL / "SKILL.md"):
            metin = dosya.read_text(encoding="utf-8")
            once, sonra = re.search(r"Önce:\n+((?:>.*\n)+)\nSonra:\n+((?:>.*\n)+)", metin).groups()
            duz = re.sub(r"^> ?", "", sonra, flags=re.M)
            self.temiz(re.sub(r"^> ?", "", once, flags=re.M), duz)
            self.assertNotIn("LOTO", duz)
            self.assertEqual(denetle_metin(duz)[1], [])

    def test_olmayan_dosya(self):
        sonuc = calistir("cikar.py", "olmayan-dosya.md")
        self.assertEqual(sonuc.returncode, 2)
        self.assertIn("okunamadı", sonuc.stderr)


class DenetimKurallariTesti(unittest.TestCase):
    """denetle.py: kural ve seçenekler."""

    def kodlar(self, metin, *secenekler):
        return [b["kod"] for b in denetle_metin(metin, *secenekler)[1]]

    def test_baglanti_temizligi(self):
        for metin in ("Son sürüm [Releases](https://ornek.com/a/b) sayfasında.",
                      "[![rozet](https://ornek.com/a.svg)](https://ornek.com/b) sayfasında son sürüm."):
            ozet = denetle_metin(metin)[2]
            self.assertEqual(ozet["en_uzun"]["kelime"], 4, ozet)
            self.assertNotIn("](", ozet["en_uzun"]["cumle"])

    def test_buyuk_turkce_bolum_basligi(self):
        with tempfile.TemporaryDirectory() as klasor:
            sozluk = Path(klasor) / "terimler.md"
            sozluk.write_text("## ŞİŞKİN FİİLLER\n\n| Kaçın | Yerine |\n|---|---|\n| zımbala* | x |\n\n"
                              "## ASCII YAZIM\n\n| Kaçın | Yerine |\n|---|---|\n| agac | ağaç |\n",
                              encoding="utf-8")
            self.assertEqual(self.kodlar("Zımbalayın.", "--sozluk", str(sozluk)), ["C5"])
            kod, bulgular, _ = denetle_metin("Bu agac eski.", "--sozluk", str(sozluk))
            self.assertEqual((kod, bulgular[0]["kod"], bulgular[0]["seviye"]), (1, "H1", "HATA"))

    def test_olmayan_sozluk(self):
        sonuc = calistir("denetle.py", ORNEK / "sade.md", "--sozluk", "olmayan.md")
        self.assertEqual(sonuc.returncode, 2)
        self.assertIn("olmayan.md", sonuc.stderr)
        self.assertEqual(sonuc.stdout, "")

    def test_kural_dosyalari_sabit(self):
        # ornekler.md ya da yeni bir başvuru dosyası kural olarak yüklenmez.
        metin = (BETIK / "denetle.py").read_text(encoding="utf-8")
        self.assertNotIn("glob(", metin)

    def test_siddet_ve_cikis_kodu(self):
        self.assertEqual(denetle_metin("Bu is icin iki kişi gerekir.")[0], 1)  # H1
        self.assertEqual(denetle_metin("Kâğıt bitti.")[0], 1)  # H2
        kod, bulgular, _ = denetle_metin("Kâğıt bitti.", "--sapka-izin")
        self.assertEqual((kod, bulgular), (0, []))
        self.assertEqual(denetle_metin("Sistem veri toplamaktadır.")[0], 0)
        self.assertEqual(denetle_metin("Sistem veri toplamaktadır.", "--fail-on", "uyari")[0], 1)
        # BİLGİ hiçbir zaman kırmaz
        self.assertEqual(denetle_metin("Boşluk 3.5 mm.", "--fail-on", "uyari")[0], 0)

    def test_burokratik_kip(self):
        self.assertEqual(self.kodlar("Motor dün durmuştu. Kapak açılmıştı."), [])
        self.assertIn("C4", self.kodlar("Motor dün durmuştur."))
        self.assertEqual(self.kodlar("Un ekmekte kalır. Alev çakmakta yanar. Kapak son basamakta durur."), [])
        self.assertIn("C4", self.kodlar("Motor durmakta ve sistem beklemektedir."))

    def test_kalin_ortada(self):
        self.assertEqual(self.kodlar("Komut `2 ** 3 ** 4` sonucu verir."), [])
        self.assertEqual(self.kodlar("- **Etiket:** Cümle burada biter."), [])
        self.assertEqual(self.kodlar("- **Etiket:** Cümlede **kalın** yazı var."), ["P5"])
        self.assertEqual(self.kodlar("Cümlede **kalın** yazı var."), ["P5"])

    def test_tablo_hucresi(self):
        tablo = "| {} | Not |\n|---|---|\n| Sistem veri toplamaktadır. | {} |\n"
        uzun = " ".join(["kelime"] * 25) + "."
        kodlar = self.kodlar(tablo.format("Belirti", uzun))
        self.assertIn("C4", kodlar)
        self.assertIn("C1", kodlar)
        for baslik in ("Kaçın", "KAÇIN", "Eşanlamlı grubu"):
            _, bulgular, ozet = denetle_metin(tablo.format(baslik, uzun))
            self.assertEqual(bulgular, [])
            self.assertEqual(ozet["atlanan"]["sözlük tablosu"], 3)
        # Sözlük tablosundan sonraki normal tablo denetlenir
        self.assertIn("C4", self.kodlar(tablo.format("Kaçın", "x") + "\n" + tablo.format("Belirti", "x")))

    def test_zarf_ve_sifat_fiil_yanlis_alarm(self):
        for cumle in ("İletken ve yarıiletken parça için gerek yok.",
                      "Basınca dayanıklı toprak kutup mektup bekler.",
                      "Lastiği, bacağı ve atığı ayırın.",
                      "Sandığı ve yastığı fıstığı koyduğunuz yere bırakın."):
            kodlar = self.kodlar(cumle)
            self.assertNotIn("C6", kodlar, cumle)
            self.assertNotIn("C7", kodlar, cumle)
        self.assertIn("C6", self.kodlar("Parçayı alıp kontrol ederek koyun."))
        self.assertIn("C7", self.kodlar("Operatörün ayarladığı makinenin ürettiği parça."))

    def test_atesman_siniri(self):
        zor = " ".join(["gerçekleştirilemeyebileceklerindendir"] * 10) + "."
        for metin in (zor, "Dur. Bak. Geç."):
            self.assertTrue(0.0 <= denetle_metin(metin)[2]["atesman"] <= 100.0)
        mesaj = [b["mesaj"] for b in denetle_metin(zor)[1] if b["kod"] == "C1"]
        self.assertIn("yoğun ve çok zor (Ateşman 0,0)", mesaj[0])

    def test_ozet_ile_c1_ayni_uzunluk(self):
        metin = 'Ekranda "bir iki üç dört beş altı yedi sekiz dokuz on" yazar.'
        ozet = denetle_metin(metin)[2]
        self.assertEqual(ozet["en_uzun"]["kelime"], 3)
        self.assertEqual(ozet["ortalama_kelime"], 3)

    def test_hece_sayisi(self):
        sys.path.insert(0, str(BETIK))
        try:
            from denetle import hece_say
        finally:
            sys.path.pop(0)
        self.assertEqual([hece_say(k) for k in ("5", "12", "20.000", "PLC", "kapak")], [1, 2, 3, 3, 2])

    def test_sozluk_tekil_eslesme(self):
        bulgular = denetle_metin("Bu en son teknoloji makine.")[1]
        self.assertEqual([b["alinti"] for b in bulgular], ["en son teknoloji"])

    def test_kisaltmada_cumle_bolunmez(self):
        for metin in ("T.C. Sanayi Bakanlığı izin verdi.", "Firma MND A.Ş. Manisa tesisinde üretir.",
                      "Sorumlu kişi Uzm. Ayşe Yılmaz oldu.", "Adres Atatürk Cad. Çiçek Sok. Numara beş.",
                      "Arama için Tel. Hattı açık."):
            self.assertEqual(denetle_metin(metin)[2]["cumle"], 1, metin)
        for metin in ("Cıvatayı 45 Nm. Sonra bekleyin.", "Besleme 24 V. Kabloyu takın.", "Elde kalan bakır tel. Kabloyu takın."):
            self.assertEqual(denetle_metin(metin)[2]["cumle"], 2, metin)

    def test_kodla_baslayan_cumle_ayrilir(self):
        self.assertEqual(denetle_metin("Dosyayı açın. `a.py` çalışır.")[2]["cumle"], 2)

    def test_h3_cumle_basi(self):
        self.assertEqual(self.kodlar("Express kargo geldi."), ["H3"])
        self.assertEqual(self.kodlar("Wi-Fi açık. QR kod hazır. PLC çalışır. Windows açılır."), [])
        # Cümle ortasında da büyük harfle yazılıyorsa özel isimdir
        self.assertEqual(self.kodlar("Qlik raporu hazır. Rapor Qlik ile açılır."), [])

    def test_h5(self):
        for metin in ("Boy 5m olur.", "Kuvvet 3kN olur.", "Basınç 2MPa olur.", "Süre 10sn olur.", "Dosya 4GB olur."):
            self.assertEqual(self.kodlar(metin), ["H5"], metin)
        self.assertEqual(self.kodlar("Boşluk 0.005 mm."), ["H5"])
        self.assertEqual(self.kodlar("Oran 3.5."), ["H5"])
        self.assertEqual(self.kodlar("Toplam 1.250 adet, 90°, 5 m ve %5 %10."), [])

    def test_h6_kivrik_tirnak(self):
        bulgular = denetle_metin("Ekranda “Hazır” yazar.")[1]
        self.assertEqual([(b["kod"], b["seviye"]) for b in bulgular], [("H6", "BİLGİ")])
        self.assertEqual(self.kodlar("Komut `“a”` yazar.\n\n```\n“b”\n```"), [])

    def test_t1(self):
        for adim in ("1. Cıvatayı sıkınız.", "1. Kapağı açınız ve bekleyin.", "1. Vana kapatılmalıdır.",
                     "1. Kapağı kapatmalısınız."):
            self.assertIn("T1", self.kodlar(adim), adim)
        for metin in ("Cıvatayı sıkınız.", "1. Cıvatayı sıkın.", "1. Pimler yuvaya oturmalı.",
                      "1. Kartınızı okutun.", "1. Temizlik işin temelidir."):
            self.assertNotIn("T1", self.kodlar(metin), metin)
        self.assertIn("T1", self.kodlar("Cıvatayı sıkınız.", "--tur", "talimat"))
        self.assertNotIn("T1", self.kodlar("1. Lütfen cevap yazınız.", "--tur", "yazisma"))

    def test_tur_cumle_siniri(self):
        cumle = " ".join(["kapak"] * 17) + "."
        self.assertNotIn("C1", self.kodlar(cumle))
        self.assertIn("C1", self.kodlar(cumle, "--tur", "talimat"))
        self.assertIn("C1", self.kodlar("1. " + cumle))
        self.assertNotIn("C1", self.kodlar("1. " + cumle, "--tur", "aciklama"))

    def test_kapali_bolum(self):
        metin = "<!-- denetle: kapat -->\nThis text is not Turkish: icin, kâğıt.\n<!-- denetle: aç -->\nKapak açık.\n"
        kod, bulgular, ozet = denetle_metin(metin)
        self.assertEqual((kod, bulgular, ozet["cumle"]), (0, [], 1))
        self.assertEqual(denetle_metin(metin + "Kâğıt bitti.")[0], 1)

    def test_coklu_dosya(self):
        sonuc = calistir("denetle.py", ORNEK / "sade.md", ORNEK / "kotu.md")
        self.assertEqual(sonuc.returncode, 1)
        self.assertEqual(sonuc.stdout.count("Sade Türkçe denetimi:"), 2)
        veri = json.loads(calistir("denetle.py", ORNEK / "sade.md", ORNEK / "kotu.md", "--json").stdout)
        self.assertEqual([Path(v["dosya"]).name for v in veri], ["sade.md", "kotu.md"])

    def test_yeni_sozluk_kelimeleri(self):
        for metin in ("Bakım esnasında durdu.", "Tolerans dahilinde kalır.", "Buna ilişkin olarak yazdık.",
                      "Hareketli aksam ısındı.", "Hızlı çalışmaya imkan sağlar.", "Bahse konu hat durdu."):
            self.assertTrue(self.kodlar(metin), metin)
        self.assertEqual(self.kodlar("Üretimde aksama oldu. Akşam vardiyası aksamıyor."), [])

    def test_kendi_belgelerimiz_uyarisiz(self):
        belgeler = [KOK / "README.md", SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
        sonuc = calistir("denetle.py", *belgeler, "--fail-on", "uyari")
        self.assertEqual(sonuc.returncode, 0, sonuc.stdout)


class AnlamIsaretiTesti(unittest.TestCase):
    """cikar.py: olumsuzluk, zorunluluk, olasılık ve yer tutucu (B kuralları)."""

    def test_olumsuzluk_duserse_hata(self):
        kod, rapor = karsilastir_metin("Pres çalışırken kapağı açmayın.\n", "Pres çalışırken kapağı açın.\n")
        self.assertEqual(kod, 1, rapor)
        self.assertIn("[HATA] B2", rapor)

    def test_y1_degil_olumsuzluk_sayilmaz(self):
        kod, rapor = karsilastir_metin("Bakım sadece bir maliyet değil, aynı zamanda bir yatırımdır.\n",
                                       "Bakım bir yatırımdır.\n")
        self.assertEqual(kod, 0, rapor)
        self.assertNotIn("B2", rapor)

    def test_madan_once_ve_siz_olumsuzluk_degil(self):
        kod, rapor = karsilastir_metin("Kapağı açmadan önce üniteyi enerjisiz hale getirin.\n",
                                       "Kapağı açmadan önce enerjiyi kesin.\n")
        self.assertNotIn("B2", rapor)

    def test_yasak_olumsuz_emre_donerse_temiz(self):
        kod, rapor = karsilastir_metin("Kalıba müdahale kesinlikle yasaktır.\n", "Kalıba dokunmayın.\n")
        self.assertNotIn("B2", rapor)

    def test_kesinlik_artarsa_uyari(self):
        kod, rapor = karsilastir_metin("Sıcak yüzey yanığa neden olabilir.\n", "Sıcak yüzey yanığa neden olur.\n")
        self.assertIn("[UYARI] B1 Kesinlik arttı", rapor)

    def test_malidir_emre_donerse_zorunluluk_korunur(self):
        kod, rapor = karsilastir_metin("Vana kapatılmalıdır.\n", "Vanayı kapatın.\n")
        self.assertNotIn("Zorunluluk azaldı", rapor)

    def test_yer_tutucu_yeni_deger_sayilmaz(self):
        kod, rapor = karsilastir_metin("Cıvatayı uygun torkla sıkın.\n",
                                       "Cıvatayı [EKSİK: tork kaç Nm?] ile sıkın.\n")
        self.assertEqual(kod, 0, rapor)
        self.assertIn("## Yer tutucular", rapor)
        self.assertNotIn("Sade metinde var, kaynakta yok\n\nBu değerler", rapor)


class BirinciCogulTesti(unittest.TestCase):
    """cikar.py --karsilastir: kaynakta olmayan birinci çoğul şahıs (B4)."""

    def test_uydurma_ozne_uyarir(self):
        kod, rapor = karsilastir_metin("Karlılık raporu bayram sonrası paylaşılacaktır.\n",
                                       "Karlılık raporunu bayramdan sonra paylaşacağız.\n")
        self.assertEqual(kod, 0, rapor)
        self.assertIn("[UYARI] B4 Birinci çoğul şahıs arttı: kaynakta 0, sade metinde 1", rapor)
        self.assertIn("paylaşacağız", rapor)

    def test_edilgen_kalirsa_temiz(self):
        kod, rapor = karsilastir_metin("Parti numaraları tedarikçiye bildirilecektir.\n",
                                       "Parti numaraları tedarikçiye [EKSİK: kim?] bildirilecek.\n")
        self.assertNotIn("B4", rapor)

    def test_kaynakta_birinci_cogul_varsa_temiz(self):
        kod, rapor = karsilastir_metin("Toplantımızda görüşülen teklif iletilecektir. Bilgilerinize sunarız.\n",
                                       "Teklifi size göndereceğiz.\n")
        self.assertNotIn("B4", rapor)

    def test_ekler(self):
        for metin in ("Hattı durdurduk.", "Kapağı açtık.", "Raporu yazıyoruz.", "Sonucu ekibimiz inceler.",
                      "Hattımızda duruş var.", "Bunu biz yaparız.", "Vanayı kapatmalıyız."):
            kod, rapor = karsilastir_metin("Hat durdu.\n", metin + "\n")
            self.assertIn("[UYARI] B4", rapor, metin)

    def test_yanlis_alarm_yok(self):
        metin = ("Betik otomatik çalışır. Plastik kapak artık temiz. Optik sensör kritik değil. "
                 "Lojistik ve istatistik ekibi taktik konuştu. Günümüzde sandık kullanılmaz. Yüzeyi temizle.\n")
        kod, rapor = karsilastir_metin("Hat durdu.\n", metin)
        self.assertNotIn("B4", rapor)


class SurumBirIkiTesti(unittest.TestCase):
    """denetle.py: v1.2.0 kuralları."""

    def bulgular(self, metin, *secenekler):
        return denetle_metin(metin, *secenekler)[1]

    def kodlar(self, metin, *secenekler):
        return [b["kod"] for b in self.bulgular(metin, *secenekler)]

    def test_yer_tutucu_uyarisi(self):
        b = self.bulgular("Cıvatayı [EKSİK: tork kaç Nm?] ile sıkın.")
        self.assertEqual([(x["kod"], x["seviye"]) for x in b], [("B3", "UYARI")])

    def test_sonraki_satir_susturur(self):
        kod, b, ozet = denetle_metin("<!-- denetle: sonraki-satır C4 -->\nSistem veri toplamaktadır.\n")
        self.assertEqual([x["kod"] for x in b], [])
        self.assertEqual(ozet["susturulan"], 1)

    def test_kodlu_kapat_ac(self):
        metin = ("<!-- denetle: kapat Y2 -->\nGünümüzde hat çalışıyor.\n<!-- denetle: aç Y2 -->\n"
                 "Günümüzde hat duruyor.\n")
        b = self.bulgular(metin)
        self.assertEqual([(x["kod"], x["satir"]) for x in b], [("Y2", 4)])

    def test_baska_kural_susturulmaz(self):
        self.assertIn("C4", self.kodlar("<!-- denetle: sonraki-satır C3 -->\nSistem veri toplamaktadır.\n"))

    def test_ingilizce_cumle_atlanir(self):
        kod, b, ozet = denetle_metin("It writes and audits Turkish text so that both readers can use it.")
        self.assertEqual(b, [])
        self.assertEqual(ozet["atlanan"]["İngilizce cümle"], 1)

    def test_ascii_turkce_ingilizce_sayilmaz(self):
        self.assertIn("H1", self.kodlar("Bu metin icin bir ornek ve degil diye yazildi."))

    def test_ve_onunde_virgul(self):
        self.assertEqual(self.kodlar("Elma, armut, ve muz aldık."), ["H7"])
        self.assertEqual(self.kodlar('Kalıplar: "Sonuç olarak", "Özetle" ve benzerleri.'), [])

    def test_aralik_cizgisi_ve_saat(self):
        b = self.bulgular("Vardiya 08.00–16.00 arasıdır.")
        self.assertEqual([(x["kod"], x["seviye"]) for x in b], [("H6", "BİLGİ")])
        self.assertEqual(self.kodlar("Toplantı saat 14.30'da başlar."), [])
        self.assertIn("H5", self.kodlar("Sapma 3.5 mm oldu."))

    def test_dir_tekduzeligi(self):
        metin = "Bu sistem hızlıdır. Bakımı kolaydır. Parçaları dayanıklıdır."
        self.assertIn("C11", self.kodlar(metin))
        self.assertNotIn("C11", self.kodlar(metin, "--tur", "talimat"))
        self.assertNotIn("C11", self.kodlar("Yıllardır çalışıyoruz. Hat hızlıdır. Pres yenidir."))

    def test_telgraf_metni(self):
        metin = "Hat durur. Pres durur. Bant durur. Robot durur. Fan durur."
        self.assertIn("C1", self.kodlar(metin, "--tur", "aciklama"))
        self.assertNotIn("C1", self.kodlar(metin, "--tur", "talimat"))

    def test_tarafindan_ture_gore(self):
        metin = "Rapor kalite bölümü tarafından onaylanır."
        sev = {x["kod"]: x["seviye"] for x in self.bulgular(metin, "--tur", "aciklama")}
        self.assertEqual(sev.get("C3"), "BİLGİ")
        sev = {x["kod"]: x["seviye"] for x in self.bulgular(metin, "--tur", "talimat")}
        self.assertEqual(sev.get("C3"), "UYARI")


class DagitimTesti(unittest.TestCase):
    """Tek dosya sürümü ve skill senaryoları."""

    def test_tek_dosya(self):
        with tempfile.TemporaryDirectory() as klasor:
            cikti = Path(klasor) / "tam.md"
            sonuc = subprocess.run([sys.executable, str(KOK / "araclar" / "tek_dosya.py"), str(cikti)],
                                   capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
            metin = cikti.read_text(encoding="utf-8")
        self.assertFalse(metin.startswith("---"))
        self.assertNotIn("\nname: sade-turkce", metin)
        for ad in (SKILL / "references").glob("*.md"):
            self.assertIn(f"# Ek: references/{ad.name}", metin)
        surum = json.loads((KOK / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        self.assertIn(f"tek dosya sürümü {surum}", metin)

    def test_senaryolar_bicimde(self):
        durumlar = [d for d in (KOK / "evals").iterdir() if d.is_dir() and d.name != "results"]
        self.assertGreaterEqual(len(durumlar), 4)
        for d in durumlar:
            self.assertRegex(d.name, r"^[a-z][a-z0-9-]*$")
            prompt = (d / "prompt.md").read_text(encoding="utf-8")
            self.assertTrue(prompt.startswith("---\n"), d.name)
            ayar = prompt.split("---")[1]
            self.assertEqual(set(re.findall(r"^(\w+):", ayar, re.M)),
                             {"tags", "max_turns", "timeout_seconds", "allowed_tools"}, d.name)
            vaka = (d / "case.yaml").read_text(encoding="utf-8")
            self.assertIn('schema_version: "1.1"', vaka)
            self.assertIn(f"name: {d.name}\n", vaka)
            graderlar = sorted((d / "graders").glob("*.md"))
            self.assertTrue(graderlar, d.name)
            for g in graderlar:
                self.assertTrue(g.read_text(encoding="utf-8").startswith("---\ntype: llm\n"), g.name)

    def test_zip_senaryo_icermez(self):
        ci = (KOK / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("'*/evals/*'", ci)
        self.assertIn("sade-turkce-tam.md", ci)


if __name__ == "__main__":
    unittest.main()
