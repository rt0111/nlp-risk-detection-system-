import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import time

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
    
    # Sidebar
    with st.sidebar:
        st.markdown("## ⚙️ Ayarlar")
        
        # Language selection
        language = st.selectbox(
            "📝 Analiz Dili",
            ["Otomatik Tespit", "Türkçe", "İngilizce"],
            help="Metin analizinde kullanılacak dil"
        )
        
        # Analysis sensitivity
        sensitivity = st.slider(
            "🎯 Tespit Hassasiyeti",
            min_value=1,
            max_value=10,
            value=9,  # Daha hassas default değer
            help="Düşük değer: Sadece açık riskler, Yüksek değer: Tüm potansiyel riskler"
        )
        
        # Risk categories
        st.markdown("### 🏷️ Risk Kategorileri")
        commercial_risk = st.checkbox("💼 Ticari Riskler", value=True)
        ethical_risk = st.checkbox("⚖️ Etik Riskler", value=True)
        legal_risk = st.checkbox("📜 Yasal Riskler", value=True)
        
        # Summary settings
        st.markdown("### 📄 Özet Ayarları")
        enable_summary = st.checkbox("📝 Otomatik Özet Çıkar", value=True)
        
        if enable_summary:
            summary_method = st.selectbox(
                "Özet Metodu",
                ["hybrid", "tfidf", "textrank", "position"],
                format_func=lambda x: {
                    "hybrid": "🔥 Hibrit (Önerilen)",
                    "tfidf": "📊 TF-IDF",
                    "textrank": "🕸️ TextRank", 
                    "position": "📍 Pozisyon Bazlı"
                }[x]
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
        
        # Export options
        st.markdown("### 📤 Çıktı Seçenekleri")
        export_json = st.checkbox("JSON Raporu", value=True)
        export_excel = st.checkbox("Excel Raporu", value=False)
        export_pdf = st.checkbox("PDF Raporu", value=False)
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("## 📤 PDF Dosyası Yükle")
        
        uploaded_file = st.file_uploader(
            "",
            type=['pdf'],
            help="PDF formatındaki onay formlarınızı yükleyin. Sadece 'Satınalma Kararı' bölümü analiz edilecek.",
            label_visibility="collapsed"
        )
        
        if uploaded_file is not None:
            st.session_state.file_uploaded = True
            
            # Show file info
            file_details = {
                "Dosya Adı": uploaded_file.name,
                "Dosya Boyutu": f"{uploaded_file.size / 1024:.2f} KB",
                "Yükleme Zamanı": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            st.success("✅ Dosya başarıyla yüklendi!")
            with st.expander("📋 Dosya Detayları"):
                for key, value in file_details.items():
                    st.write(f"**{key}:** {value}")
            
            # Process PDF button
            if st.button("🚀 Satınalma Kararı Analizini Başlat", type="primary", use_container_width=True):
                process_pdf(uploaded_file, language, sensitivity, {
                    'commercial': commercial_risk,
                    'ethical': ethical_risk,
                    'legal': legal_risk
                }, enable_summary, summary_method, summary_length)
    
    with col2:
        st.markdown("## 📊 Hızlı İstatistikler")
        
        if st.session_state.analysis_results:
            results = st.session_state.analysis_results
            
            # Risk metrics
            total_risks = len(results.get('detected_risks', []))
            high_risks = len([r for r in results.get('detected_risks', []) if r.get('severity') == 'high'])
            
            st.markdown(f"""
            <div class="metric-card">
                <h3>🎯 Toplam Risk</h3>
                <h2 style="color: #667eea;">{total_risks}</h2>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="metric-card risk-high">
                <h3>🚨 Yüksek Risk</h3>
                <h2 style="color: #ff4757;">{high_risks}</h2>
            </div>
            """, unsafe_allow_html=True)
            
            # Risk distribution chart
            if total_risks > 0:
                risk_data = pd.DataFrame({
                    'Kategori': ['Ticari', 'Etik', 'Yasal'],
                    'Sayı': [
                        len([r for r in results.get('detected_risks', []) if r.get('category') == 'commercial']),
                        len([r for r in results.get('detected_risks', []) if r.get('category') == 'ethical']),
                        len([r for r in results.get('detected_risks', []) if r.get('category') == 'legal'])
                    ]
                })
                
                fig = px.pie(risk_data, values='Sayı', names='Kategori', 
                           title="Risk Dağılımı",
                           color_discrete_sequence=['#ff4757', '#ffa502', '#2ed573'])
                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("📈 Analiz sonuçları burada görünecek")
    
    # Results section
    if st.session_state.analysis_results:
        st.markdown("---")
        st.markdown("## 📋 Detaylı Analiz Sonuçları")
        render_detailed_results(st.session_state.analysis_results)

def process_pdf(uploaded_file, language, sensitivity, risk_categories, enable_summary=True, summary_method="hybrid", summary_length=5):
    """Process uploaded PDF and analyze for suspicious content"""
    
    # Progress bar
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        # Step 1: Extract text from PDF - Sadece Satınalma Kararı bölümü
        status_text.text("📄 PDF'den Satınalma Kararı bölümü çıkarılıyor...")
        progress_bar.progress(20)
        
        pdf_processor = PDFProcessor()
        extraction_result = pdf_processor.extract_purchase_decision_section(uploaded_file)
        
        if not extraction_result['section_found']:
            st.error("❌ 'Satınalma Kararı' bölümü bulunamadı!")
            if extraction_result.get('error'):
                st.error(f"Hata: {extraction_result['error']}")
            return
        
        extracted_text = extraction_result['purchase_decision_text']
        st.session_state.pdf_text = extracted_text
        
        # Bölüm bilgilerini göster
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📄 Tam Metin Uzunluğu", f"{extraction_result['full_length']:,} karakter")
        with col2:
            st.metric("🎯 Satınalma Kararı Uzunluğu", f"{extraction_result['section_length']:,} karakter")
        with col3:
            ratio = extraction_result['extraction_ratio'] * 100
            st.metric("📊 Çıkarma Oranı", f"%{ratio:.1f}")
        
        time.sleep(0.5)
        
        # Step 2: Initialize NLP analyzer
        status_text.text("🧠 NLP modeli yükleniyor...")
        progress_bar.progress(40)
        
        nlp_analyzer = NLPAnalyzer(language=language, sensitivity=sensitivity)
        
        time.sleep(0.5)
        
        # Step 3: Analyze text
        status_text.text("🔍 Şüpheli ifadeler tespit ediliyor...")
        progress_bar.progress(70)
        
        analysis_results = nlp_analyzer.analyze_text(extracted_text, risk_categories)
        
        time.sleep(0.5)
        
        # Step 4: Extract summary if enabled
        if enable_summary:
            status_text.text("📄 Özet çıkarılıyor...")
            progress_bar.progress(85)
            
            summarizer = TextSummarizer(language=language if language != "Otomatik Tespit" else "tr")
            summary_results = summarizer.extract_summary(
                extracted_text, 
                max_sentences=summary_length,
                method=summary_method
            )
            
            analysis_results['summary'] = summary_results
            time.sleep(0.5)
        
        # Step 5: Finalize results
        status_text.text("✅ Analiz tamamlandı!")
        progress_bar.progress(100)
        
        st.session_state.analysis_results = analysis_results
        
        time.sleep(0.5)
        status_text.empty()
        progress_bar.empty()
        
        st.success("🎉 Satınalma Kararı analizi başarıyla tamamlandı!")
        st.rerun()
        
    except Exception as e:
        st.error(f"❌ Hata oluştu: {str(e)}")
        status_text.empty()
        progress_bar.empty()

def render_detailed_results(results):
    """Render detailed analysis results"""
    
    detected_risks = results.get('detected_risks', [])
    summary_data = results.get('summary', {})
    
    # Create tabs based on whether summary is available
    if summary_data:
        tab1, tab2, tab3, tab4 = st.tabs(["📄 Özet", "🎯 Risk Detayları", "📊 Görselleştirmeler", "📄 Metin Analizi"])
        
        with tab1:
            st.markdown("### 📋 Doküman Özeti")
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.markdown("#### 📝 Ana Özet")
                st.write(summary_data.get('summary', 'Özet bulunamadı'))
                
                # Anahtar noktalar
                key_points = summary_data.get('key_points', [])
                if key_points:
                    st.markdown("#### 🔑 Anahtar Noktalar")
                    for point in key_points:
                        st.write(f"• {point}")
            
            with col2:
                # Özet istatistikleri
                stats = summary_data.get('statistics', {})
                if stats:
                    st.markdown("#### 📊 Özet İstatistikleri")
                    
                    st.metric(
                        "Orijinal Uzunluk",
                        f"{stats.get('original_length', 0):,} karakter"
                    )
                    
                    st.metric(
                        "Özet Uzunluk",
                        f"{stats.get('summary_length', 0):,} karakter"
                    )
                    
                    compression_ratio = stats.get('compression_ratio', 0)
                    st.metric(
                        "Sıkıştırma Oranı",
                        f"%{compression_ratio*100:.1f}"
                    )
                    
                    st.metric(
                        "Cümle Sayısı",
                        f"{stats.get('sentence_count', 0)} cümle"
                    )
        
        # Risk detayları tab2'de olacak
        risk_tab = tab2
        viz_tab = tab3
        text_tab = tab4
    else:
        tab1, tab2, tab3 = st.tabs(["🎯 Risk Detayları", "📊 Görselleştirmeler", "📄 Metin Analizi"])
        risk_tab = tab1
        viz_tab = tab2
        text_tab = tab3
    
    # Risk kontrolü
    if not detected_risks:
        st.success("🎉 Herhangi bir şüpheli ifade tespit edilmedi!")
        return
    
    with risk_tab:
        for i, risk in enumerate(detected_risks):
            severity_color = {
                'high': '🔴',
                'medium': '🟡', 
                'low': '🟢'
            }
            
            with st.expander(f"{severity_color.get(risk.get('severity', 'low'))} {risk.get('title', 'Risk')} - {risk.get('category', 'Genel').title()}"):
                st.write(f"**Tespit Edilen Metin:** {risk.get('text', '')}")
                st.write(f"**Risk Skoru:** {risk.get('score', 0):.2f}")
                st.write(f"**Açıklama:** {risk.get('description', '')}")
                st.write(f"**Öneriler:** {risk.get('suggestions', '')}")
    
    with viz_tab:
        # Risk severity distribution
        severity_counts = {}
        for risk in detected_risks:
            severity = risk.get('severity', 'low')
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        if severity_counts:
            fig = go.Figure(data=[
                go.Bar(x=list(severity_counts.keys()), 
                      y=list(severity_counts.values()),
                      marker_color=['#2ed573', '#ffa502', '#ff4757'])
            ])
            fig.update_layout(title="Risk Seviyesi Dağılımı")
            st.plotly_chart(fig, use_container_width=True)
    
    with text_tab:
        st.markdown("### 📝 Satınalma Kararı Metni")
        if st.session_state.pdf_text:
            # Metni daha okunabilir hale getir
            display_text = st.session_state.pdf_text
            
            # Çok uzunsa kısalt
            if len(display_text) > 3000:
                display_text = display_text[:3000] + "\n\n... (devamı için aşağıdaki butona tıklayın)"
                
                if st.button("📄 Tam Metni Göster"):
                    display_text = st.session_state.pdf_text
            
            st.text_area("", display_text, height=400)
            
            # İndirme seçeneği
            if st.download_button(
                label="💾 Satınalma Kararı Metnini İndir",
                data=st.session_state.pdf_text,
                file_name="satinalma_karari.txt",
                mime="text/plain"
            ):
                st.success("✅ Metin indirildi!")

if __name__ == "__main__":
    main() 