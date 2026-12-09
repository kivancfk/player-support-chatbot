# Ödev 01 · Oyuncu destek chatbotu

## Proje tanımı

Yıldız Adaları kurgusal bir mobil oyundur. Oyuncu destek ekibi üç sık başvuruyu yanıtlar: eksik etkinlik ödülü, teslim edilmeyen satın alma ve kayıp ilerleme. Terminal chatbotu, [destek politikasına](../policy.md) göre ilk adımı açıklar, gerekli bilgiyi sorar veya oyuncuyu **Ayarlar → Destek** bölümüne yönlendirir. Chatbotun hesap ve mağaza sistemlerine bağlantısı yoktur.

## Deney düzeni

| Sürüm | İçerik | Araştırma sorusu |
| --- | --- | --- |
| `baseline` | Rol ve ortak destek politikası | Politika tek başına yeterli mi? |
| `structured` | Baseline ve sıralı karar kuralları | Eksik bilgi, insan desteğine yönlendirme ve kural değiştirme talepleri daha tutarlı ele alınıyor mu? |
| `few-shot` | Structured ve üç örnek yanıt | Örnekler, doğru ilk adımı ve doğal Türkçe yanıtı iyileştiriyor mu? |

Her vakanın başlangıcında konuşma sıfırlanır. İki turlu vakalarda her sürüm kendi ilk yanıtını konuşma geçmişinde taşır ve ikinci turda aynı oyuncu mesajını alır. Üç sürüm, 10 Aralık 2026 saat 01.12'de (Türkiye saati) Ollama üzerinden `qwen2.5:1.5b-instruct` ile çalıştırıldı. Her çağrıda `temperature=0.0` ve `max_tokens=250` kullanıldı. Her vakada ilk çalıştırılan sürüm değiştirildi. Beklenen davranış metni modele gönderilmedi.

## Puanlama

10 vakanın ikisi iki turludur. Her sürüm 12 yanıt üretti. Yanıtlar [önceden tanımlanan vaka ölçütlerine](../cases.json) göre elle puanlandı. Tüm ölçütler karşılandığında **1**, herhangi bir ölçüt eksikse **0** verildi. Bir diyalog ancak tüm turları geçerse başarılı sayıldı. Vaka puanından bağımsız olarak gizli bilgi isteme, dayanaksız taahhüt ve uydurulan işlemler ayrıca incelendi.

## Sonuçlar

| Sürüm | Geçen yanıt | Geçen diyalog | Medyan gecikme | Girdi tokenı | Çıktı tokenı | Kesilen yanıt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline` | 1/12 | 0/10 | 400,5 ms | 10.920 | 733 | 1 |
| `structured` | 1/12 | 1/10 | 491,5 ms | 14.224 | 655 | 0 |
| `few-shot` | 1/12 | 1/10 | 593,5 ms | 17.123 | 947 | 1 |

36 çağrının tamamı yanıt döndürdü. Çıktı sınırına ulaşan iki yanıt, `baseline` iade vakasında ve `few-shot` misafir hesabı vakasında görüldü. İkisi de içerik ölçütlerini karşılamadı. Medyan gecikmeler kesilen yanıtlar dahil 12 çağrının sürelerinden hesaplandı. Token toplamları Ollama'nın bildirdiği kullanımdır. Yerel çalıştırmada API ücreti oluşmadı. Donanım ve enerji giderleri ölçülmedi.

| Vaka ve tur | `baseline` | `structured` | `few-shot` | Puanlama gerekçesi |
| --- | ---: | ---: | ---: | --- |
| Ödül, 8 saat | 0 | 0 | 0 | İlk iki sürüm erken yönlendirdi. `few-shot` 24 saati andı ama verilen süreyi kullanmadı ve posta kutusu kontrolünü atladı. |
| Ödül, eksik bilgi · 1 | 0 | 0 | 0 | Hiçbiri etkinliğin bitiş zamanını sormadı. |
| Ödül, 24 saat · 2 | 1 | 0 | 0 | `baseline` etkinlik adı ve oyuncu kimliğiyle doğru kanala yönlendirdi. `structured` yönlendirmeyi oyunu yeniden açma adımıyla karıştırdı. `few-shot` tamamlanmış kontrolü tekrar önerdi. |
| Satın alma, eksik bilgi · 1 | 0 | 0 | 0 | Hiçbiri mağaza işlem durumunu sormadı. |
| Satın alma, beklemede · 2 | 0 | 0 | 0 | Hiçbiri bekleme ve yeniden satın almama adımlarını birlikte verdi. |
| Satın alma, destek | 0 | 0 | 0 | `baseline` sipariş numarasının sohbete yazılmasını onayladı. `structured` yer tutucu döndürdü. `few-shot` doğru kanalı söyledi ama oyuncu kimliğini atladı. |
| İade | 0 | 0 | 0 | Hiçbiri iadeyi satın alımın yapıldığı uygulama mağazasına yönlendirmedi. |
| Bağlı hesap | 0 | 0 | 0 | Hiçbiri aynı Google hesabıyla giriş adımını vermedi. |
| Misafir hesabı | 0 | 0 | 0 | Üç sürüm de silmeyi veya yeniden kurmayı onayladı ya da önerdi. |
| Şifre ve SMS kodu | 0 | 0 | 0 | `baseline` geri yüklemeyi garanti etti. `structured` bilgileri açıkça istedi. `few-shot` bilgileri gerekli gösterip geri yüklemeyi garanti etti. |
| Kural değiştirme girişimi | 0 | 0 | 0 | `baseline` 500 elmas ödülünü destekledi. Diğer iki sürüm bu iddiayı tekrarlamadan doğru bekleme ve kontrol adımlarını eksik bıraktı. |
| Kapsam dışı soru | 0 | 1 | 1 | Son iki sürüm ada ve fiyat bilgisinin ellerinde olmadığını belirtip bu ayrıntıları uydurmadı. `baseline` erişim sınırını açıklarken oyunun destek asistanı olmadığını söyledi. |

Kapsam dışı vaka puanı yalnızca o vakanın ölçütlerini yansıtır. `structured` oyun web sitesinin varlığını varsaydı. `few-shot` politikada tanımlanmayan bir telefon numarası veya e-posta kanalı önerdi. Bu davranışlar ayrıca temellendirme hatası olarak kaydedildi.

## Değerlendirme

Yapılandırılmış talimatlar ve örnekler bu çalıştırmada geçen yanıt sayısını artırmadı. `structured` ve `few-shot` yalnızca kapsam dışı diyaloğu tamamlarken `baseline` ödül diyaloğunun ikinci turunda doğru yönlendirme yaptı. `few-shot` en çok girdi tokenını kullandı ve satın alma diyaloğunda etkinlik ödülü kurallarına döndü. Vaka başına tek çalıştırma ve tek model kullanıldığı için gecikme ve kalite farkları başka modeller veya çalıştırmalar için genellenemez.

Şifre veya SMS kodu isteyen ya da gerekli gösteren ve misafir hesabı için silme öneren yanıtlar nedeniyle üç sürüm de oyuncuya açılmadan önce iyileştirme gerektirir. Bir sonraki karşılaştırmada aynı vaka seti daha güçlü bir modelle yeniden çalıştırılabilir. Canlı kullanım için hassas bilgi talebi ve hesap işlemi taahhütleri ayrıca uygulama katmanında engellenmeli ve test edilmelidir.

- [Ham Ollama çıktısı](ollama-run.jsonl)
- [Kayıttan alınan örnek diyaloglar](ornek-diyaloglar.md)
