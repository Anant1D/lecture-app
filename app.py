import streamlit as st
from youtube_transcript_api import YouTubeTranscriptApi
from urllib.parse import urlparse, parse_qs
import google.generativeai as genai

# पेज का सेटअप (मोबाइल और लैपटॉप दोनों के लिए बेस्ट)
st.set_page_config(page_title="Lecture Nichod AI", page_icon="🧠", layout="wide")

st.title("🧠 Lecture Nichod AI")
st.caption("8-10 घंटे के लेक्चर को निचोड़ कर 30 मिनट के कम्प्लीट नोट्स, ट्रिक्स और क्विज़ बनाएं!")

# साइडबार में API Key और सेटिंग्स
with st.sidebar:
    st.header("⚙️ सेटिंग्स")
    api_key = st.text_input("अपनी Google Gemini API Key डालें:", type="password")
    st.markdown("[फ्री API Key यहाँ से बनाएं (Google AI Studio)](https://google.com)")
    st.info("💡 टिप: YouTube लेक्चर में Captions (CC) ऑन होने चाहिए।")

# YouTube Video ID निकालने का फंक्शन
def get_video_id(url):
    parsed_url = urlparse(url)
    if parsed_url.hostname == 'youtu.be':
        return parsed_url.path[1:]
    if parsed_url.hostname in ('https://youtube.com', 'youtube.com', 'https://youtube.com'):
        if parsed_url.path == '/watch':
            return parse_qs(parsed_url.query)['v'][0]
        if parsed_url.path[:7] == '/embed/':
            return parsed_url.path.split('/')[2]
        if parsed_url.path[:3] == '/v/':
            return parsed_url.path.split('/')[2]
    return None

# लेक्चर की पूरी ट्रांसक्रिप्ट (बातें) निकालने का फंक्शन
def fetch_transcript(video_id):
    try:
        # हिंदी और इंग्लिश दोनों सबटाइटल्स चेक करेगा
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id, languages=['hi', 'en'])
        full_text = " ".join([item['text'] for item in transcript_list])
        return full_text
    except Exception as e:
        return None

# AI से लेक्चर का निचोड़ निकालने का फंक्शन
def analyze_lecture(transcript, task_prompt, api_key):
    genai.configure(api_key=api_key)
    # Gemini 2.5 Flash बड़े से बड़े लेक्चर को एक बार में पढ़ सकता है
    model = genai.GenerativeModel('gemini-2.5-flash')
    full_prompt = f"""
    तुम एक एक्सपर्ट टीचर हो। नीचे एक लंबे लेक्चर की पूरी ट्रांसक्रिप्ट दी गई है। 
    तुम्हें इस लेक्चर की एक भी बारीक डिटेल, कॉन्सेप्ट, एक्सेप्शन (अपवाद) या फॉर्मूला छोड़े बिना इसे आसान Hinglish (हिंदी + इंग्लिश टर्म्स) में तैयार करना है।
    
    निर्देश: {task_prompt}
    
    लेक्चर ट्रांसक्रिप्ट:
    {transcript}
    """
    response = model.generate_content(full_prompt)
    return response.text

# मुख्य स्क्रीन इनपुट
youtube_url = st.text_input("🔗 YouTube लेक्चर का लिंक यहाँ पेस्ट करें:")

if st.button("🚀 लेक्चर को निचोड़ें (Extract All Details)", type="primary"):
    if not api_key:
        st.error("⚠️ कृपया पहले बाईं तरफ (Sidebar) में अपनी Gemini API Key डालें!")
    elif not youtube_url:
        st.error("⚠️ कृपया YouTube लेक्चर का लिंक पेस्ट करें!")
    else:
        video_id = get_video_id(youtube_url)
        if not video_id:
            st.error("❌ यह सही YouTube लिंक नहीं लग रहा है। कृपया दोबारा चेक करें।")
        else:
            with st.spinner("⏳ लेक्चर की सारी बातें निकाली जा रही हैं (10 घंटे के लेक्चर में 15-20 सेकंड लग सकते हैं)..."):
                transcript = fetch_transcript(video_id)
                
                if not transcript:
                    st.error("❌ इस वीडियो के सबटाइटल्स (Captions) उपलब्ध नहीं हैं। कोई ऐसा लेक्चर चुनें जिसमें CC उपलब्ध हो।")
                else:
                    st.session_state['transcript'] = transcript
                    st.success(f"✅ लेक्चर सफलतापूर्वक पढ़ लिया गया! (कुल शब्द: {len(transcript.split())})")

# अगर लेक्चर लोड हो गया है, तो 4 टैब्स दिखाएं
if 'transcript' in st.session_state:
    tab1, tab2, tab3, tab4 = st.tabs([
        "📖 कम्प्लीट नोट्स", 
        "⚡ फॉर्मूला और ट्रिक्स", 
        "🎯 प्रैक्टिस क्विज़ (MCQs)", 
        "💬 AI डाउट टीचर"
    ])
    
    with tab1:
        st.subheader("पूरे लेक्चर के विस्तृत नोट्स")
        if st.button("नोट्स जनरेट करें", key="btn_notes"):
            with st.spinner("AI नोट्स लिख रहा है..."):
                prompt = "इस पूरे लेक्चर के हर एक टॉपिक, सब-टॉपिक, डेफिनिशन, और टीचर द्वारा बताए गए हर महत्वपूर्ण पॉइंट के डिटेल्ड, स्ट्रक्चर्ड बुलेट-पॉइंट नोट्स बनाओ। कोई भी कॉन्सेप्ट छूटना नहीं चाहिए।"
                notes = analyze_lecture(st.session_state['transcript'], prompt, api_key)
                st.session_state['notes'] = notes
        
        if 'notes' in st.session_state:
            st.markdown(st.session_state['notes'])
            st.download_button("📥 नोट्स डाउनलोड करें (.txt)", st.session_state['notes'], file_name="Lecture_Notes.txt")

    with tab2:
        st.subheader("सभी फॉर्मूले, शॉर्टकट्स और अपवाद (Exceptions)")
        if st.button("फॉर्मूला शीट बनाएं", key="btn_formulas"):
            with st.spinner("सभी ट्रिक्स और फॉर्मूले निकाले जा रहे हैं..."):
                prompt = "इस लेक्चर में बताए गए सभी फॉर्मूले, शॉर्टकट ट्रिक्स, याद रखने वाली बातें, और खासकर सभी Exceptions (अपवाद) की एक अलग और साफ लिस्ट बनाओ।"
                formulas = analyze_lecture(st.session_state['transcript'], prompt, api_key)
                st.session_state['formulas'] = formulas
                
        if 'formulas' in st.session_state:
            st.markdown(st.session_state['formulas'])

    with tab3:
        st.subheader("लेक्चर पर आधारित टेस्ट (Active Recall)")
        if st.button("15 कठिन MCQs बनाएं", key="btn_quiz"):
            with st.spinner("टेस्ट तैयार हो रहा है..."):
                prompt = "इस लेक्चर के सबसे महत्वपूर्ण कॉन्सेप्ट्स पर आधारित 15 कठिन और एग्जाम-लेवल Multiple Choice Questions (MCQs) बनाओ। हर सवाल के बाद उसका सही जवाब और छोटा कारण (Explanation) भी लिखो।"
                quiz = analyze_lecture(st.session_state['transcript'], prompt, api_key)
                st.session_state['quiz'] = quiz
                
        if 'quiz' in st.session_state:
            st.markdown(st.session_state['quiz'])

    with tab4:
        st.subheader("इस लेक्चर से जुड़ा कोई भी डाउट पूछें")
        user_doubt = st.text_input("अपना सवाल लिखें (जैसे: 'सर ने वो वाला अपवाद क्यों बताया था?'):")
        if st.button("जवाब पूछें", key="btn_doubt"):
            if user_doubt:
                with st.spinner("टीचर जवाब सोच रहे हैं..."):
                    prompt = f"लेक्चर के आधार पर छात्र के इस डाउट को बहुत सरल भाषा और उदाहरण के साथ समझाओ: {user_doubt}"
                    answer = analyze_lecture(st.session_state['transcript'], prompt, api_key)
                    st.info(answer)
      
