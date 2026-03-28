# BMTC AI Navigator 🚌🤖

A next-generation Natural Language search engine for Bengaluru Metropolitan Transport Corporation (BMTC) bus routes, built natively on Google Cloud Platform. 

This application completely reimagines public transit search by allowing commuters to query bus routes using conversational language instead of rigid forms. It leverages the native AI capabilities of Google Cloud AlloyDB and Gemini 2.5 Flash to automatically translate user intent into dynamic database filters.

## 🌟 Features
- **Natural Language Querying**: Ask questions exactly how you would speak: *"I need an Express bus to the Airport"* or *"Find ordinary buses going near Whitefield"*.
- **In-Database Generative AI**: Uses AlloyDB's native `ai.if()` function to evaluate complex semantic conditions directly inside the PostgreSQL engine.
- **Glassmorphic UI**: A premium, responsive web interface built with modern CSS.
- **Serverless Architecture**: Fully deployed on Google Cloud Run for automatic horizontal scaling and zero-maintenance secure hosting.

## 🛠️ Tech Stack
- **Database Backend**: Google Cloud AlloyDB for PostgreSQL (Private IP)
- **AI Integration**: Vertex AI (gemini-2.5-flash) natively via `google_ml_integration`
- **Application Server**: Python 3, Flask, SQLAlchemy, pg8000
- **Cloud Infrastructure**: Google Cloud Run, Virtual Private Cloud (VPC)

## 🚀 Step-by-Step Deployment

1. **Environment Setup**: Ensure your Google Cloud Project has an active AlloyDB cluster running with the `google_ml_integration` extension enabled.
2. **Database Credentials**: In `app.py`, update `DB_HOST` to your actual AlloyDB Private IP address, and set your unique `DB_PASS`.
3. **Deploy to Cloud Run**: Execute the following `gcloud` command to containerize the app, securely deploy it, and build a VPC tunnel to the private database network:
```bash
gcloud run deploy bmtc-ai-app \
  --source . \
  --region us-central1 \
  --network=default \
  --subnet=default \
  --vpc-egress=all-traffic \
  --allow-unauthenticated
