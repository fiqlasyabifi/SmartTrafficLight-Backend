"""
MEMBUAT 3 AKUN AMBULANS FIREBASE
Dijalankan di server/komputer tepercaya, bukan di aplikasi Android.

Fungsi:
1. Menginisialisasi Firebase Admin SDK.
2. Membuat akun email/password jika belum ada.
3. Memasang custom claims untuk role dan identitas ambulans.
4. Menyimpan profil akun ke Realtime Database.
5. Menghindari pembuatan akun duplikat.

Jalankan:
python contoh_server_buat_akun.py

Password dimasukkan secara interaktif dan tidak ditampilkan di terminal.
"""

import json
import getpass
from pathlib import Path

import firebase_admin
from firebase_admin import credentials, auth, db


# ============================================================
# 1. KONFIGURASI FIREBASE
# ============================================================

SERVICE_ACCOUNT_PATH = Path(
    r"C:\STL-credentials\firebase-admin-key.json"
)

EXPECTED_PROJECT_ID = "smart-traffic-light-rawa-d711e"

DATABASE_URL = (
    "https://smart-traffic-light-rawa-d711e-default-rtdb."
    "asia-southeast1.firebasedatabase.app"
)

MIN_PASSWORD_LENGTH = 12


# ============================================================
# 2. DATA TIGA AKUN AMBULANS
# ============================================================
# Ganti alamat email contoh dengan email yang akan digunakan.
# ID ambulans sebaiknya tetap konsisten dengan sistem dashboard.

AMBULANS = [
    {
        "email": "fiqlacampus24@gmail.com",
        "ambulance_id": "ambulance_1",
        "ambulance_name": "Ambulans 1",
    },
    {
        "email": "novitaflora1@gmail.com",
        "ambulance_id": "ambulance_2",
        "ambulance_name": "Ambulans 2",
    },
    {
        "email": "dandiraditya737@gmail.com",
        "ambulance_id": "ambulance_3",
        "ambulance_name": "Ambulans 3",
    },
]


# ============================================================
# 3. VALIDASI KONFIGURASI
# ============================================================

def validasi_konfigurasi():
    if not SERVICE_ACCOUNT_PATH.is_file():
        raise FileNotFoundError(
            "File Firebase Admin credentials tidak ditemukan:\n"
            f"{SERVICE_ACCOUNT_PATH}"
        )

    if not AMBULANS:
        raise ValueError("Daftar akun ambulans masih kosong.")

    emails = []
    ambulance_ids = []

    for akun in AMBULANS:
        email = akun["email"].strip().lower()
        ambulance_id = akun["ambulance_id"].strip()
        ambulance_name = akun["ambulance_name"].strip()

        if (
            not email
            or "@" not in email
            or email.endswith("@contoh.com")
        ):
            raise ValueError(
                f"Email belum benar atau masih menggunakan contoh: {email}"
            )

        if not ambulance_id or not ambulance_name:
            raise ValueError(
                f"Identitas ambulans belum lengkap: {akun}"
            )

        emails.append(email)
        ambulance_ids.append(ambulance_id)

    if len(emails) != len(set(emails)):
        raise ValueError("Ada email yang digunakan lebih dari satu kali.")

    if len(ambulance_ids) != len(set(ambulance_ids)):
        raise ValueError("Ada ambulance_id yang sama.")

    # Pastikan Service Account berasal dari project yang dituju.
    with SERVICE_ACCOUNT_PATH.open("r", encoding="utf-8") as file:
        service_data = json.load(file)

    actual_project_id = service_data.get("project_id")

    if actual_project_id != EXPECTED_PROJECT_ID:
        raise ValueError(
            "Project ID Service Account tidak sesuai.\n"
            f"Seharusnya : {EXPECTED_PROJECT_ID}\n"
            f"Ditemukan  : {actual_project_id}"
        )


# ============================================================
# 4. INISIALISASI FIREBASE ADMIN SDK
# ============================================================

def inisialisasi_firebase():
    try:
        app = firebase_admin.get_app()
        print("Firebase Admin SDK sudah diinisialisasi.")
        return app

    except ValueError:
        cred = credentials.Certificate(
            str(SERVICE_ACCOUNT_PATH)
        )

        app = firebase_admin.initialize_app(
            cred,
            {
                "databaseURL": DATABASE_URL,
                "projectId": EXPECTED_PROJECT_ID,
            },
        )

        print("Firebase Admin SDK berhasil diinisialisasi.")
        return app


# ============================================================
# 5. INPUT PASSWORD UNTUK AKUN BARU
# ============================================================

def minta_password(ambulance_name):
    while True:
        password = getpass.getpass(
            f"Masukkan password baru untuk {ambulance_name}: "
        )

        if len(password) < MIN_PASSWORD_LENGTH:
            print(
                f"Password minimal {MIN_PASSWORD_LENGTH} karakter. "
                "Silakan masukkan password yang lebih kuat."
            )
            continue

        konfirmasi = getpass.getpass(
            "Ulangi password: "
        )

        if password != konfirmasi:
            print("Password tidak sama. Silakan ulangi.")
            continue

        return password


# ============================================================
# 6. MEMBUAT ATAU MENGAMBIL AKUN
# ============================================================

def buat_atau_ambil_akun(email, ambulance_id, ambulance_name):

    print("\n----------------------------------------")
    print(f"Memproses: {ambulance_name}")
    print(f"Email    : {email}")
    print("----------------------------------------")

    # Periksa apakah akun sudah terdaftar.
    try:
        user = auth.get_user_by_email(email)

        print("Akun sudah terdaftar. Tidak membuat duplikat.")

        status_pembuatan = "AKUN SUDAH ADA"

    except auth.UserNotFoundError:
        password = minta_password(ambulance_name)

        user = auth.create_user(
            email=email,
            password=password,
            display_name=ambulance_name,
        )

        print("Akun Authentication berhasil dibuat.")

        status_pembuatan = "AKUN BARU DIBUAT"

    # Perbarui nama tampilan jika belum sesuai.
    if user.display_name != ambulance_name:
        user = auth.update_user(
            user.uid,
            display_name=ambulance_name,
        )

    # Pertahankan custom claims yang mungkin sudah ada.
    custom_claims = dict(user.custom_claims or {})

    custom_claims.update({
        "role": "ambulance",
        "ambulance_id": ambulance_id,
        "ambulance_name": ambulance_name,
    })

    # Pasang role dan identitas ke Firebase Authentication.
    auth.set_custom_user_claims(
        user.uid,
        custom_claims,
    )

    # Akun yang dinonaktifkan di Authentication tetap tidak aktif.
    is_active = not user.disabled

    # Simpan profil ke Realtime Database.
    account_data = {
        "role": "ambulance",
        "ambulance_id": ambulance_id,
        "ambulance_name": ambulance_name,
        "active": is_active,
    }

    db.reference(
        f"/ambulance/accounts/{user.uid}"
    ).update(account_data)

    print(f"UID      : {user.uid}")
    print(f"Status   : {status_pembuatan}")
    print(f"Aktif    : {is_active}")
    print("Custom claims dan profil Firebase berhasil disinkronkan.")

    return user.uid


# ============================================================
# 7. MENONAKTIFKAN AKUN AMBULANS
# ============================================================
# Fungsi ini tidak dijalankan otomatis.
# Panggil secara manual jika suatu akun perlu dinonaktifkan.

def nonaktifkan_akun(uid):

    auth.update_user(
        uid,
        disabled=True,
    )

    auth.revoke_refresh_tokens(uid)

    db.reference(
        f"/ambulance/accounts/{uid}"
    ).update({
        "active": False,
    })

    print(f"Akun dengan UID {uid} berhasil dinonaktifkan.")


# ============================================================
# 8. PROSES UTAMA
# ============================================================

def main():

    print("========================================")
    print("  SETUP TIGA AKUN AMBULANS FIREBASE")
    print("========================================")

    validasi_konfigurasi()
    inisialisasi_firebase()

    berhasil = 0
    gagal = 0

    for akun in AMBULANS:
        try:
            uid = buat_atau_ambil_akun(
                email=akun["email"].strip().lower(),
                ambulance_id=akun["ambulance_id"],
                ambulance_name=akun["ambulance_name"],
            )

            print(f"BERHASIL: {akun['ambulance_name']} | UID: {uid}")
            berhasil += 1

        except Exception as error:
            print(
                f"GAGAL: {akun['ambulance_name']} | "
                f"{type(error).__name__}: {error}"
            )
            gagal += 1

    print("\n========================================")
    print("HASIL PROSES")
    print("========================================")
    print(f"Berhasil : {berhasil}")
    print(f"Gagal    : {gagal}")
    print("========================================")

    if gagal > 0:
        print("Periksa pesan error pada akun yang gagal.")
    else:
        print("Ketiga akun berhasil diproses.")


if __name__ == "__main__":
    main()