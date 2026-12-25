# Average Precision (AP) & mAP — Python murni

Kelanjutan dari `computer-vision/iou-nms/`: IoU mencocokkan prediksi dengan
ground truth, NMS membuang deteksi ganda, lalu modul ini menilai kualitas
deteksi yang tersisa.

## Konsep

- Prediksi diurutkan dari **confidence tertinggi**, masing-masing dilabeli
  **TP** (cocok dengan objek asli, IoU ≥ ambang) atau **FP** (tidak cocok /
  duplikat).
- Sambil menuruni daftar itu, **precision** = TP / (TP + FP) dan
  **recall** = TP / total objek asli dihitung di tiap langkah.
- **AP** (Average Precision) = luas di bawah kurva precision–recall dengan
  interpolasi all-point. AP menilai *ranking*: deteksi benar yang muncul di
  confidence tinggi memberi nilai lebih besar daripada yang muncul belakangan.
- **mAP** = rata-rata AP semua kelas. **mAP@0.5** berarti label TP/FP
  ditentukan dengan ambang IoU 0,5.

## Contoh

```python
from average_precision import average_precision, mean_average_precision

# 4 objek asli; urutan deteksi menurut confidence: TP FP TP TP FP TP
print(average_precision([1, 0, 1, 1, 0, 1], 4))  # 0.7917

map_value, aps = mean_average_precision({
    "daun_sehat": ([1, 1], 2),
    "daun_sakit": ([1], 2),
})
print(map_value, aps)  # 0.75 {'daun_sehat': 1.0, 'daun_sakit': 0.5}
```

## Tes

```bash
python3 test_average_precision.py
```

## Catatan

Implementasi belajar yang disederhanakan: label TP/FP dianggap sudah hasil
pencocokan IoU, dan AP dihitung per kelas dari satu daftar deteksi gabungan.
Framework seperti Ultralytics YOLO melakukan hal yang sama dalam skala besar,
ditambah mAP@0.5:0.95 (rata-rata AP pada ambang IoU 0,5 sampai 0,95).
