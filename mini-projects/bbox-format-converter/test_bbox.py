"""Tes untuk bbox.py — jalankan: python3 test_bbox.py"""

from bbox import (
    clip_xyxy,
    format_yolo_line,
    parse_yolo_line,
    xywh_to_xyxy,
    xyxy_to_xywh,
    xyxy_to_yolo,
    yolo_to_xyxy,
)


def close(actual, expected, tol=1e-9):
    return len(actual) == len(expected) and all(
        abs(a - e) <= tol for a, e in zip(actual, expected))


def raises(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def main():
    passed = 0

    # xyxy <-> xywh
    assert xyxy_to_xywh((100, 80, 300, 280)) == (100, 80, 200, 200)
    passed += 1
    assert xywh_to_xyxy((100, 80, 200, 200)) == (100, 80, 300, 280)
    passed += 1
    assert xywh_to_xyxy(xyxy_to_xywh((5, 7, 9, 20))) == (5, 7, 9, 20)
    passed += 1

    # xyxy <-> yolo (gambar 640x480)
    assert close(xyxy_to_yolo((100, 80, 300, 280), 640, 480),
                 (0.3125, 0.375, 0.3125, 200 / 480))
    passed += 1
    assert close(yolo_to_xyxy((0.3125, 0.375, 0.3125, 200 / 480), 640, 480),
                 (100, 80, 300, 280))
    passed += 1
    # Kotak memenuhi seluruh gambar -> center 0.5, ukuran 1.0.
    assert xyxy_to_yolo((0, 0, 640, 480), 640, 480) == (0.5, 0.5, 1.0, 1.0)
    passed += 1
    # Round-trip di ukuran gambar lain tetap kembali ke kotak asal.
    box = (13, 29, 401, 377)
    assert close(yolo_to_xyxy(xyxy_to_yolo(box, 800, 600), 800, 600), box)
    passed += 1

    # clip ke batas gambar
    assert clip_xyxy((-20, 10, 700, 500), 640, 480) == (0, 10, 640, 480)
    passed += 1
    assert clip_xyxy((10, 10, 50, 50), 640, 480) == (10, 10, 50, 50)
    passed += 1
    assert raises(lambda: clip_xyxy((700, 0, 800, 100), 640, 480))
    passed += 1

    # Baris label YOLO
    assert (format_yolo_line(1, (100, 80, 300, 280), 640, 480)
            == "1 0.312500 0.375000 0.312500 0.416667")
    passed += 1
    class_id, parsed = parse_yolo_line(
        "1 0.312500 0.375000 0.312500 0.416667", 640, 480)
    assert class_id == 1 and close(parsed, (100, 80, 300, 280), tol=1e-3)
    passed += 1
    assert raises(lambda: parse_yolo_line("1 0.5 0.5", 640, 480))
    passed += 1

    # Kotak / ukuran tidak valid ditolak, bukan diam-diam dihitung.
    assert raises(lambda: xyxy_to_xywh((300, 80, 100, 280)))
    passed += 1
    assert raises(lambda: xywh_to_xyxy((0, 0, 0, 10)))
    passed += 1
    assert raises(lambda: xyxy_to_yolo((0, 0, 10, 10), 0, 480))
    passed += 1
    assert raises(lambda: yolo_to_xyxy((0.5, 0.5, -0.2, 0.4), 640, 480))
    passed += 1
    assert raises(lambda: format_yolo_line(-1, (0, 0, 10, 10), 640, 480))
    passed += 1

    print(f"{passed}/{passed} tests passed")


if __name__ == "__main__":
    main()
