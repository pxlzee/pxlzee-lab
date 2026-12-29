# Audio Converter API

API kecil untuk mengonversi file audio antar format, dibangun dengan
FastAPI dan ffmpeg. Upload file, pilih format tujuan, terima file
hasil konversinya.

## Tujuan

Belajar membuat API yang menerima upload file dan menjalankan proses
eksternal (ffmpeg) dengan aman: format tujuan dari allowlist, batas
ukuran upload, dan tidak ada input pengguna yang bisa berubah jadi
perintah shell.

## Endpoint

| Method | Path       | Keterangan                                              |
| ------ | ---------- | ------------------------------------------------------- |
| GET    | `/health`  | Cek server hidup dan ffmpeg tersedia                    |
| POST   | `/convert` | Upload `file` + field `to` (`wav`/`mp3`/`ogg`), terima file hasil |

Batas upload 25 MB. File sementara dibersihkan setelah respons terkirim.

## Cara menjalankan

Butuh Python 3.9+ dan ffmpeg terpasang di sistem
(`brew install ffmpeg` di macOS).

```bash
python3 -m venv venv
source venv/bin/activate
pip3 install -r requirements.txt
uvicorn main:app --reload
```

Lalu coba dengan curl:

```bash
curl http://127.0.0.1:8000/health

curl -X POST http://127.0.0.1:8000/convert \
  -F "file=@rekaman.wav" \
  -F "to=mp3" \
  -o rekaman.mp3
```

Dokumentasi interaktif otomatis ada di http://127.0.0.1:8000/docs

## Tes

```bash
pip3 install pytest httpx
python3 -m pytest test_main.py -q
```

Audio tes dibuat sintetis pakai ffmpeg (nada sine 440 Hz, 1 detik),
jadi tidak ada file biner yang perlu disimpan di repo.
Hasil: **10/10 tes lolos** — konversi wav→mp3, wav→ogg, mp3→wav,
format case-insensitive, penolakan format di luar allowlist, percobaan
shell injection di field format, file kosong, file bukan audio, dan
upload melebihi batas ukuran.

## Pelajaran

- ffmpeg dijalankan dengan daftar argumen (`subprocess.run([...])`),
  bukan string shell, jadi nama file dan nilai form tidak pernah bisa
  jadi perintah. Tes shell injection membuktikannya.
- Batas ukuran dicek sambil streaming per chunk, bukan setelah file
  utuh masuk memori, jadi upload raksasa ditolak lebih awal.
- Nama file di disk dibuat tetap (`input.<ext>`), nama asli pengguna
  hanya dipakai untuk nama file unduhan, bukan path.
- File hasil harus tetap ada sampai respons selesai terkirim, jadi
  pembersihan folder sementara dipasang sebagai background task,
  bukan langsung setelah konversi.
