# Değişiklik geçmişi

## 1.2.1

- Skill senaryoları repo kökündeki `evals/` klasörüne taşındı. `claude plugin eval` senaryoların `skills/` altında durmasına izin vermiyor.
- `evals/results/` klasörü git dışında tutulur.

## 1.2.0

### Eklendi

- B kuralları (bilgi koruma): kesinlik derecesi (B1), olumsuzluk (B2), eksik bilgi için yer tutucu (B3).
- `cikar.py --karsilastir` olumsuzluk, zorunluluk ve olasılık kelimelerini sayar. Olumsuzluk azalırsa HATA, kesinlik ya da zorunluluk değişirse UYARI verir. "Sadece X değil" kalıbındaki "değil" sayılmaz.
- `[EKSİK: ...]` yer tutucusu. `denetle.py` kalan yer tutucuyu UYARI olarak gösterir. `cikar.py` onu yeni değer saymaz.
- Kural koduyla susturma: `<!-- denetle: sonraki-satır C3 -->`, `<!-- denetle: kapat C6 -->`, `<!-- denetle: aç C6 -->`.
- `denetle.py` İngilizce cümleleri ayırıp atlar.
- H7: "ve", "veya", "yahut" önünde virgül.
- H6: sayı aralığında kısa çizgi.
- C11: art arda üç cümle "-dır" ile bitiyor.
- C1: art arda beş çok kısa cümle (telgraf metni).
- U1: uyarı seviyesi ile kip arasındaki bağ.
- Y10: ikame tiki. Y1'e kılık değiştirmiş karşıtlık notu.
- Skill senaryoları.
- Tek dosya sürümü: her sürümde Releases sayfasında `sade-turkce-tam.md`.

### Değişti

- "tarafından" açıklama ve yazışmada BİLGİ seviyesinde. Talimatta UYARI kaldı.
- `08.30` ve `saat 14.00` gibi saatler artık ondalık sayı sayılmıyor.
- README: claude.ai'de marketplace ile kurulum, kurum için GitHub eşitleme, şapka konumlanması, benzer projeler.
- Skill açıklaması teknik ve saha metnine odaklandı.

## 1.1.0

- `denetle.py` birden çok dosya alır; `--fail-on` ve `--tur` seçenekleri eklendi.
- `cikar.py` birim farkını ve seviyesi düşen uyarıyı da bulur.
- Ortak parçalar `ortak.py` dosyasına taşındı.

## 1.0.0

- İlk sürüm.
