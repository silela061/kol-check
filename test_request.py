import json

import requests


payload = {
    "target_month": "2026-05",
    "include_unconfirmed": False,
    "base_data": [
        {
            "blogger": "小红",
            "platform": "小红书",
            "base_price": 5000,
            "base_content": "护肤笔记",
            "base_publish_time": "2026-05-12",
            "base_deliverables": "1 篇图文",
            "owner": "Amy",
            "status": "active",
            "notes": "",
        },
        {
            "blogger": "阿明",
            "platform": "抖音",
            "base_price": 8000,
            "base_content": "短视频种草",
            "base_publish_time": "2026-05-18",
            "base_deliverables": "1 条视频",
            "owner": "Ben",
            "status": "active",
            "notes": "",
        },
    ],
    "changes": [
        {
            "month": "2026-05",
            "blogger": "小红",
            "field": "price",
            "new_value": 5500,
            "change_type": "temporary",
            "confirmed": True,
            "notes": "本月加急费用",
        },
        {
            "month": "2026-05",
            "blogger": "阿明",
            "field": "publish_time",
            "new_value": "2026-05-20",
            "change_type": "permanent",
            "confirmed": False,
            "notes": "长期档期调整，待确认",
        },
    ],
}


response = requests.post("http://127.0.0.1:8000/summary", json=payload, timeout=30)
response.raise_for_status()
print(json.dumps(response.json(), ensure_ascii=False, indent=2))
