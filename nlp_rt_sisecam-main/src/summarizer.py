import re
import math
import spacy
import unicodedata
from typing import List, Dict, Tuple
from collections import Counter, defaultdict
import streamlit as st

class TextSummarizer:
    """
    PDF metinlerinden özet çıkaran sınıf - API kullanmadan
    """
    
    def __init__(self, language: str = "tr"):
        self.language = language
        self.nlp = None
        self._initialize_model()
        self._initialize_character_corrections()
        
        # Türkçe ve İngilizce stop words
        self.stop_words = {
            # Türkçe stop words
            've', 'bu', 'bir', 'için', 'ile', 'olan', 'olarak', 'da', 'de', 
            'ki', 'en', 'çok', 'daha', 'kadar', 'sonra', 'ancak', 'veya',
            'ama', 'fakat', 'lakin', 'her', 'tüm', 'bütün', 'hiç', 'şu',
            'o', 'bu', 'şey', 'gibi', 'nasıl', 'neden', 'niçin', 'nerede',
            'var', 'yok', 'ile', 'bin', 'den', 'dan', 'ten', 'tan', 'nin',
            'nın', 'nun', 'nün', 'ler', 'lar', 'dir', 'dır', 'dur', 'dür',
            'tir', 'tır', 'tur', 'tür', 'ken', 'iken', 'miş', 'mış', 'muş', 'müş',
            'sın', 'sin', 'sun', 'sün', 'im', 'ım', 'um', 'üm', 'iz', 'ız', 'uz', 'üz',
            'olan', 'olan', 'olarak', 'oldu', 'olduğu', 'olduğunu', 'oldukları',
            'yapılan', 'yapılması', 'yapılmış', 'edildi', 'edilmiş', 'edilen',
            # İngilizce stop words
            'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through',
            'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had'
        }
    
    def _initialize_model(self):
        """spaCy modelini yükle"""
        try:
            if self.language == "tr" or self.language == "Türkçe":
                try:
                    self.nlp = spacy.load("tr_core_news_lg")
                except OSError:
                    self.nlp = spacy.load("tr_core_news_sm")
            else:
                try:
                    self.nlp = spacy.load("en_core_web_lg")
                except OSError:
                    self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            st.warning("spaCy modeli bulunamadı, temel özet çıkarma kullanılacak")
            self.nlp = None
    
    def _initialize_character_corrections(self):
        """Karakter düzeltme sözlüklerini başlatır"""
        # Yaygın hatalı karakter değişimleri
        self.character_replacements = {
            '&': ['i', 'ı', 'ş', 'ç', 'ğ', 'ü', 'ö'],
            '#': ['ı', 'i'],
            '$': ['ş', 's'],
            '%': ['ç', 'c'],
            '^': ['ğ', 'g'],
            '*': ['ü', 'u'],
            '+': ['ö', 'o'],
        }
        
        # Bilinen kelime düzeltmeleri
        self.word_corrections = {
            # Sık kullanılan kelimeler için doğrudan mapping
            'tedar&kç&': 'tedarikçi',
            'tedarikç&': 'tedarikçi',
            'tedar&kçi': 'tedarikçi',
            'f&rma': 'firma', 
            'f&rmanın': 'firmanın',
            'f&rmada': 'firmada',
            'f&rmalar': 'firmalar',
            'ş&rket': 'şirket',
            'ş&rketin': 'şirketin',
            'ş&rketi': 'şirketi',
            'ş&rketinden': 'şirketinden',
            'ş&rketine': 'şirketine',
            'tem&n': 'temin',
            'tem&nat': 'teminat',
            'tem&nci': 'teminci',
            'düzenlenm&ş': 'düzenlenmiş',
            'düzenlenm&şt&r': 'düzenlenmiştir',
            'ver&lm&ş': 'verilmiş',
            'ver&lm&şt&r': 'verilmiştir',
            'yapılm&ş': 'yapılmış',
            'yapılm&şt&r': 'yapılmıştır',
            'alınm&ş': 'alınmış',
            'alınm&şt&r': 'alınmıştır',
            'ed&lm&ş': 'edilmiş',
            'ed&lm&şt&r': 'edilmiştir',
            'başlatılm&ş': 'başlatılmış',
            'başlatılm&şt&r': 'başlatılmıştır',
            'sağlanm&ş': 'sağlanmış',
            'sağlanm&şt&r': 'sağlanmıştır',
            'tutulm&ş': 'tutulmuş',
            'tutulm&şt&r': 'tutulmuştur',
            'beyannames&': 'beyannamesi',
            'beyannameler&': 'beyannameleri',
            'beyannemes&': 'beyannamesi',
            'maltadak&': 'maltadaki',
            'dak&': 'daki',
            'dek&': 'deki',
            'tak&': 'taki',
            'tek&': 'teki',
            'onaylar&': 'onayları',
            'onay&': 'onayı',
            'prosedürler&': 'prosedürleri',
            'prosedür&': 'prosedürü',
            'b&lg&': 'bilgi',
            'b&lg&ler': 'bilgiler',
            'b&lg&leri': 'bilgileri',
            'b&lg&nin': 'bilginin',
            'f&yat': 'fiyat',
            'f&yatı': 'fiyatı',
            'f&yatlar': 'fiyatlar',
            'f&yatları': 'fiyatları',
            'm&ktar': 'miktar',
            'm&ktarı': 'miktarı',
            'm&ktarlar': 'miktarlar',
            'mal&yet': 'maliyet',
            'mal&yeti': 'maliyeti',
            'mal&yetler': 'maliyetler',
            '&şlem': 'işlem',
            '&şlemi': 'işlemi',
            '&şlemler': 'işlemler',
            '&ç&n': 'için',
            '&le': 'ile',
            '&hab': 'ihale',
            '&haleler': 'ihaleler',
            '&haleyi': 'ihaleyi',
            'gümr&k': 'gümrük',
            'gümr&ğü': 'gümrüğü',
            'gümr&kçü': 'gümrükçü',
            'sözleşme&': 'sözleşmesi',
            'anlaşma&': 'anlaşması',
            'karar&': 'kararı',
            'durum&': 'durumu',
            'belgeler&': 'belgeleri',
            'belgeler&n': 'belgelerin',
            'belgeler&ni': 'belgelerini',
            'tar&h': 'tarih',
            'tar&hi': 'tarihi',
            'tar&hinde': 'tarihinde',
            'müd&r': 'müdür',
            'müd&rü': 'müdürü',
            'müd&rlük': 'müdürlük',
            'ek&p': 'ekip',
            'ek&bi': 'ekibi',
            'ek&bine': 'ekibine',
            'hed&ye': 'hediye',
            'hed&yesi': 'hediyesi',
            'hed&yeler': 'hediyeler',
            'k&ş&sel': 'kişisel',
            'k&ş&nin': 'kişinin',
            'kom&syon': 'komisyon',
            'kom&syonu': 'komisyonu',
            'kom&syoncu': 'komisyoncu',
            'nak&t': 'nakit',
            'nak&di': 'nakdi',
            'nak&tten': 'nakitten',
            'res&m': 'resim',
            'res&mler': 'resimler',
            'resm&': 'resmi',
            'resm&n': 'resmin',
            'yazıl&': 'yazılı',
            'yazıl&m': 'yazılım',
            'sözl&': 'sözlü',
            'normal&': 'normali',
            'g&zl&': 'gizli',
            'g&zlen': 'gizlen',
            'ac&l': 'acil',
            'ac&len': 'acilen',
            'alternat&f': 'alternatif',
            'öncel&k': 'öncelik',
            'öncel&ği': 'önceliği',
            'rak&p': 'rakip',
            'rak&bi': 'rakibi',
            'rak&pler': 'rakipler',
            'tekl&f': 'teklif',
            'tekl&fi': 'teklifi',
            'tekl&fler': 'teklifler',
            'satın&': 'satını',
            'alım&': 'alımı',
            'sat&m': 'satım',
            'sat&mı': 'satımı',
            'üret&m': 'üretim',
            'üret&mi': 'üretimi',
            'ürüt&m': 'üretim',
            'menşe&': 'menşei',
            'menşel&': 'menşeli',
            'aracı&': 'aracısı',
            'sah&b&': 'sahibi',
            'sah&p': 'sahip',
            'kayınb&rader&': 'kayınbiraderi',
            'a&le': 'aile',
            'a&len': 'ailen',
            'avar&a': 'avaria',
            'avantaj&': 'avantajı',
            'b&l&nm': 'bilinm',
            'b&l&nmeye': 'bilinmeye',
            'çal&şıl': 'çalışıl',
            'çal&şılma': 'çalışılma',
            'gerçekleşt&r&l': 'gerçekleştiril',
            'göster&l': 'gösteril',
            'kararlaştırıl': 'kararlaştırıl',
            'koord&ne': 'koordine',
            'tanın': 'tanın',
            'terc&h': 'tercih',
            'vak&t': 'vakit',
            've&': 'vei',
            'yönet&m': 'yönetim',
            'yönet&ci': 'yönetici',
            'yönet&min': 'yönetimin',
            '&nd&r&m': 'indirim',
            '&nd&r&mi': 'indirimi',
            'neden&yle': 'nedeniyle',
            'üzer&nden': 'üzerinden',
            'belgeler&nde': 'belgelerinde',
            'türk&ye': 'türkiye',
            'gümr&k': 'gümrük',
            'başlanmıştır': 'başlanmıştır',
            'araştırması': 'araştırması',
            'yapılmamıştır': 'yapılmamıştır',
            'ver&lm&şt&r': 'verilmiştir',
            'karar&': 'kararı',
            'anlaşma&': 'anlaşması',
            'prosedürler&': 'prosedürleri',
            'onay&': 'onayı',
            'alternat&f': 'alternatif',
            'araştırması': 'araştırması',
            'çal&şılmaya': 'çalışılmaya',
            'başlanm&ştır': 'başlanmıştır',
            'ver&lmeye': 'verilmeye',
            'göster&lm&şt&r': 'gösterilmiştir',
            'gerçekleşt&r&lm&ş': 'gerçekleştirilmiş',
            'üzer&ne': 'üzerine',
            'r&cası': 'ricası',
            'çalışılmaya': 'çalışılmaya',
            'tedarikç&': 'tedarikçi',
            'bey\'&n': 'bey\'in',
            'beyin': 'beyin',
            'çer&ğ&': 'çeriği',
            'çer&k': 'çerik',
            'çer&m': 'çerim',
            'sadeleşt&r&lm&şt&r': 'sadeleştirilmiştir',
            'b&lg&ler&n&n': 'bilgilerinin',
            'sızmaması': 'sızmaması',
            'fatura': 'fatura',
            'içer&ğ&': 'içeriği',
            'içer&k': 'içerik',
            'dışarıya': 'dışarıya'
        }
    
    def extract_summary(self, text: str, max_sentences: int = 5, method: str = "hybrid") -> Dict:
        """
        Metinden özet çıkarır
        
        Args:
            text: Özetlenecek metin
            max_sentences: Maksimum cümle sayısı
            method: 'tfidf', 'textrank', 'position', 'hybrid'
        
        Returns:
            Dict: Özet bilgileri
        """
        if not text or len(text.strip()) < 100:
            return {
                'summary': "Metin çok kısa, özet çıkarılamadı.",
                'key_points': [],
                'statistics': {'original_length': len(text), 'summary_length': 0}
            }
        
        # Metni temizle ve cümlelere böl
        sentences = self._preprocess_text(text)
        
        if len(sentences) <= max_sentences:
            return {
                'summary': ' '.join(sentences),
                'key_points': sentences,
                'statistics': {
                    'original_length': len(text),
                    'summary_length': len(' '.join(sentences)),
                    'compression_ratio': 1.0
                }
            }
        
        # Seçilen metoda göre özet çıkar
        if method == "tfidf":
            summary_sentences = self._tfidf_summarize(sentences, max_sentences)
        elif method == "textrank":
            summary_sentences = self._textrank_summarize(sentences, max_sentences)
        elif method == "position":
            summary_sentences = self._position_based_summarize(sentences, max_sentences)
        else:  # hybrid
            summary_sentences = self._hybrid_summarize(sentences, max_sentences)
        
        # Anahtar noktaları çıkar
        key_points = self._extract_key_points(text)
        
        summary_text = ' '.join(summary_sentences)
        
        return {
            'summary': summary_text,
            'key_points': key_points,
            'statistics': {
                'original_length': len(text),
                'summary_length': len(summary_text),
                'compression_ratio': len(summary_text) / len(text) if len(text) > 0 else 0,
                'sentence_count': len(summary_sentences)
            }
        }
    
    def _preprocess_text(self, text: str) -> List[str]:
        """Metni temizle ve cümlelere böl"""
        # Unicode normalizasyonu
        text = unicodedata.normalize('NFC', text)
        
        # Karakter düzeltme (önce bu yapılmalı)
        text = self._fix_character_encoding(text)
        
        # Fazla boşlukları temizle
        text = re.sub(r'\s+', ' ', text)
        
        # Türkçe karakterleri koruyarak temizle
        # Latin Extended-A, Latin Extended-B ve temel Latin karakterleri dahil
        text = re.sub(r'[^\u0000-\u007F\u00C0-\u00FF\u0100-\u017F\u0180-\u024F\s\.,;:!?()-]', '', text)
        
        # Cümlelere böl
        sentences = re.split(r'[.!?]+', text)
        
        # Temizle ve filtrele
        cleaned_sentences = []
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 20 and len(sentence.split()) > 3:  # Çok kısa cümleleri atla
                cleaned_sentences.append(sentence)
        
        return cleaned_sentences
    
    def _tfidf_summarize(self, sentences: List[str], max_sentences: int) -> List[str]:
        """TF-IDF skorlarına göre en önemli cümleleri seç"""
        # Kelime frekanslarını hesapla
        word_freq = Counter()
        for sentence in sentences:
            words = self._extract_words(sentence)
            word_freq.update(words)
        
        # TF-IDF skorlarını hesapla
        sentence_scores = {}
        for i, sentence in enumerate(sentences):
            words = self._extract_words(sentence)
            score = 0
            for word in words:
                tf = words.count(word) / len(words) if len(words) > 0 else 0
                idf = math.log(len(sentences) / (1 + sum(1 for s in sentences if word in self._extract_words(s))))
                score += tf * idf
            
            sentence_scores[i] = score / len(words) if len(words) > 0 else 0
        
        # En yüksek skorlu cümleleri seç
        top_sentences = sorted(sentence_scores.items(), key=lambda x: x[1], reverse=True)[:max_sentences]
        top_sentences.sort(key=lambda x: x[0])  # Orijinal sırayı koru
        
        return [sentences[i] for i, _ in top_sentences]
    
    def _textrank_summarize(self, sentences: List[str], max_sentences: int) -> List[str]:
        """TextRank algoritması ile özetleme"""
        # Cümle benzerlik matrisi oluştur
        similarity_matrix = self._build_similarity_matrix(sentences)
        
        # PageRank algoritması uygula
        scores = self._pagerank(similarity_matrix)
        
        # En yüksek skorlu cümleleri seç
        ranked_sentences = [(i, scores[i]) for i in range(len(sentences))]
        ranked_sentences.sort(key=lambda x: x[1], reverse=True)
        
        top_indices = sorted([i for i, _ in ranked_sentences[:max_sentences]])
        return [sentences[i] for i in top_indices]
    
    def _position_based_summarize(self, sentences: List[str], max_sentences: int) -> List[str]:
        """Pozisyon bazlı özetleme (başlangıç ve son cümleler)"""
        sentence_scores = {}
        
        for i, sentence in enumerate(sentences):
            # Pozisyon skoru (başlangıç ve son %20'de daha yüksek)
            position_score = 1.0
            if i < len(sentences) * 0.2:  # İlk %20
                position_score = 2.0
            elif i > len(sentences) * 0.8:  # Son %20
                position_score = 1.5
            
            # Cümle uzunluğu skoru
            length_score = min(len(sentence.split()) / 20, 1.0)
            
            # Anahtar kelime skoru
            keyword_score = self._calculate_keyword_score(sentence)
            
            sentence_scores[i] = position_score * length_score * keyword_score
        
        # En yüksek skorlu cümleleri seç
        top_sentences = sorted(sentence_scores.items(), key=lambda x: x[1], reverse=True)[:max_sentences]
        top_sentences.sort(key=lambda x: x[0])
        
        return [sentences[i] for i, _ in top_sentences]
    
    def _hybrid_summarize(self, sentences: List[str], max_sentences: int) -> List[str]:
        """Hibrit yaklaşım: TF-IDF + Pozisyon + Anahtar kelimeler"""
        sentence_scores = {}
        
        # TF-IDF skorları
        tfidf_scores = self._get_tfidf_scores(sentences)
        
        for i, sentence in enumerate(sentences):
            # TF-IDF skoru
            tfidf_score = tfidf_scores.get(i, 0)
            
            # Pozisyon skoru
            position_score = 1.0
            if i < len(sentences) * 0.15:  # İlk %15
                position_score = 1.8
            elif i > len(sentences) * 0.85:  # Son %15
                position_score = 1.3
            
            # Cümle uzunluğu skoru (çok kısa veya uzun cümleleri penalize et)
            word_count = len(sentence.split())
            if 8 <= word_count <= 25:
                length_score = 1.0
            else:
                length_score = 0.7
            
            # Anahtar kelime skoru
            keyword_score = self._calculate_keyword_score(sentence)
            
            # Sayısal veri skoru
            numeric_score = 1.2 if re.search(r'\d+', sentence) else 1.0
            
            # Final skor
            sentence_scores[i] = (tfidf_score * 0.4 + 
                                position_score * 0.2 + 
                                keyword_score * 0.3 + 
                                length_score * 0.05 + 
                                numeric_score * 0.05)
        
        # En yüksek skorlu cümleleri seç
        top_sentences = sorted(sentence_scores.items(), key=lambda x: x[1], reverse=True)[:max_sentences]
        top_sentences.sort(key=lambda x: x[0])
        
        return [sentences[i] for i, _ in top_sentences]
    
    def _extract_words(self, text: str) -> List[str]:
        """Metinden kelimeleri çıkar ve temizle"""
        # Unicode normalizasyonu
        text = unicodedata.normalize('NFC', text)
        
        # Türkçe ve diğer Latin karakterleri dahil et
        # Unicode karakter aralıkları kullanarak daha kapsamlı
        words = re.findall(r'\b[\u0041-\u005A\u0061-\u007A\u00C0-\u00FF\u0100-\u017F\u0180-\u024F]+\b', text.lower())
        
        # Stop words ve çok kısa kelimeleri filtrele
        return [word for word in words if word not in self.stop_words and len(word) > 2]
    
    def _build_similarity_matrix(self, sentences: List[str]) -> List[List[float]]:
        """Cümle benzerlik matrisi oluştur"""
        matrix = [[0.0 for _ in range(len(sentences))] for _ in range(len(sentences))]
        
        for i in range(len(sentences)):
            for j in range(len(sentences)):
                if i != j:
                    matrix[i][j] = self._sentence_similarity(sentences[i], sentences[j])
        
        return matrix
    
    def _sentence_similarity(self, sent1: str, sent2: str) -> float:
        """İki cümle arasındaki benzerliği hesapla"""
        words1 = set(self._extract_words(sent1))
        words2 = set(self._extract_words(sent2))
        
        if len(words1.union(words2)) == 0:
            return 0.0
        
        return len(words1.intersection(words2)) / len(words1.union(words2))
    
    def _pagerank(self, matrix: List[List[float]], damping: float = 0.85, max_iter: int = 100) -> List[float]:
        """PageRank algoritması"""
        n = len(matrix)
        if n == 0:
            return []
        
        scores = [1.0] * n
        
        for _ in range(max_iter):
            new_scores = [(1 - damping)] * n
            
            for i in range(n):
                for j in range(n):
                    if matrix[j][i] > 0:
                        row_sum = sum(matrix[j])
                        if row_sum > 0:
                            new_scores[i] += damping * scores[j] * matrix[j][i] / row_sum
            
            # Konverjans kontrolü
            if sum(abs(new_scores[i] - scores[i]) for i in range(n)) < 0.001:
                break
            
            scores = new_scores
        
        return scores
    
    def _get_tfidf_scores(self, sentences: List[str]) -> Dict[int, float]:
        """TF-IDF skorlarını hesapla"""
        word_freq = Counter()
        for sentence in sentences:
            words = self._extract_words(sentence)
            word_freq.update(words)
        
        scores = {}
        for i, sentence in enumerate(sentences):
            words = self._extract_words(sentence)
            score = 0
            for word in set(words):
                tf = words.count(word) / len(words) if len(words) > 0 else 0
                idf = math.log(len(sentences) / (1 + sum(1 for s in sentences if word in self._extract_words(s))))
                score += tf * idf
            
            scores[i] = score / len(words) if len(words) > 0 else 0
        
        return scores
    
    def _calculate_keyword_score(self, sentence: str) -> float:
        """Anahtar kelime skorunu hesapla"""
        # Unicode normalize
        sentence = unicodedata.normalize('NFC', sentence)
        
        important_keywords = [
            # Türkçe anahtar kelimeler
            'onay', 'form', 'başvuru', 'talep', 'açıklama', 'sebep', 'neden',
            'firma', 'şirket', 'şirketi', 'şirketinden', 'şirketine', 'şirketin',
            'tedarikçi', 'müşteri', 'fiyat', 'maliyet', 'tutar', 'miktar',
            'proje', 'işlem', 'süreç', 'anlaşma', 'sözleşme', 'karar', 'kararı',
            'beyanname', 'beyannamesi', 'gümrük', 'izin', 'izinler', 'belge',
            'arkadaş', 'arkadaşı', 'arkadaşının', 'yakın', 'alım', 'satım',
            'düzenleme', 'düzenlenmiş', 'düzenlenmiştir', 'yapılmış', 'yapılması',
            'gerekli', 'mevcut', 'eldeki', 'kayıt', 'kayıtlar', 'durum',
            # İngilizce anahtar kelimeler
            'approval', 'form', 'application', 'request', 'explanation', 'reason',
            'company', 'supplier', 'customer', 'price', 'cost', 'amount',
            'project', 'process', 'transaction', 'agreement', 'document', 'contract'
        ]
        
        sentence_lower = sentence.lower()
        score = 1.0
        
        for keyword in important_keywords:
            if keyword in sentence_lower:
                score += 0.15  # Biraz daha yüksek puan
        
        return min(score, 2.5)  # Maksimum 2.5
    
    def _extract_key_points(self, text: str) -> List[str]:
        """Metinden anahtar noktaları çıkar"""
        key_points = []
        
        if self.nlp:
            try:
                doc = self.nlp(text)
                
                # Named entities
                entities = [(ent.text, ent.label_) for ent in doc.ents 
                           if ent.label_ in ['ORG', 'PERSON', 'MONEY', 'PERCENT']]
                
                for entity, label in entities[:5]:  # İlk 5 entity
                    key_points.append(f"{label}: {entity}")
                
                # Önemli noun phrase'ler
                noun_phrases = [chunk.text for chunk in doc.noun_chunks 
                               if len(chunk.text.split()) > 1 and len(chunk.text) < 50]
                
                # Frekansa göre sırala
                phrase_freq = Counter(noun_phrases)
                for phrase, _ in phrase_freq.most_common(3):
                    if phrase not in [kp.split(': ', 1)[-1] for kp in key_points]:
                        key_points.append(f"Anahtar Kavram: {phrase}")
                
            except Exception:
                pass
        
        # Eğer spaCy çalışmazsa basit anahtar kelime çıkarımı
        if not key_points:
            # Unicode normalize
            normalized_text = unicodedata.normalize('NFC', text)
            
            # Tekrar eden önemli kelimeleri bul - Tüm Latin karakterleri dahil et
            words = re.findall(r'\b[\u0041-\u005A\u0061-\u007A\u00C0-\u00FF\u0100-\u017F\u0180-\u024F]{4,}\b', normalized_text.lower())
            word_freq = Counter([w for w in words if w not in self.stop_words])
            
            for word, freq in word_freq.most_common(5):
                if freq > 1:
                    key_points.append(f"Önemli Kelime: {word} ({freq} kez)")
        
        return key_points[:8]  # Maksimum 8 anahtar nokta
    
    def _fix_character_encoding(self, text: str) -> str:
        """Bozuk karakter encoding'ini düzeltir"""
        if not text:
            return text
        
        # 1. Doğrudan kelime düzeltmeleri (en hızlı)
        for corrupted_word, correct_word in self.word_corrections.items():
            text = text.replace(corrupted_word, correct_word)
        
        # 2. Pattern-based düzeltmeler
        # & karakteri en yaygın bozuk karakter, akıllı düzeltme
        text = self._fix_ampersand_patterns(text)
        
        # 3. Diğer bozuk karakterler için genel düzeltme
        for bad_char, possible_replacements in self.character_replacements.items():
            if bad_char != '&' and bad_char in text:  # & zaten yukarıda işlendi
                # Context-based replacement (şimdilik en yaygın olanı kullan)
                text = text.replace(bad_char, possible_replacements[0])
        
        return text
    
    def _fix_ampersand_patterns(self, text: str) -> str:
        """& karakteri için akıllı düzeltmeler"""
        
        # Yaygın pattern'ler
        patterns = [
            # Kesme işareti sonrası &n → 'in
            (r'\'&n\b', '\'in'),
            (r'\'&([bcçdfgğhjklmnpqrsştvwxyz])', lambda m: '\'i' + m.group(1)),
            
            # &çer, &çeriğ pattern'leri
            (r'&çer&ğ&', 'içeriği'),
            (r'&çer&k', 'içerik'),
            (r'&çeriği', 'içeriği'),
            
            # Kalan &'ler için son tarama
            (r'tedarikç&', 'tedarikçi'),
            (r'(\w+)ç&\b', lambda m: m.group(1) + 'çi'),
            
            # -miş/-mış/-muş/-müş ekleri
            (r'(\w+)m&ş(\w*)', lambda m: m.group(1) + 'miş' + m.group(2)),
            (r'(\w+)m&şt&r', lambda m: m.group(1) + 'miştir'),
            (r'(\w+)l&m&ş(\w*)', lambda m: m.group(1) + 'limiş' + m.group(2)),
            (r'(\w+)l&m&şt&r', lambda m: m.group(1) + 'limiştir'),
            
            # &r&l pattern'leri (düzeltme için)
            (r'(\w+)t&r&l(\w+)', lambda m: m.group(1) + 'tiril' + m.group(2)),
            (r'(\w+)şt&r&l(\w+)', lambda m: m.group(1) + 'ştiril' + m.group(2)),
            
            # -ı/-i ekleri
            (r'(\w+)&n(\w+)', lambda m: m.group(1) + 'in' + m.group(2)),
            (r'(\w+)&([bcçdfgğhjklmnpqrsştvwxyz])', lambda m: m.group(1) + 'i' + m.group(2)),
            
            # Kelime başındaki &
            (r'\b&([bcçdfgğhjklmnpqrsştvwxyz])', lambda m: 'i' + m.group(1)),
            
            # Yaygın kelime kalıpları
            (r'\bf&(\w+)', lambda m: 'fi' + m.group(1)),  # firma, fiyat vb.
            (r'\bş&(\w+)', lambda m: 'şi' + m.group(1)),  # şirket vb.
            (r'\bt&(\w+)', lambda m: 'ti' + m.group(1)),  # tip, tir vb.
            (r'\bm&(\w+)', lambda m: 'mi' + m.group(1)),  # miktar vb.
            (r'\bg&(\w+)', lambda m: 'gi' + m.group(1)),  # gizli vb.
            (r'\bk&(\w+)', lambda m: 'ki' + m.group(1)),  # kişi vb.
            (r'\bb&(\w+)', lambda m: 'bi' + m.group(1)),  # bilgi vb.
            (r'\bd&(\w+)', lambda m: 'di' + m.group(1)),  # durum vb.
            (r'\by&(\w+)', lambda m: 'yi' + m.group(1)),  # yine vb.
            (r'\bz&(\w+)', lambda m: 'zi' + m.group(1)),  # zirve vb.
            
            # Kelime ortasındaki &
            (r'(\w)&(\w)', lambda m: self._smart_middle_replacement(m.group(1), m.group(2))),
        ]
        
        for pattern, replacement in patterns:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        
        return text
    
    def _smart_middle_replacement(self, before_char: str, after_char: str) -> str:
        """Kelime ortasındaki & için akıllı karakter seçimi"""
        # Sesli harflerden sonra genellikle 'ı' gelir
        if before_char.lower() in 'aıou':
            return before_char + 'ı' + after_char
        # Sessiz harflerden sonra genellikle 'i' gelir  
        elif before_char.lower() in 'bcçdfgğhjklmnpqrsştvwxyz':
            return before_char + 'i' + after_char
        # Türkçe karakterlerden sonra context'e göre
        elif before_char.lower() in 'çğöşü':
            return before_char + 'i' + after_char
        else:
            # Default olarak 'i' kullan
            return before_char + 'i' + after_char 