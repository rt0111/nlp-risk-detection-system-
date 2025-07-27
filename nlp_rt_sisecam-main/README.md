# 🔍 PDF Onay Formlarında Şüpheli Açıklama Tespit Sistemi

## 📋 Proje Açıklaması

Bu proje, PDF formatındaki onay formlarının açıklama bölümlerinde yer alan metinleri analiz ederek ticari, etik veya yasal açıdan sorun teşkil edebilecek ifadeleri otomatik olarak tespit etmek için geliştirilmiştir.

### 🎯 Hedefler
- **Çok Dilli Destek**: Türkçe ve İngilizce metinleri analiz etme
- **Otomatik Tespit**: Şüpheli ifadeleri ML ve rule-based yöntemlerle bulma
- **Kullanıcı Dostu Arayüz**: Streamlit ile modern web interface
- **Kapsamlı Analiz**: Ticari, etik ve yasal risk kategorilerinde değerlendirme

### 🔍 Tespit Edilen İfade Türleri
- ✅ Ticaret kısıtlamalarını dolanma (ambargo)
- ✅ Rekabet kurallarına aykırılıklar
- ✅ Yanıltıcı fatura/teslimat bilgileri
- ✅ Sözlü/kayıt dışı anlaşmalar
- ✅ Şeffaflığa aykırı kararlar
- ✅ Etik dışı ifadeler

## 🚀 Kurulum

```bash
# Repository'yi klonlayın
git clone <repo-url>
cd sisecam_nlp_rt

# Virtual environment oluşturun
python -m venv venv
source venv/bin/activate  # Linux/Mac
# veya
venv\Scripts\activate  # Windows

# Bağımlılıkları yükleyin
pip install -r requirements.txt

# Türkçe dil modelini indirin
python -m spacy download tr_core_news_lg
python -m spacy download en_core_web_lg
```

## 🎮 Kullanım

```bash
# Uygulamayı başlatın
streamlit run app.py
```

## 📁 Proje Yapısı

```
sisecam_nlp_rt/
├── 📱 app.py                 # Ana Streamlit uygulaması
├── 📂 src/
│   ├── 📄 pdf_processor.py   # PDF metin çıkarma
│   ├── 🧠 nlp_analyzer.py    # Şüpheli ifade tespiti
│   ├── 🎨 ui_components.py   # UI bileşenleri
│   └── 🔧 utils.py           # Yardımcı fonksiyonlar
├── 🤖 models/                # NLP modelleri ve pattern'ler
├── 📊 data/                  # Test verileri
├── 🧪 tests/                 # Test dosyaları
├── 🎨 assets/                # CSS, resimler vs.
└── 📋 requirements.txt       # Python bağımlılıkları
```

## 🔧 Teknoloji Stack

- **Frontend**: Streamlit
- **PDF İşleme**: pdfplumber, PyMuPDF
- **NLP**: spaCy, Transformers, BERT
- **Veri İşleme**: pandas, numpy
- **Görselleştirme**: plotly, altair

## 👥 Katkıda Bulunma

1. Fork edin
2. Feature branch oluşturun (`git checkout -b feature/amazing-feature`)
3. Commit yapın (`git commit -m 'Add amazing feature'`)
4. Push edin (`git push origin feature/amazing-feature`)
5. Pull Request açın

## 📝 Lisans

Bu proje MIT lisansı altında lisanslanmıştır.

---
💡 **Not**: Bu sistem şirket içi uyum süreçlerini desteklemek için tasarlanmıştır. 