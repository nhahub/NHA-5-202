# 📡 Meta Comment Ingestion & AI Auto-Reply Technical Guide
**Subsystem:** Instagram & Facebook Real-Time Comment Retrieval, Ingestion, and Automated Response Engine  
**Tech Stack:** Meta Graph API (v21.0) • n8n Workflow Automation • Google Gemini Agent • AWS RDS PostgreSQL • Streamlit Dashboard  
**Date:** November 2026  

---

## 📑 Table of Contents
1. [Architecture Overview & Data Flow](#1-architecture-overview--data-flow)
2. [How Meta Comments Are Retrieved (Push vs. Pull)](#2-how-meta-comments-are-retrieved-push-vs-pull)
3. [Method 1: Real-Time Webhooks (Push - 2 to 4s Latency)](#3-method-1-real-time-webhooks-push---recommended)
4. [Method 2: Scheduled Polling (Pull - Fallback)](#4-method-2-scheduled-polling-pull---fallback)
5. [The Meta Webhook Verification Handshake](#5-the-meta-webhook-verification-handshake)
6. [Incoming Webhook Payload Schemas](#6-incoming-webhook-payload-schemas)
7. [The n8n Gemini Agent & AWS RDS Execution Flow](#7-the-n8n-gemini-agent--aws-rds-execution-flow)
8. [Dispatching Replies via Meta Graph API](#8-dispatching-replies-via-meta-graph-api)
9. [Step-by-Step Meta Developer Portal Setup Guide](#9-step-by-step-meta-developer-portal-setup-guide)
10. [Streamlit Management Dashboard Integration](#10-streamlit-management-dashboard-integration)

---

## 1. Architecture Overview & Data Flow

```text
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ 🌐 CLIENT / SOCIAL USERS (Instagram App & Facebook App)                                          │
│ Customer asks: "How much is the Running Shoe Pro and do you ship to Alexandria?"                │
└──────────────────────────────────────────────┬───────────────────────────────────────────────────┘
                                               │
                                               ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ 🏢 META CLOUD PLATFORM (Graph API v21.0)                                                         │
│ Detects new comment on Reel / Video / Post ──> Fires Webhook Event POST to n8n                   │
└──────────────────────────────────────────────┬───────────────────────────────────────────────────┘
                                               │
                                               ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ ⚡ N8N WORKFLOW AUTOMATION ENGINE                                                               │
│                                                                                                  │
│ 1. [ Webhook Trigger Node ]                                                                     │
│    • Catches incoming JSON instantly (Zero-delay trigger)                                        │
│    • Extracts: comment_id, author_username, text, media_id, platform                             │
│                      │                                                                           │
│                      ▼                                                                           │
│ 2. [ Anti-Loop Gate: Postgres Node ]                                                            │
│    • SELECT 1 FROM public.replied_comments WHERE comment_id = :id                                │
│    • If already answered: HALT (Prevents infinite bot loops & duplicate replies)                 │
│                      │                                                                           │
│                      ▼                                                                           │
│ 3. [ Product Catalog Query: Postgres Node ]                                                     │
│    • Queries AWS RDS table `public.products` for matching product names, SKUs, and pricing       │
│                      │                                                                           │
│                      ▼                                                                           │
│ 4. [ AI Customer Service Agent: Gemini Node ]                                                    │
│    • Model: gemini-3.5-flash-lite (temp = 0.0)                                                   │
│    • Injects catalog facts + customer question                                                   │
│    • Generates polite, accurate, grounded response with exact price & stock                      │
│                      │                                                                           │
│                      ▼                                                                           │
│ 5. [ Dispatch Reply: HTTP Request Node ]                                                         │
│    • Instagram: POST /{comment-id}/replies                                                       │
│    • Facebook:  POST /{comment-id}/comments + Optional Private Messenger DM                      │
│                      │                                                                           │
│                      ▼                                                                           │
│ 6. [ Audit & Logging: Postgres Node ]                                                            │
│    • INSERT INTO public.replied_comments (comment_id, user, comment, ai_reply, latency, NOW())   │
└──────────────────────────────────────────────┬───────────────────────────────────────────────────┘
                                               │
                                               ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ 🖥️ STREAMLIT CONTROL & MONITORING DASHBOARD (app.py)                                             │
│ • Live Comment Monitor: View live incoming stream & bot responses                                │
│ • Product Catalog Manager: View/Edit AWS RDS products that the Gemini bot reads from            │
│ • Webhook Simulator: Test sample comments without needing live Instagram interactions            │
│ • Anti-Loop Audit Log: Inspect processed comment records                                         │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. How Meta Comments Are Retrieved (Push vs. Pull)

| Feature | Method 1: Webhook Event (Push) ⭐ | Method 2: Scheduled Polling (Pull) |
|---|---|---|
| **Mechanism** | Meta actively pushes an HTTP POST to n8n | n8n cron job periodically calls Meta GET endpoint |
| **Response Latency** | **2–4 seconds** (Instantaneous) | **1–5 minutes** (Delayed until next cron run) |
| **API Quota Consumption** | Zero polling calls (Consumes quota only on reply) | High (Continuous polling hits rate limits) |
| **Server Load** | Event-driven (Runs only when a comment exists) | Always running on schedule |
| **Infrastructure Requirement** | Public HTTPS endpoint (n8n domain / Cloud / ngrok) | Works behind local network without public IP |
| **Production Recommendation** | **Primary / Industry Standard** | **Local Development & Fallback Only** |

---

## 3. Method 1: Real-Time Webhooks (Push - Recommended)

### The Mechanism
1. When your Meta App is subscribed to Webhooks, Meta monitors your Instagram Business Account and Facebook Page 24/7.
2. The exact millisecond a customer hits "Post" on a comment under your Reel or Post, Meta's edge servers assemble a JSON payload and send an **HTTP POST request** to your registered n8n webhook URL:
   `https://your-n8n-domain.com/webhook/meta-incoming-comments`
3. The n8n Webhook node acts as a listener. The arrival of the HTTP request is what **wakes up and triggers** the entire pipeline.

---

## 4. Method 2: Scheduled Polling (Pull - Fallback)

### When to Use
Used when developing locally without a public domain or if Webhook verification permissions are pending review.

### The Mechanism
1. **Trigger:** n8n `Schedule Trigger` node fires every **60 seconds**.
2. **Fetch Instagram Comments:**
   ```http
   GET https://graph.facebook.com/v21.0/{media-id}/comments?fields=id,text,from,timestamp&access_token={PAGE_ACCESS_TOKEN}
   ```
3. **Fetch Facebook Comments:**
   ```http
   GET https://graph.facebook.com/v21.0/{page-id}/feed?fields=comments{id,message,from,created_time}&access_token={PAGE_ACCESS_TOKEN}
   ```
4. **Diff Filter:** n8n compares fetched IDs against AWS RDS `public.replied_comments` and processes only new, unhandled entries.

---

## 5. The Meta Webhook Verification Handshake

When you first register an n8n webhook URL inside Meta's Developer Portal, Meta sends a one-time verification **GET request** to verify ownership. Your n8n Webhook node handles this automatically.

### Meta Verification Query Parameters:
```http
GET https://your-n8n-domain.com/webhook/meta-incoming-comments
  ?hub.mode=subscribe
  &hub.challenge=1158201444
  &hub.verify_token=my_secret_verify_token_123
```

### Required Response:
Your n8n webhook node must return the plain text value of `hub.challenge` with HTTP Status `200 OK`. Once returned, Meta marks the webhook **Verified 🟢**.

---

## 6. Incoming Webhook Payload Schemas

### A. Instagram Comment Payload (Reel or Feed Post)
```json
{
  "object": "instagram",
  "entry": [
    {
      "id": "178414053092118",
      "time": 1732560000,
      "changes": [
        {
          "field": "comments",
          "value": {
            "id": "17987654321098765",
            "text": "How much is the Running Shoe Pro in size 42 and do you ship to Alexandria?",
            "from": {
              "id": "258963147",
              "username": "ahmed_style"
            },
            "media": {
              "id": "18012345678901234",
              "media_product_type": "REELS"
            }
          }
        }
      ]
    }
  ]
}
```

### B. Facebook Page Comment Payload (Video or Post)
```json
{
  "object": "page",
  "entry": [
    {
      "id": "109876543210987",
      "time": 1732560000,
      "changes": [
        {
          "field": "feed",
          "value": {
            "item": "comment",
            "verb": "add",
            "comment_id": "109876543210987_987654321098765",
            "parent_id": "109876543210987_123456789012345",
            "post_id": "109876543210987_123456789012345",
            "message": "Do you offer cash on delivery for Studio ANC Headphones?",
            "sender_name": "Sarah Mansour",
            "sender_id": "987654321"
          }
        }
      ]
    }
  ]
}
```

---

## 7. The n8n Gemini Agent & AWS RDS Execution Flow

### Step 1: Anti-Loop Gate (AWS RDS PostgreSQL)
Before invoking the AI model, n8n queries the database to prevent duplicate responses:
```sql
SELECT 1 FROM public.replied_comments WHERE comment_id = :comment_id;
```
- **If Row Exists:** Flow terminates immediately.
- **If Empty:** Proceeds to product intelligence retrieval.

### Step 2: Grounding with AWS RDS Product Catalog
n8n executes a query against `public.products` to retrieve verified inventory:
```sql
SELECT sku, product_name, price, stock_status, shipping_details, faq 
FROM public.products;
```

### Step 3: Google Gemini Agent Prompt & Guardrails
The retrieved rows and user comment are passed into the Gemini Agent node:

```text
[SYSTEM INSTRUCTION]
You are a friendly, professional, and concise customer service representative for our official brand.
Your ONLY source of truth is the verified product catalog provided below.

CRITICAL CONSTRAINTS:
1. Ground every statement in the catalog. Never fabricate prices, stock quantities, or delivery times.
2. If the user asks about a product not in the catalog, politely ask them to DM us or check our website.
3. Keep replies under 280 characters so they are concise for mobile feeds.
4. Always address the customer by their handle (@username).

[CATALOG DATA]
- Running Shoe Pro (SKU: SNK-39): $49.99 | Sizes: 39-45 | Stock: In Stock (14 pairs) | Shipping: 2-3 business days across Egypt.
- Studio ANC Headphones (SKU: ANC-PRO): $79.99 | Warranty: 1-Year Official | Shipping: Free standard shipping.

[CUSTOMER COMMENT]
Author: @ahmed_style
Platform: Instagram
Comment: "How much is the Running Shoe Pro in size 42 and do you ship to Alexandria?"
```

**Gemini Output:**
> *"Hi @ahmed_style! The Running Shoe Pro is $49.99 and size 42 is in stock! We deliver to Alexandria within 2-3 business days. Check your DMs for details! 👟"*

---

## 8. Dispatching Replies via Meta Graph API

### A. Instagram Public Reply
```http
POST https://graph.facebook.com/v21.0/{comment-id}/replies
Authorization: Bearer {PAGE_ACCESS_TOKEN}
Content-Type: application/json

{
  "message": "Hi @ahmed_style! The Running Shoe Pro is $49.99 and size 42 is in stock! We deliver to Alexandria within 2-3 business days. Check your DMs for details! 👟"
}
```

### B. Facebook Page Public Reply
```http
POST https://graph.facebook.com/v21.0/{comment-id}/comments
Authorization: Bearer {PAGE_ACCESS_TOKEN}
Content-Type: application/json

{
  "message": "Hi Sarah! Yes, Cash on Delivery is available for Studio ANC Headphones ($79.99) with full 1-year warranty. We sent you an order link in Messenger!"
}
```

### C. Facebook Private Messenger DM (Direct 1-on-1 Funnel)
Facebook allows Pages to initiate a private Messenger conversation directly in response to a user's comment:
```http
POST https://graph.facebook.com/v21.0/{page-id}/messages
Authorization: Bearer {PAGE_ACCESS_TOKEN}
Content-Type: application/json

{
  "recipient": {
    "comment_id": "{comment-id}"
  },
  "message": {
    "text": "Hi Sarah! Here is your exclusive 10% discount link to complete your order: https://yourbrand.com/checkout?code=SAVE10"
  }
}
```

### D. Audit Recording in AWS RDS
```sql
INSERT INTO public.replied_comments (
    comment_id, platform, author, user_comment, ai_reply, response_latency, replied_at
) VALUES (
    '17987654321098765', 'Instagram', '@ahmed_style', 
    'How much is Running Shoe Pro?', 
    'Hi @ahmed_style! The Running Shoe Pro is $49.99...', 
    '2.4s', NOW()
);
```

---

## 9. Step-by-Step Meta Developer Portal Setup Guide

1. **Create / Access App:** Navigate to [developers.facebook.com](https://developers.facebook.com) $\to$ **My Apps** $\to$ Select or Create your Business App.
2. **Add Products:**
   - Add **Webhooks**
   - Add **Instagram Graph API**
   - Add **Facebook Pages API**
3. **Configure Webhooks:**
   - Go to **Webhooks** $\to$ Select dropdown: **Instagram**.
   - Click **Subscribe to this object**.
   - **Callback URL:** Enter your n8n Production Webhook URL (`https://your-n8n.com/webhook/meta-comments`).
   - **Verify Token:** Enter your custom verification string (e.g., `meta_auto_reply_secret_2026`).
   - Subscribe to field: **`comments`** and **`mentions`**.
4. **Subscribe Page:**
   - Switch dropdown to **Page**.
   - Subscribe to field: **`feed`**.
5. **Permissions Required on Access Token:**
   - `pages_show_list`
   - `pages_read_engagement`
   - `pages_manage_posts`
   - `pages_manage_engagement`
   - `instagram_basic`
   - `instagram_manage_comments`
   - `instagram_manage_messages`

---

## 10. Streamlit Management Dashboard Integration

The Streamlit interface (`app.py` / `meta_ai_auto_reply.py`) operates as the **Manager's Command Center**:

1. **Live Activity Stream:** Displays incoming comments and the Gemini bot's replies in real time with latency metrics.
2. **AWS RDS Catalog Editor:** Allows marketing and inventory staff to add, edit, or disable product SKUs in PostgreSQL without writing SQL.
3. **Interactive Webhook Simulator:** Enables internal QA testing — entering a simulated comment dispatches a real test payload to the n8n webhook, allowing live verification without spamming public social feeds.
4. **Anti-Loop Safety Switch:** A global toggle in the sidebar that allows administrators to pause automatic dispatches during system maintenance or promotions.
