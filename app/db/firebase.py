
import firebase_admin
from firebase_admin import credentials, firestore, storage
from app.utils.config import settings

def initialize_firebase():
    cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
    firebase_admin.initialize_app(cred, {
        'storageBucket': settings.FIREBASE_STORAGE_BUCKET
    })

    db = firestore.client(database_id=settings.FIREBASE_DATABASE_ID)
    bucket = storage.bucket()

    return db, bucket

# Initialize Firebase and get db and bucket
db, bucket = initialize_firebase()