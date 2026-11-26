You can obtain all six credentials directly inside your Cloudflare Dashboard across three quick sections.

1. CLOUDFLARE_ACCOUNT_ID & CLOUDFLARE_API_TOKEN

You can get both from the Workers AI page in one go:
1. Log in to the Cloudflare Dashboard and select your account.
2. In the left sidebar, go to AI > Workers AI.
3. Click the Use REST API button near the top right.
4. Copy Account ID: Under the Account ID field on that page, click Copy — this is your CLOUDFLARE_ACCOUNT_ID. (Alternatively, it is the 32-character string in your dashboard URL: ://cloudflare.com<ACCOUNT_ID>/...)
5. Create API Token: On the same page, click Create a Workers AI API Token (or go to My Profile > API Tokens > Create Token and select the Workers AI template).
6. Click Continue to summary > Create Token, then copy the token shown — this is your CLOUDFLARE_API_TOKEN. (Save it immediately; Cloudflare only shows it once.)

2. R2_BUCKET_NAME & R2_PUBLIC_BASE_URL

Create your storage bucket and turn on its public URL:
1. In the left sidebar of the dashboard, go to R2 Object Storage. (If this is your first time using R2, Cloudflare will ask you to activate the R2 plan—it has a free tier of 10 GB/month, though it requires a payment method on file.)
2. Click Create bucket.
3. Enter a lowercase name (for example, ai-generated-images) and click Create bucket — this name is your R2_BUCKET_NAME.
4. Inside your new bucket, click the Settings tab at the top.
5. Scroll down to the Public access section:
	• For testing/development: Under R2.dev subdomain, click Allow Access, type allow to confirm, and copy the resulting https://pub-xxxxxxxxxxxxxxxx.r2.dev link — this is your R2_PUBLIC_BASE_URL.
	• For production: Under Custom Domains, click Connect Domain, enter a domain/subdomain you own on Cloudflare (e.g., ://yourdomain.com), and use https://yourdomain.com as your R2_PUBLIC_BASE_URL.

3. R2_ACCESS_KEY_ID & R2_SECRET_ACCESS_KEY

Generate S3-compatible keys so aioboto3 can upload files to your bucket:
1. Go back to the main R2 Object Storage overview page in the left sidebar.
2. On the right side under Account Details, click Manage R2 API Tokens.
3. Click Create API token.
4. Give the token a name (e.g., python-r2-uploader).
5. Under Permissions, select Object Read & Write.
6. (Optional) Under Specify bucket(s), select Apply to specific buckets only and choose your R2_BUCKET_NAME for tighter security.
7. Click Create API Token.
8. Copy both values displayed on the confirmation screen (they are only shown once):
	• Access Key ID → R2_ACCESS_KEY_ID
	• Secret Access Key → R2_SECRET_ACCESS_KEY

Security Tip

Store these values in a .env file (and load them with python-dotenv) rather than hardcoding them into your Python script, and make sure .env is added to your .gitignore.
Would you like:
A snippet showing how to load these from a .env file automaticallyHelp setting up a custom domain on R2 instead of r2.devA FastAPI route wrapping this entire flow into a ready-to-deploy API
