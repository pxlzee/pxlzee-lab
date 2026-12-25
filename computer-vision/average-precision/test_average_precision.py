"""Tes average_precision.py — jalankan: python3 test_average_precision.py"""
from average_precision import (
    average_precision,
    mean_average_precision,
    precision_recall_points,
)

passed = 0


def check(name, got, want, tol=1e-9):
    global passed
    assert abs(got - want) <= tol, f"{name}: dapat {got}, harusnya {want}"
    passed += 1
    print(f"OK {name}: {got:.4f}")


# Semua deteksi benar dan semua objek ketemu -> AP sempurna.
check("AP sempurna", average_precision([1, 1, 1], 3), 1.0)

# Tidak ada deteksi sama sekali -> AP 0.
check("AP kosong", average_precision([], 5), 0.0)

# Semua deteksi salah -> AP 0.
check("AP semua FP", average_precision([0, 0, 0], 2), 0.0)

# Satu TP dari dua objek: recall mentok 0.5, precision 1 -> AP 0.5.
check("AP setengah recall", average_precision([1], 2), 0.5)

# FP di depan menurunkan AP: urutan FP, TP, TP dengan 2 objek.
# Titik: (0, 0), (0.5, 0.5), (1.0, 2/3). Interpolasi all-point:
# AP = 0.5 * 2/3 + 0.5 * 2/3 = 2/3.
check("AP FP di depan", average_precision([0, 1, 1], 2), 2 / 3)

# Ranking sempurna di awal, FP belakangan tidak mengurangi AP.
check("AP FP di belakang", average_precision([1, 1, 0, 0], 2), 1.0)

# Contoh klasik: 4 objek, urutan TP FP TP TP FP TP.
# Recall akhir 1.0; AP all-point = 0.25*1 + 0.25*0.75 + 0.25*0.75 + 0.25*(4/6)
# = 0.25 + 0.1875 + 0.1875 + 0.1667 = 0.7917 (pembulatan).
check(
    "AP contoh klasik",
    average_precision([1, 0, 1, 1, 0, 1], 4),
    0.25 + 0.1875 + 0.1875 + 0.25 * (4 / 6),
)

# Titik precision-recall manual.
pts = precision_recall_points([1, 0, 1], 4)
assert pts == [(0.25, 1.0), (0.25, 0.5), (0.5, 2 / 3)], pts
passed += 1
print(f"OK titik PR: {pts}")

# mAP dua kelas: kelas A sempurna, kelas B AP 0.5 -> mAP 0.75.
map_value, aps = mean_average_precision(
    {"daun_sehat": ([1, 1], 2), "daun_sakit": ([1], 2)}
)
check("mAP dua kelas", map_value, 0.75)
check("AP daun_sehat", aps["daun_sehat"], 1.0)
check("AP daun_sakit", aps["daun_sakit"], 0.5)

# total_ground_truth 0 harus error, bukan diam-diam menghasilkan angka.
try:
    average_precision([1], 0)
    raise AssertionError("harusnya ValueError")
except ValueError:
    passed += 1
    print("OK total_ground_truth 0 ditolak")

print(f"\n{passed}/{passed} tes lolos")
