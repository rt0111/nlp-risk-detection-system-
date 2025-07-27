import re
import spacy
from typing import List, Dict, Tuple, Optional
import streamlit as st
import numpy as np
from datetime import datetime

try:
    from transformers import pipeline
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    st.warning("Transformers library not available. Some NLP features may be limited.")

class NLPAnalyzer:
    """
    Şüpheli ifadeleri tespit eden NLP analiz sınıfı
    """
    
    def __init__(self, language: str = "Otomatik Tespit", sensitivity: int = 7):
        self.language = language
        self.sensitivity = sensitivity
        self.nlp = None
        self.sentiment_analyzer = None
        
        # Risk pattern'lerini yükle
        self.risk_patterns = self._load_risk_patterns()
        self.suspicious_keywords = self._load_suspicious_keywords()
        
        # NLP modellerini yükle
        self._initialize_models()
    
    def _initialize_models(self):
        """NLP modellerini başlatır"""
        try:
            # SpaCy modelini yükle
            if self.language == "Türkçe":
                try:
                    self.nlp = spacy.load("tr_core_news_lg")
                except OSError:
                    st.warning("Türkçe model bulunamadı, küçük model kullanılıyor")
                    self.nlp = spacy.load("tr_core_news_sm")
            elif self.language == "İngilizce":
                try:
                    self.nlp = spacy.load("en_core_web_lg")
                except OSError:
                    st.warning("İngilizce model bulunamadı, küçük model kullanılıyor")
                    self.nlp = spacy.load("en_core_web_sm")
            else:  # Otomatik tespit
                try:
                    self.nlp = spacy.load("xx_ent_wiki_sm")  # Multilingual model
                except OSError:
                    st.warning("Çok dilli model bulunamadı, İngilizce model kullanılıyor")
                    self.nlp = spacy.load("en_core_web_sm")
            
            # Sentiment analyzer
            if TRANSFORMERS_AVAILABLE:
                try:
                    self.sentiment_analyzer = pipeline(
                        "sentiment-analysis",
                        model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                        return_all_scores=True
                    )
                except Exception:
                    self.sentiment_analyzer = None
            else:
                self.sentiment_analyzer = None
            
        except Exception as e:
            st.error(f"Model yükleme hatası: {str(e)}")
            # Fallback: Temel model
            self.nlp = spacy.blank("tr")
    
    def _load_risk_patterns(self) -> Dict[str, List[str]]:
        """Risk kategorileri için regex pattern'leri yükler"""
        return {
            'commercial': [
                r'(?:ambargo|embargo|yaptırım|sanctions?)\s*(?:nedeniyle|dolayı|sebebi)',
                r'kısıtlama(?:lar)?\s*(?:nedeniyle|dolayı|sebebi)',
                r'doğrudan\s*(?:temin|alım|satın\s*alma)\s*(?:mümkün\s*olmadı|yapılamadı)',
                r'üçüncü\s*(?:bir\s*)?firma\s*aracılığıyla',
                r'dolaylı\s*(?:temin|alım|satın\s*alma)',
                r'resmi\s*teklif\s*(?:alınmadan|olmadan)',
                r'prosedür\s*(?:atlanarak|ihmal\s*edilerek)',
                r'normal\s*süreç\s*(?:dışında|aksine)',
                r'hızlı\s*(?:ilerletil|geçiril)',
                r'acil\s*(?:işlem|süreç)',
                r'(?:fiyat|maliyet)\s*bilgi(?:si|leri)\s*(?:gizlen|saklan)',
                r'içerik\s*sadeleştir',
                r'sözlü\s*(?:anlaşma|söz|vaat)',
                r'kayıt\s*dışı\s*(?:işlem|anlaşma)',
                r'resmi\s*olmayan\s*(?:anlaşma|düzenleme)',
                r'gizli\s*(?:anlaşma|düzenleme|protokol)',
                r'özel\s*(?:düzenleme|indirim|ayrıcalık)',
                r'ambargo\s*(?:dolanmak|dolaş|atlatmak)',
                r'gümrük\s*(?:kaçak|yasal\s*olmayan)',
                r'fiyat\s*(?:anlaşma|kartel|manipülasyon)',
                r'pazar\s*(?:bölüş|paylaş)',
                r'rekabet\s*(?:engel|yasakla)',
                r'tekel\s*(?:oluştur|kur)',
            ],
            'ethical': [
                r'(?:birim\s*)?yönetici(?:si|nin)?\s*bilgisi\s*dahilinde',
                r'(?:üst|ast)\s*(?:yönetici|amir)\s*(?:talimat|emir)ı',
                r'yönetim\s*talimatı\s*doğrultusunda',
                r'(?:kişisel|özel)\s*(?:yarar|çıkar|rica)',
                r'(?:aile|akraba|yakın)\s*(?:şirket|firma|işletme)',
                r'rüşvet\s*(?:ver|al|teklif)',
                r'komisyon\s*(?:öde|al|gizli)',
                r'hediye\s*(?:ver|al|gizli)',
                r'yasal\s*olmayan\s*(?:ödem|komisyon)',
                r'etik\s*(?:dışı|olmayan|aykırı)',
                r'çıkar\s*(?:çatışma|karmaşa)',
                r'yakın\s*(?:arkadaş|dost|akraba)',
                r'kişisel\s*(?:ilişki|bağlantı)',
                r'özel\s*(?:rica|istek|talep)',
            ],
            'legal': [
                r'(?:dışarıya|dış)\s*(?:sızmam|sızmaması|verilmem)',
                r'bilgi\s*(?:gizlen|saklan|sızdırılmam)',
                r'maliyet\s*bilgi(?:si|leri)\s*(?:gizlen|saklan)',
                r'(?:resmi|yasal)\s*(?:prosedür|süreç)\s*(?:atlanarak|ihmal\s*edilerek)',
                r'(?:onay|izin)\s*(?:alınmadan|olmadan)',
                r'yetkisiz\s*(?:işlem|süreç)',
                r'yasal\s*(?:olmayan|dışı|aykırı)',
                r'kanun\s*(?:dışı|aykırı|ihlal)',
                r'mevzuat\s*(?:aykırı|ihlal)',
                r'düzenleme\s*(?:aykırı|ihlal)',
                r'yaptırım\s*(?:atla|dolaş|kaç)',
                r'müfettiş\s*(?:gizle|sakla)',
                r'denetim\s*(?:engel|sakla)',
                r'belge\s*(?:sakla|gizle|yok\s*et)',
                r'bilgi\s*(?:gizle|sakla|sil)',
                r'kayıt\s*(?:tutma|sakla|gizle)',
                r'şeffaflık\s*(?:aykırı|engel)',
            ]
        }
    
    def _load_suspicious_keywords(self) -> Dict[str, List[str]]:
        """Şüpheli anahtar kelimeleri yükler"""
        return {
            'commercial': [
                'embargo', 'ambargo', 'sanctions', 'yaptırım', 'kısıtlama', 'kısıtlamalar',
                'doğrudan temin', 'üçüncü firma', 'aracılığıyla', 'dolaylı',
                'resmi teklif', 'alınmadan', 'olmadan', 'prosedür', 'atlanarak',
                'hızlı ilerletil', 'acil işlem', 'normal süreç dışında',
                'maliyet bilgisi', 'içerik sadeleştir', 'bilgi gizlen',
                'cartel', 'kartel', 'monopoly', 'tekel',
                'price fixing', 'fiyat sabitleme', 'bid rigging',
                'market sharing', 'pazar paylaşım', 'conspiracy',
                'verbal agreement', 'sözlü anlaşma', 'handshake deal',
                'off-the-record', 'kayıt dışı', 'under the table',
                'resmi olmayan', 'gizli anlaşma', 'özel düzenleme'
            ],
            'ethical': [
                'yöneticinin bilgisi', 'dahilinde', 'yönetim talimatı',
                'kişisel yarar', 'özel rica', 'aile şirket', 'yakın firma',
                'bribe', 'rüşvet', 'kickback', 'komisyon',
                'corruption', 'yolsuzluk', 'conflict of interest',
                'çıkar çatışması', 'nepotism', 'kayırmacılık',
                'favor', 'iyilik', 'personal benefit', 'kişisel yarar',
                'gift', 'hediye', 'entertainment', 'ağırlama',
                'personal favor', 'kişisel rica', 'etik dışı'
            ],
            'legal': [
                'dışarıya sızmaması', 'bilgi gizleme', 'maliyet bilgileri',
                'onay alınmadan', 'izin olmadan', 'yetkisiz işlem',
                'prosedür ihlali', 'şeffaflık aykırı', 'gizleme',
                'illegal', 'yasadışı', 'unlawful', 'hukuksuz',
                'violation', 'ihlal', 'breach', 'aykırılık',
                'non-compliance', 'uyumsuzluk', 'fraud', 'dolandırıcılık',
                'forgery', 'sahtecilik', 'falsification', 'tahrif',
                'cover-up', 'örtbas', 'concealment', 'gizleme',
                'yasal olmayan', 'kanun dışı', 'mevzuat aykırı'
            ]
        }
    
    def analyze_text(self, text: str, risk_categories: Dict[str, bool]) -> Dict:
        """
        Metni analiz eder ve şüpheli ifadeleri tespit eder
        
        Args:
            text: Analiz edilecek metin
            risk_categories: Aktif risk kategorileri
            
        Returns:
            dict: Analiz sonuçları
        """
        if not text or not text.strip():
            return {
                'detected_risks': [],
                'summary': {'total_risks': 0, 'high_risks': 0, 'medium_risks': 0, 'low_risks': 0},
                'metadata': {'analysis_date': datetime.now().isoformat(), 'text_length': 0}
            }
        
        detected_risks = []
        
        # 1. Pattern-based analiz
        pattern_risks = self._analyze_with_patterns(text, risk_categories)
        detected_risks.extend(pattern_risks)
        
        # 2. Keyword-based analiz
        keyword_risks = self._analyze_with_keywords(text, risk_categories)
        detected_risks.extend(keyword_risks)
        
        # 3. Context-based analiz (NLP)
        context_risks = self._analyze_with_context(text, risk_categories)
        detected_risks.extend(context_risks)
        
        # 4. Sentiment analiz
        sentiment_risks = self._analyze_sentiment(text)
        detected_risks.extend(sentiment_risks)
        
        # Duplikatları temizle ve skorları birleştir
        detected_risks = self._deduplicate_risks(detected_risks)
        
        # Hassasiyet filtrelemesi
        detected_risks = self._filter_by_sensitivity(detected_risks)
        
        # Summary oluştur
        summary = self._create_summary(detected_risks)
        
        return {
            'detected_risks': detected_risks,
            'summary': summary,
            'metadata': {
                'analysis_date': datetime.now().isoformat(),
                'text_length': len(text),
                'language': self.language,
                'sensitivity': self.sensitivity
            }
        }
    
    def _analyze_with_patterns(self, text: str, risk_categories: Dict[str, bool]) -> List[Dict]:
        """Regex pattern'leri ile analiz yapar"""
        risks = []
        
        for category, patterns in self.risk_patterns.items():
            if not risk_categories.get(category, False):
                continue
                
            for pattern in patterns:
                matches = re.finditer(pattern, text, re.IGNORECASE | re.UNICODE)
                for match in matches:
                    # Context'i de al
                    context_start = max(0, match.start() - 30)
                    context_end = min(len(text), match.end() + 30)
                    context = text[context_start:context_end]
                    
                    risk = {
                        'title': f'Pattern Tespiti: {category.title()}',
                        'category': category,
                        'text': context,
                        'start_pos': match.start(),
                        'end_pos': match.end(),
                        'score': 0.9,  # Pattern'ler çok yüksek güvenilirlik
                        'severity': self._calculate_severity(0.9),
                        'description': f'{category.title()} kategorisinde şüpheli pattern tespit edildi: "{match.group()}"',
                        'suggestions': self._get_suggestions(category),
                        'detection_method': 'pattern'
                    }
                    risks.append(risk)
        
        return risks
    
    def _analyze_with_keywords(self, text: str, risk_categories: Dict[str, bool]) -> List[Dict]:
        """Anahtar kelimeler ile analiz yapar"""
        risks = []
        text_lower = text.lower()
        
        for category, keywords in self.suspicious_keywords.items():
            if not risk_categories.get(category, False):
                continue
                
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    # Context'i bul
                    pos = text_lower.find(keyword.lower())
                    context_start = max(0, pos - 50)
                    context_end = min(len(text), pos + len(keyword) + 50)
                    context = text[context_start:context_end]
                    
                    risk = {
                        'title': f'Anahtar Kelime: {keyword}',
                        'category': category,
                        'text': context,
                        'start_pos': pos,
                        'end_pos': pos + len(keyword),
                        'score': 0.75,  # Keyword'ler de yüksek skor
                        'severity': self._calculate_severity(0.75),
                        'description': f'"{keyword}" şüpheli anahtar kelimesi tespit edildi',
                        'suggestions': self._get_suggestions(category),
                        'detection_method': 'keyword'
                    }
                    risks.append(risk)
        
        return risks
    
    def _analyze_with_context(self, text: str, risk_categories: Dict[str, bool]) -> List[Dict]:
        """NLP modeli ile bağlamsal analiz yapar"""
        risks = []
        
        if not self.nlp:
            return risks
        
        try:
            doc = self.nlp(text)
            
            # Cümle bazında analiz
            for sent in doc.sents:
                sent_text = sent.text.strip()
                if len(sent_text) < 10:  # Çok kısa cümleler
                    continue
                
                # Named entity'leri kontrol et
                entities = [(ent.text, ent.label_) for ent in sent.ents]
                
                # Suspicious context patterns
                suspicious_score = self._calculate_context_suspicion(sent_text, entities)
                
                if suspicious_score > 0.5:
                    category = self._determine_category_from_context(sent_text)
                    
                    if risk_categories.get(category, False):
                        risk = {
                            'title': 'Bağlamsal Risk Tespiti',
                            'category': category,
                            'text': sent_text,
                            'start_pos': sent.start_char,
                            'end_pos': sent.end_char,
                            'score': suspicious_score,
                            'severity': self._calculate_severity(suspicious_score),
                            'description': 'NLP analizi ile şüpheli bağlam tespit edildi',
                            'suggestions': self._get_suggestions(category),
                            'detection_method': 'context',
                            'entities': entities
                        }
                        risks.append(risk)
        
        except Exception as e:
            st.warning(f"Bağlamsal analiz hatası: {str(e)}")
        
        return risks
    
    def _analyze_sentiment(self, text: str) -> List[Dict]:
        """Sentiment analizi yapar"""
        risks = []
        
        if not self.sentiment_analyzer:
            return risks
        
        try:
            # Metni cümlelere böl
            sentences = re.split(r'[.!?]+', text)
            
            for sentence in sentences:
                sentence = sentence.strip()
                if len(sentence) < 10:
                    continue
                
                # Sentiment analizi
                sentiment_results = self.sentiment_analyzer(sentence)
                
                # Negatif sentiment'leri kontrol et
                negative_score = 0
                for result in sentiment_results[0]:
                    if result['label'] == 'LABEL_0':  # Negative
                        negative_score = result['score']
                
                # Yüksek negatif sentiment + şüpheli kelimeler
                if negative_score > 0.7:
                    suspicious_words = self._find_suspicious_context_words(sentence)
                    
                    if suspicious_words:
                        risk = {
                            'title': 'Negatif Sentiment + Şüpheli Bağlam',
                            'category': 'ethical',
                            'text': sentence,
                            'score': negative_score * 0.8,
                            'severity': self._calculate_severity(negative_score * 0.8),
                            'description': f'Yüksek negatif sentiment ({negative_score:.2f}) ve şüpheli kelimeler tespit edildi',
                            'suggestions': 'Bu ifadenin daha net ve şeffaf bir şekilde ifade edilmesi önerilir',
                            'detection_method': 'sentiment',
                            'suspicious_words': suspicious_words
                        }
                        risks.append(risk)
        
        except Exception as e:
            st.warning(f"Sentiment analizi hatası: {str(e)}")
        
        return risks
    
    def _calculate_context_suspicion(self, text: str, entities: List[Tuple]) -> float:
        """Bağlamsal şüphe skorunu hesaplar"""
        score = 0.0
        text_lower = text.lower()
        
        # Belirsizlik ifadeleri
        uncertainty_phrases = [
            'sanki', 'gibi', 'belki', 'muhtemelen', 'olabilir',
            'perhaps', 'maybe', 'might', 'could be', 'seems like'
        ]
        
        # Kaçamak ifadeler
        evasive_phrases = [
            'normal şekilde', 'bildiğiniz gibi', 'her zamanki',
            'usual way', 'you know', 'as always', 'typical'
        ]
        
        # Aciliyet ifadeleri
        urgency_phrases = [
            'hemen', 'acil', 'çabuk', 'immediately', 'urgent', 'asap'
        ]
        
        for phrase in uncertainty_phrases:
            if phrase in text_lower:
                score += 0.2
        
        for phrase in evasive_phrases:
            if phrase in text_lower:
                score += 0.3
        
        for phrase in urgency_phrases:
            if phrase in text_lower:
                score += 0.1
        
        # Entity kontrolü (ORG, PERSON, MONEY)
        for entity_text, entity_type in entities:
            if entity_type in ['ORG', 'PERSON', 'MONEY']:
                score += 0.1
        
        return min(score, 1.0)
    
    def _determine_category_from_context(self, text: str) -> str:
        """Bağlamdan risk kategorisini belirler"""
        text_lower = text.lower()
        
        commercial_indicators = ['fiyat', 'anlaşma', 'price', 'deal', 'contract']
        ethical_indicators = ['hediye', 'komisyon', 'gift', 'favor', 'personal']
        legal_indicators = ['yasa', 'mevzuat', 'law', 'regulation', 'compliance']
        
        commercial_count = sum(1 for word in commercial_indicators if word in text_lower)
        ethical_count = sum(1 for word in ethical_indicators if word in text_lower)
        legal_count = sum(1 for word in legal_indicators if word in text_lower)
        
        if commercial_count >= ethical_count and commercial_count >= legal_count:
            return 'commercial'
        elif ethical_count >= legal_count:
            return 'ethical'
        else:
            return 'legal'
    
    def _find_suspicious_context_words(self, text: str) -> List[str]:
        """Şüpheli bağlam kelimelerini bulur"""
        suspicious_context = [
            'gizli', 'saklı', 'özel', 'secret', 'hidden', 'private',
            'usual', 'normal', 'typical', 'standard'
        ]
        
        found_words = []
        text_lower = text.lower()
        
        for word in suspicious_context:
            if word in text_lower:
                found_words.append(word)
        
        return found_words
    
    def _calculate_severity(self, score: float) -> str:
        """Risk skoruna göre önem derecesini hesaplar"""
        if score >= 0.65:
            return 'high'
        elif score >= 0.35:
            return 'medium'
        else:
            return 'low'
    
    def _get_suggestions(self, category: str) -> str:
        """Risk kategorisine göre öneriler döner"""
        suggestions = {
            'commercial': '''
            • Tüm ticari işlemler resmi prosedürler çerçevesinde yürütülmelidir
            • Ambargo/yaptırım kontrolü yapılmalı, yasal değerlendirme alınmalıdır  
            • Üçüncü parti firmaların due diligence kontrolleri tamamlanmalıdır
            • Tüm anlaşmalar yazılı olarak yapılmalı, sözlü anlaşmalardan kaçınılmalıdır
            • Fiyat bilgileri şeffaf olmalı, gizli düzenlemelerden uzak durulmalıdır
            ''',
            'ethical': '''
            • Çıkar çatışması riski detaylı değerlendirilmelidir
            • Karar alma süreçleri objektif kriterlere dayalı olmalıdır
            • Kişisel rica veya talimatlar yerine resmi prosedürler izlenmelidir
            • Etik kurul onayı alınmalı, uygunluk kontrolü yapılmalıdır
            • Yönetici bilgisi değil, resmi onay süreçleri takip edilmelidir
            ''',
            'legal': '''
            • Yasal uygunluk kontrolü eksiksiz yapılmalıdır
            • Gerekli resmi onaylar alınmadan işlem yapılmamalıdır
            • Bilgi saklama/gizleme yerine şeffaflık sağlanmalıdır
            • Mevzuat gereklilikleri tam olarak yerine getirilmelidir
            • Hukuk müşavirliğinden görüş alınması önerilir
            '''
        }
        return suggestions.get(category, 'Detaylı inceleme yapılması önerilir.')
    
    def _deduplicate_risks(self, risks: List[Dict]) -> List[Dict]:
        """Duplicate riskleri temizler ve skorları birleştirir"""
        unique_risks = {}
        
        for risk in risks:
            key = (risk['category'], risk['text'][:50])  # İlk 50 karakter
            
            if key in unique_risks:
                # Daha yüksek skoru kullan
                if risk['score'] > unique_risks[key]['score']:
                    unique_risks[key] = risk
            else:
                unique_risks[key] = risk
        
        return list(unique_risks.values())
    
    def _filter_by_sensitivity(self, risks: List[Dict]) -> List[Dict]:
        """Hassasiyet ayarına göre filtreleme yapar"""
        threshold = (10 - self.sensitivity) / 10 * 0.3  # 0.0 - 0.27 arası (daha hassas)
        
        filtered_risks = []
        for risk in risks:
            if risk['score'] >= threshold:
                filtered_risks.append(risk)
        
        return filtered_risks
    
    def _create_summary(self, risks: List[Dict]) -> Dict:
        """Analiz özetini oluşturur"""
        total_risks = len(risks)
        high_risks = len([r for r in risks if r['severity'] == 'high'])
        medium_risks = len([r for r in risks if r['severity'] == 'medium'])
        low_risks = len([r for r in risks if r['severity'] == 'low'])
        
        return {
            'total_risks': total_risks,
            'high_risks': high_risks,
            'medium_risks': medium_risks,
            'low_risks': low_risks,
            'categories': {
                'commercial': len([r for r in risks if r['category'] == 'commercial']),
                'ethical': len([r for r in risks if r['category'] == 'ethical']),
                'legal': len([r for r in risks if r['category'] == 'legal'])
            }
        } 