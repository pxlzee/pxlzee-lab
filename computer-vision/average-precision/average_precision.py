"""Precision, recall, Average Precision (AP), dan mAP dalam Python murni.

Kelanjutan dari modul IoU + Non-Maximum Suppression: setelah deteksi
disaring NMS, metrik inilah yang menilai kualitas deteksinya.

Konsep singkat:
- Setiap prediksi diberi label TP (true positive) atau FP (false positive),
  biasanya hasil pencocokan IoU >= ambang (mis. 0.5) dengan ground truth.
- Prediksi diurutkan dari confidence tertinggi. Sambil berjalan menuruni
  daftar itu, precision dan recall dihitung di tiap langkah.
- AP adalah luas di bawah kurva precision-recall (interpolasi all-point,
  cara yang dipakai COCO/VOC modern): seberapa bagus ranking deteksinya.
- mAP adalah rata-rata AP semua kelas. mAP@0.5 berarti pencocokan TP/FP
  memakai ambang IoU 0.5.
"""


def precision_recall_points(tp_fp, total_ground_truth):
    """Hitung titik (recall, precision) untuk tiap prediksi.

    tp_fp: daftar 1 (TP) / 0 (FP), sudah urut confidence menurun.
    total_ground_truth: jumlah objek asli kelas ini di seluruh data uji.
    """
    if total_ground_truth <= 0:
        raise ValueError("total_ground_truth harus lebih dari 0")
    points = []
    tp = fp = 0
    for is_tp in tp_fp:
        if is_tp:
            tp += 1
        else:
            fp += 1
        precision = tp / (tp + fp)
        recall = tp / total_ground_truth
        points.append((recall, precision))
    return points


def average_precision(tp_fp, total_ground_truth):
    """AP satu kelas dengan interpolasi all-point.

    Precision di tiap recall diganti precision maksimum pada recall
    yang lebih besar (kurva dibuat monoton), lalu AP = jumlah
    (delta recall * precision terinterpolasi).
    """
    points = precision_recall_points(tp_fp, total_ground_truth)
    if not points:
        return 0.0

    recalls = [0.0] + [r for r, _ in points] + [1.0]
    precisions = [0.0] + [p for _, p in points] + [0.0]

    # Interpolasi: precision[i] = max(precision[i], precision[i+1], ...)
    for i in range(len(precisions) - 2, -1, -1):
        precisions[i] = max(precisions[i], precisions[i + 1])

    ap = 0.0
    for i in range(1, len(recalls)):
        if recalls[i] != recalls[i - 1]:
            ap += (recalls[i] - recalls[i - 1]) * precisions[i]
    return ap


def mean_average_precision(per_class):
    """mAP dari dict {nama_kelas: (tp_fp, total_ground_truth)}."""
    if not per_class:
        raise ValueError("per_class tidak boleh kosong")
    aps = {
        name: average_precision(tp_fp, total)
        for name, (tp_fp, total) in per_class.items()
    }
    return sum(aps.values()) / len(aps), aps
