from datetime import datetime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Meta AI Auto-Reply Engine",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Pitch-black theme with soft luminous white glow
st.markdown(
    """
    <style>
        .stApp {
            background-color: #050506;
            color: #f4f4f5;
        }
        [data-testid="stSidebar"] {
            background-color: #09090b;
            border-right: 1px solid rgba(255, 255, 255, 0.14);
        }
        .glow-header {
            background: linear-gradient(145deg, rgba(255,255,255,0.06), rgba(255,255,255,0.01));
            border: 1px solid rgba(255, 255, 255, 0.28);
            box-shadow: 0 0 24px rgba(255, 255, 255, 0.12), inset 0 0 12px rgba(255, 255, 255, 0.04);
            border-radius: 16px;
            padding: 18px 22px;
            margin-bottom: 18px;
        }
        .glow-card {
            background: rgba(14, 14, 17, 0.92);
            border: 1px solid rgba(255, 255, 255, 0.22);
            box-shadow: 0 0 18px rgba(255, 255, 255, 0.09);
            border-radius: 14px;
            padding: 16px;
            margin-bottom: 14px;
        }
        .glow-title {
            color: #ffffff;
            text-shadow: 0 0 14px rgba(255, 255, 255, 0.45);
            font-weight: 700;
            margin: 0;
        }
        .muted-text {
            color: #a1a1aa;
            font-size: 0.9rem;
        }
        .badge-white {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.78rem;
            color: #ffffff;
            background: rgba(255, 255, 255, 0.10);
            border: 1px solid rgba(255, 255, 255, 0.35);
            box-shadow: 0 0 10px rgba(255, 255, 255, 0.18);
        }
        div[data-testid="stMetric"] {
            background-color: #0c0c0f;
            border: 1px solid rgba(255, 255, 255, 0.22);
            box-shadow: 0 0 15px rgba(255, 255, 255, 0.08);
            padding: 12px 16px;
            border-radius: 12px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# Sample pipeline data simulating webhook events, PostgreSQL catalog lookup, and LLM response
if "comments_log" not in st.session_state:
    st.session_state.comments_log = [
        {
            "id": "ig_cmt_90412",
            "platform": "Instagram",
            "user": "@nadia_style",
            "comment": "Is Running Shoe Pro available in size 39 and do you ship to Arish?",
            "ai_reply": "Hi Nadia! Yes, SKU SNK-39 is currently in stock for $49.99, and shipping is available in 2-4 business days. We also sent details via DM.",
            "channel": "Public Reply + Messenger DM",
            "latency": "2.6s",
            "status": "Sent",
        },
        {
            "id": "fb_cmt_77105",
            "platform": "Facebook",
            "user": "Mahmoud Hassan",
            "comment": "How much is Studio ANC Headphones and does it include warranty?",
            "ai_reply": "Hi Mahmoud! Studio ANC Headphones (ANC-PRO) is available for $79.99 and includes a 1-year official warranty.",
            "channel": "Public Reply",
            "latency": "3.1s",
            "status": "Sent",
        },
    ]

catalog_df = pd.DataFrame(
    [
        {"sku": "SNK-39", "product_name": "Running Shoe Pro", "price": "$49.99", "stock_status": "In Stock (14)"},
        {"sku": "ANC-PRO", "product_name": "Studio ANC Headphones", "price": "$79.99", "stock_status": "In Stock (8)"},
        {"sku": "WTC-04", "product_name": "Smart Watch V4", "price": "$64.99", "stock_status": "Low Stock (2)"},
    ]
)

# Sidebar navigation and runtime controls
with st.sidebar:
    st.markdown('<h3 class="glow-title">Meta Auto-Reply</h3>', unsafe_allow_html=True)
    st.markdown('<p class="muted-text">n8n • LLM Agent • AWS RDS PostgreSQL</p>', unsafe_allow_html=True)
    st.divider()

    page = st.radio(
        "Navigation",
        ["Live Monitor", "Product Catalog (RDS)", "Anti-Loop & Audit Log"],
        label_visibility="collapsed",
    )

    st.divider()
    anti_loop = st.toggle("Anti-Loop Gate (Deduplication)", value=True)
    auto_send = st.toggle("Auto-Dispatch via Meta Graph API", value=True)
    st.caption("Prevents duplicate replies by checking `replied_comments` before generating or sending.")

# Header
st.markdown(
    """
    <div class="glow-header">
        <span class="badge-white">WEBHOOKS ACTIVE • 2–4s TARGET</span>
        <h2 class="glow-title" style="margin-top: 8px;">AI Auto-Reply Engine — Instagram & Facebook</h2>
        <p class="muted-text" style="margin-bottom: 0;">Real-time comment ingestion, anti-loop deduplication, grounded AWS RDS PostgreSQL catalog lookup, and brand-aligned LLM responses.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# KPI metrics
m1, m2, m3, m4 = st.columns(4)
m1.metric("Avg. Response Latency", "2.8s", "-0.4s")
m2.metric("Comments Processed", str(len(st.session_state.comments_log) + 1240), "+18")
m3.metric("Anti-Loop Protection", "Enabled" if anti_loop else "Paused", "100% Safe")
m4.metric("Catalog Grounding", "99.8%", "RDS Synced")

st.markdown("---")

if page == "Live Monitor":
    col_feed, col_sim = st.columns([1.45, 1])

    with col_feed:
        st.markdown('<div class="glow-card">', unsafe_allow_html=True)
        st.subheader("Live Comment & Reply Feed")
        platform_filter = st.selectbox("Filter by Platform", ["All", "Instagram", "Facebook"])

        for item in st.session_state.comments_log:
            if platform_filter != "All" and item["platform"] != platform_filter:
                continue
            st.markdown(
                f"""
                <div class="glow-card" style="padding: 12px 14px;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <strong>{item["platform"]} • {item["user"]}</strong>
                        <span class="badge-white">{item["latency"]} | {item["status"]}</span>
                    </div>
                    <p style="margin: 8px 0 6px 0;"><strong>Comment:</strong> {item["comment"]}</p>
                    <p style="margin: 0; color: #e4e4e7;"><strong>AI Agent Reply:</strong> {item["ai_reply"]}</p>
                    <p class="muted-text" style="margin: 6px 0 0 0;">Dispatch: {item["channel"]} • ID: <code>{item["id"]}</code></p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    with col_sim:
        st.markdown('<div class="glow-card">', unsafe_allow_html=True)
        st.subheader("Simulate Incoming Webhook")

        with st.form("simulate_webhook_form"):
            sim_platform = st.selectbox("Platform", ["Instagram", "Facebook"])
            sim_user = st.text_input("Username", value="@customer_test")
            sim_comment = st.text_area("Incoming Comment", value="What is the price of Smart Watch V4 and is it in stock?")
            sim_channel = st.selectbox("Dispatch Channel", ["Public Reply", "Public Reply + Messenger DM"])
            submitted = st.form_submit_button("Run Pipeline")

        if submitted:
            comment_id = f"{'ig' if sim_platform == 'Instagram' else 'fb'}_{int(datetime.now().timestamp())}"
            if anti_loop:
                reply_text = (
                    "Hi there! Smart Watch V4 (WTC-04) is currently available for $64.99 (low stock). "
                    "Deduplication check passed and reply was processed automatically."
                )
                status_label = "Sent" if auto_send else "Draft Ready"
            else:
                reply_text = "Warning: Anti-Loop Gate is off. Enable deduplication before live Meta Graph API dispatch."
                status_label = "Warning"

            st.session_state.comments_log.insert(
                0,
                {
                    "id": comment_id,
                    "platform": sim_platform,
                    "user": sim_user,
                    "comment": sim_comment,
                    "ai_reply": reply_text,
                    "channel": sim_channel,
                    "latency": "2.4s",
                    "status": status_label,
                },
            )
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

elif page == "Product Catalog (RDS)":
    st.markdown('<div class="glow-card">', unsafe_allow_html=True)
    st.subheader("Grounded Product Catalog (AWS RDS PostgreSQL)")
    st.caption("Used by the AI Customer Service Agent to prevent hallucinations on pricing and stock availability.")
    st.dataframe(catalog_df, use_container_width=True, hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)

else:
    st.markdown('<div class="glow-card">', unsafe_allow_html=True)
    st.subheader("Anti-Loop & Audit Log (`replied_comments`)")
    audit_df = pd.DataFrame(
        [
            {"comment_id": row["id"], "platform": row["platform"], "channel": row["channel"], "status": row["status"]}
            for row in st.session_state.comments_log
        ]
    )
    st.dataframe(audit_df, use_container_width=True, hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)