# Konverter Format Bounding Box — Python murni

Mini-project akhir pekan, kelanjutan rangkaian computer vision di repo ini
(`computer-vision/iou-nms/` dan `computer-vision/average-precision/`):
sebelum IoU dan mAP bisa dihitung, kotak dari dataset dan prediksi harus
berada dalam format yang sama dulu.

## Tujuan

Mengubah bounding box antar tiga format yang paling sering ditemui saat
melatih model deteksi objek, tanpa dependensi apa pun:

| Format | Isi | Satuan |
| --- | --- | --- |
| `xyxy` (Pascal VOC) | `x_min, y_min, x_max, y_max` | piksel |
| `xywh` (COCO) | `x_min, y_min, width, height` | piksel |
| `yolo` | `x_center, y_center, width, height` | ternormalisasi 0–1 |

Plus dua utilitas label: membuat/membaca satu baris file label `.txt`
YOLO (`<class> <cx> <cy> <w> <h>`) dan memotong kotak yang keluar batas
gambar (`clip_xyxy`).

## Cara menjalankan

```bash
python3 bbox.py        # contoh konversi satu kotak
python3 test_bbox.py   # 18 tes
```

```python
from bbox import xyxy_to_yolo, format_yolo_line, parse_yolo_line

box = (100, 80, 300, 280)                 # piksel, gambar 640x480
print(xyxy_to_yolo(box, 640, 480))        # (0.3125, 0.375, 0.3125, 0.4166...)
print(format_yolo_line(1, box, 640, 480)) # 1 0.312500 0.375000 0.312500 0.416667
print(parse_yolo_line("1 0.312500 0.375000 0.312500 0.416667", 640, 480))
```

## Hasil

Contoh di atas berjalan dan 18/18 tes lolos, termasuk round-trip
`xyxy -> yolo -> xyxy`, kotak sepenuh gambar, clipping di tepi gambar,
dan penolakan kotak tidak valid (lebar/tinggi nol atau negatif, ukuran
gambar nol, kotak sepenuhnya di luar gambar).

## Pelajaran

- YOLO menyimpan **titik tengah + ukuran ternormalisasi**, bukan sudut.
  Salah mengira `cx, cy` sebagai sudut kiri-atas menggeser semua kotak
  sejauh setengah lebarnya — bug yang diam-diam merusak training.
- Normalisasi membuat label tidak peduli resolusi gambar, tapi konversi
  balik butuh ukuran gambar aslinya; tanpa itu label YOLO tidak bisa
  digambar ulang di piksel.
- Membulatkan label ke 6 desimal (standar file `.txt` YOLO) membuat
  round-trip meleset sekitar 0,0001 piksel — cukup kecil untuk diabaikan,
  tapi jadi alasan tes round-trip memakai toleransi, bukan kesamaan persis.
- Kotak prediksi sering keluar batas gambar; memotongnya dulu
  (`clip_xyxy`) mencegah IoU dihitung dari area yang tidak ada di gambar.
