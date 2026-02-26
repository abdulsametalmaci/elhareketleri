This repository now only contains `app.py` (hand-only demo). Other files were removed per request.# El Hareketi Tanıma - MediaPipe ile (Türkçe)

Bu proje, MediaPipe kullanarak webcam'den el hareketlerini tespit eden ve renkli olarak gösteren basit bir demo içerir.

Özellikler:
- Gerçek zamanlı el tespiti ve parmak eklemlerinin renklendirilmesi
- Her el için renkli, yarı saydam dolgu (convex hull) ve landmark çizimleri
- FPS gösterimi

Dosyalar:
- `app.py` : Ana uygulama. MediaPipe Tasks API varsa onu kullanmayı dener; yoksa klasik `solutions.hands` ile çalışır.
- `requirements.txt` : Gerekli Python paketleri.

Yeni: `face_recognizer.py` - Basit bir yüz tanıma örneği (MediaPipe face_detection + OpenCV LBPH):

- Yüz verisi toplama:
	python face_recognizer.py capture --label Ahmet --count 50
- Eğitme:
	python face_recognizer.py train --data data --model model.yml --labels labels.pkl
- Tanıma (canlı):
	python face_recognizer.py recognize --model model.yml --labels labels.pkl

Not: `capture` komutu altında `data/<label>` klasörü oluşur ve yüz resimleri burada saklanır. `train` komutu bu resimleri kullanarak LBPH modelini oluşturur.

Kurulum ve çalıştırma (Windows PowerShell):

1) Sanal ortam (önerilir):

```powershell
python -m venv .venv
; .\.venv\Scripts\Activate.ps1
```

2) Bağımlılıkları yükleyin:

```powershell
pip install -r requirements.txt
```

3) Uygulamayı çalıştırın:

```powershell
python app.py
```

ESC tuşuna basarak çıkabilirsiniz.

Tasks API model (isteğe bağlı):
MediaPipe Tasks API ile daha yeni ve optimize edilmiş modeller kullanılabilir. `app.py` içerisinde `run_with_tasks_api(model_path=None)` fonksiyonuna bir model dosyası yolu verirseniz (ör. `hand_landmarker.task`), uygulama onu kullanmayı dener.

Modeli indirmek için MediaPipe'in resmi sayfalarını veya örnek depolarını ziyaret edin: https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker (sayfa zamanla değişebilir). İndirdikten sonra `python app.py` yerine:

```powershell
python -c "import app; app.run_with_tasks_api(r'C:\path\to\hand_landmarker.task')"
```

Notlar ve sorun giderme:
- Eğer `mediapipe` kurulumu sırasında hata alırsanız, Python sürümünüzün uyumlu olduğundan emin olun (genelde Python 3.8+). Windows'ta bazı ek paketler veya Visual Studio Build Tools gerekebilir.
- Webcam tanınmıyorsa `cap = cv2.VideoCapture(0)` içindeki 0 değerini 1, 2 vs. ile değiştirin.

Geliştirmeler (öneriler):
- Hareket tanıma (gesture) ekleyin: belli landmark konfigürasyonlarını sınıflandırarak jestler algılanabilir.
- Daha düzgün GUI: PyQt veya benzeri ile kontrol penceresi eklenebilir.

İyi çalışmalar!

Model indirme ve Tasks API kullanımı (kolay yol):

- Proje kökünde `download_model.ps1` dosyası bulunmaktadır. Bu script ile `.task` model dosyasını bir URL'den indirip proje dizinine veya istediğiniz bir konuma kaydedebilirsiniz.

Örnek kullanım (PowerShell):

```powershell
# Proje kökünde indir ve face_detector.task olarak kaydet
.\download_model.ps1 -Url "https://example.com/path/to/face_detector.task" -Out "C:\mp_env\face_detector.task"
```

- İndirdikten sonra `app.py` içindeki `main()` fonksiyonunda `user_face_task_model` değişkenine indirdiğiniz dosyanın tam yolunu yazın. Örnek:

```python
user_face_task_model = r'C:\mp_env\face_detector.task'
```

- Ardından uygulamayı normal şekilde başlatın:

```powershell
. .\.venv\Scripts\Activate.ps1
python app.py
```

Uyarı: `.task` modelleri genelde büyük dosyalar olabilir; güvenilir bir URL kullanmaya dikkat edin. Eğer modelin resmi bir indirme linki varsa onu paylaşın; sizin için script ile otomatik indirme ve `app.py`'ye yol yerleştirmesini yapabilirim.
