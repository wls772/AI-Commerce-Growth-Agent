# -*- coding: utf-8 -*-
import sys
import os

sys.path.insert(0, r'd:\AI Growth Operating System\ai-commerce-agent')
os.chdir(r'd:\AI Growth Operating System\ai-commerce-agent')

from database.dashboard_models import DashboardDatabase

db = DashboardDatabase()
alerts = db.get_alert_events(limit=20)

print('=== 告警事件详情 ===')
for i, alert in enumerate(alerts[:10]):
    print(f"\n告警 {i+1}:")
    print(f"  id: {alert.get('id')}")
    print(f"  rule_id: '{alert.get('rule_id')}' (isdigit: {str(alert.get('rule_id', '')).isdigit()})")
    print(f"  alert_level: {alert.get('alert_level')}")
    print(f"  metric_type: {alert.get('metric_type')}")
    print(f"  message: {alert.get('message', '')[:50]}")
