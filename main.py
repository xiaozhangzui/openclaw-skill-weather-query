#!/usr/bin/env python3
import requests
import sys
import json
import os
import hmac
import hashlib
import base64
import urllib.parse
import uuid
import time

# 读取彩云天气API密钥
def get_caiyun_credentials():
    try:
        with open(os.path.expanduser("~/.caiyun_credentials"), "r") as f:
            key, secret = f.read().strip().split(":")
            return key, secret
    except:
        return None, None

APP_KEY, APP_SECRET = get_caiyun_credentials()

# 导入城市经纬度数据
from cities import CITY_GEO

def sign(method, path, query, nonce, timestamp):
    """计算彩云天气API签名"""
    # 1. 对query参数排序
    sorted_keys = sorted(query.keys())
    query_parts = []
    for k in sorted_keys:
        encoded_key = urllib.parse.quote_plus(k, safe="")
        encoded_value = urllib.parse.quote_plus(query[k], safe="")
        query_parts.append(f"{encoded_key}={encoded_value}")
    query_str = "&".join(query_parts)
    
    # 2. 构建签名字符串
    string_to_sign = ":".join([method, path, query_str, APP_KEY, nonce, timestamp])
    
    # 3. HMAC-SHA256计算
    h = hmac.new(APP_SECRET.encode("utf-8"), string_to_sign.encode("utf-8"), hashlib.sha256)
    
    # 4. URL安全Base64编码
    signature = base64.urlsafe_b64encode(h.digest()).decode("utf-8")
    return signature

def get_weather(city, type="current"):
    if not APP_KEY or not APP_SECRET:
        print("❌ 未配置彩云天气API密钥")
        return
    
    # 获取城市经纬度
    if city not in CITY_GEO:
        print(f"❌ 暂不支持城市：{city}，已支持的城市：{', '.join(sorted(CITY_GEO.keys()))}")
        return
    
    lon, lat = CITY_GEO[city]
    nonce = str(uuid.uuid4())
    timestamp = str(int(time.time()))
    
    try:
        if type == "current":
            path = f"/v2.6/{APP_KEY}/{lon},{lat}/realtime"
            query = {}
            signature = sign("GET", path, query, nonce, timestamp)
            
            headers = {
                "x-cy-nonce": nonce,
                "x-cy-timestamp": timestamp,
                "x-cy-signature": signature
            }
            
            url = f"https://api.caiyunapp.com{path}"
            response = requests.get(url, headers=headers, timeout=10)
            data = response.json()
            
            if data['status'] == 'ok':
                realtime = data['result']['realtime']
                weather_map = {
                    "CLEAR_DAY": "晴天", "CLEAR_NIGHT": "晴夜",
                    "PARTLY_CLOUDY_DAY": "多云", "PARTLY_CLOUDY_NIGHT": "多云",
                    "CLOUDY": "阴天", "LIGHT_RAIN": "小雨",
                    "MODERATE_RAIN": "中雨", "HEAVY_RAIN": "大雨",
                    "STORM_RAIN": "暴雨", "LIGHT_SNOW": "小雪",
                    "MODERATE_SNOW": "中雪", "HEAVY_SNOW": "大雪",
                    "FOG": "雾", "HAZE": "雾霾", "WIND": "大风",
                    "LIGHT_HAZE": "轻度雾霾"
                }
                wea = weather_map.get(realtime['skycon'], realtime['skycon'])
                
                print(f"🌤️  {city} 实时天气")
                print("="*40)
                print(f"温度：{int(realtime['temperature'])}℃")
                print(f"体感：{int(realtime['apparent_temperature'])}℃")
                print(f"天气：{wea}")
                print(f"湿度：{int(realtime['humidity']*100)}%")
                print(f"气压：{int(realtime['pressure']/1000)}hPa")
                print(f"能见度：{realtime['visibility']}km")
                print(f"风向：{int(realtime['wind']['direction'])}°，{int(realtime['wind']['speed'])} km/h")
                print(f"更新时间：{time.strftime('%Y-%m-%d %H:%M', time.localtime())}")
                print()
                
        elif type == "forecast":
            # 每日预报API
            path = f"/v2.6/{APP_KEY}/{lon},{lat}/daily"
            query = {"dailysteps": "3"}
            signature = sign("GET", path, query, nonce, timestamp)
            
            headers = {
                "x-cy-nonce": nonce,
                "x-cy-timestamp": timestamp,
                "x-cy-signature": signature
            }
            
            url = f"https://api.caiyunapp.com{path}?dailysteps=3"
            response = requests.get(url, headers=headers, timeout=10)
            data = response.json()
            
            if data['status'] == 'ok':
                daily = data['result']['daily']
                weather_map = {
                    "CLEAR_DAY": "晴天", "CLEAR_NIGHT": "晴夜",
                    "PARTLY_CLOUDY_DAY": "多云", "PARTLY_CLOUDY_NIGHT": "多云",
                    "CLOUDY": "阴天", "LIGHT_RAIN": "小雨",
                    "MODERATE_RAIN": "中雨", "HEAVY_RAIN": "大雨",
                    "STORM_RAIN": "暴雨", "LIGHT_SNOW": "小雪",
                    "MODERATE_SNOW": "中雪", "HEAVY_SNOW": "大雪",
                    "FOG": "雾", "HAZE": "雾霾", "WIND": "大风",
                    "LIGHT_HAZE": "轻度雾霾"
                }
                
                print(f"🌤️  {city} 未来3天天气预报")
                print("="*40)
                for i in range(3):
                    day = daily['skycon'][i]
                    temp = daily['temperature'][i]
                    date = day['date'].split('T')[0]
                    wea = weather_map.get(day['value'], day['value'])
                    print(f"📅 {date}")
                    print(f"   天气：{wea}")
                    print(f"   温度：{int(temp['min'])} ~ {int(temp['max'])}℃")
                    print(f"   降水概率：{int(daily['precipitation'][i]['probability']*100)}%")
                    print()
                    
        elif type == "aqi":
            path = f"/v2.6/{APP_KEY}/{lon},{lat}/air"
            query = {}
            signature = sign("GET", path, query, nonce, timestamp)
            
            headers = {
                "x-cy-nonce": nonce,
                "x-cy-timestamp": timestamp,
                "x-cy-signature": signature
            }
            
            url = f"https://api.caiyunapp.com{path}"
            response = requests.get(url, headers=headers, timeout=10)
            data = response.json()
            
            if data['status'] == 'ok':
                aqi = data['result']['realtime']
                level_map = {
                    0: "优", 1: "良", 2: "轻度污染", 3: "中度污染",
                    4: "重度污染", 5: "严重污染"
                }
                level = level_map.get(aqi['aqi']['chn'] // 50, "未知")
                print(f"💨 {city} 空气质量")
                print("="*40)
                print(f"空气质量指数（AQI）：{aqi['aqi']['chn']}")
                print(f"空气质量等级：{aqi['description']['chn']}")
                print(f"PM2.5：{aqi['pm25']} μg/m³")
                print(f"PM10：{aqi['pm10']} μg/m³")
                print(f"臭氧（O3）：{aqi['o3']} μg/m³")
                print(f"二氧化氮（NO2）：{aqi['no2']} μg/m³")
                print(f"二氧化硫（SO2）：{aqi['so2']} μg/m³")
                print()
                
    except Exception as e:
        print(f"❌ 查询失败：{str(e)}")
        print("请检查API密钥是否正确，或稍后再试")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("使用方法：")
        print("  python main.py current <城市名>  # 查询实时天气")
        print("  python main.py forecast <城市名> # 查询未来3天预报")
        print("  python main.py aqi <城市名>      # 查询空气质量")
        sys.exit(1)    
    type = sys.argv[1]
    city = sys.argv[2]    
    get_weather(city, type)
