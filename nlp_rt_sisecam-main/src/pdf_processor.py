import pdfplumber
import io
import re
import unicodedata
from typing import Optional, Dict, List
from datetime import datetime
import streamlit as st

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    st.warning("PyMuPDF not available. Only pdfplumber will be used for PDF processing.")

class PDFProcessor:
    """
    PDF dosyalarından metin çıkarma ve işleme sınıfı
    """
    
    def __init__(self):
        self.supported_formats = ['.pdf']
    
    def extract_text(self, uploaded_file) -> str:
        """
        Yüklenen PDF dosyasından metin çıkarır
        
        Args:
            uploaded_file: Streamlit uploaded file object
            
        Returns:
            str: Çıkarılan metin
        """
        try:
            # Dosyayı bytes olarak oku
            file_bytes = uploaded_file.read()
            
            # pdfplumber ile metin çıkarma (birinci tercih)
            text = self._extract_with_pdfplumber(file_bytes)
            
            # Eğer pdfplumber başarısız olursa PyMuPDF dene
            if (not text or len(text.strip()) < 50) and PYMUPDF_AVAILABLE:
                text = self._extract_with_pymupdf(file_bytes)
            
            # Metni temizle
            cleaned_text = self._clean_text(text)
            
            return cleaned_text
            
        except Exception as e:
            st.error(f"PDF işleme hatası: {str(e)}")
            return ""
    
    def extract_total_purchase_value(self, uploaded_file) -> Dict:
        """
        PDF'den "Toplam Alım Değeri" bilgisini çıkarır ve onay otoritesini belirler
        
        Args:
            uploaded_file: Streamlit uploaded file object
            
        Returns:
            dict: Toplam alım değeri, onay otoritesi ve diğer bilgiler
        """
        try:
            file_bytes = uploaded_file.read()
            full_text = self._extract_with_pdfplumber(file_bytes)
            
            if not full_text and PYMUPDF_AVAILABLE:
                full_text = self._extract_with_pymupdf(file_bytes)
            
            if not full_text:
                return {
                    'success': False,
                    'error': 'PDF metni çıkarılamadı',
                    'total_value': None,
                    'currency': None,
                    'approval_authority': None
                }
            
            # Genel Bilgiler bölümünü bul
            general_info_text = self._extract_general_info_section(full_text)
            
            if not general_info_text:
                return {
                    'success': False,
                    'error': 'Genel Bilgiler bölümü bulunamadı',
                    'total_value': None,
                    'currency': None,
                    'approval_authority': None
                }
            
            # Toplam Alım Değerini çıkar
            value_info = self._extract_purchase_value(general_info_text)
            
            if not value_info['found']:
                return {
                    'success': False,
                    'error': 'Toplam Alım Değeri bulunamadı',
                    'total_value': None,
                    'currency': None,
                    'approval_authority': None
                }
            
            # Onay otoritesini belirle
            approval_authority = self._determine_approval_authority(value_info['value_usd'])
            
            return {
                'success': True,
                'total_value': value_info['value_usd'],
                'currency': 'USD',
                'original_text': value_info['original_text'],
                'approval_authority': approval_authority,
                'general_info_section': general_info_text
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Hata: {str(e)}',
                'total_value': None,
                'currency': None,
                'approval_authority': None
            }
    
    def _extract_general_info_section(self, text: str) -> str:
        """
        Metinden "Genel Bilgiler" bölümünü çıkarır
        
        Args:
            text: Tam PDF metni
            
        Returns:
            str: Genel Bilgiler bölümü metni
        """
        # Unicode normalize
        text = unicodedata.normalize('NFC', text)
        
        # Genel Bilgiler için olası başlık pattern'leri
        general_info_headers = [
            r'Genel\s+Bilgiler',
            r'GENEL\s+BİLGİLER',
            r'Genel\s+Bilgiler\s*:',
            r'GENEL\s+BİLGİLER\s*:',
            r'Genel\s+Bilgiler\s*[-–—]',
            r'GENEL\s+BİLGİLER\s*[-–—]',
            r'\d+\.\s*Genel\s+Bilgiler',
            r'\d+\.\s*GENEL\s+BİLGİLER'
        ]
        
        # Genel Bilgiler başlığını bul
        start_pos = -1
        for pattern in general_info_headers:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                start_pos = match.start()
                break
        
        if start_pos == -1:
            return ""
        
        # Bir sonraki ana başlığı bul (bölümün bittiği yer)
        next_section_patterns = [
            r'\n\s*\d+\.\s*[A-ZÇĞIİÖŞÜ][a-zçğıiöşü]+',  # Numaralı başlık
            r'\n\s*[A-ZÇĞIİÖŞÜ][A-ZÇĞIİÖŞÜ\s]{10,}',  # Büyük harfli başlık
            r'\n\s*Satınalma\s+Kararı',  # Satınalma Kararı başlığı
            r'\n\s*SATINALMA\s+KARARI'
        ]
        
        end_pos = len(text)
        text_after_start = text[start_pos:]
        
        for pattern in next_section_patterns:
            match = re.search(pattern, text_after_start[100:])  # İlk 100 karakteri atla
            if match:
                end_pos = start_pos + 100 + match.start()
                break
        
        return text[start_pos:end_pos]
    
    def _extract_purchase_value(self, text: str) -> Dict:
        """
        Metinden Toplam Alım Değerini çıkarır
        
        Args:
            text: Genel Bilgiler bölümü metni
            
        Returns:
            dict: Değer bilgileri
        """
        # Toplam Alım Değeri için pattern'ler
        value_patterns = [
            r'Toplam\s+Alım\s+Değeri\s*:?\s*([\d.,]+)\s*(USD|\$)',
            r'TOPLAM\s+ALIM\s+DEĞERİ\s*:?\s*([\d.,]+)\s*(USD|\$)',
            r'Toplam\s+Alım\s+Değeri\s*:?\s*\$?\s*([\d.,]+)',
            r'TOPLAM\s+ALIM\s+DEĞERİ\s*:?\s*\$?\s*([\d.,]+)',
            r'Total\s+Purchase\s+Value\s*:?\s*([\d.,]+)\s*(USD|\$)',
            r'Total\s+Purchase\s+Value\s*:?\s*\$?\s*([\d.,]+)'
        ]
        
        for pattern in value_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value_str = match.group(1)
                # Sayıyı temizle ve float'a çevir
                value_clean = re.sub(r'[^\d.]', '', value_str.replace(',', ''))
                try:
                    value_usd = float(value_clean)
                    return {
                        'found': True,
                        'value_usd': value_usd,
                        'original_text': match.group(0)
                    }
                except ValueError:
                    continue
        
        return {
            'found': False,
            'value_usd': None,
            'original_text': None
        }
    
    def _determine_approval_authority(self, value_usd: float) -> str:
        """
        USD değerine göre onay otoritesini belirler
        
        Args:
            value_usd: USD cinsinden toplam alım değeri
            
        Returns:
            str: Onay otoritesi
        """
        if value_usd <= 1000:
            return "Satınalmacı"
        elif value_usd <= 5000:
            return "Şef / Kategori Yöneticisi"
        elif value_usd <= 75000:
            return "Müdür / Bölge Müdürü"
        elif value_usd <= 150000:
            return "Direktör"
        elif value_usd <= 400000:
            return "Kıdemli Direktör"
        elif value_usd <= 600000:
            return "Genel Müdür Yardımcısı"
        else:
            return "Genel Müdür"
    
    def generate_approval_report(self, uploaded_file) -> Dict:
        """
        PDF analizi yaparak onay raporu oluşturur
        
        Args:
            uploaded_file: Streamlit uploaded file object
            
        Returns:
            dict: Onay raporu
        """
        # Toplam alım değerini çıkar
        value_result = self.extract_total_purchase_value(uploaded_file)
        
        if not value_result['success']:
            return {
                'success': False,
                'error': value_result['error'],
                'report': None
            }
        
        # Rapor formatını oluştur
        report = f"""
**ONAY OTORİTESİ BELİRLEME RAPORU**

Dosya Adı: {uploaded_file.name}
Analiz Tarihi: {datetime.now().strftime('%d.%m.%Y %H:%M')}

**ÇIKARILAN BİLGİLER:**
Toplam Alım Değeri: ${value_result['total_value']:,.2f} USD
Bulunan Metin: "{value_result['original_text']}"

**ONAY OTORİTESİ:**
{value_result['approval_authority']}

**ONAY KADEMELER TABLOSU:**
 • $0 - $1,000: Satınalmacı
 • $1,001 - $5,000: Şef / Kategori Yöneticisi
 • $5,001 - $75,000: Müdür / Bölge Müdürü
 • $75,001 - $150,000: Direktör
 • $150,001 - $400,000: Kıdemli Direktör
 • $400,001 - $600,000: Genel Müdür Yardımcısı
 • $600,001+: Genel Müdür

**SONUÇ:**
Belirtilen ${value_result['total_value']:,.2f} USD tutarındaki satınalma için 
{value_result['approval_authority']} onayı gerekmektedir.
"""
        
        return {
            'success': True,
            'report': report,
            'total_value': value_result['total_value'],
            'approval_authority': value_result['approval_authority']
        }
    
    def _extract_with_pdfplumber(self, file_bytes: bytes) -> str:
        """pdfplumber kullanarak metin çıkarma"""
        try:
            text = ""
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n\n"
            return text
        except Exception:
            return ""
    
    def _extract_with_pymupdf(self, file_bytes: bytes) -> str:
        """PyMuPDF kullanarak metin çıkarma"""
        if not PYMUPDF_AVAILABLE:
            return ""
            
        try:
            text = ""
            pdf_document = fitz.open(stream=file_bytes, filetype="pdf")
            
            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                page_text = page.get_text()
                text += page_text + "\n\n"
            
            pdf_document.close()
            return text
        except Exception:
            return ""
    
    def _clean_text(self, text: str) -> str:
        """
        Çıkarılan metni temizler ve normalize eder
        
        Args:
            text: Ham metin
            
        Returns:
            str: Temizlenmiş metin
        """
        if not text:
            return ""
        
        # Unicode normalizasyonu - Türkçe karakterleri düzgün işle
        text = unicodedata.normalize('NFC', text)
        
        # Fazla boşlukları temizle
        text = re.sub(r'\s+', ' ', text)
        
        # Satır sonlarını normalize et
        text = re.sub(r'\n+', '\n', text)
        
        # Özel karakterleri temizle - Tüm Latin karakterleri koru
        # Unicode aralıkları: Basic Latin, Latin-1 Supplement, Latin Extended-A/B
        text = re.sub(r'[^\u0000-\u007F\u00C0-\u00FF\u0100-\u017F\u0180-\u024F\s\.,;:!?()-]', '', text)
        
        # Başında ve sonunda boşlukları temizle
        text = text.strip()
        
        return text
    
    def extract_metadata(self, uploaded_file) -> Dict:
        """
        PDF metadata bilgilerini çıkarır
        
        Args:
            uploaded_file: Streamlit uploaded file object
            
        Returns:
            dict: Metadata bilgileri
        """
        if not PYMUPDF_AVAILABLE:
            return {'error': 'PyMuPDF not available for metadata extraction'}
            
        try:
            file_bytes = uploaded_file.read()
            pdf_document = fitz.open(stream=file_bytes, filetype="pdf")
            
            metadata = {
                'page_count': pdf_document.page_count,
                'title': pdf_document.metadata.get('title', ''),
                'author': pdf_document.metadata.get('author', ''),
                'subject': pdf_document.metadata.get('subject', ''),
                'creator': pdf_document.metadata.get('creator', ''),
                'producer': pdf_document.metadata.get('producer', ''),
                'creation_date': pdf_document.metadata.get('creationDate', ''),
                'modification_date': pdf_document.metadata.get('modDate', ''),
                'file_size': len(file_bytes)
            }
            
            pdf_document.close()
            return metadata
            
        except Exception as e:
            st.warning(f"Metadata çıkarma hatası: {str(e)}")
            return {}
    
    def extract_by_sections(self, uploaded_file) -> Dict[str, str]:
        """
        PDF'i bölümlere ayırarak metin çıkarır
        
        Args:
            uploaded_file: Streamlit uploaded file object
            
        Returns:
            dict: Bölüm adları ve metinleri
        """
        try:
            file_bytes = uploaded_file.read()
            sections = {}
            
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                for i, page in enumerate(pdf.pages):
                    page_text = page.extract_text()
                    if page_text:
                        sections[f"Sayfa_{i+1}"] = self._clean_text(page_text)
            
            return sections
            
        except Exception as e:
            st.error(f"Bölümlü çıkarma hatası: {str(e)}")
            return {}
    
    def validate_pdf(self, uploaded_file) -> bool:
        """
        PDF dosyasının geçerli olup olmadığını kontrol eder
        
        Args:
            uploaded_file: Streamlit uploaded file object
            
        Returns:
            bool: Dosya geçerli mi?
        """
        if not PYMUPDF_AVAILABLE:
            # PyMuPDF yoksa sadece dosya uzantısını kontrol et
            return uploaded_file.name.lower().endswith('.pdf')
            
        try:
            file_bytes = uploaded_file.read()
            pdf_document = fitz.open(stream=file_bytes, filetype="pdf")
            
            # Temel validasyonlar
            is_valid = (
                pdf_document.page_count > 0 and
                not pdf_document.is_encrypted and
                not pdf_document.is_closed
            )
            
            pdf_document.close()
            return is_valid
            
        except Exception:
            return False 

    def extract_purchase_decision_section(self, uploaded_file) -> Dict[str, str]:
        """
        PDF'den sadece "Satınalma Kararı" bölümünü çıkarır
        
        Args:
            uploaded_file: Streamlit uploaded file object
            
        Returns:
            dict: Satınalma kararı metni ve metadata
        """
        try:
            file_bytes = uploaded_file.read()
            full_text = self._extract_with_pdfplumber(file_bytes)
            
            if not full_text and PYMUPDF_AVAILABLE:
                full_text = self._extract_with_pymupdf(file_bytes)
            
            if not full_text:
                return {
                    'purchase_decision_text': '',
                    'full_text': '',
                    'section_found': False,
                    'error': 'PDF metni çıkarılamadı'
                }
            
            # Satınalma kararı bölümünü bul
            purchase_decision_text = self._extract_purchase_decision_text(full_text)
            
            return {
                'purchase_decision_text': purchase_decision_text,
                'full_text': full_text,
                'section_found': bool(purchase_decision_text.strip()),
                'section_length': len(purchase_decision_text),
                'full_length': len(full_text),
                'extraction_ratio': len(purchase_decision_text) / len(full_text) if len(full_text) > 0 else 0
            }
            
        except Exception as e:
            st.error(f"Satınalma kararı çıkarma hatası: {str(e)}")
            return {
                'purchase_decision_text': '',
                'full_text': '',
                'section_found': False,
                'error': str(e)
            }
    
    def _extract_purchase_decision_text(self, text: str) -> str:
        """
        Metinden "Satınalma Kararı" bölümünü çıkarır (son başlık olduğu için sonuna kadar)
        
        Args:
            text: Tam PDF metni
            
        Returns:
            str: Sadece satınalma kararı metni
        """
        # Unicode normalize
        text = unicodedata.normalize('NFC', text)
        
        # Satınalma kararı için olası başlık pattern'leri
        purchase_headers = [
            r'Satınalma\s+Kararı',
            r'Satın\s+Alım\s+Kararı', 
            r'Satınalma\s+Kararı\s*:',
            r'Satın\s+Alım\s+Kararı\s*:',
            r'Satınalma\s+Kararı\s*[-–—]',
            r'Satın\s+Alım\s+Kararı\s*[-–—]',
            r'SATINALMA\s+KARARI',
            r'SATIN\s+ALIM\s+KARARI',
            r'Satınalma\s+Kararı\s*\d+',
            r'Satın\s+Alım\s+Kararı\s*\d+',
            # Alternatif yazımlar
            r'Satınalma\s+Kararı\s*\([^)]*\)',
            r'Satın\s+Alım\s+Kararı\s*\([^)]*\)',
            r'Satınalma\s+Kararı\s*\[[^\]]*\]',
            r'Satın\s+Alım\s+Kararı\s*\[[^\]]*\]'
        ]
        
        # Satınalma kararı başlığını bul
        start_pos = -1
        found_header = ""
        
        for pattern in purchase_headers:
            match = re.search(pattern, text, re.IGNORECASE)
            if match and (start_pos == -1 or match.start() > start_pos):
                start_pos = match.start()
                found_header = match.group()
        
        if start_pos == -1:
            # Başlık bulunamadı, tüm metni döndür
            st.warning("⚠️ 'Satınalma Kararı' başlığı bulunamadı. Tüm metin işlenecek.")
            return self._clean_text(text)
        
        # Başlıktan sonraki tüm metni al (son başlık olduğu için)
        purchase_text = text[start_pos:]
        
        # Başlığı kaldır (sadece içeriği al)
        # Başlık satırını bul ve kaldır
        lines = purchase_text.split('\n')
        if lines:
            # İlk satır başlık ise kaldır
            first_line = lines[0].strip()
            if re.search(r'Satınalma\s+Kararı|Satın\s+Alım\s+Kararı', first_line, re.IGNORECASE):
                lines = lines[1:]
        
        # Kalan satırları birleştir
        content_text = '\n'.join(lines)
        
        # Temizle ve döndür
        cleaned_content = self._clean_text(content_text)
        
        if cleaned_content.strip():
            st.success(f"✅ 'Satınalma Kararı' bölümü bulundu: {found_header}")
            return cleaned_content
        else:
            st.warning("⚠️ 'Satınalma Kararı' bölümü bulundu ancak içerik boş.")
            return ""