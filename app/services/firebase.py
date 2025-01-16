import firebase_admin
from firebase_admin import credentials, firestore, storage
import os

def initialize_firebase():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    service_account_path = os.path.join(current_dir, 'serviceAccountKey.json')

    cred = credentials.Certificate(service_account_path)
    firebase_admin.initialize_app(cred, {
        'storageBucket': 'easyto-video.firebasestorage.app'
    })

    db = firestore.client(database_id='easyto-video')
    bucket = storage.bucket()

    return db, bucket

# Initialize Firebase and get db and bucket
db, bucket = initialize_firebase()