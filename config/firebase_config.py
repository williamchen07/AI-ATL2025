# config/firebase_config.py
import firebase_admin
from firebase_admin import credentials, firestore
import os

cred = credentials.Certificate(os.path.join(os.getcwd(), "/Users/arnavjain/Docs/AI-ATL2025/crime-watch-ai-firebase-adminsdk-fbsvc-a6a2150590.json"))
firebase_admin.initialize_app(cred)

db = firestore.client()
