import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from typing import Dict, List, Any

def render_header():
    """Ana sayfa başlığını render eder"""
    st.markdown("""
    <div style="text-align: center; padding: 2rem; background: linear-gradient(90deg, #667eea 0%, #764ba2 100%); 
                border-radius: 10px; margin-bottom: 2rem; color: white;">
        <h1>🔍 PDF Onay Formlarında Şüpheli Açıklama Tespit Sistemi</h1>
        <p style="font-size: 1.2rem; margin-top: 1rem;">
            Ticari, etik ve yasal riskleri otomatik olarak tespit eden AI sistemi
        </p>
    </div>
    """, unsafe_allow_html=True)

def render_sidebar():
    """Sidebar bileşenlerini render eder"""
    with st.sidebar:
        st.markdown("## ⚙️ Ayarlar")
        
        # Dil seçimi
        language = st.selectbox(
            "📝 Analiz Dili",
            ["Otomatik Tespit", "Türkçe", "İngilizce"],
            help="Metin analizinde kullanılacak dil"
        )
        
        # Hassasiyet
        sensitivity = st.slider(
            "🎯 Tespit Hassasiyeti",
            min_value=1,
            max_value=10,
            value=7,
            help="Düşük değer: Sadece açık riskler, Yüksek değer: Tüm potansiyel riskler"
        )
        
        return language, sensitivity

def render_results(results: Dict):
    """Analiz sonuçlarını render eder"""
    if not results or not results.get('detected_risks'):
        st.success("🎉 Herhangi bir şüpheli ifade tespit edilmedi!")
        return
    
    detected_risks = results['detected_risks']
    summary = results['summary']
    
    # Özet kartları
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("🎯 Toplam Risk", summary['total_risks'])
    
    with col2:
        st.metric("🚨 Yüksek Risk", summary['high_risks'], 
                 delta=f"{summary['high_risks']/summary['total_risks']*100:.1f}%")
    
    with col3:
        st.metric("⚠️ Orta Risk", summary['medium_risks'])
    
    with col4:
        st.metric("ℹ️ Düşük Risk", summary['low_risks'])
    
    # Risk dağılım grafikleri
    render_risk_charts(summary, detected_risks)
    
    # Detaylı risk listesi
    render_detailed_risks(detected_risks)

def render_risk_charts(summary: Dict, risks: List[Dict]):
    """Risk grafiklerini render eder"""
    col1, col2 = st.columns(2)
    
    with col1:
        # Seviye dağılımı
        severity_data = pd.DataFrame({
            'Seviye': ['Yüksek', 'Orta', 'Düşük'],
            'Sayı': [summary['high_risks'], summary['medium_risks'], summary['low_risks']],
            'Renk': ['#ff4757', '#ffa502', '#2ed573']
        })
        
        fig_severity = px.pie(
            severity_data, 
            values='Sayı', 
            names='Seviye',
            title="Risk Seviyesi Dağılımı",
            color_discrete_sequence=['#ff4757', '#ffa502', '#2ed573']
        )
        fig_severity.update_layout(height=300)
        st.plotly_chart(fig_severity, use_container_width=True)
    
    with col2:
        # Kategori dağılımı
        categories = summary.get('categories', {})
        category_data = pd.DataFrame({
            'Kategori': ['Ticari', 'Etik', 'Yasal'],
            'Sayı': [
                categories.get('commercial', 0),
                categories.get('ethical', 0),
                categories.get('legal', 0)
            ]
        })
        
        fig_category = px.bar(
            category_data,
            x='Kategori',
            y='Sayı',
            title="Risk Kategorisi Dağılımı",
            color='Sayı',
            color_continuous_scale='Viridis'
        )
        fig_category.update_layout(height=300)
        st.plotly_chart(fig_category, use_container_width=True)

def render_detailed_risks(risks: List[Dict]):
    """Detaylı risk listesini render eder"""
    st.markdown("### 📋 Detaylı Risk Analizi")
    
    # Risk kategorilerine göre grupla
    commercial_risks = [r for r in risks if r['category'] == 'commercial']
    ethical_risks = [r for r in risks if r['category'] == 'ethical']
    legal_risks = [r for r in risks if r['category'] == 'legal']
    
    # Tabs oluştur
    tab1, tab2, tab3, tab4 = st.tabs(["💼 Ticari Riskler", "⚖️ Etik Riskler", "📜 Yasal Riskler", "📊 Tüm Riskler"])
    
    with tab1:
        render_risk_category(commercial_risks, "commercial")
    
    with tab2:
        render_risk_category(ethical_risks, "ethical")
    
    with tab3:
        render_risk_category(legal_risks, "legal")
    
    with tab4:
        render_all_risks_table(risks)

def render_risk_category(risks: List[Dict], category: str):
    """Belirli bir kategori için riskleri render eder"""
    if not risks:
        st.info(f"Bu kategoride risk tespit edilmedi.")
        return
    
    category_names = {
        'commercial': 'Ticari',
        'ethical': 'Etik', 
        'legal': 'Yasal'
    }
    
    category_icons = {
        'commercial': '💼',
        'ethical': '⚖️',
        'legal': '📜'
    }
    
    st.markdown(f"#### {category_icons[category]} {category_names[category]} Riskler ({len(risks)} adet)")
    
    for i, risk in enumerate(risks):
        severity_colors = {
            'high': '#ff4757',
            'medium': '#ffa502',
            'low': '#2ed573'
        }
        
        severity_icons = {
            'high': '🔴',
            'medium': '🟡',
            'low': '🟢'
        }
        
        with st.expander(
            f"{severity_icons[risk['severity']]} {risk['title']} (Risk: {risk['score']:.2f})",
            expanded=risk['severity'] == 'high'
        ):
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.markdown("**📝 Tespit Edilen Metin:**")
                st.code(risk['text'], language=None)
                
                st.markdown("**📋 Açıklama:**")
                st.write(risk['description'])
                
                st.markdown("**💡 Öneriler:**")
                st.info(risk['suggestions'])
            
            with col2:
                # Risk kartı
                st.markdown(f"""
                <div style="background: white; padding: 1rem; border-radius: 8px; 
                           border-left: 4px solid {severity_colors[risk['severity']]}; 
                           box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                    <h4>Risk Detayları</h4>
                    <p><strong>Skor:</strong> {risk['score']:.2f}</p>
                    <p><strong>Seviye:</strong> {risk['severity'].title()}</p>
                    <p><strong>Metod:</strong> {risk['detection_method'].title()}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Ek bilgiler varsa göster
                if 'entities' in risk:
                    st.markdown("**🏷️ Tespit Edilen Varlıklar:**")
                    for entity_text, entity_type in risk['entities']:
                        st.text(f"• {entity_text} ({entity_type})")

def render_all_risks_table(risks: List[Dict]):
    """Tüm riskleri tablo formatında gösterir"""
    if not risks:
        st.info("Risk tespit edilmedi.")
        return
    
    # DataFrame oluştur
    df_data = []
    for risk in risks:
        df_data.append({
            'Başlık': risk['title'],
            'Kategori': risk['category'].title(),
            'Seviye': risk['severity'].title(),
            'Skor': f"{risk['score']:.2f}",
            'Metin': risk['text'][:100] + "..." if len(risk['text']) > 100 else risk['text'],
            'Metod': risk['detection_method'].title()
        })
    
    df = pd.DataFrame(df_data)
    
    # Filtreler
    col1, col2, col3 = st.columns(3)
    
    with col1:
        category_filter = st.multiselect(
            "Kategori Filtresi:",
            options=['Commercial', 'Ethical', 'Legal'],
            default=['Commercial', 'Ethical', 'Legal']
        )
    
    with col2:
        severity_filter = st.multiselect(
            "Seviye Filtresi:",
            options=['High', 'Medium', 'Low'],
            default=['High', 'Medium', 'Low']
        )
    
    with col3:
        min_score = st.slider("Minimum Skor:", 0.0, 1.0, 0.0, 0.1)
    
    # Filtreleme uygula
    filtered_df = df[
        (df['Kategori'].isin(category_filter)) &
        (df['Seviye'].isin(severity_filter)) &
        (df['Skor'].astype(float) >= min_score)
    ]
    
    # Tabloyu göster
    st.dataframe(
        filtered_df,
        use_container_width=True,
        height=400
    )
    
    # CSV indirme
    if not filtered_df.empty:
        csv = filtered_df.to_csv(index=False)
        st.download_button(
            label="📥 CSV Olarak İndir",
            data=csv,
            file_name=f"risk_analysis_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

def render_upload_area():
    """Dosya yükleme alanını render eder"""
    st.markdown("""
    <div style="border: 2px dashed #667eea; border-radius: 10px; padding: 2rem; 
                text-align: center; background: #f8f9fa; margin: 1rem 0;">
        <h3>📤 PDF Dosyası Yükleyin</h3>
        <p>Onay formlarınızı buraya sürükleyip bırakın veya dosya seçin</p>
    </div>
    """, unsafe_allow_html=True)

def render_progress_indicator(progress: int, status: str):
    """İlerleme göstergesini render eder"""
    progress_bar = st.progress(progress)
    status_text = st.empty()
    status_text.text(status)
    
    return progress_bar, status_text

def render_statistics_cards(summary: Dict):
    """İstatistik kartlarını render eder"""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div style="background: white; padding: 1.5rem; border-radius: 10px;
                   box-shadow: 0 2px 4px rgba(0,0,0,0.1); border-left: 4px solid #667eea;">
            <h3>🎯 Toplam Risk</h3>
            <h2 style="color: #667eea; margin: 0;">{summary.get('total_risks', 0)}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div style="background: white; padding: 1.5rem; border-radius: 10px;
                   box-shadow: 0 2px 4px rgba(0,0,0,0.1); border-left: 4px solid #ff4757;">
            <h3>🚨 Yüksek Risk</h3>
            <h2 style="color: #ff4757; margin: 0;">{summary.get('high_risks', 0)}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div style="background: white; padding: 1.5rem; border-radius: 10px;
                   box-shadow: 0 2px 4px rgba(0,0,0,0.1); border-left: 4px solid #ffa502;">
            <h3>⚠️ Orta Risk</h3>
            <h2 style="color: #ffa502; margin: 0;">{summary.get('medium_risks', 0)}</h2>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div style="background: white; padding: 1.5rem; border-radius: 10px;
                   box-shadow: 0 2px 4px rgba(0,0,0,0.1); border-left: 4px solid #2ed573;">
            <h3>ℹ️ Düşük Risk</h3>
            <h2 style="color: #2ed573; margin: 0;">{summary.get('low_risks', 0)}</h2>
        </div>
        """, unsafe_allow_html=True) 