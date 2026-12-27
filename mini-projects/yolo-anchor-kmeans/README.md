# Anchor Box K-Means untuk YOLO — Python murni

Mini-project akhir pekan, kelanjutan rangkaian computer vision di repo ini
(`computer-vision/iou-nms/`, `computer-vision/average-precision/`, dan
`mini-projects/bbox-format-converter/`): setelah format kotak beres, bentuk
kotak di dataset menentukan anchor yang sebaiknya dipakai model.

## Tujuan

Memasang (fit) anchor box ke ukuran kotak asli di label YOLO memakai
k-means, tanpa dependensi apa pun. Anchor adalah bentuk kotak prior yang
diperhalus model deteksi saat training; anchor yang mirip bentuk objek
asli membuat model lebih mudah belajar.

Yang membedakan dari k-means biasa: jaraknya **`1 - IoU`** antar pasangan
`(width, height)` yang dianggap sepusat, bukan jarak Euclidean. Kotak
tinggi-kurus dan kotak pendek-lebar bisa sama jauhnya secara Euclidean
dari anchor persegi, padahal tumpang tindihnya beda jauh.

Isi `anchors.py`:

- `parse_label_sizes(lines)` — ambil `(w, h)` dari baris label YOLO
  (`<class> <cx> <cy> <w> <h>`), dengan validasi rentang 0–1.
- `iou_wh(a, b)` — IoU dua bentuk sepusat.
- `kmeans_anchors(boxes, k, seed=42)` — k-means dengan seeding gaya
  k-means++, deterministik untuk seed yang sama; cluster kosong diisi
  ulang dengan kotak yang paling buruk cocoknya. Hasil terurut luas
  menaik.
- `avg_iou(boxes, anchors)` — rata-rata IoU tiap kotak dengan anchor
  terbaiknya; metrik untuk memilih `k`.
- `format_anchors(anchors, image_size=640)` — render anchor sebagai
  pasangan piksel seperti yang diminta konfigurasi YOLO.

## Cara menjalankan

```bash
python3 anchors.py        # demo: 100 label sintetis, k = 1, 3, 6
python3 test_anchors.py   # 24 tes
```

```python
from anchors import parse_label_sizes, kmeans_anchors, avg_iou, format_anchors

with open("labels.txt") as f:
    boxes = parse_label_sizes(f)
anchors = kmeans_anchors(boxes, k=9)
print(avg_iou(boxes, anchors), format_anchors(anchors))
```

## Hasil

Demo memakai 100 label sintetis dari tiga kelompok bentuk (kecil persegi,
lebar seperti kendaraan, tinggi seperti orang):

```text
k=1  avg IoU=0.267  anchors(px@640)=100,118
k=3  avg IoU=0.784  anchors(px@640)=31,31, 66,254, 226,98
k=6  avg IoU=0.839  anchors(px@640)=15,12, 20,34, 33,23, 37,38, 66,254, 226,98
```

24/24 tes lolos, termasuk pemulihan persis tiga bentuk berbeda, avg IoU
sempurna 1,0 pada data tanpa noise, determinisme seed, dan penolakan
label tidak valid (jumlah field salah, pusat di luar 0–1, lebar nol atau
di atas 1).

## Pelajaran

- Satu anchor untuk semua bentuk itu buruk: avg IoU cuma 0,267. Naik ke
  `k=3` (sesuai tiga kelompok bentuk di data) melonjak ke 0,784,
  sedangkan `k=6` hanya menambah ke 0,839 — titik manisnya ada di jumlah
  kelompok bentuk asli, bukan sebanyak-banyaknya anchor.
- Jarak `1 - IoU` membuat cluster mengelompok menurut **bentuk**, bukan
  sekadar ukuran; itulah yang dibutuhkan anchor.
- Seeding acak bikin hasil k-means bisa beda tiap run. Seed tetap +
  seeding gaya k-means++ membuat anchor bisa direproduksi persis —
  penting supaya konfigurasi training tidak berubah diam-diam.
- Cluster bisa kosong di tengah iterasi; mengisinya ulang dengan kotak
  terburuk mencegah anchor terbuang percuma.
- Anchor dihitung dari ukuran ternormalisasi, tapi konfigurasi YOLO
  memintanya dalam piksel pada ukuran input tertentu (mis. 640) — konversi
  terakhir ini gampang terlupa.
