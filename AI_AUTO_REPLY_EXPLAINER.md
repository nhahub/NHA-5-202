# 🤖 Meta AI-Powered Auto-Reply Bot Architecture
### Instagram & Facebook Page Customer Engagement Engine

This document accompanies the architecture diagram: [`ai_auto_reply_architecture.png`](./ai_auto_reply_architecture.png).

---

## 📌 Executive Summary
This subsystem automatically detects incoming customer comments across **Instagram (Reels & Posts)** and **Facebook Pages (Videos & Posts)** in real time. It retrieves factual product details from an **AWS RDS PostgreSQL Product Database**, generates accurate, on-brand responses using an **AI Customer Service Agent (LLM)**, and publishes replies via the official **Meta Graph API**—with automated public comment replies and private Messenger DMs, orchestrated within **n8n**.

---

## 🌐 Instagram vs. Facebook Ingestion & Dispatch

| Feature | Instagram (Reels & Posts) | Facebook Page (Videos & Posts) |
| :--- | :--- | :--- |
| **Ingestion Trigger** | Real-Time Meta Webhook (`comments`) | Real-Time Meta Webhook (`feed`) |
| **Response Latency** | **2–4 seconds** (Instant Push) | **2–4 seconds** (Instant Push) |
| **Public Comment Reply** | `POST https://graph.facebook.com/v21.0/{comment-id}/replies` | `POST https://graph.facebook.com/v21.0/{comment-id}/comments` |
| **Private Direct Message** | Optional via Instagram Messaging API | `POST /{page-id}/messages` with `recipient={"comment_id": "..."}` |
| **E-Commerce DM Funnel** | *"Check your DMs for details"* | Direct 1-on-1 Messenger checkout link & discount code |
| **Official Identity** | Verified Instagram Business Profile | Verified Facebook Page Identity |

---

## 🔄 End-to-End Workflow Breakdown

### Step 1: Real-Time Meta Ingestion
* **Instagram**: Meta Webhook pushes a notification whenever a user comments on any Reel or Feed post.
* **Facebook**: Meta Page `feed` Webhook pushes a notification whenever a user comments on any Page video or post.
* **Payload**: n8n extracts `comment_id`, `platform`, `author_username`, `comment_text`, `media_id`, and `timestamp`.

### Step 2: Anti-Loop & Deduplication Gate
* **Why it is critical**: Completely prevents infinite reply loops, bot self-replies, and customer spam.
* **Mechanism**: Queries `public.replied_comments` in AWS RDS PostgreSQL:
  ```sql
  SELECT 1 FROM public.replied_comments WHERE comment_id = :incoming_comment_id;
  ```
  - **If exists**: Flow halts immediately (comment already resolved).
  - **If not exists**: Proceeds to product intelligence retrieval.

### Step 3: Product Knowledgebase (AWS RDS PostgreSQL)
* **Table**: `public.products`
* Contains verified, grounded inventory facts:
  - `product_name`, `sku`, `price`, `discount_price`
  - `stock_status`, `available_sizes_or_colors`
  - `shipping_cost`, `estimated_delivery_time`
  - `key_features`, `materials`, `faq`
* Injects exact catalog data into the prompt, eliminating AI hallucinations.

### Step 4: AI Customer Service Agent (LLM)
* **Prompt Instructions**:
  - Act as a polite, professional, concise brand customer service representative.
  - Rely **strictly** on the provided product database information.
  - Never guess or fabricate prices, delivery dates, or stock status.
  - Provide fallback contact instructions if the user asks something outside the catalog.
  - Include a clear call-to-action (CTA) or link.

### Step 5: Dispatching Meta Responses
* **Instagram Public Reply**: Calls `POST https://graph.facebook.com/v21.0/{comment-id}/replies` with `message="{ai_reply}"`.
* **Facebook Public Reply**: Calls `POST https://graph.facebook.com/v21.0/{comment-id}/comments` with `message="{ai_reply}"`.
* **Facebook Private DM**: Sends a private message directly to the commenter's Messenger inbox via `POST /{page-id}/messages` containing checkout links and promo codes.

### Step 6: Audit & Deduplication Log
* Records the interaction into AWS RDS PostgreSQL:
  ```sql
  INSERT INTO public.replied_comments (
      comment_id, platform, author, user_comment, ai_reply, response_latency, replied_at
  ) VALUES (
      :comment_id, :platform, :author, :user_comment, :ai_reply, :latency, NOW()
  );
  ```
* Locks the comment against any future re-processing and provides management analytics on customer questions and conversion trends.
