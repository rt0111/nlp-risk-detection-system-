import json
import pandas as pd
import os
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import streamlit as st

def save_results(results: Dict, file_format: str = "json", filename: Optional[str] = None) -> str:
    """
    Analiz sonuçlarını dosya olarak kaydeder
    
    Args:
        results: Analiz sonuçları
        file_format: Dosya formatı (json, excel, csv)
        filename: Dosya adı (opsiyonel)
    
    Returns:
        str: Kaydedilen dosyanın yolu
    """
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"risk_analysis_{timestamp}"
    
    if file_format.lower() == "json":
        filepath = f"{filename}.json"
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
    
    elif file_format.lower() == "excel":
        filepath = f"{filename}.xlsx"
        
        # Ana sonuçlar
        summary_df = pd.DataFrame([results['summary']])
        
        # Risk detayları
        risks_data = []
        for risk in results.get('detected_risks', []):
            risks_data.append({
                'Başlık': risk.get('title', ''),
                'Kategori': risk.get('category', ''),
                'Seviye': risk.get('severity', ''),
                'Skor': risk.get('score', 0),
                'Tespit Edilen Metin': risk.get('text', ''),
                'Açıklama': risk.get('description', ''),
                'Öneriler': risk.get('suggestions', ''),
                'Tespit Metodu': risk.get('detection_method', '')
            })
        
        risks_df = pd.DataFrame(risks_data)
        
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            summary_df.to_excel(writer, sheet_name='Özet', index=False)
            risks_df.to_excel(writer, sheet_name='Risk Detayları', index=False)
    
    elif file_format.lower() == "csv":
        filepath = f"{filename}.csv"
        
        risks_data = []
        for risk in results.get('detected_risks', []):
            risks_data.append({
                'Başlık': risk.get('title', ''),
                'Kategori': risk.get('category', ''),
                'Seviye': risk.get('severity', ''),
                'Skor': risk.get('score', 0),
                'Tespit Edilen Metin': risk.get('text', ''),
                'Açıklama': risk.get('description', ''),
                'Öneriler': risk.get('suggestions', ''),
                'Tespit Metodu': risk.get('detection_method', '')
            })
        
        df = pd.DataFrame(risks_data)
        df.to_csv(filepath, index=False, encoding='utf-8')
    
    else:
        raise ValueError(f"Desteklenmeyen dosya formatı: {file_format}")
    
    return filepath

def load_config() -> Dict:
    """
    Konfigürasyon dosyasını yükler
    
    Returns:
        dict: Konfigürasyon ayarları
    """
    default_config = {
        "language_models": {
            "turkish": "tr_core_news_lg",
            "english": "en_core_web_lg",
            "multilingual": "xx_ent_wiki_sm"
        },
        "sensitivity_levels": {
            "low": 0.7,
            "medium": 0.5,
            "high": 0.3
        },
        "risk_categories": {
            "commercial": True,
            "ethical": True,
            "legal": True
        },
        "export_formats": ["json", "excel", "csv"],
        "ui_settings": {
            "theme": "modern",
            "sidebar_expanded": True,
            "show_charts": True
        }
    }
    
    config_file = "config.json"
    
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # Default config ile merge et
            merged_config = {**default_config, **config}
            return merged_config
        
        except Exception as e:
            st.warning(f"Konfigürasyon dosyası yüklenemedi: {str(e)}")
            return default_config
    
    return default_config

def save_config(config: Dict) -> bool:
    """
    Konfigürasyon ayarlarını kaydeder
    
    Args:
        config: Kaydedilecek konfigürasyon
    
    Returns:
        bool: Başarı durumu
    """
    try:
        with open("config.json", 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        st.error(f"Konfigürasyon kaydedilemedi: {str(e)}")
        return False

def format_risk_report(results: Dict) -> str:
    """
    Risk analizi sonuçlarını formatlanmış metin raporu olarak döner
    
    Args:
        results: Analiz sonuçları
    
    Returns:
        str: Formatlanmış rapor
    """
    report = []
    
    # Başlık
    report.append("=" * 60)
    report.append("PDF ŞÜPHELİ AÇIKLAMA TESPİT RAPORU")
    report.append("=" * 60)
    report.append("")
    
    # Metadata
    metadata = results.get('metadata', {})
    report.append(f"Analiz Tarihi: {metadata.get('analysis_date', 'Bilinmiyor')}")
    report.append(f"Metin Uzunluğu: {metadata.get('text_length', 0)} karakter")
    report.append(f"Analiz Dili: {metadata.get('language', 'Bilinmiyor')}")
    report.append(f"Hassasiyet: {metadata.get('sensitivity', 'Bilinmiyor')}")
    report.append("")
    
    # Özet
    summary = results.get('summary', {})
    report.append("ÖZET")
    report.append("-" * 20)
    report.append(f"Toplam Risk Sayısı: {summary.get('total_risks', 0)}")
    report.append(f"Yüksek Risk: {summary.get('high_risks', 0)}")
    report.append(f"Orta Risk: {summary.get('medium_risks', 0)}")
    report.append(f"Düşük Risk: {summary.get('low_risks', 0)}")
    report.append("")
    
    # Kategori dağılımı
    categories = summary.get('categories', {})
    report.append("KATEGORİ DAĞILIMI")
    report.append("-" * 20)
    report.append(f"Ticari Riskler: {categories.get('commercial', 0)}")
    report.append(f"Etik Riskler: {categories.get('ethical', 0)}")
    report.append(f"Yasal Riskler: {categories.get('legal', 0)}")
    report.append("")
    
    # Detaylı riskler
    detected_risks = results.get('detected_risks', [])
    if detected_risks:
        report.append("DETAYLI RİSK ANALİZİ")
        report.append("-" * 30)
        
        for i, risk in enumerate(detected_risks, 1):
            report.append(f"\n{i}. RİSK:")
            report.append(f"   Başlık: {risk.get('title', 'Bilinmiyor')}")
            report.append(f"   Kategori: {risk.get('category', 'Bilinmiyor').title()}")
            report.append(f"   Seviye: {risk.get('severity', 'Bilinmiyor').title()}")
            report.append(f"   Skor: {risk.get('score', 0):.2f}")
            report.append(f"   Tespit Metodu: {risk.get('detection_method', 'Bilinmiyor').title()}")
            report.append(f"   Tespit Edilen Metin: {risk.get('text', '')[:200]}...")
            report.append(f"   Açıklama: {risk.get('description', '')}")
            report.append(f"   Öneriler: {risk.get('suggestions', '')}")
            report.append("")
    
    else:
        report.append("✅ Herhangi bir şüpheli ifade tespit edilmedi!")
    
    report.append("=" * 60)
    report.append(f"Rapor Oluşturma Zamanı: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    return "\n".join(report)

def validate_file_upload(uploaded_file) -> Tuple[bool, str]:
    """
    Yüklenen dosyayı validate eder
    
    Args:
        uploaded_file: Streamlit uploaded file object
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if uploaded_file is None:
        return False, "Dosya seçilmedi"
    
    # Dosya boyutu kontrolü (10MB limit)
    if uploaded_file.size > 10 * 1024 * 1024:
        return False, "Dosya boyutu 10MB'ı aşamaz"
    
    # Dosya tipi kontrolü
    if not uploaded_file.name.lower().endswith('.pdf'):
        return False, "Sadece PDF dosyaları desteklenmektedir"
    
    # Dosya içeriği temel kontrolü
    file_bytes = uploaded_file.read()
    uploaded_file.seek(0)  # Reset file pointer
    
    # PDF header kontrolü
    if not file_bytes.startswith(b'%PDF'):
        return False, "Geçersiz PDF dosyası"
    
    return True, ""

def get_sample_data() -> Dict:
    """
    Demo için örnek veri döner
    
    Returns:
        dict: Örnek analiz sonuçları
    """
    return {
        'detected_risks': [
            {
                'title': 'Gizli Anlaşma İfadesi',
                'category': 'commercial',
                'text': 'Bu işlem normal şekilde yapılacak, bildiğiniz gibi',
                'score': 0.75,
                'severity': 'high',
                'description': 'Belirsiz ve şeffaf olmayan ifade tespit edildi',
                'suggestions': 'İşlem detayları açık ve net bir şekilde belirtilmelidir',
                'detection_method': 'pattern'
            },
            {
                'title': 'Kişisel Çıkar İfadesi',
                'category': 'ethical',
                'text': 'Kişisel ricam üzerine bu düzenleme yapılmıştır',
                'score': 0.68,
                'severity': 'medium',
                'description': 'Etik kurallara aykırı olabilecek ifade',
                'suggestions': 'Tüm kararlar objektif kriterlere dayalı olmalıdır',
                'detection_method': 'keyword'
            }
        ],
        'summary': {
            'total_risks': 2,
            'high_risks': 1,
            'medium_risks': 1,
            'low_risks': 0,
            'categories': {
                'commercial': 1,
                'ethical': 1,
                'legal': 0
            }
        },
        'metadata': {
            'analysis_date': datetime.now().isoformat(),
            'text_length': 1500,
            'language': 'Türkçe',
            'sensitivity': 7
        }
    }

def create_download_link(data: str, filename: str, mime_type: str = "text/plain") -> str:
    """
    Veri için indirme linki oluşturur
    
    Args:
        data: İndirilecek veri
        filename: Dosya adı
        mime_type: MIME tipi
    
    Returns:
        str: Download link HTML
    """
    import base64
    
    b64 = base64.b64encode(data.encode()).decode()
    href = f'<a href="data:{mime_type};base64,{b64}" download="{filename}">📥 {filename} İndir</a>'
    return href

def cleanup_temp_files(directory: str = ".") -> int:
    """
    Geçici dosyaları temizler
    
    Args:
        directory: Temizlenecek dizin
    
    Returns:
        int: Silinen dosya sayısı
    """
    import glob
    
    patterns = ["*.tmp", "temp_*", "*_temp.*"]
    deleted_count = 0
    
    for pattern in patterns:
        for file_path in glob.glob(os.path.join(directory, pattern)):
            try:
                os.remove(file_path)
                deleted_count += 1
            except Exception:
                continue
    
    return deleted_count

def log_analysis(results: Dict, user_id: str = "anonymous") -> bool:
    """
    Analiz sonuçlarını loglama için kaydeder
    
    Args:
        results: Analiz sonuçları
        user_id: Kullanıcı ID'si
    
    Returns:
        bool: Başarı durumu
    """
    try:
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'user_id': user_id,
            'total_risks': results['summary']['total_risks'],
            'high_risks': results['summary']['high_risks'],
            'categories': results['summary']['categories'],
            'text_length': results['metadata']['text_length']
        }
        
        log_file = "analysis_log.jsonl"
        
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
        
        return True
    
    except Exception:
        return False 