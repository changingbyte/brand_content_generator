"""
Brand Content Generator - Main Streamlit Application

Complete UI for brand content generation with Instagram posts and reels.
"""

import logging
import os
import json
import io
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List

import streamlit as st

from utils.logger import setup_logging
from gemini_client import GeminiClient

setup_logging()
log = logging.getLogger(__name__)

# Import utilities
import utils.brand_storage as brand_storage
import utils.brand_analyzer as brand_analyzer
import utils.content_calendar as content_calendar
import utils.content_generator as content_generator
import utils.content_editor as content_editor
import utils.topic_brainstorm as topic_brainstorm
import utils.platform_formatter as platform_formatter
import utils.auto_scheduler as auto_scheduler

# Page configuration
st.set_page_config(
    page_title="Brand Content Generator",
    page_icon="📱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Beautiful CSS styling (similar to existing app)
st.markdown("""
<style>
    .main-title {
        font-size: 4rem;
        font-weight: 800;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin: 0;
        padding: 1rem 0;
    }
    
    .subtitle {
        text-align: center;
        font-size: 1.3rem;
        color: #666;
        margin-top: -1rem;
        margin-bottom: 2rem;
    }
    
    .stButton>button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 1.5rem;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize session state variables."""
    defaults = {
        'gemini_client': None,
        'current_brand': None,
        'current_campaign': None,
        'brand_config': None,
        'campaign_config': None,
        'calendar': None,
        'page': 'dashboard',
        'api_key_set': False
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def check_api_key():
    """Check if Gemini API key is set."""
    return os.getenv('GEMINI_API_KEY') or st.session_state.get('api_key')


def main_dashboard():
    """Main dashboard page."""
    st.markdown('<h1 class="main-title">📱 Brand Content Generator</h1>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Create Instagram posts and reels for your brand campaigns</p>', unsafe_allow_html=True)
    
    # Status check
    api_key = check_api_key()
    brands = brand_storage.list_brands()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        status = "✅ Ready" if api_key else "❌ Missing"
        st.metric("API Key", status)
    
    with col2:
        st.metric("Brands", len(brands))
    
    with col3:
        total_campaigns = sum(len(brand_storage.list_campaigns(b)) for b in brands)
        st.metric("Campaigns", total_campaigns)
    
    st.divider()
    
    # Quick actions
    st.header("🚀 Quick Actions")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("⚙️ Setup API Key", use_container_width=True):
            st.session_state.page = "api_setup"
            st.rerun()
    
    with col2:
        if st.button("🏢 Create Brand", use_container_width=True):
            st.session_state.page = "brand_setup"
            st.rerun()
    
    with col3:
        if st.button("📅 Create Campaign", use_container_width=True):
            st.session_state.page = "campaign_setup"
            st.rerun()
    
    with col4:
        if st.button("💡 Topic Brainstorm", use_container_width=True):
            st.session_state.page = "topic_brainstorm"
            st.rerun()
    
    st.divider()

    st.subheader("🔍 Search Campaigns")
    
    search_query = st.text_input("Search campaigns", placeholder="Type brand or campaign name...")

    if search_query and search_query.strip():
        campaigns = brand_storage.search_campaigns(search_query)
        st.write(f"**Found:** {len(campaigns)} campaign(s)")
        if campaigns:
            for brand, campaign in campaigns:
                if st.button(f"Open {campaign} ({brand})", key=f"open_sr_{brand}_{campaign}"):
                    st.session_state.current_brand = brand
                    st.session_state.current_campaign = campaign
                    st.session_state.page = "content_calendar"
                    st.rerun()
        else:
            st.info("No campaigns match your search.")
    else:
        st.caption("Enter a search term above to find campaigns by brand or campaign name.")

    st.divider()
    st.subheader("Create Content Calendar")
    with col1:
        if st.button("Create Content Calendar", use_container_width=True):
            st.session_state.page = "content_calendar"
            st.rerun()
    

    # Recent brands
    if brands:
        st.header("📁 Your Brands")
        for brand in brands[:5]:
            with st.expander(f"🏢 {brand}"):
                campaigns = brand_storage.list_campaigns(brand)
                st.write(f"**Campaigns:** {len(campaigns)}")
                if campaigns:
                    for campaign in campaigns:
                        if st.button(f"Open {campaign}", key=f"open_{brand}_{campaign}"):
                            st.session_state.current_brand = brand
                            st.session_state.current_campaign = campaign
                            st.session_state.page = "campaign_view"
                            st.rerun()


def api_setup_page():
    """API key setup page."""
    st.markdown('<h1 class="main-title">⚙️ API Setup</h1>', unsafe_allow_html=True)
    
    api_key = check_api_key()
    
    if api_key:
        st.success("✅ API Key is set!")
        st.info(f"Key: {api_key[:10]}...{api_key[-4:]}")
        
        if st.button("🔄 Change API Key"):
            st.session_state.api_key = None
            if 'GEMINI_API_KEY' in os.environ:
                del os.environ['GEMINI_API_KEY']
            st.rerun()
        
        # Test connection
        if st.button("🔍 Test Connection"):
            try:
                client = GeminiClient()
                models = client.list_available_models()
                if models:
                    st.success(f"✅ Connected! Available models: {len(models)}")
                    st.session_state.gemini_client = client
                else:
                    st.warning("⚠️ Connected but no models available")
            except Exception as e:
                st.error(f"❌ Connection failed: {e}")
    else:
        st.warning("⚠️ API Key not set")
        api_key_input = st.text_input("Enter your Gemini API Key:", type="password", placeholder="AIza...")
        
        if st.button("💾 Save API Key"):
            if api_key_input:
                os.environ['GEMINI_API_KEY'] = api_key_input
                st.session_state.api_key = api_key_input
                st.success("✅ API Key saved!")
                st.rerun()
            else:
                st.error("Please enter a valid API key")
    
    if st.button("🏠 Back to Dashboard"):
        st.session_state.page = "dashboard"
        st.rerun()


def brand_setup_page():
    """Brand onboarding page."""
    st.markdown('<h1 class="main-title">🏢 Brand Setup</h1>', unsafe_allow_html=True)
    
    with st.form("brand_form"):
        st.subheader("Brand Information")
        
        brand_name = st.text_input("Brand Name *", placeholder="Enter your brand name")
        brand_description = st.text_area("Brand Description *", placeholder="Describe your brand, values, and target audience...", height=150)
        website_url = st.text_input("Website URL (optional)", placeholder="https://example.com")
        
        st.subheader("Brand Assets")
        logo_file = st.file_uploader("Upload Logo (PNG/JPG)", type=['png', 'jpg', 'jpeg'])
        
        col1, col2 = st.columns(2)
        with col1:
            submit = st.form_submit_button("💾 Create Brand", type="primary", use_container_width=True)
        with col2:
            cancel = st.form_submit_button("❌ Cancel", use_container_width=True)
        
        if submit:
            if not brand_name or not brand_description:
                st.error("Please fill in all required fields")
            else:
                with st.spinner("Creating brand profile..."):
                    try:
                        # Create brand folder structure
                        brand_folder = brand_storage.ensure_brand_structure(brand_name)
                        
                        # Save logo if provided
                        logo_path = None
                        if logo_file:
                            logo_bytes = logo_file.read()
                            logo_path = brand_storage.save_logo(brand_name, logo_file.name, logo_bytes)
                            
                            # Analyze logo
                            logo_data = brand_analyzer.analyze_logo(str(logo_path))
                        else:
                            logo_data = {}
                        
                        # Analyze website if provided
                        website_data = {}
                        if website_url:
                            website_data = brand_analyzer.analyze_website(website_url)
                        
                        # Create brand profile
                        brand_profile = brand_analyzer.create_brand_profile(logo_data, website_data, brand_description)
                        
                        # Create brand config
                        brand_config = {
                            "brand_name": brand_name,
                            "description": brand_description,
                            "website_url": website_url or "",
                            "logo_path": str(logo_path) if logo_path else "",
                            **brand_profile
                        }
                        
                        # Save brand config
                        brand_storage.save_brand_config(brand_name, brand_config)
                        log.info("Brand created: %s", brand_name)
                        st.success(f"✅ Brand '{brand_name}' created successfully!")
                        st.session_state.current_brand = brand_name
                        st.session_state.brand_config = brand_config
                        
                        if st.button("Continue to Campaign Setup"):
                            st.session_state.page = "campaign_setup"
                            st.rerun()
                    
                    except Exception as e:
                        log.exception("Error creating brand %s: %s", brand_name, e)
                        st.error(f"Error creating brand: {e}")
        
        if cancel:
            st.session_state.page = "dashboard"
            st.rerun()
    
    if st.button("🏠 Back to Dashboard"):
        st.session_state.page = "dashboard"
        st.rerun()


def campaign_setup_page():
    """Campaign setup page."""
    st.markdown('<h1 class="main-title">📅 Campaign Setup</h1>', unsafe_allow_html=True)
    
    brands = brand_storage.list_brands()
    
    if not brands:
        st.warning("⚠️ Please create a brand first!")
        if st.button("Create Brand"):
            st.session_state.page = "brand_setup"
            st.rerun()
        return
    
    selected_brand = st.selectbox("Select Brand", brands, index=0 if st.session_state.current_brand in brands else 0)
    
    if selected_brand:
        st.session_state.current_brand = selected_brand
        brand_config = brand_storage.load_brand_config(selected_brand)
        st.session_state.brand_config = brand_config
    
    with st.form("campaign_form"):
        st.subheader("Campaign Details")
        
        campaign_name = st.text_input("Campaign Name *", placeholder="30-Day Instagram Campaign")
        objective = st.selectbox("Campaign Objective *", 
                               ["Awareness", "Engagement", "Conversion", "Education", "Brand Building"])
        target_audience = st.text_input("Target Audience *", placeholder="e.g., Young professionals, 25-35")
        
        st.subheader("Campaign Duration")
        start_date = st.date_input("Start Date *", value=datetime.now().date())
        total_days = st.number_input("Campaign Duration (days)", min_value=1, max_value=90, value=30)
        
        st.subheader("Campaign Details")
        key_messages = st.text_area("Key Messages (one per line)", placeholder="Message 1\nMessage 2\nMessage 3", height=100)
        cta = st.text_input("Call to Action", placeholder="Visit our website, Follow us, etc.")
        
        col1, col2 = st.columns(2)
        with col1:
            submit = st.form_submit_button("💾 Create Campaign", type="primary", use_container_width=True)
        with col2:
            cancel = st.form_submit_button("❌ Cancel", use_container_width=True)
        
        if submit:
            if not campaign_name or not objective or not target_audience:
                st.error("Please fill in all required fields")
            else:
                with st.spinner("Creating campaign..."):
                    try:
                        # Create campaign structure
                        campaign_folder = brand_storage.ensure_campaign_structure(selected_brand, campaign_name)
                        
                        # Parse key messages
                        key_messages_list = [m.strip() for m in key_messages.split('\n') if m.strip()] if key_messages else []
                        
                        # Create campaign config
                        campaign_config = {
                            "campaign_name": campaign_name,
                            "objective": objective,
                            "target_audience": target_audience,
                            "duration": {
                                "start_date": start_date.strftime("%Y-%m-%d"),
                                "end_date": (start_date + timedelta(days=total_days-1)).strftime("%Y-%m-%d"),
                                "total_days": total_days
                            },
                            "key_messages": key_messages_list,
                            "call_to_action": cta or ""
                        }
                        
                        # Create empty calendar
                        calendar = content_calendar.create_empty_calendar(
                            start_date.strftime("%Y-%m-%d"), total_days
                        )
                        campaign_config["content_schedule"] = calendar
                        
                        # Save campaign config
                        brand_storage.save_campaign_config(selected_brand, campaign_name, campaign_config)
                        log.info("Campaign created: %s for brand %s", campaign_name, selected_brand)
                        st.success(f"✅ Campaign '{campaign_name}' created successfully!")
                        st.session_state.current_campaign = campaign_name
                        st.session_state.campaign_config = campaign_config
                        st.session_state.calendar = calendar
                        
                        if st.button("Continue to Content Calendar"):
                            st.session_state.page = "content_calendar"
                            st.rerun()
                    
                    except Exception as e:
                        log.exception("Error creating campaign %s: %s", campaign_name, e)
                        st.error(f"Error creating campaign: {e}")
        
        if cancel:
            st.session_state.page = "dashboard"
            st.rerun()
    
    if st.button("🏠 Back to Dashboard"):
        st.session_state.page = "dashboard"
        st.rerun()


def content_calendar_page():
    """Content calendar scheduling page."""
    st.markdown('<h1 class="main-title">📅 Content Calendar</h1>', unsafe_allow_html=True)
    
    if not st.session_state.current_brand or not st.session_state.current_campaign:
        st.warning("⚠️ Please select a brand and campaign first!")
        if st.button("Go to Campaign Setup"):
            st.session_state.page = "campaign_setup"
            st.rerun()
        return
    
    brand_name = st.session_state.current_brand
    campaign_name = st.session_state.current_campaign
    
    # Load campaign config
    campaign_config = brand_storage.load_campaign_config(brand_name, campaign_name)
    if not campaign_config:
        st.error("Campaign not found!")
        return
    
    calendar = campaign_config.get("content_schedule", {})
    total_days = campaign_config.get("duration", {}).get("total_days", 30)
    
    st.subheader(f"Campaign: {campaign_name}")
    st.write(f"**Duration:** {total_days} days")
    
    # Topic options from Topic Brainstorm (selected_topics or all generated topics)
    topic_sources = st.session_state.get("selected_topics") or st.session_state.get("topics") or []
    topic_choices = [t.get("title", "?") for t in topic_sources if t.get("title")]
    
    # Calendar view
    st.header("📅 Schedule Content")
    if not topic_choices:
        st.caption("💡 **Tip:** Use **Topic Brainstorm** first, pick topics with \"Use This Topic\", then come here to assign them to days.")
        if st.button("💡 Open Topic Brainstorm", key="cal_to_brainstorm"):
            st.session_state.page = "topic_brainstorm"
            st.rerun()
    
    # Day selector
    selected_day = st.selectbox("Select Day to Configure", range(1, total_days + 1), format_func=lambda x: f"Day {x}")
    
    day_key = f"day_{selected_day}"
    day_data = calendar.get(day_key, {})
    topics_for_day = list(day_data.get("topics", []))
    
    with st.form(f"day_{selected_day}_form"):
        st.subheader(f"Day {selected_day} Configuration")
        
        posts_count = st.number_input("Number of Posts", min_value=0, max_value=5, value=day_data.get("posts_count", 0), key=f"posts_{selected_day}")
        
        content_types = st.multiselect("Content Types", ["post", "reel"], default=day_data.get("content_types", []), key=f"types_{selected_day}")
        
        post_format = None
        include_images = "no"
        
        if "post" in content_types:
            post_format = st.selectbox("Post Format", ["square", "portrait", "story"], 
                                     index=0 if not day_data.get("post_format") else ["square", "portrait", "story"].index(day_data.get("post_format", "square")),
                                     key=f"format_{selected_day}")
            include_images = st.radio("Include Images", ["yes", "no", "mixed"], 
                                     index=["yes", "no", "mixed"].index(day_data.get("include_images", "no")),
                                     key=f"images_{selected_day}")
        
        if topic_choices:
            default_t = [t for t in topics_for_day if t in topic_choices]
            topics_for_day = st.multiselect(
                "Topics for this day (optional)",
                options=topic_choices,
                default=default_t,
                key=f"topics_{selected_day}",
                help="From Topic Brainstorm. First topic is used for reels; posts use the list in order."
            )
        
        if st.form_submit_button("💾 Save Day Configuration", use_container_width=True):
            calendar = content_calendar.update_day_schedule(
                calendar, selected_day, posts_count, content_types,
                post_format, include_images, topics=topics_for_day
            )
            
            # Update campaign config
            campaign_config["content_schedule"] = calendar
            brand_storage.save_campaign_config(brand_name, campaign_name, campaign_config)
            st.session_state.calendar = calendar
            st.session_state.campaign_config = campaign_config
            
            st.success(f"✅ Day {selected_day} configured!")
            st.rerun()
    
    # Calendar summary
    st.divider()
    st.header("📊 Calendar Summary")
    
    summary = content_calendar.get_content_summary(calendar)
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Posts", summary["posts"])
    with col2:
        st.metric("Total Reels", summary["reels"])
    with col3:
        st.metric("Scheduled Days", summary["total_days"])
    
    # Continue to generation
    if summary["total_days"] > 0:
        if st.button("🚀 Continue to Content Generation", use_container_width=True):
            st.session_state.page = "content_generation"
            st.rerun()
    
    if st.button("🏠 Back to Dashboard"):
        st.session_state.page = "dashboard"
        st.rerun()


def content_generation_page():
    """Content generation page."""
    st.markdown('<h1 class="main-title">🚀 Content Generation</h1>', unsafe_allow_html=True)
    
    if not st.session_state.current_brand or not st.session_state.current_campaign:
        st.warning("⚠️ Please select a brand and campaign first!")
        return
    
    if not check_api_key():
        st.error("⚠️ Please set your API key first!")
        if st.button("Go to API Setup"):
            st.session_state.page = "api_setup"
            st.rerun()
        return
    
    brand_name = st.session_state.current_brand
    campaign_name = st.session_state.current_campaign
    
    # Initialize Gemini client
    if not st.session_state.gemini_client:
        try:
            st.session_state.gemini_client = GeminiClient()
        except Exception as e:
            st.error(f"Failed to initialize Gemini client: {e}")
            return
    
    # Load configs
    brand_config = brand_storage.load_brand_config(brand_name)
    campaign_config = brand_storage.load_campaign_config(brand_name, campaign_name)
    
    if not brand_config or not campaign_config:
        st.error("Config not found!")
        return
    
    calendar = campaign_config.get("content_schedule", {})
    summary = content_calendar.get_content_summary(calendar)
    
    st.subheader(f"Campaign: {campaign_name}")
    st.write(f"**Posts to generate:** {summary['posts']}")
    st.write(f"**Reels to generate:** {summary['reels']}")
    st.write(f"**Days scheduled:** {summary['total_days']}")
    
    # Generation mode
    st.header("⚙️ Generation Settings")
    
    generation_mode = st.radio("Generation Mode", 
                              ["Generate All Days", "Generate Specific Day Range", "Generate Single Day"],
                              horizontal=True)
    
    if generation_mode == "Generate All Days":
        days_to_generate = content_calendar.get_scheduled_days(calendar)
    elif generation_mode == "Generate Specific Day Range":
        day_start = st.number_input("Start Day", min_value=1, max_value=30, value=1)
        day_end = st.number_input("End Day", min_value=1, max_value=30, value=30)
        days_to_generate = [d for d in range(day_start, day_end + 1) if f"day_{d}" in calendar and calendar[f"day_{d}"].get("scheduled")]
    else:
        selected_day = st.number_input("Select Day", min_value=1, max_value=30, value=1)
        days_to_generate = [selected_day] if f"day_{selected_day}" in calendar and calendar[f"day_{selected_day}"].get("scheduled") else []
    
    if st.button("🚀 Generate Content", type="primary", use_container_width=True):
        if not days_to_generate:
            st.warning("No days selected for generation!")
        else:
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            def progress_callback(day_num, status, message):
                progress = (day_num / len(days_to_generate)) if days_to_generate else 0
                progress_bar.progress(progress)
                status_text.text(f"Day {day_num}: {message}")
            
            try:
                log.info("Content generation started: brand=%s, campaign=%s, days=%s", brand_name, campaign_name, days_to_generate)
                # Filter calendar to only scheduled days
                filtered_calendar = {k: v for k, v in calendar.items() if v.get("day_number") in days_to_generate}
                
                results = content_generator.generate_30_day_content(
                    st.session_state.gemini_client,
                    brand_config,
                    campaign_config,
                    filtered_calendar,
                    progress_callback
                )
                
                # Save generated content
                for post in results["posts"]:
                    if post.get("image_bytes"):
                        image_path = brand_storage.save_image(brand_name, campaign_name, post["post_id"], post["image_bytes"])
                        post["image_path"] = str(image_path)
                        post["image_bytes"] = None
                    
                    brand_storage.save_content_item(brand_name, campaign_name, "posts", post["post_id"], post)
                
                for reel in results["reels"]:
                    if reel.get("video_bytes"):
                        video_path = brand_storage.save_video(brand_name, campaign_name, reel["reel_id"], reel["video_bytes"])
                        reel["video_path"] = str(video_path)
                        reel["video_bytes"] = None
                    
                    brand_storage.save_content_item(brand_name, campaign_name, "reels", reel["reel_id"], reel)
                
                progress_bar.progress(1.0)
                status_text.text("✅ Generation complete!")
                log.info("Content generation complete: %s posts, %s reels, %s errors", len(results["posts"]), len(results["reels"]), len(results.get("errors", [])))
                st.success(f"✅ Generated {len(results['posts'])} posts and {len(results['reels'])} reels!")
                
                if results["errors"]:
                    st.warning(f"⚠️ {len(results['errors'])} errors occurred")
                    with st.expander("View Errors"):
                        for error in results["errors"]:
                            st.write(error)
                
                if st.button("View Generated Content"):
                    st.session_state.page = "content_gallery"
                    st.rerun()
            
            except Exception as e:
                log.exception("Error generating content for %s / %s: %s", brand_name, campaign_name, e)
                st.error(f"Error generating content: {e}")
                import traceback
                st.code(traceback.format_exc())
    
    if st.button("🏠 Back to Dashboard"):
        st.session_state.page = "dashboard"
        st.rerun()


def content_gallery_page():
    """Content gallery page."""
    st.markdown('<h1 class="main-title">📁 Content Gallery</h1>', unsafe_allow_html=True)
    
    if not st.session_state.current_brand or not st.session_state.current_campaign:
        st.warning("⚠️ Please select a brand and campaign first!")
        return
    
    brand_name = st.session_state.current_brand
    campaign_name = st.session_state.current_campaign
    
    # Load posts and reels
    posts = brand_storage.list_content_items(brand_name, campaign_name, "posts")
    reels = brand_storage.list_content_items(brand_name, campaign_name, "reels")
    
    st.subheader(f"Campaign: {campaign_name}")
    
    tab1, tab2 = st.tabs(["📸 Posts", "🎬 Reels"])
    
    with tab1:
        st.write(f"**Total Posts:** {len(posts)}")
        
        for post_id in posts:
            post_data = brand_storage.load_content_item(brand_name, campaign_name, "posts", post_id)
            if post_data:
                with st.expander(f"Post: {post_id[:8]}..."):
                    col1, col2 = st.columns([1, 2])
                    
                    with col1:
                        if post_data.get("image_path") and Path(post_data["image_path"]).exists():
                            st.image(post_data["image_path"])
                        elif post_data.get("has_image"):
                            st.write("Image generated but not saved")
                    
                    with col2:
                        st.write("**Caption:**")
                        st.text_area("", value=post_data.get("caption", ""), height=100, disabled=True, key=f"caption_{post_id}")
                        st.write("**Hashtags:**")
                        st.write(post_data.get("hashtag_string", ""))
                        
                        if st.button("Edit", key=f"edit_{post_id}"):
                            st.session_state.editing_content = post_id
                            st.session_state.editing_type = "post"
                            st.session_state.page = "content_editor"
                            st.rerun()
    
    with tab2:
        st.write(f"**Total Reels:** {len(reels)}")
        
        for reel_id in reels:
            reel_data = brand_storage.load_content_item(brand_name, campaign_name, "reels", reel_id)
            if reel_data:
                with st.expander(f"Reel: {reel_id[:8]}..."):
                    if reel_data.get("video_path") and Path(reel_data["video_path"]).exists():
                        st.video(reel_data["video_path"])
                    else:
                        st.write("Video generated but not saved")
                    
                    st.write("**Prompt:**")
                    st.write(reel_data.get("prompt", ""))
                    
                    if st.button("Edit", key=f"edit_reel_{reel_id}"):
                        st.session_state.editing_content = reel_id
                        st.session_state.editing_type = "reel"
                        st.session_state.page = "content_editor"
                        st.rerun()
    
    if st.button("🏠 Back to Dashboard"):
        st.session_state.page = "dashboard"
        st.rerun()


def topic_brainstorm_page():
    """Topic brainstorm page."""
    st.markdown('<h1 class="main-title">💡 Topic Brainstorm</h1>', unsafe_allow_html=True)
    
    if not st.session_state.current_brand or not st.session_state.current_campaign:
        st.warning("⚠️ Please select a brand and campaign first!")
        return
    
    if not check_api_key():
        st.error("⚠️ Please set your API key first!")
        return
    
    brand_name = st.session_state.current_brand
    campaign_name = st.session_state.current_campaign
    
    if not st.session_state.gemini_client:
        try:
            st.session_state.gemini_client = GeminiClient()
        except Exception as e:
            st.error(f"Failed to initialize Gemini client: {e}")
            return
    
    brand_config = brand_storage.load_brand_config(brand_name)
    campaign_config = brand_storage.load_campaign_config(brand_name, campaign_name)
    
    st.subheader("Generate Topic Ideas")
    
    topic_count = st.number_input("Number of topics to generate", min_value=5, max_value=50, value=20)
    
    if st.button("💡 Generate Topics", type="primary"):
        with st.spinner("Generating topics..."):
            topics = topic_brainstorm.brainstorm_topics(
                st.session_state.gemini_client,
                brand_config,
                campaign_config,
                topic_count
            )
            
            st.session_state.topics = topics
            st.success(f"✅ Generated {len(topics)} topics!")
    
    if st.session_state.get("topics"):
        topics = st.session_state.topics
        
        st.header("📋 Generated Topics")
        
        # Filter options
        col1, col2 = st.columns(2)
        with col1:
            category_filter = st.selectbox("Filter by Category", 
                                         ["All"] + topic_brainstorm.get_topic_categories(topics))
        with col2:
            search_query = st.text_input("Search topics")
        
        # Filter topics
        filtered_topics = topics
        if category_filter != "All":
            filtered_topics = topic_brainstorm.filter_topics_by_category(filtered_topics, category_filter)
        if search_query:
            filtered_topics = topic_brainstorm.search_topics(filtered_topics, search_query)
        
        # Display topics
        selected = st.session_state.setdefault("selected_topics", [])
        for topic in filtered_topics:
            with st.expander(f"💡 {topic.get('title', 'Untitled')}"):
                st.write(f"**Description:** {topic.get('description', '')}")
                st.write(f"**Category:** {topic.get('category', 'general')}")
                st.write(f"**Tags:** {', '.join(topic.get('tags', []))}")
                st.write(f"**Suitable for:** {', '.join(topic.get('suitable_for', []))}")
                
                if st.button("Use This Topic", key=f"use_{topic['topic_id']}"):
                    if not any(s.get("topic_id") == topic.get("topic_id") for s in selected):
                        selected.append(topic)
                    st.success(f"✓ Added '{topic.get('title')}' to your calendar topics.")
                    st.rerun()
        
        # Selected-for-calendar section
        if selected:
            st.divider()
            st.subheader("📌 Selected for calendar")
            st.caption("Assign these in **Content Calendar** to specific days. Content Generation will use them for posts and reels.")
            for t in selected:
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.markdown(f"• **{t.get('title','?')}**")
                with col2:
                    if st.button("Remove", key=f"rm_{t.get('topic_id')}"):
                        st.session_state.selected_topics = [s for s in selected if s.get("topic_id") != t.get("topic_id")]
                        st.rerun()
            if st.button("🗓️ Go to Content Calendar", type="primary"):
                st.session_state.page = "content_calendar"
                st.rerun()
            if st.button("Clear selected"):
                st.session_state.selected_topics = []
                st.rerun()
    
    if st.button("🏠 Back to Dashboard"):
        st.session_state.page = "dashboard"
        st.rerun()


def content_editor_page():
    """Content editor page."""
    st.markdown('<h1 class="main-title">✏️ Edit Content</h1>', unsafe_allow_html=True)
    
    # This would be implemented for editing/regenerating content
    st.info("Content editor functionality - to be implemented")
    
    if st.button("🏠 Back to Dashboard"):
        st.session_state.page = "dashboard"
        st.rerun()


def main():
    """Main application."""
    initialize_session_state()
    page = st.session_state.page
    log.debug("page=%s", page)
    # Page routing
    
    if page == "dashboard":
        main_dashboard()
    elif page == "api_setup":
        api_setup_page()
    elif page == "brand_setup":
        brand_setup_page()
    elif page == "campaign_setup":
        campaign_setup_page()
    elif page == "content_calendar":
        content_calendar_page()
    elif page == "content_generation":
        content_generation_page()
    elif page == "content_gallery":
        content_gallery_page()
    elif page == "topic_brainstorm":
        topic_brainstorm_page()
    elif page == "content_editor":
        content_editor_page()
    else:
        main_dashboard()


if __name__ == "__main__":
    main()
