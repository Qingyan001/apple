from datetime import datetime, timedelta
import random
from imageai.models import DetectionRecord
from plant.models import Plant, Panel
from auser.models import User
import pytz

plant = Plant.objects.first()
panel = Panel.objects.filter(plant=plant).first()
user = User.objects.filter(role="super").first()

if not (plant and panel and user):
    print("❌ 数据不全")
else:
    # 清空旧数据（可选）
    DetectionRecord.objects.filter(upload_time__date__gte="2025-10-16").delete()

    # 用 UTC 时间插入
    utc = pytz.UTC
    base = utc.localize(datetime(2025, 10, 16))
    defects = ["Bird-drop", "Clean", "Dusty", "Electrical-damage"]
    modes = ["single", "batch"]

    for i in range(14):
        for h in [9, 15]:
            upload_time = base + timedelta(days=i, hours=h)
            DetectionRecord.objects.create(
                plant_id=plant.id,
                user_id=user.id,
                upload_time=upload_time,
                defect_type=random.choice(defects),
                confidence=round(random.uniform(0.7, 0.95), 4),
                detection_mode=random.choice(modes),
                area_code=panel.area_code,
                panel_code=panel.panel_code,
                original_image_format="jpg",
                result_image_format="jpg",
                original_image_data=b"",
                result_image_data=b"",
            )
    print("✅ 已插入 28 条 UTC 时间检测记录（2025-10-16 到 2025-10-23）")