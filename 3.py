#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
汽车维护保养管理系统 - Python Flask版本（增强版）
包含：
1）报价单中「添加配件（从库存选择）」并在转结算时自动扣库存
2）数据管理新增 云同步（Google Sheet / OneDrive）接口（模拟）
运行方法：python app.py
然后在浏览器打开：http://localhost:5000
"""

from flask import Flask, render_template_string, jsonify, request
import json
import os
from datetime import datetime

app = Flask(__name__)
app.config['JSON_AS_ASCII'] = False  # 支持中文

# 数据文件路径
DATA_FILE = 'auto_maintenance_data.json'

# 初始数据（如果没有文件则使用）
INITIAL_DATA = {
    "customers": [
        {
            "id": "1",
            "name": "张三",
            "phone": "13800138000",
            "address": "北京市朝阳区xx路xx号",
            "vehicles": ["v1"]
        }
    ],
    "vehicles": [
        {
            "id": "v1",
            "customerId": "1",
            "plate": "京A12345",
            "brand": "奥迪",
            "model": "A4L",
            "year": "2020",
            "vin": "LFVBA2XX8L1234567",
            "mileage": 45000,
            "lastServiceDate": "2025-08-20",
            "nextServiceMileage": 50000,
            "nextServiceDate": "2026-02-20",
            "notes": ""
        }
    ],
    "inventory": [
        {
            "id": "i1",
            "name": "机油(5W-30)",
            "category": "机油",
            "quantity": 50,
            "unit": "瓶",
            "purchasePrice": 45,
            "salePrice": 80,
            "lastPurchaseDate": "2025-10-01",
            "supplier": "壳牌供应商"
        }
    ],
    "maintenanceRecords": [
        {
            "id": "m1",
            "recordNumber": "20250820-01",
            "vehicleId": "v1",
            "date": "2025-08-20",
            "mileage": 45000,
            "type": "常规保养",
            "items": [
                {"name": "更换机油", "quantity": 4, "unit": "升", "price": 80.0, "itemType": "service"},
                {"name": "更换机滤", "quantity": 1, "unit": "个", "price": 35.0, "itemType": "parts"}
            ],
            "laborCost": 100,
            "totalCost": 4*80.0 + 1*35.0 + 100,
            "technician": "李师傅",
            "notes": "常规保养，一切正常"
        }
    ],
    "quotes": [],
    "invoices": []
}

# 加载数据
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    # deep copy-like minimal
    return json.loads(json.dumps(INITIAL_DATA))

# 保存数据
def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# 生成ID
def generate_id():
    import random
    import string
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))

# 主页路由
@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

# API: 获取所有数据
@app.route('/api/data', methods=['GET'])
def get_data():
    data = load_data()
    return jsonify(data)

# API: 保存所有数据
@app.route('/api/data', methods=['POST'])
def update_data():
    data = request.json
    save_data(data)
    return jsonify({"success": True, "message": "数据保存成功"})

# API: 添加客户
@app.route('/api/customers', methods=['POST'])
def add_customer():
    data = load_data()
    customer = request.json
    customer['id'] = generate_id()
    customer['vehicles'] = []
    data['customers'].append(customer)
    save_data(data)
    return jsonify({"success": True, "data": customer})

# API: 更新客户
@app.route('/api/customers/<customer_id>', methods=['PUT'])
def update_customer(customer_id):
    data = load_data()
    customer = request.json
    for i, c in enumerate(data['customers']):
        if c['id'] == customer_id:
            data['customers'][i] = customer
            break
    save_data(data)
    return jsonify({"success": True, "data": customer})


# API: 删除客户（新增）
@app.route('/api/customers/<customer_id>', methods=['DELETE'])
def delete_customer(customer_id):
    data = load_data()
    customer = None
    for c in data['customers']:
        if c['id'] == customer_id:
            customer = c
            break
    
    if not customer:
        return jsonify({"success": False, "message": "客户不存在"}), 404
    
    # 删除客户的所有车辆
    vehicle_ids = customer.get('vehicles', [])
    data['vehicles'] = [v for v in data['vehicles'] if v['id'] not in vehicle_ids]
    
    # 删除客户
    data['customers'] = [c for c in data['customers'] if c['id'] != customer_id]
    
    save_data(data)
    return jsonify({"success": True, "message": "客户及其车辆已删除"})

# API: 添加车辆
@app.route('/api/vehicles', methods=['POST'])
def add_vehicle():
    data = load_data()
    vehicle = request.json
    vehicle['id'] = generate_id()
    data['vehicles'].append(vehicle)
    
    # 更新客户的车辆列表
    for customer in data['customers']:
        if customer['id'] == vehicle['customerId']:
            if 'vehicles' not in customer:
                customer['vehicles'] = []
            customer['vehicles'].append(vehicle['id'])
            break
    
    save_data(data)
    return jsonify({"success": True, "data": vehicle})

# API: 更新车辆
@app.route('/api/vehicles/<vehicle_id>', methods=['PUT'])
def update_vehicle(vehicle_id):
    data = load_data()
    vehicle = request.json
    for i, v in enumerate(data['vehicles']):
        if v['id'] == vehicle_id:
            data['vehicles'][i] = vehicle
            break
    save_data(data)
    return jsonify({"success": True, "data": vehicle})


# API: 删除车辆（新增）
@app.route('/api/vehicles/<vehicle_id>', methods=['DELETE'])
def delete_vehicle(vehicle_id):
    data = load_data()
    vehicle = None
    for v in data['vehicles']:
        if v['id'] == vehicle_id:
            vehicle = v
            break
    
    if not vehicle:
        return jsonify({"success": False, "message": "车辆不存在"}), 404
    
    # 从客户的车辆列表中移除
    for customer in data['customers']:
        if 'vehicles' in customer and vehicle_id in customer['vehicles']:
            customer['vehicles'].remove(vehicle_id)
            break
    
    # 删除车辆
    data['vehicles'] = [v for v in data['vehicles'] if v['id'] != vehicle_id]
    
    save_data(data)
    return jsonify({"success": True, "message": "车辆已删除"})

# API: 添加库存
@app.route('/api/inventory', methods=['POST'])
def add_inventory():
    data = load_data()
    item = request.json
    item['id'] = generate_id()
    data['inventory'].append(item)
    save_data(data)
    return jsonify({"success": True, "data": item})

# API: 更新库存
@app.route('/api/inventory/<item_id>', methods=['PUT'])
def update_inventory(item_id):
    data = load_data()
    item = request.json
    for i, inv in enumerate(data['inventory']):
        if inv['id'] == item_id:
            data['inventory'][i] = item
            break
    save_data(data)
    return jsonify({"success": True, "data": item})

# API: 添加维修记录
@app.route('/api/maintenance', methods=['POST'])
def add_maintenance():
    data = load_data()
    record = request.json
    record['id'] = generate_id()
    
    # 生成维修记录编号：日期+两位数字（当天的第几条记录）
    record_date = record.get('date', datetime.now().strftime('%Y-%m-%d'))
    date_str = record_date.replace('-', '')
    
    # 统计当天已有的记录数
    same_day_records = [r for r in data['maintenanceRecords'] if r.get('date') == record_date]
    next_number = len(same_day_records) + 1
    record['recordNumber'] = f"{date_str}-{next_number:02d}"
    
    # 计算总价：每项 单价 * 数量 + 工时费
    items = record.get('items', [])
    total_items = sum((item.get('quantity', 0) * item.get('price', 0)) for item in items)
    labor = record.get('laborCost', 0) or 0
    record['totalCost'] = total_items + labor
    
    data['maintenanceRecords'].append(record)
    
    # 更新车辆里程和保养日期
    for vehicle in data['vehicles']:
        if vehicle['id'] == record['vehicleId']:
            vehicle['mileage'] = record['mileage']
            vehicle['lastServiceDate'] = record['date']
            break
    
    save_data(data)
    return jsonify({"success": True, "data": record})

# API: 添加报价单
@app.route('/api/quotes', methods=['POST'])
def add_quote():
    data = load_data()
    quote = request.json
    quote['id'] = generate_id()
    quote['status'] = 'pending'
    # 计算总价：每项 单价 * 数量 + 工时费
    items = quote.get('items', [])
    total_items = sum((item.get('quantity', 0) * item.get('price', 0)) for item in items)
    labor = quote.get('laborCost', 0) or 0
    quote['totalCost'] = total_items + labor
    data['quotes'].append(quote)
    save_data(data)
    return jsonify({"success": True, "data": quote})


# API: 更新报价单（新增）
@app.route('/api/quotes/<quote_id>', methods=['PUT'])
def update_quote(quote_id):
    data = load_data()
    quote = request.json
    for i, q in enumerate(data['quotes']):
        if q['id'] == quote_id:
            items = quote.get('items', [])
            total_items = sum((item.get('quantity', 0) * item.get('price', 0)) for item in items)
            labor = quote.get('laborCost', 0) or 0
            quote['totalCost'] = total_items + labor
            data['quotes'][i] = quote
            break
    save_data(data)
    return jsonify({"success": True, "data": quote})

# API: 删除报价单（新增）
@app.route('/api/quotes/<quote_id>', methods=['DELETE'])
def delete_quote(quote_id):
    data = load_data()
    data['quotes'] = [q for q in data['quotes'] if q['id'] != quote_id]
    save_data(data)
    return jsonify({"success": True, "message": "报价单已删除"})

# API: 报价单转维修记录（新增）
@app.route('/api/quotes/<quote_id>/convert-to-maintenance', methods=['POST'])
def convert_quote_to_maintenance(quote_id):
    data = load_data()
    quote = None
    for q in data['quotes']:
        if q['id'] == quote_id:
            quote = q
            break
    
    if not quote:
        return jsonify({"success": False, "message": "报价单不存在"}), 404
    
    record = {
        'id': generate_id(),
        'vehicleId': quote['vehicleId'],
        'date': datetime.now().strftime('%Y-%m-%d'),
        'mileage': quote.get('mileage', 0),
        'type': quote.get('type', '维修'),
        'items': quote.get('items', []),
        'laborCost': quote.get('laborCost', 0),
        'totalCost': quote.get('totalCost', 0),
        'technician': quote.get('technician', ''),
        'notes': quote.get('notes', '') + ' (由报价单转换)'
    }
    
    data['maintenanceRecords'].append(record)
    
    for vehicle in data['vehicles']:
        if vehicle['id'] == record['vehicleId']:
            if record['mileage']:
                vehicle['mileage'] = record['mileage']
            vehicle['lastServiceDate'] = record['date']
            break
    
    for q in data['quotes']:
        if q['id'] == quote_id:
            q['status'] = 'converted_to_maintenance'
            break
    
    save_data(data)
    return jsonify({"success": True, "data": record})

# API: 报价单转结算单（已修改：结算时会检查并扣除库存）
@app.route('/api/quotes/<quote_id>/convert', methods=['POST'])
def convert_quote(quote_id):
    data = load_data()
    quote = None
    for q in data['quotes']:
        if q['id'] == quote_id:
            quote = q
            break
    
    if not quote:
        return jsonify({"success": False, "message": "报价单不存在"}), 404

    # === 新增：先检查库存是否足够（针对 itemType == 'parts'） ===
    insufficient = []
    for item in quote.get('items', []):
        if item.get('itemType') == 'parts' or item.get('itemType') == 'inventory' or item.get('fromInventory'):
            # 匹配策略：优先按 inventory id，如果没有则按名称匹配
            inv_matched = None
            inv_id = item.get('inventoryId')
            if inv_id:
                for inv in data['inventory']:
                    if inv['id'] == inv_id:
                        inv_matched = inv
                        break
            else:
                for inv in data['inventory']:
                    if inv['name'] == item.get('name'):
                        inv_matched = inv
                        break
            if inv_matched:
                if inv_matched.get('quantity', 0) < item.get('quantity', 0):
                    insufficient.append({"name": item.get('name'), "need": item.get('quantity', 0), "stock": inv_matched.get('quantity', 0)})
            else:
                insufficient.append({"name": item.get('name'), "need": item.get('quantity', 0), "stock": 0})

    if insufficient:
        # 返回库存不足信息
        return jsonify({"success": False, "message": "库存不足", "details": insufficient}), 400

    # === 若通过检查，则扣减库存并生成结算单 ===
    # 扣减库存
    for item in quote.get('items', []):
        if item.get('itemType') == 'parts' or item.get('itemType') == 'inventory' or item.get('fromInventory'):
            inv_matched = None
            inv_id = item.get('inventoryId')
            if inv_id:
                for inv in data['inventory']:
                    if inv['id'] == inv_id:
                        inv_matched = inv
                        break
            else:
                for inv in data['inventory']:
                    if inv['name'] == item.get('name'):
                        inv_matched = inv
                        break
            if inv_matched:
                inv_matched['quantity'] = max(0, inv_matched.get('quantity', 0) - item.get('quantity', 0))

    # 标记报价为已转结算并生成 invoice
    for q in data['quotes']:
        if q['id'] == quote_id:
            q['status'] = 'converted'
            break

    invoice = quote.copy()
    invoice['id'] = generate_id()
    invoice['quoteId'] = quote_id
    invoice['invoiceDate'] = datetime.now().strftime('%Y-%m-%d')
    invoice['status'] = 'pending'  # 修改：默认为待结算
    # recompute total just in case
    items = invoice.get('items', [])
    total_items = sum((item.get('quantity', 0) * item.get('price', 0)) for item in items)
    labor = invoice.get('laborCost', 0) or 0
    invoice['totalCost'] = total_items + labor

    data['invoices'].append(invoice)
    save_data(data)
    return jsonify({"success": True, "data": invoice})



# API: 确认结算（新增）
@app.route('/api/invoices/<invoice_id>/confirm', methods=['POST'])
def confirm_invoice(invoice_id):
    data = load_data()
    for invoice in data['invoices']:
        if invoice['id'] == invoice_id:
            invoice['status'] = 'paid'
            invoice['paidDate'] = datetime.now().strftime('%Y-%m-%d')
            break
    save_data(data)
    return jsonify({"success": True, "message": "结算确认成功"})

# API: 导出数据
@app.route('/api/export', methods=['GET'])
def export_data():
    data = load_data()
    return jsonify(data)

# API: 导入数据
@app.route('/api/import', methods=['POST'])
def import_data():
    data = request.json
    save_data(data)
    return jsonify({"success": True, "message": "数据导入成功"})

# === 新增：模拟同步到 Google Sheet 的接口（占位） ===
@app.route('/api/sync/google', methods=['POST'])
def sync_google():
    data = load_data()
    # TODO: 在此处实现 Google OAuth + Sheets API 写入（gspread 等）
    # 当前为模拟接口：直接返回成功（前端会提示）
    return jsonify({"success": True, "message": "已模拟同步到 Google Sheet（接口占位，未真实写入）"})

# === 新增：模拟同步到 OneDrive 的接口（占位） ===
@app.route('/api/sync/onedrive', methods=['POST'])
def sync_onedrive():
    data = load_data()
    # TODO: 在此处实现 OneDrive 文件写入或 Microsoft Graph API 集成（msal 等）
    # 当前为模拟接口：直接返回成功（前端会提示）
    return jsonify({"success": True, "message": "已模拟同步到 OneDrive（接口占位，未真实写入）"})

# API: 清空数据（危险操作）
@app.route('/api/clear', methods=['POST'])
def api_clear():
    empty = {
        "customers": [],
        "vehicles": [],
        "inventory": [],
        "maintenanceRecords": [],
        "quotes": [],
        "invoices": []
    }
    save_data(empty)
    return jsonify({"success": True, "message": "已清空数据"})

# ----------------- 前端 HTML 模板（包含 JS） -----------------
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>汽车维护保养管理系统</title>
    <style>
        /* （样式与原版一致，略） */
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif; background: #f5f5f5; }
        .header { background: white; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .header-content { max-width: 1200px; margin: 0 auto; padding: 20px; display: flex; align-items: center; justify-content: space-between; }
        .header h1 { font-size: 24px; color: #333; display: flex; align-items: center; gap: 10px; }
        .header-icon { color: #3b82f6; font-size: 28px; }
        .backup-btn { background: #10b981; color: white; border: none; padding: 10px 20px; border-radius: 6px; cursor: pointer; }
        .backup-btn:hover { background: #059669; }
        .tabs { background: white; margin: 20px auto; max-width: 1200px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); overflow: hidden; }
        .tab-list { display: flex; border-bottom: 1px solid #e5e7eb; }
        .tab-btn { flex: 1; padding: 15px; border: none; background: white; cursor: pointer; font-size: 14px; font-weight: 600; color: #6b7280; transition: all 0.2s; }
        .tab-btn.active { background: #3b82f6; color: white; }
        .tab-btn:hover:not(.active) { background: #f3f4f6; }
        .container { max-width: 1200px; margin: 0 auto 20px; padding: 0 20px; }
        .content { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); display: none; }
        .content.active { display: block; }
        .btn { padding: 10px 20px; border: none; border-radius: 6px; cursor: pointer; font-size: 14px; font-weight: 500; transition: all 0.2s; }
        .btn-primary { background: #3b82f6; color: white; }
        .btn-primary:hover { background: #2563eb; }
        .btn-success { background: #10b981; color: white; }
        .btn-success:hover { background: #059669; }
        .btn-danger { background: #ef4444; color: white; }
        .btn-danger:hover { background: #dc2626; }
        .btn-secondary { background: #6b7280; color: white; }
        .btn-secondary:hover { background: #4b5563; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #e5e7eb; }
        th { background: #f9fafb; font-weight: 600; color: #374151; }
        tr:hover { background: #f9fafb; }
        .card { background: white; border: 1px solid #e5e7eb; border-radius: 8px; padding: 16px; margin-bottom: 16px; }
        .card-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; margin-top: 20px; }
        .stat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 16px; margin-bottom: 20px; }
        .stat-card { padding: 20px; border-radius: 8px; border-left: 4px solid; }
        .stat-card.blue { background: #eff6ff; border-color: #3b82f6; }
        .stat-card.green { background: #f0fdf4; border-color: #10b981; }
        .stat-card.orange { background: #fff7ed; border-color: #f97316; }
        .stat-card.purple { background: #faf5ff; border-color: #a855f7; }
        .stat-value { font-size: 32px; font-weight: bold; margin-top: 8px; }
        .modal { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.5); z-index: 1000; }
        .modal.active { display: flex; align-items: center; justify-content: center; }
        .modal-content { background: white; border-radius: 8px; width: 90%; max-width: 800px; max-height: 90vh; overflow-y: auto; }
        .modal-header { padding: 20px; border-bottom: 1px solid #e5e7eb; display: flex; justify-content: space-between; align-items: center; }
        .modal-body { padding: 20px; }
        .modal-close { background: none; border: none; font-size: 24px; cursor: pointer; color: #6b7280; }
        .modal-close:hover { color: #374151; }
        .form-group { margin-bottom: 16px; }
        .form-label { display: block; margin-bottom: 6px; font-weight: 500; color: #374151; }
        .form-input { width: 100%; padding: 10px; border: 1px solid #d1d5db; border-radius: 6px; font-size: 14px; }
        .form-input:focus { outline: none; border-color: #3b82f6; }
        .form-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; }
        .search-box { margin-bottom: 20px; position: relative; }
        .search-input { width: 100%; padding: 10px 10px 10px 40px; border: 1px solid #d1d5db; border-radius: 6px; }
        .search-icon { position: absolute; left: 12px; top: 12px; color: #9ca3af; }
        .alert { padding: 16px; border-radius: 8px; margin-bottom: 16px; border-left: 4px solid; }
        .alert-warning { background: #fef3c7; border-color: #f59e0b; color: #92400e; }
        .alert-success { background: #d1fae5; border-color: #10b981; color: #065f46; }
        .alert-info { background: #dbeafe; border-color: #3b82f6; color: #1e40af; }
        .toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
        .hidden { display: none !important; }
        .loading { text-align: center; padding: 40px; color: #6b7280; }
        @media (max-width: 768px) {
            .header-content { flex-direction: column; gap: 10px; }
            .tab-list { flex-wrap: wrap; }
            .tab-btn { font-size: 12px; padding: 12px 8px; }
            .stat-grid { grid-template-columns: 1fr; }
            .card-grid { grid-template-columns: 1fr; }
        }
    </style>
</head>
<body>
    <!-- 导航栏 -->
    <div class="header">
        <div class="header-content">
            <h1>
                <span class="header-icon">🔧</span>
                汽车维护保养管理系统
            </h1>
            <button class="backup-btn" onclick="openBackupModal()">📦 数据管理</button>
        </div>
    </div>

    <!-- 标签页 -->
    <div class="tabs">
        <div class="tab-list">
            <button class="tab-btn active" onclick="switchTab('dashboard')">📊 看板</button>
            <button class="tab-btn" onclick="switchTab('customers')">👥 客户管理</button>
            <button class="tab-btn" onclick="switchTab('vehicles')">🚗 车辆管理</button>
            <button class="tab-btn" onclick="switchTab('inventory')">📦 库存管理</button>
            <button class="tab-btn" onclick="switchTab('maintenance')">🔧 维修记录</button>
            <button class="tab-btn" onclick="switchTab('quotes')">💰 报价结算</button>
        </div>
    </div>

    <!-- 内容区 -->
    <div class="container">
        <!-- 看板 -->
        <div id="dashboard" class="content active">
            <div class="stat-grid">
                <div class="stat-card blue">
                    <div>客户总数</div>
                    <div class="stat-value" id="stat-customers">0</div>
                </div>
                <div class="stat-card green">
                    <div>车辆总数</div>
                    <div class="stat-value" id="stat-vehicles">0</div>
                </div>
                <div class="stat-card orange">
                    <div>待处理报价</div>
                    <div class="stat-value" id="stat-quotes">0</div>
                </div>
                <div class="stat-card purple">
                    <div>本月收入</div>
                    <div class="stat-value" id="stat-revenue">¥0</div>
                </div>
            </div>
            
            <div class="alert alert-warning" id="maintenance-alerts"></div>
            
            <h3 style="margin-top: 20px; margin-bottom: 10px;">最近维修记录</h3>
            <table id="recent-maintenance-table">
                <thead>
                    <tr>
                        <th>日期</th>
                        <th>车牌</th>
                        <th>类型</th>
                        <th>里程</th>
                        <th>费用</th>
                        <th>技师</th>
                    </tr>
                </thead>
                <tbody></tbody>
            </table>
        </div>

        <!-- 客户管理 -->
        <div id="customers" class="content">
            <div class="toolbar">
                <h2>客户管理</h2>
                <button class="btn btn-primary" onclick="openCustomerModal()">➕ 添加客户</button>
            </div>
            <div class="search-box">
                <span class="search-icon">🔍</span>
                <input type="text" class="search-input" placeholder="搜索客户姓名或电话..." onkeyup="searchCustomers(this.value)">
            </div>
            <table id="customers-table">
                <thead>
                    <tr>
                        <th>姓名</th>
                        <th>电话</th>
                        <th>地址</th>
                        <th>车辆数</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody></tbody>
            </table>
        </div>

        <!-- 车辆管理 -->
        <div id="vehicles" class="content">
            <div class="toolbar">
                <h2>车辆管理</h2>
            </div>
            <div class="search-box">
                <span class="search-icon">🔍</span>
                <input type="text" class="search-input" placeholder="搜索车牌、品牌或型号..." onkeyup="searchVehicles(this.value)">
            </div>
            <div class="card-grid" id="vehicles-grid"></div>
        </div>

        <!-- 库存管理 -->
        <div id="inventory" class="content">
            <div class="toolbar">
                <h2>库存管理</h2>
                <button class="btn btn-primary" onclick="openInventoryModal()">➕ 添加库存</button>
            </div>
            <div class="search-box">
                <span class="search-icon">🔍</span>
                <input type="text" class="search-input" placeholder="搜索配件名称或分类..." onkeyup="searchInventory(this.value)">
            </div>
            <table id="inventory-table">
                <thead>
                    <tr>
                        <th>名称</th>
                        <th>分类</th>
                        <th>库存</th>
                        <th>进货价</th>
                        <th>售价</th>
                        <th>供应商</th>
                        <th>最后进货</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody></tbody>
            </table>
        </div>

        <!-- 维修记录 -->
        <div id="maintenance" class="content">
            <div class="toolbar">
                <h2>维修记录</h2>
                <button class="btn btn-primary" onclick="openMaintenanceModal()">➕ 添加记录</button>
            </div>
            <div id="maintenance-list"></div>
        </div>

        <!-- 报价结算 -->
        <div id="quotes" class="content">
            <h2>报价单</h2>
            <button class="btn btn-primary" onclick="openQuoteModal()" style="margin-bottom: 20px;">➕ 新建报价</button>
            <table id="quotes-table">
                <thead>
                    <tr>
                        <th>日期</th>
                        <th>车牌</th>
                        <th>客户</th>
                        <th>金额</th>
                        <th>状态</th>
                        <th>操作</th>
                    </tr>
                </thead>
                <tbody></tbody>
            </table>
            
            <h2 style="margin-top: 40px;">结算单</h2>
            <table id="invoices-table">
                <thead>
                    <tr>
                        <th>结算日期</th>
                        <th>车牌</th>
                        <th>客户</th>
                        <th>金额</th>
                        <th>状态</th>
                    </tr>
                </thead>
                <tbody></tbody>
            </table>
        </div>
    </div>

    <!-- 模态框容器 -->
    <div id="modal-container"></div>

    <script>
        // 全局数据
        let appData = {
            customers: [],
            vehicles: [],
            inventory: [],
            maintenanceRecords: [],
            quotes: [],
            invoices: []
        };

        // 加载数据
        async function loadData() {
            try {
                const response = await fetch('/api/data');
                appData = await response.json();
                renderAll();
            } catch (error) {
                console.error('加载数据失败:', error);
                alert('加载数据失败，请刷新页面重试');
            }
        }

        // 渲染所有内容
        function renderAll() {
            renderDashboard();
            renderCustomers();
            renderVehicles();
            renderInventory();
            renderMaintenance();
            renderQuotes();
        }

        // 切换标签页
        function switchTab(tabName) {
            document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
            event.target.classList.add('active');
            document.querySelectorAll('.content').forEach(content => content.classList.remove('active'));
            document.getElementById(tabName).classList.add('active');
        }

        // 渲染看板
        function renderDashboard() {
            document.getElementById('stat-customers').textContent = appData.customers.length;
            document.getElementById('stat-vehicles').textContent = appData.vehicles.length;
            document.getElementById('stat-quotes').textContent = appData.quotes.filter(q => q.status === 'pending').length;
            
            const currentMonth = new Date().getMonth();
            const monthlyRevenue = appData.invoices
                .filter(inv => new Date(inv.invoiceDate).getMonth() === currentMonth && inv.status === 'paid')
                .reduce((sum, inv) => sum + (inv.totalCost || 0), 0);
            document.getElementById('stat-revenue').textContent = '¥' + monthlyRevenue.toFixed(2);
            
            const alerts = getMaintenanceDue();
            const alertsDiv = document.getElementById('maintenance-alerts');
            if (alerts.length === 0) {
                alertsDiv.innerHTML = '<strong>✅ 暂无需要保养的车辆</strong>';
            } else {
                alertsDiv.innerHTML = '<strong>⚠️ 保养提醒 (' + alerts.length + ')</strong><br><br>' +
                    alerts.map(v => {
                        const customer = appData.customers.find(c => c.id === v.customerId);
                        return `<div style="margin-bottom: 10px;">
                            <strong>${v.plate}</strong> - ${v.brand} ${v.model} (${customer?.name} ${customer?.phone})<br>
                            <span style="color: #dc2626;">距离保养里程还有 ${v.nextServiceMileage - v.mileage} 公里</span>
                        </div>`;
                    }).join('');
            }
            
            const tbody = document.querySelector('#recent-maintenance-table tbody');
            tbody.innerHTML = appData.maintenanceRecords.slice(-10).reverse().map(record => {
                const vehicle = appData.vehicles.find(v => v.id === record.vehicleId);
                return `<tr>
                    <td style="font-family: monospace;">${record.recordNumber || '无'}</td>
                    <td>${record.date}</td>
                    <td>${vehicle?.plate}</td>
                    <td>${record.type}</td>
                    <td>${record.mileage} km</td>
                    <td style="font-weight: bold;">¥${(record.totalCost || 0).toFixed(2)}</td>
                    <td>${record.technician}</td>
                </tr>`;
            }).join('');
        }

        // 获取需要保养的车辆
        function getMaintenanceDue() {
            return appData.vehicles.filter(v => {
                const mileageDue = v.mileage >= v.nextServiceMileage - 1000;
                return mileageDue;
            });
        }

        // 渲染客户列表
        function renderCustomers(filter = '') {
            const tbody = document.querySelector('#customers-table tbody');
            const filtered = appData.customers.filter(c => 
                c.name.includes(filter) || c.phone.includes(filter)
            );
            
            tbody.innerHTML = filtered.map(customer => `
                <tr>
                    <td><strong>${customer.name}</strong></td>
                    <td>${customer.phone}</td>
                    <td>${customer.address || ''}</td>
                    <td>${(customer.vehicles || []).length}</td>
                    <td>
                        <button class="btn btn-primary" style="padding: 6px 12px; margin-right: 5px;" onclick='editCustomer(${JSON.stringify(customer)})'>编辑</button>
                        <button class="btn btn-success" style="padding: 6px 12px; margin-right: 5px;" onclick='openVehicleModal("${customer.id}")'>添加车辆</button>
                        <button class="btn btn-danger" style="padding: 6px 12px;" onclick='deleteCustomer("${customer.id}")'>删除</button>
                    </td>
                </tr>
            `).join('');
        }

        // 搜索客户
        function searchCustomers(query) {
            renderCustomers(query);
        }

        // 渲染车辆列表
        function renderVehicles(filter = '') {
            const grid = document.getElementById('vehicles-grid');
            const filtered = appData.vehicles.filter(v =>
                v.plate.includes(filter) || v.brand.includes(filter) || v.model.includes(filter)
            );
            
            grid.innerHTML = filtered.map(vehicle => {
                const customer = appData.customers.find(c => c.id === vehicle.customerId);
                const records = appData.maintenanceRecords.filter(r => r.vehicleId === vehicle.id);
                
                return `<div class="card">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                        <div>
                            <h3 style="margin-bottom: 5px;">${vehicle.plate}</h3>
                            <p style="color: #6b7280;">${vehicle.brand} ${vehicle.model} (${vehicle.year})</p>
                        </div>
                        <div style="font-size: 32px;">🚗</div>
                    </div>
                    <div style="font-size: 14px; line-height: 1.8;">
                        <p><strong>车主:</strong> ${customer?.name} (${customer?.phone})</p>
                        <p><strong>车架号:</strong> ${vehicle.vin}</p>
                        <p><strong>当前里程:</strong> ${vehicle.mileage} km</p>
                        <p><strong>上次保养:</strong> ${vehicle.lastServiceDate}</p>
                        <p><strong>下次保养:</strong> ${vehicle.nextServiceMileage} km 或 ${vehicle.nextServiceDate}</p>
                        <p><strong>维修记录:</strong> ${records.length} 次</p>
                        ${vehicle.notes ? `<p><strong>备注:</strong> ${vehicle.notes}</p>` : ''}
                    </div>
                    <div style="margin-top: 15px; display: flex; gap: 10px;">
                        <button class="btn btn-primary" style="flex: 1;" onclick='editVehicle(${JSON.stringify(vehicle)})'>编辑</button>
                        <button class="btn btn-success" style="flex: 1;" onclick='openMaintenanceModal("${vehicle.id}")'>维修记录</button>
                        <button class="btn btn-danger" style="flex: 1;" onclick='deleteVehicle("${vehicle.id}")'>删除</button>
                    </div>
                </div>`;
            }).join('');
        }

        // 搜索车辆
        function searchVehicles(query) {
            renderVehicles(query);
        }

        // 渲染库存列表
        function renderInventory(filter = '') {
            const tbody = document.querySelector('#inventory-table tbody');
            const filtered = appData.inventory.filter(i =>
                i.name.includes(filter) || i.category.includes(filter)
            );
            
            tbody.innerHTML = filtered.map(item => `
                <tr>
                    <td><strong>${item.name}</strong></td>
                    <td>${item.category}</td>
                    <td style="${item.quantity < 10 ? 'color: #dc2626; font-weight: bold;' : ''}">${item.quantity} ${item.unit}</td>
                    <td>¥${(item.purchasePrice || 0).toFixed(2)}</td>
                    <td style="font-weight: bold;">¥${(item.salePrice || 0).toFixed(2)}</td>
                    <td>${item.supplier || ''}</td>
                    <td>${item.lastPurchaseDate}</td>
                    <td>
                        <button class="btn btn-primary" style="padding: 6px 12px;" onclick='editInventory(${JSON.stringify(item)})'>编辑</button>
                    </td>
                </tr>
            `).join('');
        }

        // 搜索库存
        function searchInventory(query) {
            renderInventory(query);
        }

        // 渲染维修记录
        function renderMaintenance() {
            const list = document.getElementById('maintenance-list');
            list.innerHTML = (appData.maintenanceRecords || []).slice().reverse().map(record => {
                const vehicle = appData.vehicles.find(v => v.id === record.vehicleId);
                const customer = appData.customers.find(c => c.id === vehicle?.customerId);
                
                return `<div class="card">
                    <div style="display: flex; justify-between; margin-bottom: 10px;">
                        <div>
                            <h3>${vehicle?.plate} - ${vehicle?.brand} ${vehicle?.model}</h3>
                            <p style="color: #6b7280; font-size: 14px;">车主: ${customer?.name} | 技师: ${record.technician}</p>
                            <p style="color: #6b7280; font-size: 14px;">编号: ${record.recordNumber || '无'} | ${record.date} | 里程: ${record.mileage} km</p>
                        </div>
                        <span style="background: #dbeafe; color: #1e40af; padding: 4px 12px; border-radius: 20px; height: fit-content;">
                            ${record.type}
                        </span>
                    </div>
                    <div style="background: #f9fafb; padding: 12px; border-radius: 6px; margin-bottom: 10px;">
                        <p style="font-weight: 600; margin-bottom: 8px;">服务项目:</p>
                        <ul style="list-style: none;">
                            ${record.items.map(item => `
                                <li style="display: flex; justify-between; margin-bottom: 4px; font-size: 14px;">
                                    <span>${item.name} x ${item.quantity} ${item.unit}</span>
                                    <span style="font-weight: 600;">¥${item.price.toFixed(2)}</span>
                                </li>
                            `).join('')}
                            <li style="display: flex; justify-content: space-between; border-top: 1px solid #e5e7eb; padding-top: 4px; margin-top: 4px; font-size: 14px;">
                                <span>工时费</span>
                                <span style="font-weight: 600;">¥${(record.laborCost || 0).toFixed(2)}</span>
                            </li>
                        </ul>
                    </div>
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <p style="color: #6b7280; font-size: 14px;">备注: ${record.notes || '无'}</p>
                        <p style="font-size: 18px; font-weight: bold; color: #3b82f6;">
                            总计: ¥${(record.totalCost || 0).toFixed(2)}
                        </p>
                    </div>
                </div>`;
            }).join('');
        }

        // 渲染报价单和结算单
        function renderQuotes() {
            const quotesTbody = document.querySelector('#quotes-table tbody');
            quotesTbody.innerHTML = (appData.quotes || []).map(quote => {
                const vehicle = appData.vehicles.find(v => v.id === quote.vehicleId);
                const customer = appData.customers.find(c => c.id === vehicle?.customerId);
                
                let statusText = '待确认';
                let statusColor = '#fef3c7';
                let statusTextColor = '#92400e';
                
                if (quote.status === 'converted') {
                    statusText = '已转结算';
                    statusColor = '#e5e7eb';
                    statusTextColor = '#374151';
                } else if (quote.status === 'converted_to_maintenance') {
                    statusText = '已转维修';
                    statusColor = '#dbeafe';
                    statusTextColor = '#1e40af';
                }
                
                return `<tr>
                    <td>${quote.date}</td>
                    <td>${vehicle?.plate}</td>
                    <td>${customer?.name}</td>
                    <td style="font-weight: bold;">¥${(quote.totalCost || 0).toFixed(2)}</td>
                    <td>
                        <span style="background: ${statusColor}; 
                                     color: ${statusTextColor}; 
                                     padding: 4px 12px; border-radius: 20px; font-size: 12px;">
                            ${statusText}
                        </span>
                    </td>
                    <td>
                        <button class="btn btn-primary" style="padding: 4px 8px; margin-right: 5px; font-size: 12px;" onclick="viewQuoteById('${quote.id}')">详情</button>
                        ${quote.status === 'pending' ? 
                            `<button class="btn btn-success" style="padding: 4px 8px; margin-right: 5px; font-size: 12px;" onclick="editQuoteById('${quote.id}')">修改</button>
                            <button class="btn btn-success" style="padding: 4px 8px; margin-right: 5px; font-size: 12px;" onclick="convertQuoteToMaintenance('${quote.id}')">转维修</button>
                            <button class="btn btn-success" style="padding: 4px 8px; margin-right: 5px; font-size: 12px;" onclick="convertToInvoice('${quote.id}')">转结算</button>
                            <button class="btn btn-danger" style="padding: 4px 8px; font-size: 12px;" onclick="deleteQuote('${quote.id}')">删除</button>` 
                            : quote.status === 'converted_to_maintenance' ?
                            `<button class="btn btn-success" style="padding: 4px 8px; font-size: 12px;" onclick="convertToInvoice('${quote.id}')">转结算</button>`
                            : ''}
                    </td>
                </tr>`;
            }).join('');
            
            const invoicesTbody = document.querySelector('#invoices-table tbody');
            invoicesTbody.innerHTML = (appData.invoices || []).map(invoice => {
                const vehicle = appData.vehicles.find(v => v.id === invoice.vehicleId);
                const customer = appData.customers.find(c => c.id === vehicle?.customerId);
                
                const isPending = invoice.status === 'pending';
                const statusText = isPending ? '待结算' : '已结算';
                const statusColor = isPending ? '#fef3c7' : '#d1fae5';
                const statusTextColor = isPending ? '#92400e' : '#065f46';
                
                return `<tr>
                    <td>${invoice.invoiceDate}</td>
                    <td>${vehicle?.plate}</td>
                    <td>${customer?.name}</td>
                    <td style="font-weight: bold; color: #10b981;">¥${(invoice.totalCost || 0).toFixed(2)}</td>
                    <td>
                        <span style="background: ${statusColor}; color: ${statusTextColor}; padding: 4px 12px; border-radius: 20px; font-size: 12px;">
                            ${statusText}
                        </span>
                    </td>
                    <td>
                        ${isPending ? 
                            `<button class="btn btn-success" style="padding: 6px 12px;" onclick="confirmInvoice('${invoice.id}')">确定结算</button>` 
                            : `<span style="color: #6b7280; font-size: 12px;">已于 ${invoice.paidDate || ''} 结算</span>`}
                    </td>
                </tr>`;
            }).join('');
        }

        // 打开客户模态框
        function openCustomerModal(customer = null) {
            const isEdit = customer !== null;
            showModal('客户信息', `
                <form onsubmit="saveCustomer(event, ${isEdit})">
                    <input type="hidden" id="customer-id" value="${customer?.id || ''}">
                    <div class="form-group">
                        <label class="form-label">客户姓名 *</label>
                        <input type="text" class="form-input" id="customer-name" required value="${customer?.name || ''}">
                    </div>
                    <div class="form-group">
                        <label class="form-label">联系电话 *</label>
                        <input type="tel" class="form-input" id="customer-phone" required value="${customer?.phone || ''}">
                    </div>
                    <div class="form-group">
                        <label class="form-label">地址</label>
                        <input type="text" class="form-input" id="customer-address" value="${customer?.address || ''}">
                    </div>
                    <div style="display: flex; gap: 10px; margin-top: 20px;">
                        <button type="submit" class="btn btn-primary" style="flex: 1;">保存</button>
                        <button type="button" class="btn btn-secondary" style="flex: 1;" onclick="closeModal()">取消</button>
                    </div>
                </form>
            `);
        }

        // 编辑客户
        function editCustomer(customer) {
            openCustomerModal(customer);
        }

        // 保存客户
        async function saveCustomer(event, isEdit) {
            event.preventDefault();
            
            const customerData = {
                id: document.getElementById('customer-id').value,
                name: document.getElementById('customer-name').value,
                phone: document.getElementById('customer-phone').value,
                address: document.getElementById('customer-address').value,
                vehicles: isEdit ? (appData.customers.find(c => c.id === document.getElementById('customer-id').value)?.vehicles || []) : []
            };
            
            try {
                if (isEdit) {
                    await fetch(`/api/customers/${customerData.id}`, {
                        method: 'PUT',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(customerData)
                    });
                } else {
                    await fetch('/api/customers', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(customerData)
                    });
                }
                
                await loadData();
                closeModal();
                alert('保存成功！');
            } catch (error) {
                alert('保存失败，请重试');
            }
        }



        // 删除客户（新增）
        async function deleteCustomer(customerId) {
            if (!confirm('确定要删除此客户及其所有车辆吗？此操作不可恢复！')) return;
            
            try {
                await fetch(`/api/customers/${customerId}`, {
                    method: 'DELETE'
                });
                await loadData();
                alert('客户已删除！');
            } catch (error) {
                alert('删除失败，请重试');
            }
        }

        // 删除车辆（新增）
        async function deleteVehicle(vehicleId) {
            if (!confirm('确定要删除此车辆吗？')) return;
            
            try {
                await fetch(`/api/vehicles/${vehicleId}`, {
                    method: 'DELETE'
                });
                await loadData();
                alert('车辆已删除！');
            } catch (error) {
                alert('删除失败，请重试');
            }
        }

        // 打开车辆模态框
        function openVehicleModal(customerId = '', vehicle = null) {
            const isEdit = vehicle !== null;
            showModal('车辆信息', `
                <form onsubmit="saveVehicle(event, ${isEdit})">
                    <input type="hidden" id="vehicle-id" value="${vehicle?.id || ''}">
                    <div class="form-group">
                        <label class="form-label">车主 *</label>
                        <select class="form-input" id="vehicle-customer" required>
                            <option value="">选择车主</option>
                            ${appData.customers.map(c => 
                                `<option value="${c.id}" ${c.id === (vehicle?.customerId || customerId) ? 'selected' : ''}>${c.name} - ${c.phone}</option>`
                            ).join('')}
                        </select>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label class="form-label">车牌号 *</label>
                            <input type="text" class="form-input" id="vehicle-plate" required value="${vehicle?.plate || ''}">
                        </div>
                        <div class="form-group">
                            <label class="form-label">品牌 *</label>
                            <input type="text" class="form-input" id="vehicle-brand" required value="${vehicle?.brand || ''}">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label class="form-label">型号 *</label>
                            <input type="text" class="form-input" id="vehicle-model" required value="${vehicle?.model || ''}">
                        </div>
                        <div class="form-group">
                            <label class="form-label">年份 *</label>
                            <input type="text" class="form-input" id="vehicle-year" required value="${vehicle?.year || ''}">
                        </div>
                    </div>
                    <div class="form-group">
                        <label class="form-label">车架号(VIN)</label>
                        <input type="text" class="form-input" id="vehicle-vin" value="${vehicle?.vin || ''}">
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label class="form-label">当前里程(km)</label>
                            <input type="number" class="form-input" id="vehicle-mileage" value="${vehicle?.mileage || ''}">
                        </div>
                        <div class="form-group">
                            <label class="form-label">上次保养日期</label>
                            <input type="date" class="form-input" id="vehicle-lastServiceDate" value="${vehicle?.lastServiceDate || ''}">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label class="form-label">下次保养里程(km)</label>
                            <input type="number" class="form-input" id="vehicle-nextServiceMileage" value="${vehicle?.nextServiceMileage || ''}">
                        </div>
                        <div class="form-group">
                            <label class="form-label">下次保养日期</label>
                            <input type="date" class="form-input" id="vehicle-nextServiceDate" value="${vehicle?.nextServiceDate || ''}">
                        </div>
                    </div>
                    <div class="form-group">
                        <label class="form-label">备注</label>
                        <textarea class="form-input" id="vehicle-notes" rows="3">${vehicle?.notes || ''}</textarea>
                    </div>
                    <div style="display: flex; gap: 10px; margin-top: 20px;">
                        <button type="submit" class="btn btn-primary" style="flex: 1;">保存</button>
                        <button type="button" class="btn btn-secondary" style="flex: 1;" onclick="closeModal()">取消</button>
                    </div>
                </form>
            `);
        }

        // 编辑车辆
        function editVehicle(vehicle) {
            openVehicleModal('', vehicle);
        }

        // 保存车辆
        async function saveVehicle(event, isEdit) {
            event.preventDefault();
            
            const vehicleData = {
                id: document.getElementById('vehicle-id').value,
                customerId: document.getElementById('vehicle-customer').value,
                plate: document.getElementById('vehicle-plate').value,
                brand: document.getElementById('vehicle-brand').value,
                model: document.getElementById('vehicle-model').value,
                year: document.getElementById('vehicle-year').value,
                vin: document.getElementById('vehicle-vin').value,
                mileage: parseInt(document.getElementById('vehicle-mileage').value) || 0,
                lastServiceDate: document.getElementById('vehicle-lastServiceDate').value,
                nextServiceMileage: parseInt(document.getElementById('vehicle-nextServiceMileage').value) || 0,
                nextServiceDate: document.getElementById('vehicle-nextServiceDate').value,
                notes: document.getElementById('vehicle-notes').value
            };
            
            try {
                if (isEdit) {
                    await fetch(`/api/vehicles/${vehicleData.id}`, {
                        method: 'PUT',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(vehicleData)
                    });
                } else {
                    await fetch('/api/vehicles', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(vehicleData)
                    });
                }
                
                await loadData();
                closeModal();
                alert('保存成功！');
            } catch (error) {
                alert('保存失败，请重试');
            }
        }

        // 打开库存模态框
        function openInventoryModal(item = null) {
            const isEdit = item !== null;
            showModal('库存信息', `
                <form onsubmit="saveInventory(event, ${isEdit})">
                    <input type="hidden" id="inventory-id" value="${item?.id || ''}">
                    <div class="form-row">
                        <div class="form-group">
                            <label class="form-label">配件名称 *</label>
                            <input type="text" class="form-input" id="inventory-name" required value="${item?.name || ''}">
                        </div>
                        <div class="form-group">
                            <label class="form-label">分类 *</label>
                            <input type="text" class="form-input" id="inventory-category" required value="${item?.category || ''}">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label class="form-label">数量 *</label>
                            <input type="number" class="form-input" id="inventory-quantity" required value="${item?.quantity || ''}">
                        </div>
                        <div class="form-group">
                            <label class="form-label">单位 *</label>
                            <input type="text" class="form-input" id="inventory-unit" required value="${item?.unit || ''}">
                        </div>
                        <div class="form-group">
                            <label class="form-label">进货日期</label>
                            <input type="date" class="form-input" id="inventory-date" value="${item?.lastPurchaseDate || new Date().toISOString().split('T')[0]}">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label class="form-label">进货价 *</label>
                            <input type="number" step="0.01" class="form-input" id="inventory-purchase" required value="${item?.purchasePrice || ''}">
                        </div>
                        <div class="form-group">
                            <label class="form-label">售价 *</label>
                            <input type="number" step="0.01" class="form-input" id="inventory-sale" required value="${item?.salePrice || ''}">
                        </div>
                    </div>
                    <div class="form-group">
                        <label class="form-label">供应商</label>
                        <input type="text" class="form-input" id="inventory-supplier" value="${item?.supplier || ''}">
                    </div>
                    <div style="display: flex; gap: 10px; margin-top: 20px;">
                        <button type="submit" class="btn btn-primary" style="flex: 1;">保存</button>
                        <button type="button" class="btn btn-secondary" style="flex: 1;" onclick="closeModal()">取消</button>
                    </div>
                </form>
            `);
        }

        // 编辑库存
        function editInventory(item) {
            openInventoryModal(item);
        }

        // 保存库存
        async function saveInventory(event, isEdit) {
            event.preventDefault();
            
            const inventoryData = {
                id: document.getElementById('inventory-id').value,
                name: document.getElementById('inventory-name').value,
                category: document.getElementById('inventory-category').value,
                quantity: parseInt(document.getElementById('inventory-quantity').value),
                unit: document.getElementById('inventory-unit').value,
                purchasePrice: parseFloat(document.getElementById('inventory-purchase').value),
                salePrice: parseFloat(document.getElementById('inventory-sale').value),
                lastPurchaseDate: document.getElementById('inventory-date').value,
                supplier: document.getElementById('inventory-supplier').value
            };
            
            try {
                if (isEdit) {
                    await fetch(`/api/inventory/${inventoryData.id}`, {
                        method: 'PUT',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(inventoryData)
                    });
                } else {
                    await fetch('/api/inventory', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(inventoryData)
                    });
                }
                
                await loadData();
                closeModal();
                alert('保存成功！');
            } catch (error) {
                alert('保存失败，请重试');
            }
        }

        // 打开维修记录模态框
        function openMaintenanceModal(vehicleId = '') {
            let itemsHTML = '';
            showModal('维修记录', `
                <form onsubmit="saveMaintenance(event)">
                    <div class="form-group">
                        <label class="form-label">车辆 *</label>
                        <select class="form-input" id="maintenance-vehicle" required onchange="updateMileage()">
                            <option value="">选择车辆</option>
                            ${appData.vehicles.map(v => {
                                const customer = appData.customers.find(c => c.id === v.customerId);
                                return `<option value="${v.id}" data-mileage="${v.mileage}" ${v.id === vehicleId ? 'selected' : ''}>
                                    ${v.plate} - ${v.brand} ${v.model} (${customer?.name})
                                </option>`;
                            }).join('')}
                        </select>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label class="form-label">日期 *</label>
                            <input type="date" class="form-input" id="maintenance-date" required value="${new Date().toISOString().split('T')[0]}">
                        </div>
                        <div class="form-group">
                            <label class="form-label">里程(km) *</label>
                            <input type="number" class="form-input" id="maintenance-mileage" required>
                        </div>
                        <div class="form-group">
                            <label class="form-label">类型 *</label>
                            <select class="form-input" id="maintenance-type" required>
                                <option value="">选择类型</option>
                                <option value="常规保养">常规保养</option>
                                <option value="大保养">大保养</option>
                                <option value="维修">维修</option>
                                <option value="检查">检查</option>
                            </select>
                        </div>
                    </div>
                    <div class="form-group">
                        <label class="form-label">服务项目</label>
                        <div id="maintenance-items">${itemsHTML}</div>
                        <div style="margin-top: 10px; display: flex; gap: 10px;">
                            <button type="button" class="btn btn-secondary" onclick="addMaintenanceItem()">+ 添加项目</button>
                            <button type="button" class="btn btn-success" onclick="selectFromInventory()">从库存选择</button>
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label class="form-label">工时费</label>
                            <input type="number" step="0.01" class="form-input" id="maintenance-labor" value="0">
                        </div>
                        <div class="form-group">
                            <label class="form-label">技师 *</label>
                            <input type="text" class="form-input" id="maintenance-technician" required>
                        </div>
                    </div>
                    <div class="form-group">
                        <label class="form-label">备注</label>
                        <textarea class="form-input" id="maintenance-notes" rows="3"></textarea>
                    </div>
                    <div style="display: flex; gap: 10px; margin-top: 20px;">
                        <button type="submit" class="btn btn-primary" style="flex: 1;">保存</button>
                        <button type="button" class="btn btn-secondary" style="flex: 1;" onclick="closeModal()">取消</button>
                    </div>
                </form>
            `);
            
            if (vehicleId) {
                updateMileage();
            }
        }

        // 更新里程
        function updateMileage() {
            const select = document.getElementById('maintenance-vehicle');
            const mileage = select.options[select.selectedIndex].dataset.mileage;
            document.getElementById('maintenance-mileage').value = mileage;
        }

        // 添加服务项目
        let itemIndex = 0;
        function addMaintenanceItem() {
            const container = document.getElementById('maintenance-items');
            const itemId = 'item-' + (itemIndex++);
            const itemHTML = `
                <div class="form-row" id="${itemId}" style="background: #f9fafb; padding: 10px; border-radius: 6px; margin-bottom: 10px; align-items:center;">
                    <div style="flex: 2;">
                        <input type="text" class="form-input" placeholder="项目名称" required>
                    </div>
                    <div style="flex: 1;">
                        <input type="number" class="form-input" placeholder="数量" value="1" required>
                    </div>
                    <div style="flex: 1;">
                        <input type="text" class="form-input" placeholder="单位" required>
                    </div>
                    <div style="flex: 1;">
                        <input type="number" step="0.01" class="form-input" placeholder="单价" required>
                    </div>
                    <button type="button" class="btn btn-danger" onclick="document.getElementById('${itemId}').remove()" style="padding: 10px;">×</button>
                </div>
            `;
            container.insertAdjacentHTML('beforeend', itemHTML);
        }



        // 从库存选择商品（新增）
        function selectFromInventory() {
            if (appData.inventory.length === 0) {
                alert('库存为空，请先添加库存商品！');
                return;
            }
            
            const currentVehicleId = document.getElementById('maintenance-vehicle')?.value || '';
            
            showModal('选择库存商品', `
                <div style="max-height: 400px; overflow-y: auto;">
                    <table style="width: 100%;">
                        <thead>
                            <tr>
                                <th>配件名称</th>
                                <th>库存</th>
                                <th>售价</th>
                                <th>操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${appData.inventory.map(item => `
                                <tr>
                                    <td>${item.name}</td>
                                    <td>${item.quantity} ${item.unit}</td>
                                    <td>¥${item.salePrice.toFixed(2)}</td>
                                    <td>
                                        <button class="btn btn-primary" style="padding: 4px 8px;" 
                                                onclick="addInventoryItem('${item.name.replace(/'/g, "\\'")}', '${item.unit}', ${item.salePrice}, '${currentVehicleId}')">选择</button>
                                    </td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
                <div style="margin-top: 20px;">
                    <button class="btn btn-secondary" style="width: 100%;" onclick="openMaintenanceModal('${currentVehicleId}')">返回</button>
                </div>
            `);
        }

        // 添加库存商品到维修记录
        function addInventoryItem(name, unit, price, vehicleId) {
            openMaintenanceModal(vehicleId);
            setTimeout(() => {
                const container = document.getElementById('maintenance-items');
                const itemId = 'item-' + (itemIndex++);
                const itemHTML = `
                    <div class="form-row" id="${itemId}" style="background: #f9fafb; padding: 10px; border-radius: 6px; margin-bottom: 10px; align-items:center;">
                        <div style="flex: 2;">
                            <input type="text" class="form-input" value="${name}" required>
                        </div>
                        <div style="flex: 1;">
                            <input type="number" class="form-input" value="1" required>
                        </div>
                        <div style="flex: 1;">
                            <input type="text" class="form-input" value="${unit}" required>
                        </div>
                        <div style="flex: 1;">
                            <input type="number" step="0.01" class="form-input" value="${price}" required>
                        </div>
                        <button type="button" class="btn btn-danger" onclick="document.getElementById('${itemId}').remove()" style="padding: 10px;">×</button>
                    </div>
                `;
                container.insertAdjacentHTML('beforeend', itemHTML);
            }, 100);
        }

        // 保存维修记录（计算：单价*数量）
        async function saveMaintenance(event) {
            event.preventDefault();
            
            const itemsContainer = document.getElementById('maintenance-items');
            const itemRows = itemsContainer.querySelectorAll('.form-row');
            const items = Array.from(itemRows).map(row => {
                const inputs = row.querySelectorAll('input');
                return {
                    name: inputs[0].value,
                    quantity: parseFloat(inputs[1].value),
                    unit: inputs[2].value,
                    price: parseFloat(inputs[3].value),
                    itemType: inputs[0].value.toLowerCase().includes('更换') ? 'parts' : 'service'
                };
            });
            
            const laborCost = parseFloat(document.getElementById('maintenance-labor').value) || 0;
            const totalCost = items.reduce((sum, item) => sum + (item.quantity * item.price), 0) + laborCost;
            
            const maintenanceData = {
                vehicleId: document.getElementById('maintenance-vehicle').value,
                date: document.getElementById('maintenance-date').value,
                mileage: parseInt(document.getElementById('maintenance-mileage').value),
                type: document.getElementById('maintenance-type').value,
                items: items,
                laborCost: laborCost,
                totalCost: totalCost,
                technician: document.getElementById('maintenance-technician').value,
                notes: document.getElementById('maintenance-notes').value
            };
            
            try {
                await fetch('/api/maintenance', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(maintenanceData)
                });
                
                await loadData();
                closeModal();
                alert('保存成功！');
            } catch (error) {
                alert('保存失败，请重试');
            }
        }

        // === 报价单：弹窗内新增“添加配件（从库存）”按钮与相关函数 ===
        function openQuoteModal() {
            showModal('新建报价单', `
                <form onsubmit="saveQuote(event)">
                    <div class="form-group">
                        <label class="form-label">车辆 *</label>
                        <select class="form-input" id="quote-vehicle" required>
                            <option value="">选择车辆</option>
                            ${appData.vehicles.map(v => {
                                const customer = appData.customers.find(c => c.id === v.customerId);
                                return `<option value="${v.id}">${v.plate} - ${v.brand} ${v.model} (${customer?.name})</option>`;
                            }).join('')}
                        </select>
                    </div>
                    <div class="form-group">
                        <label class="form-label">报价项目</label>
                        <div id="quote-items"></div>
                        <div style="display:flex; gap:10px; margin-top:10px;">
                            <button type="button" class="btn btn-secondary" onclick="addQuoteItem()">+ 手动添加项目</button>
                            <button type="button" class="btn btn-secondary" onclick="saveCurrentQuoteData(); addPartFromInventory()">🧩 从库存添加配件</button>
                        </div>
                    </div>
                    <div class="form-group">
                        <label class="form-label">工时费</label>
                        <input type="number" step="0.01" class="form-input" id="quote-labor" value="0">
                    </div>
                    <div class="form-group">
                        <label class="form-label">备注</label>
                        <textarea class="form-input" id="quote-notes" rows="3"></textarea>
                    </div>
                    <div style="display: flex; gap: 10px; margin-top: 20px;">
                        <button type="submit" class="btn btn-primary" style="flex: 1;">创建报价</button>
                        <button type="button" class="btn btn-secondary" style="flex: 1;" onclick="closeModal()">取消</button>
                    </div>
                </form>
            `);
        }

        // 添加报价项目（手动）
        function addQuoteItem() {
            const container = document.getElementById('quote-items');
            const itemId = 'quote-item-' + (itemIndex++);
            const itemHTML = `
                <div class="form-row" id="${itemId}" style="background: #f9fafb; padding: 10px; border-radius: 6px; margin-bottom: 10px; align-items:center;">
                    <div style="flex: 2;">
                        <input type="text" class="form-input" placeholder="项目名称" required>
                    </div>
                    <div style="flex: 1;">
                        <input type="number" class="form-input" placeholder="数量" value="1" required>
                    </div>
                    <div style="flex: 1;">
                        <input type="text" class="form-input" placeholder="单位" required>
                    </div>
                    <div style="flex: 1;">
                        <input type="number" step="0.01" class="form-input" placeholder="单价" required>
                    </div>
                    <button type="button" class="btn btn-danger" onclick="document.getElementById('${itemId}').remove()" style="padding: 10px;">×</button>
                </div>
            `;
            container.insertAdjacentHTML('beforeend', itemHTML);
        }

        // === 新增：从库存中选择配件并加入报价（会带上 inventoryId、itemType='parts'、fromInventory 标记） ===
        function addPartFromInventory() {
            // 生成库存下拉
            if (!appData.inventory || appData.inventory.length === 0) {
                alert('库存为空，请先添加库存项目');
                return;
            }
            const options = appData.inventory.map(i => `<option value="${i.id}" data-price="${i.salePrice}" data-unit="${i.unit}" data-qty="${i.quantity}">${i.name} (${i.category}) - 库存:${i.quantity}${i.unit} - ¥${i.salePrice.toFixed(2)}</option>`).join('');
            showModal('从库存选择配件', `
                <div class="form-group">
                    <label class="form-label">选择配件</label>
                    <select class="form-input" id="select-part">${options}</select>
                </div>
                <div class="form-row">
                    <div class="form-group">
                        <label class="form-label">数量</label>
                        <input type="number" class="form-input" id="select-qty" value="1" min="1">
                    </div>
                    <div class="form-group">
                        <label class="form-label">单位</label>
                        <input type="text" class="form-input" id="select-unit" value="">
                    </div>
                    <div class="form-group">
                        <label class="form-label">单价（可编辑）</label>
                        <input type="number" step="0.01" class="form-input" id="select-price" value="">
                    </div>
                </div>
                <div style="display:flex; gap:10px; margin-top:10px;">
                    <button class="btn btn-primary" onclick="confirmAddPart()">确认添加</button>
                    <button class="btn btn-secondary" onclick="closeModal()">取消</button>
                </div>
            `);

            // 预填信息
            const sel = document.getElementById('select-part');
            if (sel) {
                document.getElementById('select-unit').value = sel.selectedOptions[0].dataset.unit || '';
                document.getElementById('select-price').value = parseFloat(sel.selectedOptions[0].dataset.price || 0).toFixed(2);
            }
            // 监听更换
            setTimeout(() => {
                const selEl = document.getElementById('select-part');
                if (selEl) {
                    selEl.onchange = () => {
                        document.getElementById('select-unit').value = selEl.selectedOptions[0].dataset.unit || '';
                        document.getElementById('select-price').value = parseFloat(selEl.selectedOptions[0].dataset.price || 0).toFixed(2);
                    };
                }
            }, 50);
        }

        // 临时存储报价单数据
        let tempQuoteData = {
            vehicleId: '',
            labor: 0,
            notes: '',
            items: []
        };

        function confirmAddPart() {
            const sel = document.getElementById('select-part');
            if (!sel) {
                alert('选择配件失败，请重试');
                return;
            }
            
            const qty = parseFloat(document.getElementById('select-qty').value) || 1;
            const price = parseFloat(document.getElementById('select-price').value) || 0;
            const unit = document.getElementById('select-unit').value || sel.selectedOptions[0].dataset.unit;
            const invId = sel.value;
            const name = sel.selectedOptions[0].text.split('(')[0].trim();

            // 将该配件添加到临时存储
            tempQuoteData.items.push({
                name: name,
                quantity: qty,
                unit: unit,
                price: price,
                inventoryId: invId,
                fromInventory: true
            });
            
            // 关闭库存选择窗口并重新打开报价单窗口
            closeModal();
            setTimeout(() => {
                reopenQuoteModal();
            }, 100);
        }
        
        // 重新打开报价单窗口（保持已有数据）
        function reopenQuoteModal() {
            showModal('新建报价单', `
                <form onsubmit="saveQuote(event)">
                    <div class="form-group">
                        <label class="form-label">车辆 *</label>
                        <select class="form-input" id="quote-vehicle" required>
                            <option value="">选择车辆</option>
                            ${appData.vehicles.map(v => {
                                const customer = appData.customers.find(c => c.id === v.customerId);
                                return `<option value="${v.id}" ${v.id === tempQuoteData.vehicleId ? 'selected' : ''}>${v.plate} - ${v.brand} ${v.model} (${customer?.name})</option>`;
                            }).join('')}
                        </select>
                    </div>
                    <div class="form-group">
                        <label class="form-label">报价项目</label>
                        <div id="quote-items"></div>
                        <div style="display:flex; gap:10px; margin-top:10px;">
                            <button type="button" class="btn btn-secondary" onclick="addQuoteItem()">+ 手动添加项目</button>
                            <button type="button" class="btn btn-secondary" onclick="saveCurrentQuoteData(); addPartFromInventory()">🧩 从库存添加配件</button>
                        </div>
                    </div>
                    <div class="form-group">
                        <label class="form-label">工时费</label>
                        <input type="number" step="0.01" class="form-input" id="quote-labor" value="${tempQuoteData.labor}">
                    </div>
                    <div class="form-group">
                        <label class="form-label">备注</label>
                        <textarea class="form-input" id="quote-notes" rows="3">${tempQuoteData.notes}</textarea>
                    </div>
                    <div style="display: flex; gap: 10px; margin-top: 20px;">
                        <button type="submit" class="btn btn-primary" style="flex: 1;">创建报价</button>
                        <button type="button" class="btn btn-secondary" style="flex: 1;" onclick="clearTempQuoteData(); closeModal()">取消</button>
                    </div>
                </form>
            `);
            
            // 恢复已添加的项目
            setTimeout(() => {
                const container = document.getElementById('quote-items');
                tempQuoteData.items.forEach(item => {
                    const itemId = 'quote-item-' + (itemIndex++);
                    const itemHTML = `
                        <div class="form-row" id="${itemId}" style="background: #f9fafb; padding: 10px; border-radius: 6px; margin-bottom: 10px; align-items:center;">
                            <input type="hidden" class="form-input inventory-id" value="${item.inventoryId || ''}">
                            <div style="flex: 2;">
                                <input type="text" class="form-input" value="${item.name}" required>
                            </div>
                            <div style="flex: 1;">
                                <input type="number" class="form-input" value="${item.quantity}" required>
                            </div>
                            <div style="flex: 1;">
                                <input type="text" class="form-input" value="${item.unit}" required>
                            </div>
                            <div style="flex: 1;">
                                <input type="number" step="0.01" class="form-input" value="${item.price}" required>
                            </div>
                            <input type="hidden" class="form-input from-inventory" value="${item.fromInventory || false}">
                            <button type="button" class="btn btn-danger" onclick="document.getElementById('${itemId}').remove()" style="padding: 10px;">×</button>
                        </div>
                    `;
                    container.insertAdjacentHTML('beforeend', itemHTML);
                });
            }, 50);
        }
        
        // 保存当前报价单数据到临时存储
        function saveCurrentQuoteData() {
            const vehicleEl = document.getElementById('quote-vehicle');
            const laborEl = document.getElementById('quote-labor');
            const notesEl = document.getElementById('quote-notes');
            
            if (vehicleEl) tempQuoteData.vehicleId = vehicleEl.value;
            if (laborEl) tempQuoteData.labor = parseFloat(laborEl.value) || 0;
            if (notesEl) tempQuoteData.notes = notesEl.value;
            
            // 收集已添加的项目
            const container = document.getElementById('quote-items');
            if (container) {
                tempQuoteData.items = [];
                const itemRows = container.querySelectorAll('.form-row');
                itemRows.forEach(row => {
                    const inputs = row.querySelectorAll('input:not([type="hidden"])');
                    const inventoryId = row.querySelector('.inventory-id')?.value || '';
                    const fromInventory = row.querySelector('.from-inventory')?.value === 'true';
                    if (inputs.length >= 4) {
                        tempQuoteData.items.push({
                            name: inputs[0].value,
                            quantity: parseFloat(inputs[1].value) || 0,
                            unit: inputs[2].value,
                            price: parseFloat(inputs[3].value) || 0,
                            inventoryId: inventoryId,
                            fromInventory: fromInventory
                        });
                    }
                });
            }
        }
        
        // 清空临时数据
        function clearTempQuoteData() {
            tempQuoteData = {
                vehicleId: '',
                labor: 0,
                notes: '',
                items: []
            };
        }

        // 保存报价单（计算：单价*数量）
        async function saveQuote(event) {
            event.preventDefault();
            
            const itemsContainer = document.getElementById('quote-items');
            const itemRows = itemsContainer.querySelectorAll('.form-row');
            const items = Array.from(itemRows).map(row => {
                const inputs = row.querySelectorAll('input');
                // inputs sequence may vary if from-inventory hidden fields present; safer to pick by index semantics:
                // but we built rows consistently: [hidden inventoryId?, name, qty, unit, price, hidden from-inventory?]
                let idx = 0;
                let inventoryId = null;
                let fromInventory = false;
                if (row.querySelector('.inventory-id')) {
                    inventoryId = row.querySelector('.inventory-id').value;
                }
                if (row.querySelector('.from-inventory')) {
                    fromInventory = row.querySelector('.from-inventory').value === 'true';
                }
                // find visible inputs: name, quantity, unit, price (in that order among visible)
                const visibleInputs = Array.from(row.querySelectorAll('input')).filter(i => !i.classList.contains('inventory-id') && !i.classList.contains('from-inventory') && i.type !== 'hidden');
                const name = visibleInputs[0].value;
                const quantity = parseFloat(visibleInputs[1].value);
                const unit = visibleInputs[2].value;
                const price = parseFloat(visibleInputs[3].value);

                return {
                    name: name,
                    quantity: quantity,
                    unit: unit,
                    price: price,
                    itemType: fromInventory ? 'parts' : (name.toLowerCase().includes('更换') ? 'parts' : 'service'),
                    inventoryId: inventoryId,
                    fromInventory: fromInventory
                };
            });
            
            const laborCost = parseFloat(document.getElementById('quote-labor').value) || 0;
            const totalCost = items.reduce((sum, item) => sum + (item.quantity * item.price), 0) + laborCost;
            
            const quoteData = {
                vehicleId: document.getElementById('quote-vehicle').value,
                date: new Date().toISOString().split('T')[0],
                items: items,
                laborCost: laborCost,
                totalCost: totalCost,
                notes: document.getElementById('quote-notes').value
            };
            
            try {
                await fetch('/api/quotes', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(quoteData)
                });
                
                await loadData();
                clearTempQuoteData();
                closeModal();
                alert('报价单创建成功！');
            } catch (error) {
                console.error(error);
                alert('创建失败，请重试');
            }
        }


        // 通过ID查看报价单详情
        function viewQuoteById(quoteId) {
            const quote = appData.quotes.find(q => q.id === quoteId);
            if (!quote) return;
            
            const vehicle = appData.vehicles.find(v => v.id === quote.vehicleId);
            const customer = appData.customers.find(c => c.id === vehicle?.customerId);
            
            showModal('报价单详情', `
                <div style="line-height: 2;">
                    <p><strong>报价日期:</strong> ${quote.date}</p>
                    <p><strong>车牌号:</strong> ${vehicle?.plate}</p>
                    <p><strong>客户:</strong> ${customer?.name} (${customer?.phone})</p>
                    <p><strong>保养类型:</strong> ${quote.type || ''}</p>
                    <p><strong>技师:</strong> ${quote.technician || ''}</p>
                    <hr style="margin: 15px 0; border: none; border-top: 1px solid #e5e7eb;">
                    <h3 style="margin-bottom: 10px;">服务项目:</h3>
                    <table style="width: 100%; margin-bottom: 15px;">
                        <thead>
                            <tr style="background: #f9fafb;">
                                <th style="padding: 8px; text-align: left;">项目名称</th>
                                <th style="padding: 8px; text-align: center;">数量</th>
                                <th style="padding: 8px; text-align: right;">单价</th>
                                <th style="padding: 8px; text-align: right;">小计</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${(quote.items || []).map(item => `
                                <tr>
                                    <td style="padding: 8px;">${item.name}</td>
                                    <td style="padding: 8px; text-align: center;">${item.quantity} ${item.unit}</td>
                                    <td style="padding: 8px; text-align: right;">¥${item.price.toFixed(2)}</td>
                                    <td style="padding: 8px; text-align: right;">¥${(item.quantity * item.price).toFixed(2)}</td>
                                </tr>
                            `).join('')}
                            <tr style="border-top: 2px solid #e5e7eb;">
                                <td colspan="3" style="padding: 8px; text-align: right;"><strong>工时费:</strong></td>
                                <td style="padding: 8px; text-align: right;"><strong>¥${(quote.laborCost || 0).toFixed(2)}</strong></td>
                            </tr>
                            <tr style="background: #f9fafb;">
                                <td colspan="3" style="padding: 8px; text-align: right;"><strong>总计:</strong></td>
                                <td style="padding: 8px; text-align: right; font-size: 18px; color: #3b82f6;"><strong>¥${(quote.totalCost || 0).toFixed(2)}</strong></td>
                            </tr>
                        </tbody>
                    </table>
                    <p><strong>备注:</strong> ${quote.notes || '无'}</p>
                </div>
                <div style="margin-top: 20px;">
                    <button class="btn btn-secondary" style="width: 100%;" onclick="closeModal()">关闭</button>
                </div>
            `);
        }

        // 通过ID编辑报价单
        let editingQuoteItems = [];
        let editingQuoteId = '';
        function editQuoteById(quoteId) {
            const quote = appData.quotes.find(q => q.id === quoteId);
            if (!quote) return;
            
            editingQuoteItems = JSON.parse(JSON.stringify(quote.items || []));
            editingQuoteId = quoteId;
            
            showModal('修改报价单', `
                <form onsubmit="saveEditedQuote(event)">
                    <div class="form-group">
                        <label class="form-label">报价日期 *</label>
                        <input type="date" class="form-input" id="edit-quote-date" required value="${quote.date}">
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label class="form-label">保养类型 *</label>
                            <input type="text" class="form-input" id="edit-quote-type" required value="${quote.type || ''}">
                        </div>
                        <div class="form-group">
                            <label class="form-label">技师</label>
                            <input type="text" class="form-input" id="edit-quote-technician" value="${quote.technician || ''}">
                        </div>
                    </div>
                    <div class="form-group">
                        <label class="form-label">服务项目</label>
                        <div id="edit-quote-items-container"></div>
                        <button type="button" class="btn btn-secondary" onclick="addItemToEditQuote()" style="margin-top: 10px;">+ 添加项目</button>
                    </div>
                    <div class="form-group">
                        <label class="form-label">工时费</label>
                        <input type="number" step="0.01" class="form-input" id="edit-quote-labor" value="${quote.laborCost || 0}">
                    </div>
                    <div class="form-group">
                        <label class="form-label">备注</label>
                        <textarea class="form-input" id="edit-quote-notes" rows="3">${quote.notes || ''}</textarea>
                    </div>
                    <input type="hidden" id="edit-quote-vehicle" value="${quote.vehicleId}">
                    <div style="display: flex; gap: 10px; margin-top: 20px;">
                        <button type="submit" class="btn btn-primary" style="flex: 1;">保存修改</button>
                        <button type="button" class="btn btn-secondary" style="flex: 1;" onclick="closeModal()">取消</button>
                    </div>
                </form>
            `);
            
            renderEditQuoteItems();
        }

        function renderEditQuoteItems() {
            const container = document.getElementById('edit-quote-items-container');
            if (!container) return;
            container.innerHTML = editingQuoteItems.map((item, index) => `
                <div class="form-row" style="background: #f9fafb; padding: 10px; border-radius: 6px; margin-bottom: 10px; align-items: center;">
                    <div style="flex: 2;">
                        <input type="text" class="form-input" value="${item.name}" onchange="editingQuoteItems[${index}].name = this.value">
                    </div>
                    <div style="flex: 1;">
                        <input type="number" class="form-input" value="${item.quantity}" onchange="editingQuoteItems[${index}].quantity = parseFloat(this.value)">
                    </div>
                    <div style="flex: 1;">
                        <input type="text" class="form-input" value="${item.unit}" onchange="editingQuoteItems[${index}].unit = this.value">
                    </div>
                    <div style="flex: 1;">
                        <input type="number" step="0.01" class="form-input" value="${item.price}" onchange="editingQuoteItems[${index}].price = parseFloat(this.value)">
                    </div>
                    <button type="button" class="btn btn-danger" onclick="editingQuoteItems.splice(${index}, 1); renderEditQuoteItems()" style="padding: 10px;">×</button>
                </div>
            `).join('');
        }

        function addItemToEditQuote() {
            editingQuoteItems.push({
                name: '',
                quantity: 1,
                unit: '个',
                price: 0
            });
            renderEditQuoteItems();
        }

        async function saveEditedQuote(event) {
            event.preventDefault();
            
            const quoteData = {
                id: editingQuoteId,
                vehicleId: document.getElementById('edit-quote-vehicle').value,
                date: document.getElementById('edit-quote-date').value,
                type: document.getElementById('edit-quote-type').value,
                technician: document.getElementById('edit-quote-technician').value,
                items: editingQuoteItems,
                laborCost: parseFloat(document.getElementById('edit-quote-labor').value) || 0,
                notes: document.getElementById('edit-quote-notes').value,
                status: 'pending'
            };
            
            try {
                await fetch(`/api/quotes/${editingQuoteId}`, {
                    method: 'PUT',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(quoteData)
                });
                
                await loadData();
                closeModal();
                alert('报价单修改成功！');
            } catch (error) {
                alert('修改失败，请重试');
            }
        }

        async function deleteQuote(quoteId) {
            if (!confirm('确定要删除此报价单吗？')) return;
            
            try {
                await fetch(`/api/quotes/${quoteId}`, {
                    method: 'DELETE'
                });
                await loadData();
                alert('报价单已删除！');
            } catch (error) {
                alert('删除失败，请重试');
            }
        }

        async function convertQuoteToMaintenance(quoteId) {
            if (!confirm('确定要将此报价单转换为维修记录吗？')) return;
            
            try {
                const res = await fetch(`/api/quotes/${quoteId}/convert-to-maintenance`, { method: 'POST' });
                const result = await res.json();
                if (!res.ok) {
                    alert(result.message || '转换失败');
                    return;
                }
                await loadData();
                alert('已成功转换为维修记录！');
            } catch (error) {
                alert('转换失败，请重试');
            }
        }

        async function confirmInvoice(invoiceId) {
            if (!confirm('确定要确认此结算单吗？')) return;
            
            try {
                await fetch(`/api/invoices/${invoiceId}/confirm`, {
                    method: 'POST'
                });
                await loadData();
                alert('结算已确认！');
            } catch (error) {
                alert('确认失败，请重试');
            }
        }

        // 转换为结算单
        async function convertToInvoice(quoteId) {
            if (!confirm('确定要将此报价单转换为结算单吗？将自动扣减库存。')) return;
            
            try {
                const res = await fetch(`/api/quotes/${quoteId}/convert`, { method: 'POST' });
                const result = await res.json();
                if (!res.ok) {
                    console.error(result);
                    if (result.details) {
                        alert('转换失败：库存不足。详情见控制台并弹窗（JSON）。');
                        alert(JSON.stringify(result.details));
                    } else {
                        alert(result.message || '转换失败');
                    }
                    return;
                }
                await loadData();
                alert('已成功转换为结算单！（待结算状态）');
            } catch (error) {
                alert('转换失败，请重试');
            }
        }

        // 打开备份管理模态框（新增云同步按钮）
        function openBackupModal() {
            showModal('数据管理与备份', `
                <div style="margin-bottom: 20px;">
                    <h3 style="margin-bottom: 10px;">📥 导出备份</h3>
                    <p style="color: #6b7280; font-size: 14px; margin-bottom: 10px;">导出所有数据为JSON格式</p>
                    <button class="btn btn-primary" onclick="exportData()" style="width: 100%;">导出完整数据（JSON）</button>
                </div>
                
                <div style="margin-bottom: 20px;">
                    <h3 style="margin-bottom: 10px;">📤 导入备份</h3>
                    <p style="color: #6b7280; font-size: 14px; margin-bottom: 10px;">从JSON文件恢复数据</p>
                    <input type="file" id="import-file" accept=".json" style="margin-bottom: 10px;">
                    <button class="btn btn-success" onclick="importData()" style="width: 100%;">导入数据</button>
                </div>

                <div style="margin-bottom: 20px;">
                    <h3 style="margin-bottom: 10px;">☁️ 云同步（模拟）</h3>
                    <p style="color: #6b7280; font-size: 14px; margin-bottom: 10px;">点击下方按钮会调用后端同步接口（当前为模拟占位，后续可实现 OAuth 与真实写入）。</p>
                    <div style="display:flex; gap:10px;">
                        <button class="btn btn-primary" onclick="syncToGoogle()" style="flex:1;">同步到 Google Sheet</button>
                        <button class="btn btn-primary" onclick="syncToOneDrive()" style="flex:1;">同步到 OneDrive</button>
                    </div>
                </div>
                
                <div style="margin-bottom: 20px;">
                    <h3 style="margin-bottom: 10px;">📊 数据统计</h3>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                        <div style="background: #f9fafb; padding: 10px; border-radius: 6px;">
                            <div style="color: #6b7280; font-size: 14px;">客户数量</div>
                            <div style="font-size: 24px; font-weight: bold; color: #3b82f6;">${appData.customers.length}</div>
                        </div>
                        <div style="background: #f9fafb; padding: 10px; border-radius: 6px;">
                            <div style="color: #6b7280; font-size: 14px;">车辆数量</div>
                            <div style="font-size: 24px; font-weight: bold; color: #10b981;">${appData.vehicles.length}</div>
                        </div>
                        <div style="background: #f9fafb; padding: 10px; border-radius: 6px;">
                            <div style="color: #6b7280; font-size: 14px;">库存项目</div>
                            <div style="font-size: 24px; font-weight: bold; color: #f97316;">${appData.inventory.length}</div>
                        </div>
                        <div style="background: #f9fafb; padding: 10px; border-radius: 6px;">
                            <div style="color: #6b7280; font-size: 14px;">维修记录</div>
                            <div style="font-size: 24px; font-weight: bold; color: #a855f7;">${appData.maintenanceRecords.length}</div>
                        </div>
                    </div>
                </div>
                
                <div>
                    <h3 style="margin-bottom: 10px; color: #dc2626;">⚠️ 危险操作</h3>
                    <button class="btn btn-danger" onclick="clearAllData()" style="width: 100%;">清空所有数据</button>
                    <p style="color: #6b7280; font-size: 12px; margin-top: 5px; text-align: center;">此操作不可恢复，请务必先备份</p>
                </div>
            `);
        }

        // 导出数据
        async function exportData() {
            try {
                const response = await fetch('/api/export');
                const data = await response.json();
                
                const dataStr = JSON.stringify(data, null, 2);
                const dataBlob = new Blob([dataStr], { type: 'application/json' });
                const url = URL.createObjectURL(dataBlob);
                const link = document.createElement('a');
                link.href = url;
                link.download = `汽车维护数据备份_${new Date().toISOString().split('T')[0]}.json`;
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
                URL.revokeObjectURL(url);
                
                alert('数据导出成功！');
            } catch (error) {
                alert('导出失败，请重试');
            }
        }

        // 导入数据
        async function importData() {
            const fileInput = document.getElementById('import-file');
            const file = fileInput.files[0];
            
            if (!file) {
                alert('请先选择文件');
                return;
            }
            
            const reader = new FileReader();
            reader.onload = async (e) => {
                try {
                    const data = JSON.parse(e.target.result);
                    
                    if (!data.customers || !data.vehicles || !data.inventory) {
                        alert('数据格式不正确，请检查文件！');
                        return;
                    }
                    
                    await fetch('/api/import', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify(data)
                    });
                    
                    await loadData();
                    closeModal();
                    alert('数据导入成功！');
                } catch (error) {
                    alert('导入失败：文件格式错误！');
                }
            };
            reader.readAsText(file);
        }

        // 清空数据
        async function clearAllData() {
            if (!confirm('确定要清空所有数据吗？此操作不可恢复！')) return;
            if (!confirm('再次确认：真的要删除所有数据吗？')) return;
            
            try {
                await fetch('/api/clear', {
                    method: 'POST'
                });
                
                await loadData();
                closeModal();
                alert('所有数据已清空！');
            } catch (error) {
                alert('操作失败，请重试');
            }
        }

        // === 云同步前端调用（模拟） ===
        async function syncToGoogle() {
            try {
                const res = await fetch('/api/sync/google', { method: 'POST' });
                const result = await res.json();
                alert(result.message || '已触发 Google 同步（模拟）');
            } catch (e) {
                alert('同步失败，请检查网络或后端');
            }
        }
        async function syncToOneDrive() {
            try {
                const res = await fetch('/api/sync/onedrive', { method: 'POST' });
                const result = await res.json();
                alert(result.message || '已触发 OneDrive 同步（模拟）');
            } catch (e) {
                alert('同步失败，请检查网络或后端');
            }
        }

        // 显示模态框
        function showModal(title, content) {
            const modal = document.getElementById('modal-container');
            modal.innerHTML = `
                <div class="modal active">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h2>${title}</h2>
                            <button class="modal-close" onclick="closeModal()">×</button>
                        </div>
                        <div class="modal-body">
                            ${content}
                        </div>
                    </div>
                </div>
            `;
        }

        // 关闭模态框
        function closeModal() {
            document.getElementById('modal-container').innerHTML = '';
        }

        // 页面加载时初始化
        window.addEventListener('DOMContentLoaded', loadData);
    </script>
</body>
</html>
'''

if __name__ == '__main__':
    print("=" * 60)
    print("🚗 汽车维护保养管理系统（增强版）")
    print("=" * 60)
    print()
    print("系统正在启动...")
    print()
    print("启动成功！请在浏览器中打开以下地址：")
    print()
    print("    👉 http://localhost:5000")
    print()
    print("按 Ctrl+C 停止服务器")
    print("=" * 60)
    print()
    
    app.run(host='0.0.0.0', port=5000, debug=True)
