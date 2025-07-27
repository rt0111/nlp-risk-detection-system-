import pdfplumber
import io
import re
import unicodedata
from typing import Optional, Dict, List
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