# Metin türüne göre örnekler

Her örnekte önce kaynak metin, sonra sade metin var. Notlar hangi kuralın uygulandığını gösterir. Örneklerdeki sayılar kaynak metinden gelir. Sade metne yeni bilgi eklenmez.

## İçindekiler

1. Uyarı etiketi
2. İş talimatı
3. Arıza giderme tablosu
4. E-posta
5. Şartname maddesi
6. Toplantı tutanağı
7. Karma okura teknik açıklama

## 1. Uyarı etiketi

Önce:
> Makine çalışır vaziyetteyken koruyucu kapağın açılması, hareketli aksamlara temas riski nedeniyle ciddi yaralanmalara sebebiyet verebileceğinden kesinlikle yasaktır.

Sonra:
> UYARI: Makine çalışırken koruyucu kapağı açmayın. Hareketli parçalara temas ciddi yaralanmaya yol açabilir.

Notlar: U1 (ağır yaralanma olabilir, bu yüzden UYARI), U2 (komutla başla), C6 (zarf-fiil yığını bölündü), K3 ("vaziyet", "sebebiyet").

## 2. İş talimatı

Önce:
> Rulo değişimi esnasında, öncelikle hat hızının sıfıra düşürülmesi ve akabinde sarıcı ünitesinin fren kolunun aktive edilmesinin ardından, boş masura yuvasından çıkarılarak yeni masuranın, merkezleme pimleri yuvalara oturacak şekilde yerleştirilmesi gerekmektedir.

Sonra:
> 1. Hat hızını 0'a getirin.
> 2. Sarıcının fren kolunu çekin.
> 3. Boş masurayı yuvasından çıkarın.
> 4. Yeni masurayı yuvaya takın. Merkezleme pimleri yuvalara oturmalı.

Notlar: T2 (bir adım bir eylem), T3 (numara), C4 ("gerekmektedir"), K3 ("akabinde"), K2 ("aktive et" yerine kolun gerçek hareketi: "çek"). Kaynakta fren kolunun nasıl çalıştığı yazmıyorsa "çekin" fiilini seçmeden önce kullanıcıya sor.

## 3. Arıza giderme tablosu

Arıza giderme bilgisini tabloyla ver. Her satırda bir belirti olsun.

| Belirti | Olası neden | Yapılacak iş |
|---|---|---|
| Kırmızı lamba yanıp sönüyor. | Hava basıncı 4 bar altında. | Kompresörü kontrol edin. |
| Motor çalışmıyor. | Acil stop düğmesi basılı. | Kilidi açılana kadar düğmeyi saat yönünde çevirin. |

Notlar: C10 (durum önce), T1 (emir kipi). Tablo hücresinde de cümle kurallarına uy.

## 4. E-posta

Önce:
> Merhaba, geçen haftaki toplantımızda görüşülen hususlar çerçevesinde, ilgili birimlerden gerekli dönüşlerin alınmasını müteakip, revize edilmiş teklif dosyasının tarafınıza en kısa sürede iletilmesi planlanmaktadır. Bilgilerinize sunarız.

Sonra:
> Merhaba, revize teklifi birimlerden cevap gelince size göndereceğiz.
>
> Kontrol et: Gönderim tarihi var mı? "En kısa sürede" yerine tarih yazın.

Notlar: P1 ve N1 (bilgi yazısı bilgiyle başlar), K3 ("husus", "müteakip"), K5 ("en kısa sürede"), C3 ve C4 (edilgen, "-maktadır"). Selam ve kapanış e-postanın olağan parçasıdır; gereksizse kısalt, silme.

Sorun bildiren e-posta. Okurun alanındaki bir sorunu yazarken metin sert okunabilir.

Önce:
> Merhaba,
>
> Hat 3 robotu 4 Mart'tan beri üretim yapmıyor. Bu sürede robotun bildiği ürünlerde 6 iş robotsuz yapıldı. Toplam 12.400 adet.
>
> Sorularım:
> 1. Robot neden kullanılmadı?
> 2. Sonraki işlerde robotu kullanmayı planlıyor musunuz?
>
> Teşekkürler

Sonra:
> Merhaba,
>
> Hat 3'teki robotun neden boşta kaldığını sizinle birlikte anlamak istiyorum. Kayıtlara göre robot 4 Mart'tan beri üretim yapmıyor ve bu sürede bildiği ürünlerden 6 iş robotsuz yapıldı. Bu işlerin toplamı 12.400 adet.
>
> Robotu kullanmayı zorlaştıran bir arıza ya da başka bir engel var mı? Sonraki işlerde robotu kullanmayı düşünüyor musunuz?
>
> Teşekkürler

Notlar: N1 (metin suçlama gibi okunabilir, bu yüzden ilk cümle ne istendiğini söyler; amaç kaynağın sorularından çıkar). Kaynak tekil konuşuyor ("Sorularım"), bu yüzden ilk cümle "istiyorum" der. N2 ("neden kullanılmadı?" yerine engeli sor). C1 (düz yazı cümleleri ortalama 7 kelimeden 10 kelimeye çıktı). Sayılar ve sorular aynı kaldı. Yeni söz ya da istek eklenmedi (N6, B4).

## 5. Şartname maddesi

Önce:
> Teslim edilecek olan konveyör sisteminin, mevcut hatta entegre edilebilmesini teminen, PROFINET haberleşme protokolünü destekler nitelikte olması ve 24 V DC besleme gerilimi ile çalışabilir durumda olması gerekmektedir.

Sonra:
> Konveyör PROFINET ile haberleşmeli.
> Konveyör 24 V DC besleme ile çalışmalı.

Notlar: T1 (şartnamede gereksinim için "-malı"), C2 (her gereksinim ayrı satır; ayrı test edilir), C4. "Mevcut hatta entegre edilebilmesini teminen" bir amaçtır, gereksinim değildir. Gerekiyorsa ayrı bir "Amaç" satırına yaz.

## 6. Toplantı tutanağı

Önce:
> Toplantıda, hat 2'de yaşanan kalite problemlerine ilişkin olarak kapsamlı bir değerlendirme yapılmış olup, kök neden analizinin Kalite Departmanı tarafından gerçekleştirilmesine ve sonuçların bir sonraki toplantıda paylaşılmasına karar verilmiştir.

Sonra:
> Karar: Kalite bölümü hat 2'deki hataların kök neden analizini yapacak. Sonuçları bir sonraki toplantıda sunacak.
>
> Kontrol et: Sorumlu kişi ve tarih var mı?

Notlar: P1 (önce karar), C3 (işi yapan özne), C5 ("gerçekleştirilmesine"), Y3 ("kapsamlı bir değerlendirme" bilgi vermiyor).

## 7. Karma okura teknik açıklama

Okurlar arasında teknisyen de mühendis de var. Terimi silme. İlk geçtiği yerde işlevini söyleyerek açıkla.

Önce:
> Sistem, enkoder geri beslemesi üzerinden kapalı çevrim konum kontrolü yaparak servo motorun hedef pozisyondan sapmasını ±0,05 mm tolerans dahilinde tutmaktadır.

Sonra:
> Sistem kapalı çevrim konum kontrolü yapar. Enkoder motorun nerede olduğunu sürekli ölçer, sistem de hedeften her sapmada motoru geri getirir. Servo motor hedef konumdan en fazla ±0,05 mm sapar.

Notlar: Terim ("kapalı çevrim", "enkoder") korundu. Açıklama tanım gibi değil, işleyişi anlatır. C12 (kısa, uzun, kısa cümle). Tolerans aynen kaldı. C4 ("-maktadır"), C6 ("yaparak").
