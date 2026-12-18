import streamlit as st
from google import genai
from google.genai import types
import re

# पेज का सेटअप
st.set_page_config(page_title="Lecture Nichod AI", page_icon="🧠", layout="wide")

st.title("🧠 Lecture Nichod AI")
st.caption("8-10 घंटे के लेक्चर को निचोड़ कर 30 मिनट के कम्प्लीट नोट्स, ट्रिक्स और क्विज़ बनाएं!")

# अपने आप Secrets से API Key उठाने की सेटिंग
if "GEMINI_API_KEY" in st.secrets:
    api_key = st.secrets["GEMINI_API_KEY"]
else:
    with st.sidebar:
        st.header("⚙️ सेटिंग्स")
        api_key = st.text_input("अपनी Google Gemini API Key डालें:", type="password")

# हर तरह के YouTube Link को सही करने का 100% पक्का फंक्शन
def clean_youtube_url(url):
    match = re.search(r'(?:v=|\/|youtu\.be\/|live\/|shorts\/)([0-9A-Za-z_-]{11})', url)
    if match:
        vid_id = match.group(1)
        return "https://youtube.com" + "watch?v=" + vid_id
    return None

# सीधे YouTube URL से Gemini द्वारा लेक्चर निचोड़ने का फंक्शन (Video Clipping सपोर्ट के साथ)
def analyze_youtube_directly(clean_url, task_prompt, api_key, start_sec=None, end_sec=None):
    client = genai.Client(api_key=api_key)
    
    full_prompt = f"""
    तुम एक एक्सपर्ट NEET/JEE टीचर हो। इस YouTube लेक्चर को पूरा ध्यान से देखो और सुनो। 
    तुम्हें इस लेक्चर की एक भी बारीक डिटेल, कॉन्सेप्ट, एक्सेप्शन (अपवाद) या फॉर्मूला छोड़े बिना इसे आसान Hinglish (हिंदी + इंग्लिश टर्म्स) में तैयार करना है।
    
    निर्देश: {task_prompt}
    """
    
    # अगर बड़ा लेक्चर है तो समय सीमा (offset) सेट करें
    if start_sec is not None and end_sec is not None:
        video_part = types.Part(
            file_data=types.FileData(file_uri=clean_url),
            video_metadata=types.VideoMetadata(
                start_offset=f"{start_sec}s",
                end_offset=f"{end_sec}s"
            )
        )
    else:
        video_part = types.Part(
            file_data=types.FileData(file_uri=clean_url)
        )
    
    response = client.models.generate_content(
        model='gemini-3.8-flash',
        contents=types.Content(
            parts=[video_part, types.Part(text=full_prompt)]
        )
    )
    return response.text

# मुख्य स्क्रीन इनपुट
youtube_url = st.text_input("🔗 YouTube लेक्चर का लिंक यहाँ पेस्ट करें:")

# लंबे लेक्चर के लिए हिस्सा चुनने का विकल्प
lecture_part = st.selectbox(
    "⏱️ लेक्चर की लंबाई चुनें (अगर 2 घंटे से लंबा है तो हिस्सा चुनें ताकि 400 एरर न आए):",
    [
        "पूरा लेक्चर एक साथ (2 घंटे तक के वीडियो के लिए)",
        "हिस्सा 1: शुरुआत से 2 घंटे तक (0:00 - 2:00)",
        "हिस्सा 2: 2 से 4 घंटे तक (2:00 - 4:00)",
        "हिस्सा 3: 4 से 6 घंटे तक (4:00 - 6:00)",
        "हिस्सा 4: 6 से 8 घंटे तक (6:00 - 8:00)",
        "हिस्सा 5: 8 से 10 घंटे तक (8:00 - 10:00)"
    ]
)

# समय को सेकंड में बदलने का हिसाब
time_map = {
    "पूरा लेक्चर एक साथ (2 घंटे तक के वीडियो के लिए)": (None, None),
    "हिस्सा 1: शुरुआत से 2 घंटे तक (0:00 - 2:00)": (0, 7200),
    "हिस्सा 2: 2 से 4 घंटे तक (2:00 - 4:00)": (7200, 14400),
    "हिस्सा 3: 4 से 6 घंटे तक (4:00 - 6:00)": (14400, 21600),
    "हिस्सा 4: 6 से 8 घंटे तक (6:00 - 8:00)": (21600, 28800),
    "हिस्सा 5: 8 से 10 घंटे तक (8:00 - 10:00)": (28800, 36000)
}
start_s, end_s = time_map[lecture_part]

if st.button("🚀 लेक्चर को निचोड़ें (Extract All Details)", type="primary"):
    if not api_key:
        st.error("⚠️ कृपया पहले Streamlit Secrets या Sidebar में अपनी Gemini API Key डालें!")
    elif not youtube_url:
        st.error("⚠️ कृपया YouTube लेक्चर का लिंक पेस्ट करें!")
    else:
        clean_url = clean_youtube_url(youtube_url)
        if not clean_url:
            st.error("❌ यह सही YouTube लिंक नहीं लग रहा है। कृपया दोबारा चेक करें।")
        else:
            st.session_state['clean_url'] = clean_url
            st.session_state['start_s'] = start_s
            st.session_state['end_s'] = end_s
            st.success(f"✅ लिंक सेट हो गया ({clean_url})! अब नीचे किसी भी बटन पर क्लिक करें।")

# अगर लिंक सेट हो गया है, तो 4 टैब्स दिखाएं
if 'clean_url' in st.session_state:
    tab1, tab2, tab3, tab4 = st.tabs([
        "📖 कम्प्लीट नोट्स", 
        "⚡ फॉर्मूला और ट्रिक्स", 
        "🎯 प्रैक्टिस क्विज़ (MCQs)", 
        "💬 AI डाउट टीचर"
    ])
    
    with tab1:
        st.subheader("पूरे लेक्चर के विस्तृत नोट्स")
        if st.button("नोट्स जनरेट करें", key="btn_notes"):
            with st.spinner("AI लेक्चर को देखकर और सुनकर नोट्स लिख रहा है (30-50 सेकंड लग सकते हैं)..."):
                try:
                    prompt = "इस लेक्चर के हिस्से के हर एक टॉपिक, सब-टॉपिक, डेफिनिशन, और टीचर द्वारा बताए गए हर महत्वपूर्ण पॉइंट के डिटेल्ड, स्ट्रक्चर्ड बुलेट-पॉइंट नोट्स बनाओ। कोई भी कॉन्सेप्ट छूटना नहीं चाहिए।"
                    notes = analyze_youtube_directly(
                        st.session_state['clean_url'], prompt, api_key,
                        st.session_state['start_s'], st.session_state['end_s']
                    )
                    st.session_state['notes'] = notes
                except Exception as e:
                    st.error(f"एरर आया: {e}")
        
        if 'notes' in st.session_state:
            st.markdown(st.session_state['notes'])
            st.download_button("📥 नोट्स डाउनलोड करें (.txt)", st.session_state['notes'], file_name="Lecture_Notes.txt")

    with tab2:
        st.subheader("सभी फॉर्मूले, शॉर्टकट्स और अपवाद (Exceptions)")
        if st.button("फॉर्मूला शीट बनाएं", key="btn_formulas"):
            with st.spinner("सभी ट्रिक्स और फॉर्मूले निकाले जा रहे हैं..."):
                try:
                    prompt = "इस लेक्चर में बताए गए सभी फॉर्मूले, शॉर्टकट ट्रिक्स, याद रखने वाली बातें, और खासकर सभी Exceptions (अपवाद) की एक अलग और साफ लिस्ट बनाओ।"
                    formulas = analyze_youtube_directly(
                        st.session_state['clean_url'], prompt, api_key,
                        st.session_state['start_s'], st.session_state['end_s']
                    )
                    st.session_state['formulas'] = formulas
                except Exception as e:
                    st.error(f"एरर आया: {e}")
                
        if 'formulas' in st.session_state:
            st.markdown(st.session_state['formulas'])

    with tab3:
        st.subheader("लेक्चर पर आधारित टेस्ट (Active Recall)")
        if st.button("15 कठिन MCQs बनाएं", key="btn_quiz"):
            with st.spinner("टेस्ट तैयार हो रहा है..."):
                try:
                    prompt = "इस लेक्चर के सबसे महत्वपूर्ण कॉन्सेप्ट्स पर आधारित 15 कठिन और एग्जाम-लेवल Multiple Choice Questions (MCQs) बनाओ। हर सवाल के बाद उसका सही जवाब और छोटा कारण (Explanation) भी लिखो।"
                    quiz = analyze_youtube_directly(
                        st.session_state['clean_url'], prompt, api_key,
                        st.session_state['start_s'], st.session_state['end_s']
                    )
                    st.session_state['quiz'] = quiz
                except Exception as e:
                    st.error(f"एरर आया: {e}")
                
        if 'quiz' in st.session_state:
            st.markdown(st.session_state['quiz'])

    with tab4:
        st.subheader("इस लेक्चर से जुड़ा कोई भी डाउट पूछें")
        user_doubt = st.text_input("अपना सवाल लिखें:")
        if st.button("जवाब पूछें", key="btn_doubt"):
            if user_doubt:
                with st.spinner("टीचर जवाब सोच रहे हैं..."):
                    try:
                        prompt = f"इस वीडियो लेक्चर के आधार पर छात्र के इस डाउट को बहुत सरल भाषा और उदाहरण के साथ समझाओ: {user_doubt}"
                        answer = analyze_youtube_directly(
                            st.session_state['clean_url'], prompt, api_key,
                            st.session_state['start_s'], st.session_state['end_s']
                        )
                        st.info(answer)
                    except Exception as e:
                        st.error(f"एरर आया: {e}")
                        
