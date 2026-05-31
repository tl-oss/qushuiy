import os
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))

from watermark_remover import WatermarkRemover, find_images


def create_test_image(output_path, size=(800, 600), add_watermark=True):
    img = Image.new('RGB', size, color=(200, 200, 200))
    draw = ImageDraw.Draw(img)

    for i in range(0, size[0], 50):
        draw.line([(i, 0), (i, size[1])], fill=(180, 180, 180), width=1)
    for i in range(0, size[1], 50):
        draw.line([(0, i), (size[0], i)], fill=(180, 180, 180), width=1)

    draw.rectangle([(100, 100), (300, 300)], fill=(100, 150, 200))
    draw.rectangle([(400, 200), (700, 500)], fill=(200, 150, 100))
    draw.ellipse([(200, 350), (400, 550)], fill=(150, 200, 100))

    if add_watermark:
        watermark_text = "Watermark"
        try:
            font = ImageFont.truetype("arial.ttf", 36)
        except:
            font = ImageFont.load_default()

        text_bbox = draw.textbbox((0, 0), watermark_text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]

        x = size[0] - text_width - 30
        y = size[1] - text_height - 30

        draw.text((x, y), watermark_text, font=font, fill=(240, 240, 240))

    img.save(output_path, 'JPEG', quality=95)
    return output_path


def test_find_images():
    print("=" * 60)
    print("测试1: 图片发现功能")
    print("=" * 60)

    test_dir = Path("test_images")
    test_dir.mkdir(exist_ok=True)

    create_test_image(test_dir / "test1.jpg", add_watermark=True)
    create_test_image(test_dir / "test2.jpeg", add_watermark=True)
    create_test_image(test_dir / "test3.png", add_watermark=True)
    create_test_image(test_dir / "test4.webp", add_watermark=True)

    subdir = test_dir / "subfolder"
    subdir.mkdir(exist_ok=True)
    create_test_image(subdir / "test5.jpg", add_watermark=True)

    images = find_images(str(test_dir))
    print(f"找到图片数量: {len(images)}")
    for img in images:
        print(f"  - {img}")

    assert len(images) >= 5, f"应该找到至少5张图片，实际找到 {len(images)} 张"
    print("✓ 测试通过！")
    return test_dir


def test_watermark_detection():
    print("\n" + "=" * 60)
    print("测试2: 水印检测功能")
    print("=" * 60)

    remover = WatermarkRemover(threshold=230, corner_ratio=0.25)

    test_img_path = Path("test_detection.jpg")
    create_test_image(test_img_path, add_watermark=True)

    pil_img = Image.open(test_img_path)
    img_rgb = np.array(pil_img.convert('RGB'))

    mask = remover.detect_light_watermark(img_rgb)
    mask_pixels = np.count_nonzero(mask)

    print(f"检测到的水印像素数: {mask_pixels}")
    print(f"图片尺寸: {img_rgb.shape[:2]}")

    if mask_pixels > 100:
        print("✓ 测试通过！成功检测到水印区域")
    else:
        print("⚠ 警告: 检测到的水印像素较少，可能需要调整阈值")

    test_img_path.unlink()
    return mask_pixels > 0


def test_watermark_removal():
    print("\n" + "=" * 60)
    print("测试3: 水印去除功能")
    print("=" * 60)

    remover = WatermarkRemover(threshold=230, corner_ratio=0.25)

    test_img_path = Path("test_removal.jpg")
    create_test_image(test_img_path, add_watermark=True)

    original_size = test_img_path.stat().st_size
    print(f"原始文件大小: {original_size} bytes")

    success, msg = remover.remove_watermark(test_img_path)

    if success:
        new_size = test_img_path.stat().st_size
        print(f"处理后文件大小: {new_size} bytes")
        print(f"处理状态: {msg}")
        print("✓ 测试通过！图片处理成功")
    else:
        print(f"✗ 测试失败: {msg}")

    test_img_path.unlink()
    return success


def test_image_formats():
    print("\n" + "=" * 60)
    print("测试4: 不同格式图片处理")
    print("=" * 60)

    remover = WatermarkRemover()

    formats = [
        ('jpg', 'JPEG'),
        ('jpeg', 'JPEG'),
        ('png', 'PNG'),
        ('webp', 'WEBP'),
    ]

    all_passed = True
    for ext, fmt in formats:
        test_path = Path(f"test_format.{ext}")
        try:
            create_test_image(test_path, add_watermark=True)
            success, msg = remover.remove_watermark(test_path)
            if success:
                print(f"✓ {ext.upper()} 格式处理成功")
            else:
                print(f"✗ {ext.upper()} 格式处理失败: {msg}")
                all_passed = False
        except Exception as e:
            print(f"✗ {ext.upper()} 格式异常: {e}")
            all_passed = False
        finally:
            if test_path.exists():
                test_path.unlink()

    return all_passed


def cleanup_test_files():
    test_dir = Path("test_images")
    if test_dir.exists():
        for f in test_dir.rglob("*"):
            if f.is_file():
                f.unlink()
        for d in sorted(test_dir.rglob("*"), reverse=True):
            if d.is_dir():
                d.rmdir()
        test_dir.rmdir()


def main():
    print("开始水印去除算法测试...\n")

    try:
        test_find_images()
        test_watermark_detection()
        test_watermark_removal()
        test_image_formats()

        print("\n" + "=" * 60)
        print("所有测试完成！")
        print("=" * 60)
    except Exception as e:
        print(f"\n测试出错: {e}")
        import traceback
        traceback.print_exc()
    finally:
        cleanup_test_files()


if __name__ == '__main__':
    main()
