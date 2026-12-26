"""Konversi format bounding box: xyxy, xywh (COCO), dan YOLO.

Tiga format yang paling sering ditemui saat melatih model deteksi objek:

- ``xyxy`` (Pascal VOC): ``(x_min, y_min, x_max, y_max)`` dalam piksel.
- ``xywh`` (COCO): ``(x_min, y_min, width, height)`` dalam piksel.
- ``yolo``: ``(x_center, y_center, width, height)`` ternormalisasi 0-1
  terhadap ukuran gambar, seperti isi file label ``.txt`` YOLO.

Semua fungsi murni Python tanpa dependensi, supaya gampang dibaca dan
diuji. Kotak yang tidak valid (lebar/tinggi <= 0, ukuran gambar <= 0)
memunculkan ``ValueError`` alih-alih diam-diam menghasilkan angka aneh.
"""


def _check_image(image_width, image_height):
    if image_width <= 0 or image_height <= 0:
        raise ValueError("ukuran gambar harus positif")


def _check_xyxy(box):
    x_min, y_min, x_max, y_max = box
    if x_max <= x_min or y_max <= y_min:
        raise ValueError("kotak xyxy harus punya lebar dan tinggi positif")
    return x_min, y_min, x_max, y_max


def _check_xywh(box):
    x_min, y_min, width, height = box
    if width <= 0 or height <= 0:
        raise ValueError("kotak xywh harus punya lebar dan tinggi positif")
    return x_min, y_min, width, height


def xyxy_to_xywh(box):
    """(x_min, y_min, x_max, y_max) -> (x_min, y_min, width, height)."""
    x_min, y_min, x_max, y_max = _check_xyxy(box)
    return (x_min, y_min, x_max - x_min, y_max - y_min)


def xywh_to_xyxy(box):
    """(x_min, y_min, width, height) -> (x_min, y_min, x_max, y_max)."""
    x_min, y_min, width, height = _check_xywh(box)
    return (x_min, y_min, x_min + width, y_min + height)


def xyxy_to_yolo(box, image_width, image_height):
    """Kotak piksel xyxy -> (x_center, y_center, width, height) 0-1."""
    _check_image(image_width, image_height)
    x_min, y_min, x_max, y_max = _check_xyxy(box)
    x_center = (x_min + x_max) / 2 / image_width
    y_center = (y_min + y_max) / 2 / image_height
    width = (x_max - x_min) / image_width
    height = (y_max - y_min) / image_height
    return (x_center, y_center, width, height)


def yolo_to_xyxy(box, image_width, image_height):
    """Kotak YOLO ternormalisasi -> (x_min, y_min, x_max, y_max) piksel."""
    _check_image(image_width, image_height)
    x_center, y_center, width, height = box
    if width <= 0 or height <= 0:
        raise ValueError("kotak yolo harus punya lebar dan tinggi positif")
    x_min = (x_center - width / 2) * image_width
    y_min = (y_center - height / 2) * image_height
    x_max = (x_center + width / 2) * image_width
    y_max = (y_center + height / 2) * image_height
    return (x_min, y_min, x_max, y_max)


def clip_xyxy(box, image_width, image_height):
    """Potong kotak xyxy supaya tidak keluar batas gambar.

    Kotak yang seluruhnya di luar gambar memunculkan ``ValueError``,
    karena hasil potongannya bukan kotak lagi.
    """
    _check_image(image_width, image_height)
    x_min, y_min, x_max, y_max = box
    x_min = min(max(x_min, 0), image_width)
    y_min = min(max(y_min, 0), image_height)
    x_max = min(max(x_max, 0), image_width)
    y_max = min(max(y_max, 0), image_height)
    return _check_xyxy((x_min, y_min, x_max, y_max))


def format_yolo_line(class_id, box_xyxy, image_width, image_height,
                     precision=6):
    """Buat satu baris label YOLO: ``<class> <cx> <cy> <w> <h>``."""
    if class_id < 0:
        raise ValueError("class_id tidak boleh negatif")
    cx, cy, width, height = xyxy_to_yolo(box_xyxy, image_width, image_height)
    return (f"{class_id} {cx:.{precision}f} {cy:.{precision}f} "
            f"{width:.{precision}f} {height:.{precision}f}")


def parse_yolo_line(line, image_width, image_height):
    """Baca satu baris label YOLO -> (class_id, kotak xyxy piksel)."""
    parts = line.split()
    if len(parts) != 5:
        raise ValueError("baris label YOLO harus berisi 5 nilai")
    class_id = int(parts[0])
    if class_id < 0:
        raise ValueError("class_id tidak boleh negatif")
    box = tuple(float(value) for value in parts[1:])
    return class_id, yolo_to_xyxy(box, image_width, image_height)


if __name__ == "__main__":
    # Contoh: daun terdeteksi di gambar 640x480.
    box = (100, 80, 300, 280)
    print("xyxy :", box)
    print("xywh :", xyxy_to_xywh(box))
    print("yolo :", xyxy_to_yolo(box, 640, 480))
    print("label:", format_yolo_line(1, box, 640, 480))
    print("balik:", parse_yolo_line("1 0.312500 0.375000 0.312500 0.416667",
                                    640, 480))
