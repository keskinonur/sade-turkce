# Değişiklik geçmişi

## Yayımlanmadı

- `cikar.py` gün ve ay adıyla yazılan tarihi değer sayar: "2 Şubat", "30 Ocak'ta". "2 Şubat" yerine "2 Mart" yazılırsa HATA verir. Ay adından sonraki yıl birim almaz. Küçük harfle "ekim" ve "aralık" ay sayılmaz.
- Tarih yalnız tarihle eşlenir. "2 tane" ile "2 Şubat" aynı değer sayılmaz.

## 1.2.3

Çıktıyı okuyanlar metni "robot gibi" ve "sert" buldu. Ölçüm, sertliğin cümle boyundan değil, çerçeveden geldiğini gösterdi: suçlayan konu satırı, "neden yapılmadı?" sorusu, amacı olmayan veri listesi. Bu sürüm ton kurallarını ekler.

### Eklendi

- N kuralları (ton):
  - N1: önce amaç.
  - N2: suçlamayan soru, tarafsız konu satırı.
  - N3: gerekçe bir kez.
  - N4: nezaket kalır.
  - N5: kaynak "Şirketimiz" diyorsa "biz" yazılabilir.
  - N6: vurgu ve söz eklenmez.
- `denetle.py` açıklama ve yazışmada suçlama gibi okunan soruyu UYARI N2 olarak gösterir: "Robot neden kullanılmadı?". "Motor neden çalışmıyor?" gibi arıza sorusu geçer.
- `denetle.py` telgraf metnini bulur. Açıklama ve yazışmada düz yazı ortalaması 7 kelimenin altındaysa UYARI C1 verir. Art arda üç kısa cümle de UYARI alır. Selam ve kapanış satırları sayılmaz. Talimat adımları bu denetime girmez.
- `ornekler.md`: sorun bildiren e-posta örneği.
- Senaryolar: `eposta-ton-sakin`, `macun-urun-degerleri`, `forklift-uyari-ve-yasak`.
- `evals-yargic/`: kararı bilinen çıktılarla yargıç ölçütlerini sınayan vakalar.
- `araclar/eval_karsilastir.py`: eval sonuçlarını yargıçtan bağımsız olarak `cikar.py` ile karşılaştırır ve ortalama cümle boyunu verir.

### Değişti

- C1: Cümle kısa olsun, ama telgraf gibi olmasın. Açıklama ve yazışmada ortalama 8 ile 12 kelime iyidir. Bağlı iki bilgi "ve", "çünkü", "bu yüzden" ile bağlanır.
- Sadeleştir: yanıt sade metinle başlar. Betik sonucu ve Ateşman puanı gerekirse "Ne değişti" bölümüne gider.
- `cikar.py --karsilastir`: olumsuzluk yalnız soru cümlelerinde azaldıysa HATA yerine UYARI verir. E-posta konu satırı başlık gibi sayılır.
- `cikar.py` daha az yanlış alarm verir: bölüm numarası ve atfı ("4.1 ve 4.2 maddelerinde"), madde numarası, belge ve parça kodu ("KX-200") değer sayılmaz. "03/05/2019" tek tarihtir. "min", "gr" ve "Kw" birim olarak tanınır. "Kullanma." gibi tekil olumsuz emir sayılır. "görebilirsiniz" emir, "beklenmedik" birinci çoğul sayılmaz.
- Ölçütler: yeni değer ve özne ölçütleri yalnız sade metne bakar. "Kontrol et" bölümündeki sorular uydurma sayılmaz.

## 1.2.2

Eval turu 1'de model bir biçim kuralına uymak için bilgi uydurdu. Bu sürüm bilgi koruma kurallarını biçim kurallarının önüne koyar.

### Eklendi

- B4: B kuralları biçim kurallarından önce gelir. Uydurma bilgiyi "Kontrol et" bölümünde sormak yetmez, metinden de çıkar.
- `cikar.py --karsilastir` birinci çoğul şahsı sayar: "-acağız", "-ıyoruz", "-dık", "-ırız", "-ımız", "biz". Sade metinde kaynaktan fazlaysa UYARI verir.
- Senaryo: `edilgen-ozne-uydurulmaz`. İşi yapanı kaynak söylemiyorsa özne eklenmez.
- `sapkali-harf-kullanilmaz` senaryosuna iki ölçüt: "karlılık" başka kavrama dönmez, özne eklenmez.

### Değişti

- H2: Bağlam anlamı açıyorsa yalnız şapka kalkar. Kelime yalnız anlam gerçekten karışıyorsa değişir ve aynı kavramı söyler. "Kar yerine kazanç" örneği kaldırıldı.
- C3: İşi yapanı kaynak söylemiyorsa cümle edilgen kalır ya da `[EKSİK: kim?]` alır.
- U3: Kaynakta somut önlem yoksa komutun yerine yer tutucu gelir.
- SKILL.md boyu korundu. Betik açıklamaları kısaldı, iş akışını tekrar eden cümleler çıktı.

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
