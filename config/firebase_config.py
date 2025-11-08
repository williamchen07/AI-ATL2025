# config/firebase_config.py
import firebase_admin
from firebase_admin import credentials, firestore
import os

cred = credentials.Certificate(os.path.join(os.getcwd(), "firebase_credentials.json"))
firebase_admin.initialize_app(cred)

db = firestore.client()
