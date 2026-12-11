# Proje sözlüğü ve bilgi koruma

Bu dosya iki işi anlatır. Birincisi terimleri tutarlı tutmak (K1, K2, K6). İkincisi sadeleştirirken bilgi kaybetmemek. İşin büyüklüğü, ne kadar hazırlık yapılacağını belirler.

## İçindekiler

1. Büyüklük kademeleri
2. Küçük iş
3. Orta iş
4. Büyük iş
5. Proje sözlüğü şablonu
6. Karşılaştırma raporunu okuma

## 1. Büyüklük kademeleri

| Kademe | Ölçüt | Hazırlık |
|---|---|---|
| Küçük | Tek metin, 300 kelimeye kadar. E-posta, uyarı etiketi, kısa talimat. | Sözlük yok. Terimleri aklında tut. |
| Orta | Tek belge, 300 ile 3.000 kelime arası. Kılavuz bölümü, rapor, şartname. | Çıkarım, çalışma listesi, karşılaştırma. |
| Büyük | Birden çok belge, 3.000 kelimeden uzun, birden çok oturum ya da birden çok yazar. Tam kullanım kılavuzu, proje dokümanları. | `terimler.md` dosyası, kullanıcı onayı, her bölümde denetim ve karşılaştırma. |

Kelime sayısı tek ölçüt değil. Belge uzun süre kullanılacaksa ya da bir ekip birlikte yazacaksa bir üst kademeye geç. `cikar.py` raporun başında kademeyi önerir.

## 2. Küçük iş

1. Metni yaz ya da sadeleştir.
2. Her kavram için tek kelime kullandığını kontrol et.
3. Kaynaktaki her sayıyı ve uyarıyı gözle karşılaştır. Dosya sistemi varsa bu işi `cikar.py --karsilastir` yapar.

## 3. Orta iş

1. Çıkarımı çalıştır:
   ```
   python3 <skill-klasörü>/scripts/cikar.py kaynak.md
   ```
2. Raporu oku. Gerçek terimleri seç, gürültüyü at.
3. Kısa bir çalışma listesi kur: seçilen terimler, kısaltma açılımları, korunacak değerler. Bu liste senin çalışma notundur. Kullanıcıya göstermen gerekmez.
4. Eşanlamlı şüphesinde hangi kelimenin doğru olduğu açık değilse kullanıcıya sor. Örnek soru: Metinde "makine" 12 kez, "ünite" 4 kez geçiyor. İkisi aynı şey mi? Aynıysa hangisini kullanalım?
5. Metni sadeleştir.
6. Karşılaştırmayı çalıştır ve her bulguyu kapat:
   ```
   python3 <skill-klasörü>/scripts/cikar.py kaynak.md --karsilastir sade.md
   ```
7. Seçilen terimler kalıcı olacaksa kullanıcıya `terimler.md` dosyası öner.

## 4. Büyük iş

1. Çalışma klasöründe `terimler.md` var mı bak. Varsa onu oku ve kullan. Yenisini kurma.
2. Yoksa tüm belgeleri birlikte tara:
   ```
   python3 <skill-klasörü>/scripts/cikar.py bolum1.md bolum2.md bolum3.md
   ```
3. Aşağıdaki şablonla `terimler.md` dosyasını kur. Okuru ve amacı da yaz.
4. Sözlüğü kullanıcıya göster ve onay iste. Terim seçimi bir karardır. Kararı kullanıcı verir.
5. Belgeleri bölüm bölüm sadeleştir. Her bölümde iki denetim çalıştır:
   ```
   python3 <skill-klasörü>/scripts/denetle.py bolum1.md --sozluk terimler.md
   python3 <skill-klasörü>/scripts/cikar.py kaynak/bolum1.md --karsilastir sade/bolum1.md
   ```
   `--sozluk` seçeneği, proje sözlüğündeki "Kaçın" tablosunu denetime ekler. Böylece kaçınılan eşanlamlılar uyarı olarak çıkar.
6. Yeni bir terim çıkarsa önce sözlüğe ekle, sonra metinde kullan.
7. Açık soruları sözlüğün sonuna yaz. Oturum biterse bir sonraki oturum buradan devam eder.

## 5. Proje sözlüğü şablonu

Dosya adı `terimler.md` olsun. Belgelerle aynı klasörde dursun.

```markdown
# Proje sözlüğü: <proje ya da belge adı>

Okur: <kim okuyacak; örnek: hat operatörleri ve bakım teknisyenleri>
Amaç: <okur ne yapacak; örnek: kalıp değişimini tek başına yapacak>
Kapsam: <hangi belgeler>
Son güncelleme: <tarih>

## Terimler

Bu tabloyu denetle.py --sozluk ile okur. "Kaçın" sütunu kaçınılan biçimdir. "Yerine" sütunu seçilen terimdir.

| Kaçın | Yerine | Not |
|---|---|---|
| ünite* | makine | aynı kavram; kullanıcı 11.12.2026'da seçti |
| bileşen* | parça | |

## Tanımlar

Okurların bir kısmı terimi bilmiyorsa kısa tanım yaz. Tanım tek cümle olsun.

| Terim | Tanım | Metinde açıklansın mı |
|---|---|---|
| kapalı çevrim | Sistem çıkışı ölçer ve hatayı kendisi düzeltir. | evet, ilk geçtiği yerde |

## Kısaltmalar

| Kısaltma | Açılım | Metinde açılsın mı |
|---|---|---|
| LOTO | kilitleme ve etiketleme | evet |
| PLC | programlanabilir denetleyici | hayır, okur biliyor |

## Korunacak bilgiler

Sadeleştirmede değişmeyecek değerler, isimler ve koşullar. cikar.py çıktısından seç.

| Değer | Nerede | Not |
|---|---|---|
| 45 Nm | bölüm 3, adım 7 | cıvata sıkma torku |

## Açık sorular

- <kullanıcıya sorulacak ya da kaynakta eksik olan bilgi>
```

Terimler tablosunun başlığı "Kaçın" ile başlamalı. Yoksa denetim betiği tabloyu okumaz.

## 6. Karşılaştırma raporunu okuma

- **Kaynakta var, sade metinde yok (HATA):** Bir değer düşmüş. Geri ekle. Değer bilerek çıkarıldıysa (örneğin "Ek bilgi" bölümüne taşındıysa) o bölümü de karşılaştırmaya kat. Betik sayıyı birimiyle arar: "24 V" yerinde olsa da "24 saat" düştüyse HATA verir.
- **Sade metinde var, kaynakta yok (UYARI):** Yeni bir değer eklenmiş. Uydurma olabilir. Kaynakta yazıyla geçiyorsa ("üç") sorun yoktur.
- **Birim farkı (HATA):** Birim düşmüş ya da değişmiş: "45 Nm" yerine "45", "10 mm" yerine "10 cm". Birimi geri koy. Kaynakta birim yokken sade metinde varsa UYARI verir.
- **Daha az geçen değerler (UYARI):** Aynı değer kaynakta daha çok geçiyor. Tekrarı sildiysen sorun yoktur. İki değer farklı şeyleri anlatıyorsa düşeni geri ekle.
- **Kısaltma ve özel isim (BİLGİ):** Kısaltma açılmış ya da isim düşmüş olabilir. Kontrol et.
- **Uyarılar (HATA ya da BİLGİ):** Uyarı sayısı azaldıysa ya da bir uyarının seviyesi düştüyse HATA verir. Seviye yükseldiyse ya da uyarı sayısı arttıysa BİLGİ verir. Kaynaktaki etiketsiz bir uyarı etiketlenmiş olabilir. Bu iyidir ama seviyenin doğru seçildiğini kontrol et (U1).

Betik yazıyla yazılmış sayıları karşılaştırmaz. Tek haneli sayıyı yalnız birimi ya da teknik bir ismi varsa karşılaştırır: "5 mm", "Hat 3", "0 konumu". Koşulları ("lamba kırmızı yanarsa") ve sıralamayı da karşılaştırmaz. Bunları sen kontrol et.
