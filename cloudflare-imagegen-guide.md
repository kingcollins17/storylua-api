I would choose @cf/black-forest-labs/flux-1-schnell, which runs on Cloudflare's free tier (10,000 Neurons/day) and generates sharp images in just 4 diffusion steps.

Why This Model

• Free Tier Eligible. Works without a credit card under your daily 10,000-Neuron allowance.
• Fast Inference. Uses 4 steps by default (up to 8 max), keeping generation quick and Neuron usage low.
• Alternative Option. If you want an even lighter model for high-volume testing, swap the model ID to @cf/bytedance/stable-diffusion-xl-lightning (returns raw PNG bytes instead of Base64 JSON).

Python Integration Code

Grab your Account ID and create a Workers AI API Token from


import base64
import os
import requests

ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "your_account_id")
API_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "your_api_token")
MODEL = "@cf/black-forest-labs/flux-1-schnell"

url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{MODEL}"
headers = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json",
}
payload = {
    "prompt": "a cyberpunk lizard sitting on a neon rooftop, digital art",
    "steps": 4,  # Default is 4, max is 8
}

response = requests.post(url, headers=headers, json=payload, timeout=60)
response.raise_for_status()

data = response.json()
image_b64 = data["result"]["image"]

with open("output.jpg", "wb") as f:
    f.write(base64.b64decode(image_b64))

print("Saved output.jpg")



#CLOUDFLARE SDK APPROACH
Use AsyncCloudflare from the official cloudflare Python SDK to call @cf/black-forest-labs/flux-1-schnell asynchronously.

Installation & Setup

1. Install the official SDK (requires Python 3.9+):bash
pip install cloudflare
Use code with caution.
(Optional: run pip install cloudflare[aiohttp] if you prefer aiohttp over the default httpx backend.)
2. Export your credentials as environment variables (the SDK automatically reads CLOUDFLARE_API_TOKEN):bash
export CLOUDFLARE_ACCOUNT_ID="your_account_id"
export CLOUDFLARE_API_TOKEN="your_api_token"
Use code with caution.

Async Python Code (AsyncCloudflare)

python
import asyncio
import base64
import os
from cloudflare import AsyncCloudflare

MODEL = "@cf/black-forest-labs/flux-1-schnell"


async def generate_image(prompt: str, output_path: str = "output.jpg", steps: int = 4) -> None:
    account_id = os.environ["CLOUDFLARE_ACCOUNT_ID"]

    # Automatically uses CLOUDFLARE_API_TOKEN from your environment
    async with AsyncCloudflare() as client:
        response = await client.ai.run(
            model_name=MODEL,
            account_id=account_id,
            prompt=prompt,
            steps=steps,  # Default is 4, max is 8
        )

    # Extract base64 string from the Pydantic response model or dict
    image_b64 = response.image if hasattr(response, "image") else response["image"]

    with open(output_path, "wb") as f:
        f.write(base64.b64decode(image_b64))

    print(f"Saved {output_path}")


if __name__ == "__main__":
    asyncio.run(
        generate_image("a cyberpunk lizard sitting on a neon rooftop, digital art")
    )



Save the generated image directly to Cloudflare R2 using its S3-compatible API (aioboto3 for async uploads) and return your bucket's public URL.

1. One-Time R2 Bucket Setup

1. Create a bucket: In the Cloudflare Dashboard, go to R2 Object Storage > Create bucket.
2. Enable public access: Open your bucket's Settings tab, go to Public access, and either connect a custom domain or enable the Public Development URL (which gives you a https://pub-<id>.r2.dev base URL).
3. Create R2 API keys: On the main R2 Overview page, click Manage R2 API Tokens > Create API token with Object Read & Write permissions. Copy the Access Key ID and Secret Access Key.

2. Install Dependencies & Set Environment Variables

bash
pip install cloudflare aioboto3
Use code with caution.
bash
export CLOUDFLARE_ACCOUNT_ID="your_account_id"
export CLOUDFLARE_API_TOKEN="your_workers_ai_token"
export R2_ACCESS_KEY_ID="your_r2_access_key_id"
export R2_SECRET_ACCESS_KEY="your_r2_secret_access_key"
export R2_BUCKET_NAME="your-bucket-name"
export R2_PUBLIC_BASE_URL="https://pub-xxxxxxxxxxxxxxxx.r2.dev"  # Or your custom domain
Use code with caution.

3. Complete Async Python Code

python
import asyncio
import base64
import os
import uuid
import aioboto3
from cloudflare import AsyncCloudflare

MODEL = "@cf/black-forest-labs/flux-1-schnell"


async def generate_and_upload_image(prompt: str, steps: int = 4) -> str:
    account_id = os.environ["CLOUDFLARE_ACCOUNT_ID"]
    bucket_name = os.environ["R2_BUCKET_NAME"]
    public_base_url = os.environ["R2_PUBLIC_BASE_URL"].rstrip("/")

    # 1. Generate image asynchronously with Cloudflare Workers AI
    async with AsyncCloudflare() as cf_client:
        response = await cf_client.ai.run(
            model_name=MODEL,
            account_id=account_id,
            prompt=prompt,
            steps=steps,
        )

    image_b64 = response.image if hasattr(response, "image") else response["image"]
    image_bytes = base64.b64decode(image_b64)
    object_key = f"generated/{uuid.uuid4()}.jpg"

    # 2. Upload bytes asynchronously to Cloudflare R2
    session = aioboto3.Session()
    async with session.client(
        service_name="s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
    ) as r2:
        await r2.put_object(
            Bucket=bucket_name,
            Key=object_key,
            Body=image_bytes,
            ContentType="image/jpeg",
        )

    # 3. Return the public URL
    return f"{public_base_url}/{object_key}"


if __name__ == "__main__":
    url = asyncio.run(
        generate_and_upload_image(
            "a cyberpunk lizard sitting on a neon rooftop, digital art"
        )
    )
    print("Public Image URL:", url)
Use code with caution.

Key Notes

• Free Storage Allowance: Cloudflare R2 includes 10 GB of storage and zero egress fees on the free tier.
• Production URLs: Cloudflare notes that r2.dev URLs are rate-limited and meant for development—attach a custom domain to your R2 bucket in the dashboard before shipping to production.
• Alternative Service: If you need automatic image resizing, WebP/AVIF conversion, or signed URLs, you can upload to Cloudflare Images (client.images.v1.create(...)) instead of R2 (requires a paid Cloudflare Images plan).
