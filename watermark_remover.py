import cv2
import numpy as np
from PIL import Image
import os
from pathlib import Path


class WatermarkRemover:
    def __init__(self, threshold=230, corner_ratio=0.25):
        self.threshold = threshold
        self.corner_ratio = corner_ratio

    def detect_light_watermark(self, img_rgb):
        h, w = img_rgb.shape[:2]
        corner_h = int(h * self.corner_ratio)
        corner_w = int(w * self.corner_ratio)

        corner_region = img_rgb[h - corner_h:h, w - corner_w:w]

        gray = cv2.cvtColor(corner_region, cv2.COLOR_RGB2GRAY)

        mask = np.zeros((h, w), dtype=np.uint8)
        corner_mask = (gray >= self.threshold).astype(np.uint8) * 255

        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        corner_mask = cv2.dilate(corner_mask, kernel, iterations=2)
        corner_mask = cv2.medianBlur(corner_mask, 5)

        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(corner_mask, connectivity=8)
        filtered_mask = np.zeros_like(corner_mask)

        for i in range(1, num_labels):
            area = stats[i, cv2.CC_STAT_AREA]
            if 10 < area < corner_h * corner_w * 0.5:
                filtered_mask[labels == i] = 255

        kernel2 = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        filtered_mask = cv2.dilate(filtered_mask, kernel2, iterations=3)

        mask[h - corner_h:h, w - corner_w:w] = filtered_mask

        return mask

    def remove_watermark(self, image_path):
        try:
            pil_img = Image.open(image_path)
            original_format = pil_img.format

            if pil_img.mode in ('RGBA', 'LA', 'P'):
                if pil_img.mode == 'P':
                    pil_img = pil_img.convert('RGBA')
                alpha = pil_img.split()[-1] if 'A' in pil_img.mode else None
                rgb_img = pil_img.convert('RGB')
                img_rgb = np.array(rgb_img)
            else:
                alpha = None
                img_rgb = np.array(pil_img.convert('RGB'))

            img_bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)

            mask = self.detect_light_watermark(img_rgb)

            if cv2.countNonZero(mask) > 0:
                result_bgr = cv2.inpaint(img_bgr, mask, 3, cv2.INPAINT_TELEA)
                result_rgb = cv2.cvtColor(result_bgr, cv2.COLOR_BGR2RGB)
            else:
                result_rgb = img_rgb

            result_pil = Image.fromarray(result_rgb)

            if alpha is not None:
                result_pil.putalpha(alpha)

            temp_path = str(image_path) + '.tmp'

            save_format = original_format if original_format else 'JPEG'
            if save_format.upper() == 'JPEG':
                result_pil.convert('RGB').save(temp_path, format='JPEG', quality=95)
            elif save_format.upper() == 'WEBP':
                result_pil.save(temp_path, format='WEBP', quality=90)
            elif save_format.upper() == 'PNG':
                result_pil.save(temp_path, format='PNG')
            else:
                result_pil.save(temp_path, format=save_format)

            os.replace(temp_path, str(image_path))

            return True, "处理成功"
        except Exception as e:
            try:
                if os.path.exists(str(image_path) + '.tmp'):
                    os.remove(str(image_path) + '.tmp')
            except:
                pass
            return False, str(e)


def find_images(folder_path):
    folder = Path(folder_path)
    image_extensions = {'.jpg', '.jpeg', '.png', '.webp'}
    images = []

    for ext in image_extensions:
        images.extend(folder.rglob(f'*{ext}'))
        images.extend(folder.rglob(f'*{ext.upper()}'))

    return sorted(list(set(images)))
