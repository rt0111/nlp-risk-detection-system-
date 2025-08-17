import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import time
import tempfile
import os

# Import our custom modules
from src.pdf_processor import PDFProcessor
from src.nlp_analyzer import NLPAnalyzer
from src.summarizer import TextSummarizer
from src.ui_components import render_header, render_sidebar, render_results
from src.utils import save_results, load_config

# Page configuration
st.set_page_config(
    page_title="🔍 Şüpheli Açıklama Tespit Sistemi",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for beautiful styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        text-align: center;
        color: white;
    }
    
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border-left: 4px solid #667eea;
        margin: 1rem 0;
    }
    
    .risk-high { border-left-color: #ff4757 !important; }
    .risk-medium { border-left-color: #ffa502 !important; }
    .risk-low { border-left-color: #2ed573 !important; }
    
    .upload-area {
        border: 2px dashed #667eea;
        border-radius: 10px;
        padding: 2rem;
        text-align: center;
        background: #f8f9fa;
        margin: 1rem 0;
    }
    
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #667eea 0%, #764ba2 100%);
    }
    
    .stProgress > div > div > div > div {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    }
</style>
""", unsafe_allow_html=True)

def initialize_session_state():
    """Initialize session state variables"""
    if 'pdf_text' not in st.session_state:
        st.session_state.pdf_text = None
    if 'analysis_results' not in st.session_state:
        st.session_state.analysis_results = None
    if 'file_uploaded' not in st.session_state:
        st.session_state.file_uploaded = False

def main():
    initialize_session_state()
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🔍 PDF Onay Formlarında Şüpheli Açıklama Tespit Sistemi</h1>
        <p style="font-size: 1.2rem; margin-top: 1rem;">
            Ticari, etik ve yasal riskleri otomatik olarak tespit eden AI sistemi
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Ana analiz alanı
    main_analysis_area()

def main_analysis_area():
    """Ana analiz alanı"""
    
    # Sidebar
    with st.sidebar:
        st.markdown("### ⚙️ Analiz Ayarları")
        
        # Analysis type selection
        analysis_type = st.selectbox(
            "🔍 Analiz Türü",
            ["Risk Analizi", "Onay Otoritesi", "Her İkisi"],
            index=2,
            help="Yapılacak analiz türünü seçin"
        )
        
        st.markdown("---")
        
        # Language selection
        language = st.selectbox(
            "🌐 Dil Seçimi",
            ["Türkçe", "İngilizce", "Otomatik Tespit"],
            index=0
        )
        
        # Risk analysis settings (only if risk analysis is selected)
        if analysis_type in ["Risk Analizi", "Her İkisi"]:
            # Risk detection sensitivity
            sensitivity = st.slider(
                "🎯 Risk Tespit Hassasiyeti",
                min_value=0.1,
                max_value=1.0,
                value=0.7,
                step=0.1,
                help="Yüksek değer daha hassas tespit yapar"
            )
            
            st.markdown("---")
            
            # Risk categories
            st.markdown("### 🎯 Risk Kategorileri")
            risk_categories = {
                'commercial': st.checkbox("💼 Ticari Riskler", value=True),
                'ethical': st.checkbox("⚖️ Etik Riskler", value=True),
                'legal': st.checkbox("📋 Yasal Riskler", value=True)
            }
            
            st.markdown("---")
            
            # Summary settings
            st.markdown("### 📄 Özet Ayarları")
            enable_summary = st.checkbox("📝 Özet Çıkar", value=True)
            
            if enable_summary:
                summary_method = st.selectbox(
                    "Özet Yöntemi",
                    ["hybrid", "extractive", "abstractive"],
                    index=0
                )
                
                summary_length = st.slider(
                    "Özet Uzunluğu (cümle)",
                    min_value=3,
                    max_value=10,
                    value=5
                )
            else:
                summary_method = "hybrid"
                summary_length = 5
        else:
            # Default values for approval authority only
            sensitivity = 0.7
            risk_categories = {'commercial': True, 'ethical': True, 'legal': True}
            enable_summary = False
            summary_method = "hybrid"
            summary_length = 5
        
        st.markdown("---")
        
        # Export options
        st.markdown("### 💾 Dışa Aktarma")
        export_format = st.selectbox(
            "📁 Format Seçimi",
            ["JSON", "Excel", "PDF"],
            index=0
        )
    
    # Onay kademeleri tablosu (sadece onay otoritesi analizi seçiliyse göster)
    if analysis_type in ["Onay Otoritesi", "Her İkisi"]:
        with st.expander("📊 Onay Kademeleri Tablosu", expanded=False):
            approval_data = {
                'Tutar Aralığı (USD)': [
                    '$0 - $1,000',
                    '$1,001 - $5,000', 
                    '$5,001 - $75,000',
                    '$75,001 - $150,000',
                    '$150,001 - $400,000',
                    '$400,001 - $600,000',
                    '$600,001+'
                ],
                'Onay Otoritesi': [
                    'Satınalmacı',
                    'Şef / Kategori Yöneticisi',
                    'Müdür / Bölge Müdürü',
                    'Direktör',
                    'Kıdemli Direktör',
                    'Genel Müdür Yardımcısı',
                    'Genel Müdür'
                ]
            }
            
            approval_df = pd.DataFrame(approval_data)
            st.table(approval_df)
    
    # PDF yükleme alanı
    st.markdown("### 📄 PDF Dosyası Yükle")
    
    uploaded_file = st.file_uploader(
        "PDF dosyanızı seçin",
        type=['pdf'],
        help="Analiz edilecek PDF dosyası",
        key="main_pdf_uploader"
    )
    
    if uploaded_file is not None:
        # Dosya bilgileri
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📄 Dosya Adı", uploaded_file.name)
        with col2:
            file_size = len(uploaded_file.getvalue()) / 1024  # KB
            st.metric("📊 Dosya Boyutu", f"{file_size:.1f} KB")
        with col3:
            st.metric("📋 Dosya Tipi", uploaded_file.type)
        
        st.markdown("---")
        
        # Analiz butonu
        if st.button("🔍 Analizi Başlat", type="primary", key="main_analysis_btn"):
            perform_analysis(
                uploaded_file, 
                analysis_type, 
                language, 
                sensitivity, 
                risk_categories, 
                enable_summary, 
                summary_method, 
                summary_length
            )
        
        # Sonuçları göster
        if 'analysis_results' in st.session_state and st.session_state.analysis_results:
            st.markdown("---")
            st.markdown("### 📋 Analiz Sonuçları")
            render_combined_results(st.session_state.analysis_results, analysis_type)
    else:
        st.info("📤 Lütfen analiz edilecek PDF dosyasını yükleyin")

def risk_analysis_tab():
    """Risk analizi sekmesi - artık kullanılmıyor"""
    pass

def perform_analysis(uploaded_file, analysis_type, language, sensitivity, risk_categories, enable_summary, summary_method, summary_length):
    """Seçilen analiz türüne göre PDF analizi yapar"""
    
    results = {}
    
    # Risk analizi
    if analysis_type in ["Risk Analizi", "Her İkisi"]:
        with st.spinner("🔍 Risk analizi yapılıyor..."):
            risk_results = process_pdf_for_risks(
                uploaded_file, language, sensitivity, risk_categories, 
                enable_summary, summary_method, summary_length
            )
            results['risk_analysis'] = risk_results
    
    # Onay otoritesi analizi
    if analysis_type in ["Onay Otoritesi", "Her İkisi"]:
        with st.spinner("📊 Onay otoritesi analizi yapılıyor..."):
            approval_results = analyze_approval_authority_for_pdf(uploaded_file)
            results['approval_analysis'] = approval_results
    
    # Sonuçları session state'e kaydet
    st.session_state.analysis_results = results
    st.success("✅ Analiz tamamlandı!")

def process_pdf_for_risks(uploaded_file, language, sensitivity, risk_categories, enable_summary=True, summary_method="hybrid", summary_length=5):
    """PDF dosyasını risk analizi için işler"""
    
    try:
        # PDF işleme
        pdf_processor = PDFProcessor()
        
        # Geçici dosya oluştur
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            tmp_file_path = tmp_file.name
        
        try:
            # Satınalma kararı bölümünü çıkar
            purchase_decision_text = pdf_processor.extract_purchase_decision_section(tmp_file_path)
            
            if not purchase_decision_text or len(purchase_decision_text.strip()) < 50:
                st.error("❌ PDF'de 'Satınalma Kararı' bölümü bulunamadı veya çok kısa.")
                return None
            
            # NLP analizi
            nlp_analyzer = NLPAnalyzer()
            
            # Şüpheli içerik tespiti
            detected_risks = nlp_analyzer.detect_suspicious_content(
                purchase_decision_text,
                sensitivity_threshold=sensitivity,
                categories=risk_categories
            )
            
            # Özet oluştur (isteğe bağlı)
            summary_data = None
            if enable_summary:
                summarizer = TextSummarizer()
                summary_data = summarizer.summarize_text(
                    purchase_decision_text,
                    method=summary_method,
                    max_sentences=summary_length
                )
            
            return {
                'detected_risks': detected_risks,
                'summary': summary_data,
                'original_text': purchase_decision_text,
                'file_name': uploaded_file.name,
                'analysis_timestamp': datetime.now().isoformat()
            }
            
        finally:
            # Geçici dosyayı temizle
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)
                
    except Exception as e:
        st.error(f"❌ PDF işleme hatası: {str(e)}")
        return None

def analyze_approval_authority_for_pdf(uploaded_file):
    """PDF dosyasını onay otoritesi analizi için işler"""
    
    try:
        # PDF işleme
        pdf_processor = PDFProcessor()
        
        # Geçici dosya oluştur
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            tmp_file_path = tmp_file.name
        
        try:
            # Toplam alım değerini çıkar
            total_value = pdf_processor.extract_total_purchase_value(tmp_file_path)
            
            if total_value is None:
                st.warning("⚠️ PDF'de toplam alım değeri bulunamadı.")
                return None
            
            # Onay raporunu oluştur
            approval_report = pdf_processor.generate_approval_report(tmp_file_path)
            
            return {
                'total_purchase_value': total_value,
                'approval_authority': approval_report['approval_authority'],
                'approval_report': approval_report,
                'file_name': uploaded_file.name,
                'analysis_timestamp': datetime.now().isoformat()
            }
            
        finally:
            # Geçici dosyayı temizle
            if os.path.exists(tmp_file_path):
                os.unlink(tmp_file_path)
                
    except Exception as e:
        st.error(f"❌ Onay otoritesi analizi hatası: {str(e)}")
        return None

def render_combined_results(results, analysis_type):
    """Birleşik analiz sonuçlarını gösterir"""
    
    # Sekme oluştur
    tabs = []
    if analysis_type in ["Risk Analizi", "Her İkisi"] and 'risk_analysis' in results and results['risk_analysis']:
        tabs.append("🎯 Risk Analizi")
    if analysis_type in ["Onay Otoritesi", "Her İkisi"] and 'approval_analysis' in results and results['approval_analysis']:
        tabs.append("📊 Onay Otoritesi")
    
    if not tabs:
        st.warning("⚠️ Gösterilecek analiz sonucu bulunamadı.")
        return
    
    tab_objects = st.tabs(tabs)
    
    # Risk analizi sekmesi
    if "🎯 Risk Analizi" in tabs:
        tab_index = tabs.index("🎯 Risk Analizi")
        with tab_objects[tab_index]:
            risk_results = results['risk_analysis']
            render_risk_analysis_results(risk_results)
    
    # Onay otoritesi sekmesi
    if "📊 Onay Otoritesi" in tabs:
        tab_index = tabs.index("📊 Onay Otoritesi")
        with tab_objects[tab_index]:
            approval_results = results['approval_analysis']
            render_approval_analysis_results(approval_results)

def render_risk_analysis_results(results):
    """Risk analizi sonuçlarını gösterir"""
    
    if not results:
        st.error("❌ Risk analizi sonuçları bulunamadı.")
        return
    
    # Özet istatistikler
    detected_risks = results.get('detected_risks', [])
    total_risks = len(detected_risks)
    high_risks = len([r for r in detected_risks if r.get('severity') == 'high'])
    medium_risks = len([r for r in detected_risks if r.get('severity') == 'medium'])
    low_risks = len([r for r in detected_risks if r.get('severity') == 'low'])
    
    # Metrikler
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("🎯 Toplam Risk", total_risks)
    with col2:
        st.metric("🚨 Yüksek Risk", high_risks)
    with col3:
        st.metric("⚠️ Orta Risk", medium_risks)
    with col4:
        st.metric("ℹ️ Düşük Risk", low_risks)
    
    st.markdown("---")
    
    # Detaylı sonuçlar için sekmeler
    if results.get('summary'):
        risk_tabs = st.tabs(["📄 Özet", "🎯 Risk Detayları", "📊 Görselleştirme", "📝 Metin Analizi"])
    else:
        risk_tabs = st.tabs(["🎯 Risk Detayları", "📊 Görselleştirme", "📝 Metin Analizi"])
    
    tab_index = 0
    
    # Özet sekmesi
    if results.get('summary'):
        with risk_tabs[tab_index]:
            summary_data = results['summary']
            st.markdown("### 📄 Doküman Özeti")
            
            if summary_data.get('main_summary'):
                st.markdown("#### 🎯 Ana Özet")
                st.write(summary_data['main_summary'])
            
            if summary_data.get('key_points'):
                st.markdown("#### 🔑 Anahtar Noktalar")
                for i, point in enumerate(summary_data['key_points'], 1):
                    st.write(f"{i}. {point}")
            
            # Özet istatistikleri
            if summary_data.get('statistics'):
                stats = summary_data['statistics']
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("📝 Orijinal Uzunluk", f"{stats.get('original_length', 0)} karakter")
                with col2:
                    st.metric("📄 Özet Uzunluk", f"{stats.get('summary_length', 0)} karakter")
                with col3:
                    st.metric("📊 Sıkıştırma Oranı", f"{stats.get('compression_ratio', 0):.1%}")
                with col4:
                    st.metric("📝 Cümle Sayısı", stats.get('sentence_count', 0))
        
        tab_index += 1
    
    # Risk detayları sekmesi
    with risk_tabs[tab_index]:
        st.markdown("### 🎯 Tespit Edilen Riskler")
        
        if detected_risks:
            for i, risk in enumerate(detected_risks, 1):
                severity = risk.get('severity', 'unknown')
                severity_emoji = {'high': '🚨', 'medium': '⚠️', 'low': 'ℹ️'}.get(severity, '❓')
                
                with st.expander(f"{severity_emoji} Risk {i} - {severity.title()} Seviye"):
                    st.markdown(f"**📝 Tespit Edilen Metin:** {risk.get('detected_text', 'N/A')}")
                    st.markdown(f"**📊 Risk Skoru:** {risk.get('risk_score', 0):.2f}")
                    st.markdown(f"**📋 Açıklama:** {risk.get('description', 'Açıklama mevcut değil')}")
                    
                    if risk.get('suggestions'):
                        st.markdown("**💡 Öneriler:**")
                        for suggestion in risk['suggestions']:
                            st.write(f"• {suggestion}")
        else:
            st.success("✅ Herhangi bir risk tespit edilmedi!")
    
    tab_index += 1
    
    # Görselleştirme sekmesi
    with risk_tabs[tab_index]:
        st.markdown("### 📊 Risk Dağılımı")
        
        if detected_risks:
            # Severity dağılımı
            severity_counts = {'Yüksek': high_risks, 'Orta': medium_risks, 'Düşük': low_risks}
            severity_df = pd.DataFrame(list(severity_counts.items()), columns=['Seviye', 'Sayı'])
            
            fig = px.bar(severity_df, x='Seviye', y='Sayı', 
                        title="Risk Seviyesi Dağılımı",
                        color='Seviye',
                        color_discrete_map={'Yüksek': '#ff4757', 'Orta': '#ffa502', 'Düşük': '#2ed573'})
            st.plotly_chart(fig, use_container_width=True)
            
            # Kategori dağılımı
            category_counts = {}
            for risk in detected_risks:
                category = risk.get('category', 'unknown')
                category_counts[category] = category_counts.get(category, 0) + 1
            
            if category_counts:
                category_df = pd.DataFrame(list(category_counts.items()), columns=['Kategori', 'Sayı'])
                fig2 = px.pie(category_df, values='Sayı', names='Kategori', 
                             title="Risk Kategorisi Dağılımı")
                st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("📊 Görselleştirilecek risk verisi bulunmuyor.")
    
    tab_index += 1
    
    # Metin analizi sekmesi
    with risk_tabs[tab_index]:
        st.markdown("### 📝 Satınalma Kararı Metni")
        
        original_text = results.get('original_text', '')
        if original_text:
            # Metin uzunluğu kontrolü
            if len(original_text) > 2000:
                st.text_area("📄 Metin İçeriği (İlk 2000 karakter)", 
                           original_text[:2000] + "...", height=300)
                
                if st.button("📖 Tam Metni Göster"):
                    st.text_area("📄 Tam Metin İçeriği", original_text, height=500)
            else:
                st.text_area("📄 Metin İçeriği", original_text, height=300)
            
            # İndirme butonu
            st.download_button(
                label="💾 Metni İndir",
                data=original_text,
                file_name=f"satinalma_karari_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain"
            )
        else:
            st.warning("⚠️ Metin içeriği bulunamadı.")

def render_approval_analysis_results(results):
    """Onay otoritesi analizi sonuçlarını gösterir"""
    
    if not results:
        st.error("❌ Onay otoritesi analizi sonuçları bulunamadı.")
        return
    
    # Ana bilgiler
    total_value = results.get('total_purchase_value', 0)
    approval_authority = results.get('approval_authority', 'Belirlenemedi')
    
    # Metrikler
    col1, col2 = st.columns(2)
    with col1:
        st.metric("💰 Toplam Alım Değeri", f"${total_value:,.2f}" if total_value else "Bulunamadı")
    with col2:
        st.metric("👤 Onay Otoritesi", approval_authority)
    
    st.markdown("---")
    
    # Detaylı sonuçlar
    approval_tabs = st.tabs(["📊 Rapor", "📋 Çıkarılan Bilgiler", "📈 Görselleştirme"])
    
    # Rapor sekmesi
    with approval_tabs[0]:
        st.markdown("### 📊 Onay Otoritesi Raporu")
        
        report = results.get('approval_report', {})
        if report:
            st.markdown(f"**📄 Dosya:** {results.get('file_name', 'Bilinmiyor')}")
            st.markdown(f"**📅 Analiz Tarihi:** {results.get('analysis_timestamp', 'Bilinmiyor')}")
            st.markdown(f"**💰 Toplam Değer:** ${total_value:,.2f}" if total_value else "**💰 Toplam Değer:** Bulunamadı")
            st.markdown(f"**👤 Gerekli Onay Otoritesi:** {approval_authority}")
            
            if report.get('extracted_info'):
                st.markdown("**📋 Çıkarılan Bilgiler:**")
                for key, value in report['extracted_info'].items():
                    st.write(f"• **{key}:** {value}")
        else:
            st.warning("⚠️ Detaylı rapor bilgisi bulunamadı.")
    
    # Çıkarılan bilgiler sekmesi
    with approval_tabs[1]:
        st.markdown("### 📋 PDF'den Çıkarılan Bilgiler")
        
        report = results.get('approval_report', {})
        extracted_info = report.get('extracted_info', {})
        
        if extracted_info:
            for key, value in extracted_info.items():
                st.text_input(f"📝 {key}", value=str(value), disabled=True)
        else:
            st.info("📋 Çıkarılan bilgi bulunamadı.")
    
    # Görselleştirme sekmesi
    with approval_tabs[2]:
        st.markdown("### 📈 Onay Kademeleri Görselleştirmesi")
        
        # Onay kademeleri verisi
        approval_tiers = [
            {'Kademe': 'Satınalmacı', 'Min': 0, 'Max': 1000, 'Renk': '#2ed573'},
            {'Kademe': 'Şef / Kategori Yöneticisi', 'Min': 1001, 'Max': 5000, 'Renk': '#26de81'},
            {'Kademe': 'Müdür / Bölge Müdürü', 'Min': 5001, 'Max': 75000, 'Renk': '#ffa502'},
            {'Kademe': 'Direktör', 'Min': 75001, 'Max': 150000, 'Renk': '#ff6348'},
            {'Kademe': 'Kıdemli Direktör', 'Min': 150001, 'Max': 400000, 'Renk': '#ff4757'},
            {'Kademe': 'Genel Müdür Yardımcısı', 'Min': 400001, 'Max': 600000, 'Renk': '#c44569'},
            {'Kademe': 'Genel Müdür', 'Min': 600001, 'Max': 1000000, 'Renk': '#8b2635'}
        ]
        
        # Mevcut değerin hangi kademede olduğunu göster
        fig = go.Figure()
        
        for tier in approval_tiers:
            color = '#ff4757' if tier['Kademe'] == approval_authority else '#e1e8ed'
            fig.add_trace(go.Bar(
                x=[tier['Kademe']],
                y=[tier['Max']],
                name=tier['Kademe'],
                marker_color=color,
                text=f"${tier['Min']:,} - ${tier['Max']:,}",
                textposition='auto'
            ))
        
        # Mevcut değeri göster
        if total_value:
            fig.add_hline(y=total_value, line_dash="dash", line_color="red",
                         annotation_text=f"Mevcut Değer: ${total_value:,.2f}")
        
        fig.update_layout(
            title="Onay Kademeleri ve Mevcut Değer",
            xaxis_title="Onay Otoritesi",
            yaxis_title="Tutar (USD)",
            showlegend=False,
            height=500
        )
        
        st.plotly_chart(fig, use_container_width=True)

# Eski process_pdf fonksiyonu kaldırıldı - yeni birleşik analiz sistemi kullanılıyor

# Eski render_detailed_results fonksiyonu kaldırıldı - yeni birleşik sonuç gösterimi kullanılıyor

# Eski approval_authority_tab fonksiyonu kaldırıldı - yeni birleşik analiz sistemi kullanılıyor

# Eski analyze_approval_authority fonksiyonu kaldırıldı - yeni birleşik analiz sistemi kullanılıyor

# Eski render_approval_results fonksiyonu kaldırıldı - yeni birleşik sonuç gösterimi kullanılıyor

if __name__ == "__main__":
    main()