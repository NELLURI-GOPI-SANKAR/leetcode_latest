import streamlit as st
import requests
import pandas as pd
import io
import time
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import base64
import json

def get_leetcode_submissions(username):
    """Get LeetCode submission statistics for a user"""
    url = 'https://leetcode.com/graphql'
    headers = {
        'Content-Type': 'application/json',
        'Referer': f'https://leetcode.com/{username}/',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    query = """
    query getUserProfile($username: String!) {
        matchedUser(username: $username) {
            submitStats {
                acSubmissionNum {
                    difficulty
                    count
                }
                totalSubmissionNum {
                    difficulty
                    count
                }
            }
            profile {
                ranking
                userAvatar
                realName
            }
        }
    }
    """
    
    variables = {'username': username}
    payload = {'query': query, 'variables': variables}
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        
        if response.status_code != 200:
            return {
                "Total": 0, "Easy": 0, "Medium": 0, "Hard": 0,
                "Ranking": "N/A", "Acceptance_Rate": 0.0, "Status": "Request Failed"
            }
        
        data = response.json()
        if 'errors' in data or not data.get('data', {}).get('matchedUser', {}):
            return {
                "Total": 0, "Easy": 0, "Medium": 0, "Hard": 0,
                "Ranking": "N/A", "Acceptance_Rate": 0.0, "Status": "User Not Found"
            }
        
        matched_user = data['data']['matchedUser']
        submission_stats = matched_user['submitStats']
        profile = matched_user.get('profile', {})
        
        ac_submissions = {entry['difficulty']: entry['count'] for entry in submission_stats['acSubmissionNum']}
        total_submissions = {entry['difficulty']: entry['count'] for entry in submission_stats['totalSubmissionNum']}
        
        total_ac = ac_submissions.get("All", 0)
        total_sub = total_submissions.get("All", 0)
        acceptance_rate = round((total_ac / total_sub * 100), 2) if total_sub > 0 else 0.0
        
        return {
            "Total": total_ac,
            "Easy": ac_submissions.get("Easy", 0),
            "Medium": ac_submissions.get("Medium", 0),
            "Hard": ac_submissions.get("Hard", 0),
            "Ranking": profile.get("ranking", "N/A"),
            "Acceptance_Rate": acceptance_rate,
            "Status": "Success"
        }
        
    except Exception as e:
        return {
            "Total": 0, "Easy": 0, "Medium": 0, "Hard": 0,
            "Ranking": "N/A", "Acceptance_Rate": 0.0, "Status": f"Error: {str(e)}"
        }

def calculate_score(row):
    """Calculate a weighted score based on problem difficulty"""
    return row["Easy"] * 1 + row["Medium"] * 3 + row["Hard"] * 5

def get_performance_level(score):
    """Get performance level based on weighted score"""
    if score >= 250: return "💎 Master"
    elif score >= 150: return "🥇 Expert"
    elif score >= 100: return "🥈 Advanced"
    elif score >= 50: return "🥉 Intermediate"
    elif score >= 5: return "📚 Beginner"
    else: return "🌱 Starter"

def create_sample_excel():
    """Create a sample Excel file for download"""
    sample_data = {
        'roll_number': [
            '22471A4236'
        ],
        'leetcode_profile': [
            'https://leetcode.com/u/NELLURIGOPISANKAR/'
        ]
    }
    
    sample_df = pd.DataFrame(sample_data)
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        sample_df.to_excel(writer, sheet_name='Student_Data', index=False)
        
        # Get the workbook and worksheet
        workbook = writer.book
        worksheet = writer.sheets['Student_Data']
        
        # Set column widths
        worksheet.column_dimensions['A'].width = 15
        worksheet.column_dimensions['B'].width = 50
        
        # Add a header style (if openpyxl styling is available)
        try:
            from openpyxl.styles import Font, PatternFill
            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            
            for cell in worksheet[1]:
                cell.font = header_font
                cell.fill = header_fill
        except:
            pass  # Skip styling if openpyxl styling not available
    
    return output.getvalue()

def display_single_user_profile(username, user_data):
    """Display a beautiful single user profile"""
    if user_data["Status"] != "Success":
        st.error(f"❌ {user_data['Status']}")
        return
    
    weighted_score = user_data["Easy"] * 1 + user_data["Medium"] * 3 + user_data["Hard"] * 5
    performance_level = get_performance_level(weighted_score)
    
    # User Profile Header
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                padding: 2rem; border-radius: 20px; margin: 1rem 0;
                box-shadow: 0 15px 40px rgba(0,0,0,0.2);
                text-align: center; color: white;
                animation: bounceIn 1s ease-out;">
        <h2 style="margin: 0; font-family: 'Poppins', sans-serif; font-size: 2.5rem;">
            🎯 {username}
        </h2>
        <p style="margin: 0.5rem 0 0 0; font-size: 1.2rem; opacity: 0.9;">
            {performance_level}
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # User Stats
    col1, col2, col3, col4, col5 = st.columns(5)
    metrics = [
        ("🏆 Total", user_data["Total"]),
        ("🟢 Easy", user_data["Easy"]),
        ("🟡 Medium", user_data["Medium"]),
        ("🔴 Hard", user_data["Hard"]),
        ("⭐ Score", weighted_score)
    ]
    
    for col, (label, value) in zip([col1, col2, col3, col4, col5], metrics):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{value}</div>
                <div class="metric-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)
    
    # Additional Info
    col1, col2 = st.columns(2)
    with col1:
        st.info(f"📊 **Acceptance Rate:** {user_data['Acceptance_Rate']}%")
    with col2:
        st.info(f"🌟 **Global Ranking:** {user_data['Ranking']}")
    
    # Individual User Pie Chart
    if user_data["Total"] > 0:
        fig_user = go.Figure(data=[go.Pie(
            labels=['Easy', 'Medium', 'Hard'],
            values=[user_data["Easy"], user_data["Medium"], user_data["Hard"]],
            hole=0.4,
            marker=dict(
                colors=['#2ecc71', '#f39c12', '#e74c3c'],
                line=dict(color='#ffffff', width=3)
            ),
            textfont=dict(size=14, family='Poppins', color='white'),
            textinfo='label+percent+value',
            hovertemplate='<b>%{label}</b><br>Problems: %{value}<br>Percentage: %{percent}<extra></extra>',
        )])
        
        fig_user.update_layout(
            title={
                'text': f"🎯 {username}'s Problem Distribution",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 20, 'family': 'Poppins', 'color': '#2c3e50'}
            },
            font=dict(family="Poppins", size=12),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            height=400
        )
        
        fig_user.add_annotation(
            text=f"Total<br><b>{user_data['Total']}</b><br>Problems",
            x=0.5, y=0.5,
            font=dict(size=14, family='Poppins', color='#2c3e50'),
            showarrow=False
        )
        
        st.plotly_chart(fig_user, use_container_width=True)

def create_visualizations(df):
    """Create stunning visualizations"""
    if df.empty:
        return None, None
    
    # 1. Top Performers Racing Bar Chart (Top 15)
    top_15 = df.head(15).copy()
    
    fig_racing = go.Figure()
    
    # Add bars with gradient effect
    fig_racing.add_trace(go.Bar(
        x=top_15['Total'],
        y=top_15['Roll Number'],
        orientation='h',
        marker=dict(
            color=top_15['Weighted_Score'],
            colorscale='viridis',
            colorbar=dict(title="Weighted Score"),
            line=dict(color='rgba(255,255,255,0.8)', width=2)
        ),
        text=top_15['Total'],
        texttemplate='%{text}',
        textposition='outside',
        hovertemplate='<b>%{y}</b><br>Total: %{x}<br>Score: %{marker.color}<extra></extra>'
    ))
    
    fig_racing.update_layout(
        title={
            'text': "🏁 Top Performers Leaderboard",
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 24, 'family': 'Poppins', 'color': '#2c3e50'}
        },
        xaxis_title="Total Problems Solved",
        yaxis={'categoryorder': 'total ascending'},
        font=dict(family="Poppins", size=12),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        height=600,
        margin=dict(l=120, r=50, t=80, b=50),
        showlegend=False
    )
    
    # 2. Enhanced Pie Chart for Difficulty Distribution
    difficulty_totals = {
        'Easy': df['Easy'].sum(),
        'Medium': df['Medium'].sum(), 
        'Hard': df['Hard'].sum()
    }
    
    fig_pie = go.Figure(data=[go.Pie(
        labels=list(difficulty_totals.keys()),
        values=list(difficulty_totals.values()),
        hole=0.4,
        marker=dict(
            colors=['#2ecc71', '#f39c12', '#e74c3c'],
            line=dict(color='#ffffff', width=3)
        ),
        textfont=dict(size=14, family='Poppins', color='white'),
        textinfo='label+percent+value',
        hovertemplate='<b>%{label}</b><br>Problems: %{value}<br>Percentage: %{percent}<extra></extra>',
        pull=[0.05, 0.05, 0.1]  # Slightly pull out the Hard section
    )])
    
    fig_pie.update_layout(
        title={
            'text': "🎯 Problem Difficulty Distribution",
            'x': 0.5,
            'xanchor': 'center',
            'font': {'size': 24, 'family': 'Poppins', 'color': '#2c3e50'}
        },
        font=dict(family="Poppins", size=12),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        height=500,
        showlegend=True,
        legend=dict(
            orientation="v",
            yanchor="middle",
            y=0.5,
            xanchor="left",
            x=1.05
        )
    )
    
    # Add center text
    fig_pie.add_annotation(
        text=f"Total<br><b>{sum(difficulty_totals.values())}</b><br>Problems",
        x=0.5, y=0.5,
        font=dict(size=16, family='Poppins', color='#2c3e50'),
        showarrow=False
    )
    
    return fig_racing, fig_pie

def export_premium_excel(df):
    """Export to Excel with premium formatting"""
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # Main sheet with performance levels
        df_export = df.copy()
        df_export['Performance_Level'] = df_export['Weighted_Score'].apply(get_performance_level)
        df_export.to_excel(writer, sheet_name='🎯 Main Results', index=False)
        
        # Analytics sheet
        analytics = pd.DataFrame({
            'Metric': [
                '👥 Total Students', '📊 Average Score', '🏆 Top Performer', 
                '🟢 Easy Average', '🟡 Medium Average', '🔴 Hard Average',
                '💯 Perfect Scores', '⭐ Above Average', '📈 Success Rate'
            ],
            'Value': [
                len(df), f"{df['Total'].mean():.1f}", 
                f"{df.loc[df['Total'].idxmax(), 'Roll Number']} ({df['Total'].max()})",
                f"{df['Easy'].mean():.1f}", f"{df['Medium'].mean():.1f}", 
                f"{df['Hard'].mean():.1f}", len(df[df['Acceptance_Rate'] == 100]),
                len(df[df['Total'] > df['Total'].mean()]),
                f"{(len(df[df['Total'] > 0]) / len(df) * 100):.1f}%"
            ]
        })
        analytics.to_excel(writer, sheet_name='📊 Analytics', index=False)
        
        # Hall of Fame (Top 10)
        hall_of_fame = df.head(10)[['🏆 Rank', 'Roll Number', 'Total', 'Weighted_Score']].copy()
        hall_of_fame['🏆 Achievement'] = hall_of_fame['Weighted_Score'].apply(get_performance_level)
        hall_of_fame.to_excel(writer, sheet_name='🏆 Hall of Fame', index=False)
    
    return output.getvalue()

def get_base64_image(image_path):
    """Convert image to base64 string"""
    try:
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    except:
        return None

# Premium UI Configuration
st.set_page_config(
    page_title="NEC LeetCode Analytics", 
    layout="wide", 
    page_icon="🎓",
    initial_sidebar_state="expanded"
)

# Enhanced CSS with more powerful animations and FIXED SIDEBAR + New Input Field Styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;700;900&display=swap');
    
    /* Remove all default margins and paddings */
    .main {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        min-height: 100vh;
        animation: backgroundShift 20s ease infinite;
        padding: 0 !important;
        margin: 0 !important;
    }
    
    .main > div {
        padding-top: 0 !important;
        padding-bottom: 0 !important;
        margin: 0 !important;
    }
    
    .stApp > header {
        background-color: transparent;
        height: 0 !important;
    }
    
    .block-container {
        padding-top: 0 !important;
        padding-bottom: 1rem !important;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        max-width: 100% !important;
        margin: 0 !important;
    }
    
    /* Enhanced Username Input Field Styling */
    .username-input-container {
        background: linear-gradient(135deg, rgba(255,255,255,0.95) 0%, rgba(248,249,250,0.95) 100%);
        padding: 2.5rem;
        border-radius: 25px;
        box-shadow: 0 20px 50px rgba(0,0,0,0.15);
        margin: 2rem 0;
        animation: fadeInUp 1.5s ease-out;
        backdrop-filter: blur(10px);
        border: 2px solid rgba(102,126,234,0.2);
        position: relative;
        overflow: hidden;
    }
    
    .username-input-container::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(102,126,234,0.1), transparent);
        animation: inputShimmer 3s ease infinite;
    }
    
    @keyframes inputShimmer {
        0% { left: -100%; }
        100% { left: 100%; }
    }
    
    .username-input-title {
        color: #2c3e50;
        font-family: 'Poppins', sans-serif;
        font-size: 2rem;
        font-weight: 700;
        margin-bottom: 1rem;
        text-align: center;
        position: relative;
        z-index: 1;
        animation: titlePulse 2s ease-in-out infinite;
    }
    
    @keyframes titlePulse {
        0%, 100% { 
            transform: scale(1);
            text-shadow: 0 2px 10px rgba(102,126,234,0.3);
        }
        50% { 
            transform: scale(1.02);
            text-shadow: 0 4px 20px rgba(102,126,234,0.5);
        }
    }
    
    .username-input-subtitle {
        color: #667eea;
        font-family: 'Poppins', sans-serif;
        font-size: 1.1rem;
        font-weight: 500;
        text-align: center;
        margin-bottom: 2rem;
        position: relative;
        z-index: 1;
        opacity: 0.8;
    }
    
            




/* Enhanced Username Input Field Styling - Fixed Version */
.stTextInput > div > div {
    position: relative !important;
    background: linear-gradient(135deg, #667eea, #764ba2, #2ecc71, #f39c12) !important;
    border-radius: 28px !important;
    padding: 3px !important;
    animation: borderGlow 4s linear infinite !important;
}

@keyframes borderGlow {
    0% { background: linear-gradient(135deg, #667eea, #764ba2); }
    25% { background: linear-gradient(135deg, #764ba2, #2ecc71); }
    50% { background: linear-gradient(135deg, #2ecc71, #f39c12); }
    75% { background: linear-gradient(135deg, #f39c12, #e74c3c); }
    100% { background: linear-gradient(135deg, #e74c3c, #667eea); }
}

.stTextInput > div > div > input {
    background: linear-gradient(135deg, rgba(255,255,255,0.98) 0%, rgba(248,249,250,0.98) 100%) !important;
    border: none !important;
    border-radius: 25px !important;
    padding: 1.5rem 2rem !important;
    font-size: 1.3rem !important;
    font-family: 'Poppins', sans-serif !important;
    font-weight: 600 !important;
    color: #2c3e50 !important;
    transition: all 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275) !important;
    box-shadow: 
        0 15px 35px rgba(102,126,234,0.2),
        inset 0 2px 4px rgba(255,255,255,0.9) !important;
    text-align: center !important;
    letter-spacing: 1px !important;
    width: 100% !important;
    outline: none !important;
}

.stTextInput > div > div > input:focus {
    transform: translateY(-3px) scale(1.02) !important;
    box-shadow: 
        0 20px 60px rgba(118,75,162,0.3),
        0 0 30px rgba(102,126,234,0.4),
        inset 0 2px 8px rgba(255,255,255,0.95) !important;
    background: linear-gradient(135deg, rgba(255,255,255,1) 0%, rgba(240,248,255,1) 100%) !important;
    color: #1a202c !important;
    font-weight: 700 !important;
    letter-spacing: 1.5px !important;
}

.stTextInput > div > div > input::placeholder {
    color: #94a3b8 !important;
    font-style: italic !important;
    font-weight: 400 !important;
    opacity: 0.7 !important;
    letter-spacing: 0.5px !important;
    text-align: left !important;
}


    

            







    /* Enhanced Search Button Styling */
    .search-button-container .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 25px !important;
        padding: 1.2rem 3rem !important;
        font-weight: 700 !important;
        font-family: 'Poppins', sans-serif !important;
        font-size: 1.3rem !important;
        transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275) !important;
        box-shadow: 0 10px 30px rgba(102,126,234,0.3) !important;
        position: relative !important;
        overflow: hidden !important;
        width: 100% !important;
    }
    
    .search-button-container .stButton > button::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
        transition: left 0.5s;
    }
    
    .search-button-container .stButton > button:hover::before {
        left: 100%;
    }
    
    .search-button-container .stButton > button:hover {
        transform: translateY(-3px) scale(1.05) !important;
        box-shadow: 0 15px 45px rgba(118,75,162,0.4) !important;
        background: linear-gradient(135deg, #764ba2 0%, #667eea 100%) !important;
    }
    
    /* File Upload Section Enhancement */
    .file-upload-container {
        background: linear-gradient(135deg, rgba(255,255,255,0.95) 0%, rgba(248,249,250,0.95) 100%);
        padding: 2.5rem;
        border-radius: 25px;
        box-shadow: 0 20px 50px rgba(0,0,0,0.15);
        margin: 2rem 0;
        animation: fadeInDown 1.5s ease-out;
        backdrop-filter: blur(10px);
        border: 2px solid rgba(46,204,113,0.2);
        position: relative;
        overflow: hidden;
    }
    
    .file-upload-container::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(46,204,113,0.1), transparent);
        animation: uploadShimmer 4s ease infinite;
    }
    
    @keyframes uploadShimmer {
        0% { left: -100%; }
        100% { left: 100%; }
    }
    
    .file-upload-title {
        color: #2c3e50;
        font-family: 'Poppins', sans-serif;
        font-size: 1.8rem;
        font-weight: 700;
        margin-bottom: 1rem;
        text-align: center;
        position: relative;
        z-index: 1;
    }
    
    .file-upload-subtitle {
        color: #2ecc71;
        font-family: 'Poppins', sans-serif;
        font-size: 1rem;
        font-weight: 500;
        text-align: center;
        margin-bottom: 1.5rem;
        position: relative;
        z-index: 1;
        opacity: 0.8;
    }
    
    /* Sample Download Button Styling */
    .sample-download-container {
        text-align: center;
        margin: 1.5rem 0;
        position: relative;
        z-index: 1;
    }
    
    .sample-download-container .stDownloadButton > button {
        background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 20px !important;
        padding: 0.8rem 2rem !important;
        font-weight: 600 !important;
        font-family: 'Poppins', sans-serif !important;
        font-size: 1rem !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 8px 25px rgba(46,204,113,0.3) !important;
        animation: sampleButtonFloat 3s ease-in-out infinite !important;
    }
    
    @keyframes sampleButtonFloat {
        0%, 100% { transform: translateY(0px); }
        50% { transform: translateY(-3px); }
    }
    
    .sample-download-container .stDownloadButton > button:hover {
        transform: translateY(-2px) scale(1.05) !important;
        box-shadow: 0 12px 35px rgba(39,174,96,0.4) !important;
        background: linear-gradient(135deg, #27ae60 0%, #2ecc71 100%) !important;
    }
    
    @keyframes fadeInUp {
        from { 
            opacity: 0; 
            transform: translateY(30px); 
        }
        to { 
            opacity: 1; 
            transform: translateY(0); 
        }
    }
    
    /* Sidebar fixes - attach to top */
    .css-1d391kg {
        padding-top: 0 !important;
        margin-top: 0 !important;
    }
    
    .css-1y4p8pa {
        padding-top: 0 !important;
        margin-top: 0 !important;
    }
    
    .sidebar .sidebar-content {
        padding-top: 0 !important;
        margin-top: 0 !important;
    }
    
    /* Remove gap between sidebar elements */
    .css-1cypcdb {
        gap: 0 !important;
    }
    
    @keyframes backgroundShift {
        0%, 100% { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
        25% { background: linear-gradient(135deg, #764ba2 0%, #667eea 100%); }
        50% { background: linear-gradient(135deg, #2c3e50 0%, #3498db 100%); }
        75% { background: linear-gradient(135deg, #e74c3c 0%, #f39c12 100%); }
    }
    
    .college-header {
        background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
        padding: 2rem 2rem;
        border-radius: 20px;
        margin-bottom: 1rem;
        margin-top: 2rem !important;
        box-shadow: 0 15px 50px rgba(0,0,0,0.4);
        text-align: center;
        animation: headerFloat 6s ease-in-out infinite;
        position: relative;
        overflow: hidden;
    }
    
    .college-header::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 100%;
        background: linear-gradient(45deg, transparent, rgba(255,255,255,0.1), transparent);
        transform: rotate(45deg);
        animation: shimmer 3s linear infinite;
    }
    
    @keyframes headerFloat {
        0%, 100% { transform: translateY(0px) scale(1); }
        50% { transform: translateY(-10px) scale(1.02); }
    }
    
    @keyframes shimmer {
        0% { transform: translateX(-100%) translateY(-100%) rotate(45deg); }
        100% { transform: translateX(100%) translateY(100%) rotate(45deg); }
    }
    
    .college-logo {
        max-width: 200px;
        height: auto;
        margin-bottom: 1rem;
        filter: drop-shadow(0 5px 15px rgba(0,0,0,0.3));
        animation: logoFloat 4s ease-in-out infinite;
        position: relative;
        z-index: 1;
    }
    
    @keyframes logoFloat {
        0%, 100% { transform: translateY(0px); }
        50% { transform: translateY(-5px); }
    }
    
    .college-subtitle {
        color:yellow;
        font-family: 'Poppins', sans-serif;
        font-size: 40px;
        margin: 0.5rem 0;
        font-weight: 600;
        position: relative;
        z-index: 1;
        animation: subtitleSlide 3s ease-out;
    }
    
    @keyframes subtitleSlide {
        from { opacity: 0; transform: translateX(-50px); }
        to { opacity: 1; transform: translateX(0); }
    }
    
    .nec-tagline {
        color: #ffd700;
        font-family: 'Poppins', sans-serif;
        font-size: 1.1rem;
        font-weight: 600;
        margin-top: 1rem;
        position: relative;
        z-index: 1;
        animation: taglineGlow 2s ease-in-out infinite;
    }
    
    @keyframes taglineGlow {
        0%, 100% { color: #ffd700; text-shadow: 0 0 5px rgba(255,215,0,0.5); }
        50% { color: #ffed4e; text-shadow: 0 0 20px rgba(255,215,0,0.8), 0 0 30px rgba(255,215,0,0.3); }
    }
    
    @keyframes fadeInDown {
        from { opacity: 0; transform: translateY(-30px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    @keyframes bounceIn {
        0% { opacity: 0; transform: scale(0.3); }
        50% { opacity: 0.7; transform: scale(1.05); }
        70% { opacity: 0.9; transform: scale(0.9); }
        100% { opacity: 1; transform: scale(1); }
    }
    
    @keyframes slideInLeft {
        from { opacity: 0; transform: translateX(-50px); }
        to { opacity: 1; transform: translateX(0); }
    }
    
    @keyframes floatUpDown {
        0%, 100% { transform: translateY(0px); }
        50% { transform: translateY(-15px); }
    }
    
    .metric-card {
        background: linear-gradient(135deg, #ffffff 0%, #f8f9fa 100%);
        padding: 2rem 1.5rem;
        border-radius: 20px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.15);
        border: 2px solid rgba(255,255,255,0.3);
        animation: bounceIn 1s ease-out, floatUpDown 6s ease-in-out infinite;
        transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
        position: relative;
        overflow: hidden;
    }
    
    .metric-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.4), transparent);
        transition: left 0.5s;
    }
    
    .metric-card:hover::before {
        left: 100%;
    }
    
    .metric-card:hover {
        transform: translateY(-10px) scale(1.05);
        box-shadow: 0 20px 50px rgba(0,0,0,0.25);
        border-color: rgba(102, 126, 234, 0.5);
    }
    
    .metric-value {
        font-size: 2.5rem;
        font-weight: 900;
        color: #2c3e50;
        font-family: 'Poppins', sans-serif;
        position: relative;
        z-index: 1;
    }
    
    .metric-label {
        color: #7f8c8d;
        font-size: 1rem;
        font-weight: 600;
        font-family: 'Poppins', sans-serif;
        position: relative;
        z-index: 1;
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 30px;
        padding: 1rem 2.5rem;
        font-weight: 700;
        font-family: 'Poppins', sans-serif;
        transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
        box-shadow: 0 6px 20px rgba(0,0,0,0.3);
        font-size: 1.1rem;
        position: relative;
        overflow: hidden;
    }
    
    .stButton > button::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
        transition: left 0.5s;
    }
    
    .stButton > button:hover::before {
        left: 100%;
    }
    
    .stButton > button:hover {
        transform: translateY(-3px) scale(1.05);
        box-shadow: 0 12px 40px rgba(0,0,0,0.4);
        background: linear-gradient(135deg, #764ba2 0%, #667eea 100%);
    }
    
    .upload-section {
        background: rgba(255,255,255,0.95);
        padding: 2rem;
        border-radius: 20px;
        box-shadow: 0 15px 40px rgba(0,0,0,0.15);
        margin: 0.5rem 0 1rem 0;
        animation: fadeInDown 1.5s ease-out;
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255,255,255,0.3);
    }
    
    .success-animation {
        animation: bounceIn 1.5s ease-out, successPulse 2s ease-in-out infinite;
        background: linear-gradient(135deg, #00b894 0%, #00a085 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        text-align: center;
        font-weight: 700;
        font-size: 1.2rem;
        box-shadow: 0 8px 25px rgba(0,184,148,0.4);
    }
    
    @keyframes successPulse {
        0%, 100% { box-shadow: 0 8px 25px rgba(0,184,148,0.4); }
        50% { box-shadow: 0 8px 35px rgba(0,184,148,0.7), 0 0 20px rgba(0,184,148,0.3); }
    }
    
    .processing-animation {
        background: linear-gradient(270deg, #667eea, #764ba2, #2ecc71, #f39c12);
        background-size: 400% 400%;
        animation: gradientFlow 3s ease infinite, processingBounce 1s ease-in-out infinite;
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        text-align: center;
        font-weight: 700;
        font-size: 1.2rem;
    }
    
    @keyframes gradientFlow {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    
    @keyframes processingBounce {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.03); }
    }
    
    .hall-of-fame {
        background: linear-gradient(135deg, #ffd700 0%, #ffb347 100%);
        padding: 2rem;
        border-radius: 15px;
        margin: 2rem 0;
        animation: goldShine 3s ease-in-out infinite;
        box-shadow: 0 10px 30px rgba(255,215,0,0.3);
    }
    
    @keyframes goldShine {
        0%, 100% { 
            background: linear-gradient(135deg, #ffd700 0%, #ffb347 100%);
            box-shadow: 0 10px 30px rgba(255,215,0,0.3);
        }
        50% { 
            background: linear-gradient(135deg, #ffed4e 0%, #ffd700 100%);
            box-shadow: 0 15px 40px rgba(255,215,0,0.5);
        }
    }
    
    .download-section {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 20px;
        margin: 2rem 0;
        animation: downloadFloat 4s ease-in-out infinite;
        box-shadow: 0 12px 35px rgba(102,126,234,0.3);
    }
    
    @keyframes downloadFloat {
        0%, 100% { transform: translateY(0px); }
        50% { transform: translateY(-5px); }
    }
    
    .stDataFrame {
        border-radius: 15px;
        overflow: hidden;
        box-shadow: 0 10px 30px rgba(0,0,0,0.15);
        animation: fadeInDown 2s ease-out;
    }
    
    @keyframes footerGlow {
        0%, 100% { box-shadow: 0 10px 30px rgba(44,62,80,0.3); }
        50% { box-shadow: 0 15px 50px rgba(44,62,80,0.5), 0 0 20px rgba(52,73,94,0.2); }
    }
    
    .visualization-container {
        background: rgba(255,255,255,0.95);
        padding: 2rem;
        border-radius: 20px;
        margin: 2rem 0;
        box-shadow: 0 15px 40px rgba(0,0,0,0.1);
        animation: fadeInDown 2.5s ease-out;
        backdrop-filter: blur(10px);
    }
    
    /* Sidebar styling - Compact and attached to top */
    .sidebar-content {
        padding-top: 0 !important;
        margin-top: 0 !important;
    }
    
    .sidebar-logo {
        margin-bottom: 1rem !important;
        margin-top: 0 !important;
        padding-top: 0.5rem !important;
    }

    /* Single User Search Section */
    .single-user-section {
        background: linear-gradient(135deg, #e8f5e8 0%, #d4edda 100%);
        padding: 2rem;
        border-radius: 20px;
        box-shadow: 0 15px 40px rgba(0,0,0,0.1);
        margin: 1rem 0;
        animation: fadeInDown 1.5s ease-out;
        backdrop-filter: blur(10px);
        border: 2px solid rgba(46,204,113,0.3);
    }
    
    .tab-divider {
        background: rgba(255,255,255,0.95);
        padding: 1rem;
        border-radius: 15px;
        margin: 1rem 0;
        text-align: center;
        font-weight: 700;
        font-size: 1.3rem;
        color: #2c3e50;
        box-shadow: 0 8px 25px rgba(0,0,0,0.1);
        animation: bounceIn 1s ease-out;
    }
</style>
""", unsafe_allow_html=True)

# Try to load local image, fallback to placeholder
logo_base64 = get_base64_image("nec_logo.png")  # Put your image as nec_logo.png in the same folder

# College Header with Local Image or Placeholder
if logo_base64:
    logo_html = f'<img src="data:image/png;base64,{logo_base64}" alt="NEC Logo" class="college-logo">'
else:
    # Fallback to a text-based logo if image not found
    logo_html = '''
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                width: 200px; height: 120px; border-radius: 20px; 
                margin: 0 auto 1rem auto; display: flex; align-items: center; 
                justify-content: center; font-size: 3rem; color: white;
                animation: logoFloat 4s ease-in-out infinite;
                box-shadow: 0 8px 25px rgba(102,126,234,0.4);">
        🎓 NEC
    </div>
    '''

st.markdown(f"""
<div class="college-header">
    {logo_html}
    <p class="nec-tagline">🚀 LEETCODE PERFORMENCE ANALYTICS DASHBOARD</p>
    <p class="nec-tagline">✨ DONE BY : NELLURI GOPI SANKAR (22471A4236) CSE(AIML)✨</p>
</div>
""", unsafe_allow_html=True)

# Enhanced Sidebar - COMPLETELY ATTACHED TO TOP
with st.sidebar:
    st.markdown('<div class="sidebar-content">', unsafe_allow_html=True)
    
    # Remove the default spacing by using custom markdown
    st.markdown("""
    <div style="padding-top: 0; margin-top: 0;">
        <h3 style="color: #2c3e50; margin-bottom: 1rem; margin-top: 0; padding-top: 0;">🎛️ Control Panel</h3>
    </div>
    """, unsafe_allow_html=True)
    
    # Enhanced College Logo - Compact and at the very top
    st.markdown("""
    <div class="sidebar-logo" style="text-align: center; padding: 0.5rem; margin: 0;">
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                    width: 60px; height: 60px; border-radius: 50%; 
                    margin: 0 auto; display: flex; align-items: center; 
                    justify-content: center; font-size: 1.5rem;
                    animation: floatUpDown 3s ease-in-out infinite;
                    box-shadow: 0 8px 25px rgba(102,126,234,0.4);">
            🎓
        </div>
        <p style="color: #666; font-size: 0.8rem; margin: 0.3rem 0 0 0; font-weight: 600;">LEETCODE ANALYTICS</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Enhanced Sorting options - Compact
    sort_options = {
        "🏆 Total Problems": "Total",
        "🟢 Easy Problems": "Easy", 
        "🟡 Medium Problems": "Medium",
        "🔴 Hard Problems": "Hard",
        "⭐ Weighted Score": "Weighted_Score",
        "📊 Acceptance Rate": "Acceptance_Rate",
        "🔢 Roll Number": "Roll Number"
    }
    
    sort_by = st.selectbox("🔄 Sort By:", list(sort_options.keys()))
    sort_order = st.radio("📈 Order:", ["⬇️ Descending", "⬆️ Ascending"])
    show_zero = st.checkbox("👀 Show Zero Submissions", value=True)
    delay_requests = st.slider("⏱️ Request Delay (sec):", 0.5, 5.0, 1.5, 0.5)
    
    st.markdown("### 📊 Quick Stats")
    st.info("📁 Upload file to see live statistics")
    
    st.markdown('</div>', unsafe_allow_html=True)

# Enhanced Username Input Section
st.markdown("""
<div class="username-input-container">
    <div class="username-input-title">🎯 Individual LeetCode Profile Search</div>
    <div class="username-input-subtitle">Enter any LeetCode username to analyze their coding performance instantly</div>
</div>
""", unsafe_allow_html=True)

user_col1, user_col2 = st.columns([3, 1])


with user_col1:
    single_username = st.text_input(
        "",  # Empty label since we have styled title above
        placeholder="e.g., NELLURIGOPISANKAR",
        help="💡 Enter just the username (not the full URL). Example: if profile is leetcode.com/u/username/, enter 'username'",
        key="username_input"
    )

with user_col2:
    st.markdown('<div class="search-button-container">', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)  # Add spacing
    search_single = st.button("🔍 Analyze Profile", type="primary")
    st.markdown('</div>', unsafe_allow_html=True)

# Process Single User Lookup
if search_single and single_username:
    with st.spinner(f"🔄 Fetching data for {single_username}..."):
        single_user_data = get_leetcode_submissions(single_username)
        display_single_user_profile(single_username, single_user_data)

# Divider between sections
st.markdown('<div class="tab-divider">📊 Bulk Student Analysis</div>', unsafe_allow_html=True)

# Enhanced File Upload Section
st.markdown("""
<div class="file-upload-container">
    <div class="file-upload-title">📁 Upload Student Data for Bulk Analysis</div>
    <div class="file-upload-subtitle">Choose an Excel file with 'roll_number' and 'leetcode_profile' columns</div>
    <div class="sample-download-container">
""", unsafe_allow_html=True)

# Sample Excel Download Button
sample_excel_data = create_sample_excel()
st.download_button(
    label="📥 Download Sample Excel Template",
    data=sample_excel_data,
    file_name="NEC_LeetCode_Sample_Template.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    help="🎯 Download this sample file to see the exact format required. Fill in your student data and upload back!",
    key="sample_download"
)

st.markdown("""
    </div>
</div>
""", unsafe_allow_html=True)

uploaded_file = st.file_uploader(
    "Choose Excel file with 'roll_number' and 'leetcode_profile' columns",
    type=["xlsx", "xls"],
    help="🔍 Make sure your Excel file has the required columns! Use the sample template above for reference."
)

# Processing Logic
if uploaded_file:
    try:
        df = pd.read_excel(uploaded_file)
        
        required_columns = ["roll_number", "leetcode_profile"]
        if not all(col in df.columns for col in required_columns):
            st.error("❌ Missing required columns! Please check your file format.")
            st.stop()
        
        st.markdown(f'<div class="success-animation">✅ File loaded successfully! Found {len(df)} students</div>', 
                   unsafe_allow_html=True)
        
        if st.button("🚀 Start Advanced Analysis", type="primary", use_container_width=True):
            # Enhanced Processing UI
            st.markdown('<div class="processing-animation">🔄 Processing LeetCode Profiles with Advanced Analytics...</div>', 
                       unsafe_allow_html=True)
            
            results = []
            failed_profiles = []
            
            # Enhanced progress display
            prog_col1, prog_col2, prog_col3 = st.columns([2, 1, 1])
            
            with prog_col1:
                progress_bar = st.progress(0)
            with prog_col2:
                status_text = st.empty()
            with prog_col3:
                eta_text = st.empty()
            
            start_time = time.time()
            
            # Process each student with better error handling
            for idx, row in df.iterrows():
                roll_number = row["roll_number"]
                profile_link = row["leetcode_profile"]
                
                # Enhanced progress display
                current_progress = (idx + 1) / len(df)
                elapsed_time = time.time() - start_time
                if idx > 0:
                    eta = (elapsed_time / idx) * (len(df) - idx)
                    eta_text.metric("⏰ ETA", f"{eta:.0f}s")
                
                status_text.metric("🔄 Processing", f"{idx + 1}/{len(df)}")
                progress_bar.progress(current_progress)
                
                if not isinstance(profile_link, str) or "leetcode.com" not in profile_link:
                    failed_profiles.append((roll_number, "❌ Invalid URL"))
                    # Still add to results with zero values to maintain consistency
                    results.append({
                        "Roll Number": roll_number,
                        "LeetCode Profile": profile_link if isinstance(profile_link, str) else "Invalid",
                        "Username": "N/A",
                        "Total": 0,
                        "Easy": 0,
                        "Medium": 0,
                        "Hard": 0,
                        "Ranking": "N/A",
                        "Acceptance_Rate": 0.0,
                        "Status": "Invalid URL"
                    })
                    continue
                
                username = profile_link.rstrip('/').split('/')[-1]
                submission_data = get_leetcode_submissions(username)
                
                if submission_data["Status"] != "Success":
                    failed_profiles.append((roll_number, submission_data["Status"]))
                
                results.append({
                    "Roll Number": roll_number,
                    "LeetCode Profile": profile_link,
                    "Username": username,
                    "Total": submission_data["Total"],
                    "Easy": submission_data["Easy"],
                    "Medium": submission_data["Medium"],
                    "Hard": submission_data["Hard"],
                    "Ranking": submission_data["Ranking"],
                    "Acceptance_Rate": submission_data["Acceptance_Rate"],
                    "Status": submission_data["Status"]
                })
                
                time.sleep(delay_requests)
            
            if results:
                output_df = pd.DataFrame(results)
                output_df["Weighted_Score"] = output_df.apply(calculate_score, axis=1)
                output_df["Performance_Level"] = output_df["Weighted_Score"].apply(get_performance_level)
                
                # Filter and sort
                if not show_zero:
                    output_df = output_df[output_df["Total"] > 0]
                
                ascending = ("⬆️ Ascending" in sort_order)
                output_df = output_df.sort_values(
                    by=sort_options[sort_by], 
                    ascending=ascending
                ).reset_index(drop=True)
                
                output_df.insert(0, "🏆 Rank", range(1, len(output_df) + 1))
                
                # Enhanced Dashboard Metrics with Powerful Animations
                st.markdown("### 📊 Performance Dashboard")
                
                col1, col2, col3, col4, col5 = st.columns(5)
                metrics = [
                    ("👥 Students", len(output_df)),
                    ("📈 Avg Score", f"{output_df['Total'].mean():.1f}"),
                    ("🏆 Top Score", output_df["Total"].max()),
                    ("⭐ Active", len(output_df[output_df["Total"] > 0])),
                    ("💯 Success", f"{output_df['Acceptance_Rate'].mean():.1f}%")
                ]
                
                for col, (label, value) in zip([col1, col2, col3, col4, col5], metrics):
                    with col:
                        st.markdown(f"""
                        <div class="metric-card">
                            <div class="metric-value">{value}</div>
                            <div class="metric-label">{label}</div>
                        </div>
                        """, unsafe_allow_html=True)
                
                # Enhanced Hall of Fame
                st.markdown('<div class="hall-of-fame">', unsafe_allow_html=True)
                st.markdown("### 🏆 Hall of Fame - Top 10 Champions")
                top_10 = output_df.head(10)[["🏆 Rank", "Roll Number", "Total", "Performance_Level", "Weighted_Score"]]
                st.dataframe(top_10, use_container_width=True)
                st.markdown('</div>', unsafe_allow_html=True)
                
                # Complete Results
                st.markdown("### 📊 Complete Results")
                st.dataframe(
                    output_df,
                    use_container_width=True,
                    column_config={
                        "LeetCode Profile": st.column_config.LinkColumn("🔗 Profile"),
                        "Acceptance_Rate": st.column_config.NumberColumn("📊 Accept %", format="%.1f%%"),
                        "Weighted_Score": st.column_config.NumberColumn("⭐ Score", format="%d"),
                        "Performance_Level": st.column_config.TextColumn("🎯 Level")
                    }
                )
                
                # Enhanced Download Section
                st.markdown("""
                <div class="download-section">
                    <h3 style="color: white; text-align: center; margin-bottom: 1.5rem; font-size: 1.8rem;">
                        📥 Download Premium Reports
                    </h3>
                </div>
                """, unsafe_allow_html=True)
                
                dl_col1, dl_col2, dl_col3 = st.columns([1, 1, 1])
                
                with dl_col1:
                    csv_buffer = io.StringIO()
                    output_df.to_csv(csv_buffer, index=False)
                    st.download_button(
                        "📄 Download CSV Report",
                        data=csv_buffer.getvalue(),
                        file_name=f"NEC_LeetCode_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                        mime="text/csv",
                        use_container_width=True,
                        help="Download detailed CSV report with all student data"
                    )
                
                with dl_col2:
                    excel_data = export_premium_excel(output_df)
                    st.download_button(
                        "📊 Download Premium Excel",
                        data=excel_data,
                        file_name=f"NEC_LeetCode_Premium_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                        help="Download premium Excel with analytics and charts"
                    )
                
                with dl_col3:
                    # JSON export for advanced users
                    json_data = output_df.to_json(orient='records', indent=2)
                    st.download_button(
                        "🔧 Download JSON Data",
                        data=json_data,
                        file_name=f"NEC_LeetCode_Data_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
                        mime="application/json",
                        use_container_width=True,
                        help="Download JSON format for developers and API integration"
                    )
                
                # Enhanced Visualizations Section
                st.markdown("""
                <div class="visualization-container">
                    <h3 style="text-align: center; color: #2c3e50; margin-bottom: 2rem; font-size: 2rem;">
                        🎨 Advanced Visual Analytics
                    </h3>
                </div>
                """, unsafe_allow_html=True)
                
                fig_racing, fig_pie = create_visualizations(output_df)
                
                # Create two columns for the visualizations
                viz_col1, viz_col2 = st.columns([1, 1])
                
                with viz_col1:
                    if fig_racing:
                        st.plotly_chart(fig_racing, use_container_width=True)
                
                with viz_col2:
                    if fig_pie:
                        st.plotly_chart(fig_pie, use_container_width=True)
                
                # Enhanced Performance Insights
                st.markdown("### 🔍 Performance Insights")
                
                insights_col1, insights_col2, insights_col3 = st.columns(3)
                
                with insights_col1:
                    st.markdown("""
                    <div class="metric-card">
                        <h4 style="color: #2c3e50; margin-bottom: 1rem;">🎯 Top Achievers</h4>
                        <p style="color: #7f8c8d;">Students with 50+ problems solved</p>
                        <div class="metric-value" style="font-size: 2rem; color: #27ae60;">
                            {count}
                        </div>
                    </div>
                    """.format(count=len(output_df[output_df["Total"] >= 50])), unsafe_allow_html=True)
                
                with insights_col2:
                    st.markdown("""
                    <div class="metric-card">
                        <h4 style="color: #2c3e50; margin-bottom: 1rem;">🔥 Hard Problem Solvers</h4>
                        <p style="color: #7f8c8d;">Students who solved hard problems</p>
                        <div class="metric-value" style="font-size: 2rem; color: #e74c3c;">
                            {count}
                        </div>
                    </div>
                    """.format(count=len(output_df[output_df["Hard"] > 0])), unsafe_allow_html=True)
                
                with insights_col3:
                    st.markdown("""
                    <div class="metric-card">
                        <h4 style="color: #2c3e50; margin-bottom: 1rem;">⚡ Consistent Performers</h4>
                        <p style="color: #7f8c8d;">Students with 80%+ acceptance rate</p>
                        <div class="metric-value" style="font-size: 2rem; color: #3498db;">
                            {count}
                        </div>
                    </div>
                    """.format(count=len(output_df[output_df["Acceptance_Rate"] >= 80])), unsafe_allow_html=True)
                
                # Enhanced Sidebar Stats Update
                with st.sidebar:
                    st.markdown("### 📊 Live Statistics")
                    st.metric("🎯 Total Students", len(output_df))
                    st.metric("⚡ Active Coders", len(output_df[output_df["Total"] > 0]))
                    st.metric("🏆 Top Performer", f"{output_df.iloc[0]['Roll Number']}")
                    st.metric("📈 Class Average", f"{output_df['Total'].mean():.1f}")
                    st.metric("🔥 Highest Score", f"{output_df['Weighted_Score'].max()}")
                    
                    st.markdown("---")
                    st.markdown("### 🎨 Performance Levels")
                    level_counts = output_df['Performance_Level'].value_counts()
                    for level, count in level_counts.items():
                        st.metric(level, count)
                
                # Enhanced Failed Profiles Section
                if failed_profiles:
                    st.markdown("### ⚠️ Issues Found")
                    st.warning(f"Found {len(failed_profiles)} profiles with issues:")
                    failed_df = pd.DataFrame(failed_profiles, columns=["Roll Number", "Issue"])
                    st.dataframe(failed_df, use_container_width=True)
                    
                    # Add download for failed profiles
                    failed_csv = failed_df.to_csv(index=False)
                    st.download_button(
                        "📋 Download Failed Profiles Report",
                        data=failed_csv,
                        file_name=f"NEC_Failed_Profiles_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                        mime="text/csv"
                    )
        
    except Exception as e:
        st.error(f"❌ An error occurred while processing the file: {str(e)}")
        st.info("💡 Please check your file format and try again.")

# Enhanced Footer
st.markdown("""
<div style="background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%);
            padding: 2rem; border-radius: 20px; margin: 2rem 0;
            box-shadow: 0 15px 40px rgba(0,0,0,0.2);
            text-align: center; color: white;
            animation: footerGlow 4s ease-in-out infinite;">
    <h3 style="margin: 0; font-family: 'Poppins', sans-serif; font-size: 1.8rem;">
        🎓 NEC LeetCode Analytics Platform
    </h3>
    <p style="margin: 0.5rem 0 0 0; font-size: 1rem; opacity: 0.8;">
        Empowering students with data-driven insights • Built with ❤️ by Nelluri Gopi Sankar
    </p>
    <p style="margin: 0.5rem 0 0 0; font-size: 0.9rem; opacity: 0.6;">
        CSE(AIML) • Roll: 22471A4236 • Version 2.0
    </p>
</div>
""", unsafe_allow_html=True)