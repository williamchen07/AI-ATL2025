from google.cloud import aiplatform
import os
from dotenv import load_dotenv

load_dotenv()

aiplatform.init(
    project=os.getenv("PROJECT_ID"),
    location="us-central1"
)
