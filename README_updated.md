El Hareketi Tanıma - MediaPipe ile (Türkçe)

Bu proje, MediaPipe kullanarak webcam'den el hareketlerini tespit eden ve belirli parmak durumlarına göre Arduino üzerinden çıktılar (LED / Buzzer) gönderen bir demo içerir.

Önemli not (Windows):
- MediaPipe bazı Windows kurulumlarında kullanıcı adında veya proje yolunda Unicode/Türkçe karakterler olduğunda graph dosyalarını açamayabiliyor. Bu yüzden proje için ASCII-safe bir sanal ortam (`C:\mp_env`) oluşturmanızı öneriyorum. Repo içinde ayrıca `setup_venv_and_install.ps1` script'i bulunmaktadır.

Kısa kullanım

1) ASCII-safe venv oluştur ve bağımlılıkları yükle (önerilen):

```powershell
# Proje kökünden (tek sefer çalıştır):
.\setup_venv_and_install.ps1

# Ortamı aktifleştir:
& 'C:\mp_env\.venv\Scripts\Activate.ps1'
```

2) Arduino'yu hazırlayın:

- `arduino_led.ino` dosyasını Arduino IDE ile açın.
- Buzzer'ı `pin 5`'e, index-LED'i `pin 9`'a, ring-LED'i `pin 10`'a bağlayın.
- Kart ve portu (ör. `COM10`) seçip Upload (yükle) yapın.

3) Uygulamayı çalıştırın (COM10 örneği):

```powershell
# Kopya olarak ASCII ortamda çalıştırmak için (önerilen):
Copy-Item .\app.py C:\mp_env\app.py -Force
python C:\mp_env\app.py --arduino-port COM10

# veya doğrudan venv'i aktifleştirip projeyi çalıştırın:
& 'C:\mp_env\.venv\Scripts\Activate.ps1'
python app.py --arduino-port COM10
```

Davranış (varsayılan eşleme):
- İşaret parmak sadece açıkken: pin 9 üzerindeki LED yanar (seri `1`/`0`).
- Baş parmak sadece açıkken: pin 5 üzerindeki buzzer çalar (seri `2`/`3`) — 5-frame debounce uygulanır.
- Yüzük parmak sadece açıkken: pin 10 üzerindeki LED yanar (seri `4`/`5`).

Sorun giderme
- Eğer uygulama MediaPipe ile başlatılamazsa yeni bir ASCII-safe venv oluşturup oradan çalıştırın (yukarıdaki script bunu otomatik yapar).
- Eğer `pyserial` eksikse:

```powershell
& 'C:\mp_env\.venv\Scripts\python.exe' -m pip install pyserial
```

Geliştirme notları
- `app.py` içinde jest eşlemeleri ve Arduino komutları kolayca düzenlenebilir.
- Eğer başka bir port kullanıyorsanız `--arduino-port` argümanını değiştirin.

İstersen README'yi daha kısa veya İngilizce versiyonla da güncelleyeyim.
