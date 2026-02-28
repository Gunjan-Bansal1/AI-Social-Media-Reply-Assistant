import sys
import os
import json
import time
import uuid
from datetime import datetime

# ------------------ FIX PYTHON PATH ------------------
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# ------------------ IMPORTS ------------------
import streamlit as st
import database as db
import youtube_client as yt

# Force reload modules to ensure sync across development changes
import importlib
importlib.reload(db)
importlib.reload(yt)

from chains.understanding_chain import understand_tweet
from chains.intent_chain import classify_intent
from chains.reply_chain import generate_reply
from chains.language_chain import detect_language

# Reload chains
import chains.understanding_chain
import chains.intent_chain
import chains.reply_chain
import chains.language_chain
importlib.reload(chains.understanding_chain)
importlib.reload(chains.intent_chain)
importlib.reload(chains.reply_chain)
importlib.reload(chains.language_chain)

# ------------------ DATABASE INIT ------------------
db.init_db()

# ------------------ SESSION STATE INIT ------------------
if "current_comment" not in st.session_state:
    st.session_state.current_comment = None

if "history" not in st.session_state:
    st.session_state.history = []

if "last_action_status" not in st.session_state:
    st.session_state.last_action_status = None

if "edit_mode" not in st.session_state:
    st.session_state.edit_mode = False

if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = {}

# ------------------ CONFIG & CSS ------------------
st.set_page_config(
    page_title="Relay | AI Reply Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* Global Font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Message Boxes */
    .original-comment-box {
        background-color: #f0f9ff; /* Light Blue */
        padding: 20px;
        border-radius: 8px;
        border: 1px solid #bae6fd;
        margin-bottom: 20px;
        color: #0f172a;
        font-size: 1.05rem;
    }
    
    .reply-box {
        background-color: #f0fdf4; /* Light Green */
        padding: 20px;
        border-radius: 8px;
        border: 1px solid #bbf7d0;
        margin-bottom: 20px;
        color: #064e3b;
        font-size: 1.05rem;
    }

    .context-box {
        background-color: #f1f5f9; /* Slate 100 */
        padding: 15px;
        border-radius: 6px;
        border-left: 4px solid #64748b;
        color: #334155;
    }

    /* Metric Containers */
    .metric-box {
        background-color: #f8fafc;
        padding: 10px;
        border-radius: 6px;
        border: 1px solid #e2e8f0;
        text-align: center;
        margin-bottom: 10px;
    }
    .metric-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: #1e293b;
    }
    .metric-label {
        font-size: 0.8rem;
        color: #64748b;
    }
    
    /* Hide Streamlit components */
    header {visibility: hidden;}
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Button Tweaks */
    .stButton button {
        border-radius: 6px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# ------------------ HELPER FUNCTIONS ------------------
def fetch_youtube_comments():
    """Fetch from YT and insert ONLY new comments into DB"""
    with st.spinner("📥 Checking YouTube for new comments..."):
        result = yt.fetch_latest_comments()
        
        if result == "AUTH_FAILED":
            st.error("🔑 YouTube Session Expired.")
            return 0
        elif result == "QUOTA_EXCEEDED":
            st.error("📉 API Quota Exceeded.")
            return 0
        elif isinstance(result, list):
            new_inserted_count = 0
            for c in result:
                # Strictly insert new rows. DB handles skipping duplicates via PRIMARY KEY.
                if db.add_comment(
                    c['comment_id'], 
                    c['video_id'], 
                    c['text'], 
                    author_name=c.get('author'), 
                    published_at=c.get('published_at'),
                    status='pending' # All new comments start as pending
                ):
                    new_inserted_count += 1
            
            st.session_state.last_action_status = f"📥 Fetched {len(result)} comments. {new_inserted_count} new entries added to DB."
            return new_inserted_count
        return 0

def process_all_pending():
    """Run analysis for ALL pending comments strictly from DB rows"""
    pending = db.get_pending_comments()
    # Filter for comments that don't have a generated reply yet
    unprocessed = [c for c in pending if not c.get('generated_reply')]
    
    if unprocessed:
        with st.spinner(f"🤖 AI processing {len(unprocessed)} comments..."):
            for comment in unprocessed:
                process_current_comment(comment)
    
    st.session_state.last_action_status = f"✅ Processed {len(unprocessed)} comments strictly from DB queue."

def process_current_comment(comment, force_refresh=False):
    """Run the analysis pipeline or use cached result"""
    text = comment['original_text']
    comment_id = comment['comment_id']
    
    # Skip cache check if force_refresh is True
    if not force_refresh:
        # Check if we already have this in session state
        if st.session_state.analysis_result.get("comment_id") == comment_id:
            return

        # Check if we have results in the comment object (from DB)
        if comment.get('generated_reply') and comment.get('intent'):
            st.session_state.analysis_result = {
                "comment_id": comment_id,
                "message": text,
                "language": comment.get('language'),
                "meaning": comment.get('meaning'),
                "intent": comment.get('intent'),
                "reply": comment.get('generated_reply'),
            }
            return

    # Otherwise, run the full pipeline
    language = detect_language(text)
    intent = classify_intent(text)
    meaning = understand_tweet(text)
    reply = generate_reply(comment_text=text, detected_language=language, detected_intent=intent)

    st.session_state.analysis_result = {
        "comment_id": comment_id,
        "message": text,
        "language": language,
        "meaning": meaning,
        "intent": intent,
        "reply": reply,
    }
    
    db.update_comment_status(
        comment_id, 
        'pending', 
        generated_reply=reply,
        intent=intent,
        language=language,
        meaning=meaning
    )

def submit_decision(action, final_reply=None, approval_type=None):
    comment = st.session_state.current_comment
    comment_id = comment['comment_id']
    approved_at = datetime.now().isoformat()
    
    if action == "APPROVE":
        res = yt.post_reply(comment_id, final_reply)
        if res:
            db.update_comment_status(comment_id, 'replied', final_reply=final_reply, approval_type=approval_type, approved_at=approved_at)
            st.session_state.last_action_status = "✅ Reply posted to YouTube successfully!"
        else:
            st.session_state.last_action_status = "❌ Failed to publish reply."
    elif action == "REJECT":
        db.update_comment_status(comment_id, 'rejected', approval_type=approval_type, approved_at=approved_at)
        st.session_state.last_action_status = "🗑️ Comment rejected."
    else:
        st.session_state.last_action_status = "⚠️ Error in processing."

    st.session_state.current_comment = None
    st.session_state.analysis_result = {}
    st.session_state.edit_mode = False
    st.rerun()

# ------------------ SIDEBAR ------------------
with st.sidebar:
    st.subheader("YouTube Integration")
    
    if st.button("🔄 Fetch New Comments", type="primary", use_container_width=True):
        # Step 1: Fetch and Insert Stage
        new_count = fetch_youtube_comments()
        
        # Step 2: Processing Stage (strictly from DB rows)
        process_all_pending()
        
        st.rerun()

    st.divider()
    
    st.subheader("Manual Input")
    with st.expander("✍️ Analyze Custom Text", expanded=False):
        manual_input = st.text_area("Paste text here...", height=100)
        if st.button("⚡ Process Manual", use_container_width=True):
            if manual_input.strip():
                manual_id = f"manual_{uuid.uuid4().hex[:8]}"
                db.add_comment(manual_id, "manual", manual_input.strip(), author_name="Manual User", published_at=datetime.now().isoformat())
                st.session_state.last_action_status = "✅ Added manual text to queue."
                st.rerun()

    st.divider()
    
    # Queue Count
    pending_list = db.get_pending_comments()
    st.markdown("##### Pending in Queue")
    st.markdown(f"<h1 style='margin:0; font-size: 3rem; color: #FFFFFF;'>{len(pending_list)}</h1>", unsafe_allow_html=True)

    if st.button("🗑️ Clear Cache", use_container_width=True):
        st.session_state.current_comment = None
        st.session_state.analysis_result = {}
        st.session_state.last_action_status = None
        st.session_state.edit_mode = False
        st.rerun()

    st.divider()
    
    # Metrics
    st.markdown("#### 📊 Moderator Metrics")
    metrics = db.get_moderator_metrics()
    
    m1, m2 = st.columns(2)
    with m1:
        st.markdown(f"<div class='metric-box'><div class='metric-value'>{metrics['total_processed']}</div><div class='metric-label'>Processed</div></div>", unsafe_allow_html=True)
        st.markdown(f"**AI Accepted**<br><span style='font-size:1.2rem'>{metrics['ai_acceptance_rate']:.1f}%</span>", unsafe_allow_html=True)
        st.markdown(f"**Rejection Rate**<br><span style='font-size:1.2rem'>{metrics['rejection_rate']:.1f}%</span>", unsafe_allow_html=True)
    with m2:
        st.markdown(f"<div class='metric-box'><div class='metric-value'>{metrics['comments_today']}</div><div class='metric-label'>Today</div></div>", unsafe_allow_html=True)
        st.markdown(f"**Human Edited**<br><span style='font-size:1.2rem'>{metrics.get('human_edit_rate', 0):.1f}%</span>", unsafe_allow_html=True)
        st.markdown(f"**Avg Resp Time**<br><span style='font-size:1.2rem'>{metrics['avg_response_time']}m</span>", unsafe_allow_html=True)

# ------------------ MAIN CONTENT ------------------

st.title("🤖 AI Social Media Reply Assistant")
st.markdown("Automatically fetch YouTube comments, generate AI replies, and approve them.")

# Status Banner
if st.session_state.last_action_status:
    if "✅" in st.session_state.last_action_status:
        st.success(st.session_state.last_action_status)
    elif "❌" in st.session_state.last_action_status:
        st.error(st.session_state.last_action_status)
    else:
        st.info(st.session_state.last_action_status)

# Logic
pending_comments = db.get_pending_comments()

if not pending_comments:
    st.markdown("""
    <div style='text-align: center; padding: 50px; background: white; border-radius: 12px; border: 1px solid #e5e7eb; margin-top: 20px;'>
        <h3>🎉 All caught up!</h3>
        <p style='color: gray;'>No pending comments to process.</p>
    </div>
    """, unsafe_allow_html=True)
else:
    current = pending_comments[0]
    st.session_state.current_comment = current
    
    # Trigger Analysis if needed
    if st.session_state.analysis_result.get("comment_id") != current['comment_id']:
        # If the database already has the analysis, process_current_comment will just load it
        # Otherwise it will show the spinner and process it
        if not current.get('generated_reply'):
            with st.spinner("Analyzing content..."):
                process_current_comment(current)
                st.rerun()
        else:
            # Load cached result from DB into session state
            process_current_comment(current)
            st.rerun()

    res = st.session_state.analysis_result
    
    # Metadata
    author = current.get('author_name') or "Viewer"
    
    # Layout: 2 Columns
    col_left, col_right = st.columns([1, 1], gap="large")
    
    with col_left:
        st.markdown("### 📌 Original Comment")
        st.markdown(f"""<div class="original-comment-box">{res['message']}</div>""", unsafe_allow_html=True)
        
        # Regenerate Button
        if st.button("🔄 Regenerate Analysis", use_container_width=True, help="Force AI to re-analyze this comment"):
            with st.spinner("Re-analyzing..."):
                process_current_comment(current, force_refresh=True)
                st.session_state.last_action_status = "✨ Analysis regenerated with latest rules."
                st.rerun()

        st.markdown("#### AI Analysis")
        st.markdown(f"**Intent:** <span style='color:#3b82f6'>{res['intent']}</span> &nbsp;&nbsp; **Language:** <span style='color:#10b981'>{res['language']}</span>", unsafe_allow_html=True)
        
        st.markdown("""<div class="context-box"><strong>Context Summary:</strong><br>""" + res['meaning'] + "</div>", unsafe_allow_html=True)
        
        st.caption(f"Source: YouTube | ID: {current['comment_id']}")

    with col_right:
        st.markdown("### 📝 Proposed AI Reply") # Using 📝 for the pencil/edit icon concept
        
        if not st.session_state.edit_mode:
            st.markdown(f"""<div class="reply-box">{res['reply']}</div>""", unsafe_allow_html=True)
            
            # Action Buttons
            b1, b2, b3 = st.columns([2, 1, 1])
            with b1:
                if st.button("✅ Approve & Post", type="primary", use_container_width=True):
                    submit_decision("APPROVE", res["reply"], "AUTO_APPROVED")
            with b2:
                if st.button("✏️ Edit Reply", use_container_width=True):
                    st.session_state.edit_mode = True
                    st.rerun()
            with b3:
                if st.button("❌ Reject", use_container_width=True):
                    submit_decision("REJECT", None, "REJECTED")
                    
        else:
            # Edit Mode
            edited_text = st.text_area("Edit Reply", value=res["reply"], height=150)
            
            eb1, eb2 = st.columns(2)
            with eb1:
                if st.button("🚀 Approve Edit", type="primary", use_container_width=True):
                    submit_decision("APPROVE", edited_text, "HUMAN_EDITED")
            with eb2:
                if st.button("🔙 Cancel", use_container_width=True):
                    st.session_state.edit_mode = False
                    st.rerun()

